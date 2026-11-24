#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
===============================================================================
PROTOTIPO 2 — SERVIDOR LOCAL DEL MODO DESARROLLADOR
===============================================================================

Sirve la página del Prototipo 2 y una pequeña API que ejecuta el motor de
'notebooks/horarios' sobre una instancia editada en la pestaña "Edición" (modo
desarrollador): dotación docente, asignación profesor-curso y electivos.

  GET  /api/estado      Métodos disponibles (heurísticas, metaheurísticas y modelo
                        matemático), sus parámetros y los solvers de OR-Tools instalados.
  GET  /api/instancia   Instancia original (datos 2026 de DatosColegio) en el formato
                        que edita la página.
  POST /api/resolver    Resuelve una instancia con el método pedido y retorna tiempos,
                        función objetivo, auditoría y, si se pide, el horario completo
                        con el mismo formato que datos/horarios_<año>.js. Con
                        'peso_ventanas' > 0 (interruptor "Minimizar ventanas docentes"),
                        todos los métodos minimizan 1000 · duras + peso · ventanas.
  POST /api/exportar    Documentos del horario que muestra la página (2026, 2027 o un resultado):
                        horarios de los cursos en PDF, Word o Excel (formato HORARIO CURSOS
                        2026) y distribución horaria docente en PDF o Word (formato del Word
                        2026). En local también los guarda en Outputs/ con un nombre único.

La instancia editada se aplica sobre DatosColegio solo mientras dura cada resolución
(y una a la vez), así que el motor, el validador y el exportador trabajan sin cambios.

La misma API se publica en Vercel con las funciones de api/ (en esta carpeta, que es el Root
Directory del proyecto de Vercel): usan ManejadorVercel, definido aquí. Allí el motor no está en
../../notebooks sino instalado como paquete (ver pyproject.toml y notebooks/pyproject.toml).

Uso:
    python "Prototipos/Prototipo 2/servidor.py"              # http://localhost:8765
    python "Prototipos/Prototipo 2/servidor.py" --abrir      # y abre el navegador
    python "Prototipos/Prototipo 2/servidor.py" --puerto 9000
    python "Prototipos/Prototipo 2/servidor.py" --origen https://mi-app.vercel.app
        # además acepta a esa página publicada (si su solver en línea no está disponible)

Requiere lo mismo que el motor; el modelo matemático, además, OR-Tools (pip install ortools).
"""

import argparse
import copy
import inspect
import io
import json
import os
import random
import sys
import threading
import time
import webbrowser
from collections import defaultdict
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, 'notebooks'))
sys.path.insert(0, AQUI)

import exportar_datos as EX  # noqa: E402  (también deja 'notebooks' en sys.path)
from horarios import (DatosColegio as D, ExportadorExcel, HorarioEscolar, METAHEURISTICAS,  # noqa: E402
                      POR_DEFECTO, MotorHorarios, ValidadorRestricciones, crear_metaheuristica)
from horarios.modelo import ModeloHorario  # noqa: E402
from horarios.salidas import documentos as DOC  # noqa: E402

PUERTO = 8765
MAX_CUERPO = 4 * 1024 * 1024        # bytes de una petición (el horario completo pesa ≈ 0,5 MB)
EN_VERCEL = bool(os.environ.get('VERCEL'))   # funciones de api/ desplegadas en Vercel (ver vercel.json)
# Segundos máximos que acepta una resolución. En Vercel la función se corta a los 300 s
# (plan Hobby), así que se deja margen para armar el modelo y enviar la respuesta.
TIEMPO_MAX_TOPE = 240 if EN_VERCEL else 600
CANDADO = threading.Lock()          # una resolución a la vez (DatosColegio es global)

# -----------------------------------------------------------------------------
# Catálogo de métodos
# -----------------------------------------------------------------------------


# Las metaheurísticas parten de la heurística constructiva voraz (solución inicial) y usan los mismos
# movimientos (intercambios de sesiones dentro de un curso); se diferencian en su estrategia de búsqueda
METODOS = [
    {'id': 'ils', 'nombre': 'Búsqueda local iterada (ILS)', 'tipo': 'metaheurística',
     'descripcion': 'Construcción voraz y luego: descenso de mayor pendiente hasta un óptimo local, perturbación '
                    '(intercambios al azar) y aceptación de la nueva solución si no es peor.'},
    {'id': 'its', 'nombre': 'Búsqueda tabú iterada (ITS)', 'tipo': 'metaheurística',
     'descripcion': 'Construcción voraz y luego: búsqueda tabú (acepta el mejor intercambio admisible aunque '
                    'empeore, con lista tabú y aspiración), perturbación y aceptación. Método por defecto.'},
    {'id': 'sa', 'nombre': 'Recocido simulado (SA)', 'tipo': 'metaheurística',
     'descripcion': 'Construcción voraz y luego: en cada paso un intercambio al azar de una sesión en conflicto, que se '
                    'acepta si no empeora o, si empeora, con probabilidad exp(−Δ/T); la temperatura T baja de a poco '
                    'y se recalienta al llegar al mínimo.'},
    {'id': 'vns', 'nombre': 'Búsqueda de vecindario variable (VNS)', 'tipo': 'metaheurística',
     'descripcion': 'Construcción voraz y luego: agitación con k · 2 intercambios al azar, descenso de mayor pendiente y '
                    'cambio de vecindario: si mejora vuelve a k = 1; si no, agita más fuerte (k + 1, hasta k_max).'},
    {'id': 'alns', 'nombre': 'Búsqueda adaptativa en vecindarios grandes (ALNS)', 'tipo': 'metaheurística',
     'descripcion': 'Construcción voraz y luego: retira varias sesiones de algunos cursos y las vuelve a ubicar '
                    '(destrucción y reparación), con operadores elegidos por una ruleta que aprende cuáles funcionan '
                    'mejor, y aceptación de recocido simulado.'},
    {'id': 'ga', 'nombre': 'Algoritmo genético (GA)', 'tipo': 'metaheurística',
     'descripcion': 'Población de horarios (construcciones voraces): selección por torneo, cruce que hereda la semana '
                    'de cada curso de uno de los padres, mutación, mejora local de cada hijo y reemplazo del peor.'},
    {'id': 'modelo', 'nombre': 'Modelo matemático', 'tipo': 'modelo exacto',
     'descripcion': 'Programación lineal entera (Gurobi u OR-Tools): las restricciones duras van como restricciones.'},
]
IDS_METODOS = {m['id'] for m in METODOS}

# Ayuda de cada parámetro: '<método>.<parámetro>' o, si es común, solo '<parámetro>'
AYUDA_PARAMETROS = {
    'perturbaciones': 'Intercambios al azar de cada perturbación (k)',
    'laterales': 'Movimientos laterales seguidos (sin cambiar f(x)) que admite el descenso',
    'tabu_min': 'Permanencia mínima de un movimiento en la lista tabú (pasos)',
    'tabu_rango': 'Rango aleatorio que se suma a la permanencia tabú',
    'largo_tabu': 'Pasos sin mejora que cierran cada búsqueda tabú (luego se perturba)',
    'sa.temperatura_inicial': 'Temperatura T0, en unidades de f(x): con T = 1000 una violación más se acepta con prob. 0,37',
    'sa.temperatura_final': 'Bajo esta temperatura se recalienta a T0 desde la mejor solución',
    'sa.enfriamiento': 'Factor de enfriamiento geométrico: T = factor · T',
    'intentos_por_temperatura': 'Intercambios propuestos con la misma temperatura',
    'k_max': 'Cantidad de vecindarios de agitación N1 … Nk_max',
    'intercambios_por_k': 'La agitación en Nk hace k · este número de intercambios al azar',
    'cursos_destruir': 'Cursos de los que se retiran sesiones en cada iteración',
    'sesiones_por_curso': 'Sesiones que se retiran de cada curso (y luego se vuelven a ubicar)',
    'segmento': 'Iteraciones entre actualizaciones de los pesos de los operadores',
    'reaccion': 'Peso del último segmento al actualizar (0 = pesos fijos, 1 = solo el último)',
    'alns.temperatura_inicial': 'Temperatura inicial de la aceptación de recocido simulado (unidades de f(x))',
    'alns.enfriamiento': 'T = factor · T en cada iteración',
    'alns.temperatura_final': 'La temperatura no baja de este valor',
    'poblacion': 'Individuos (horarios) de la población',
    'torneo': 'Individuos al azar que compiten para ser padre (gana el de menor f(x))',
    'prob_cruce': 'Probabilidad de cruzar a los padres (si no, el hijo es copia del primero)',
    'prob_mutacion': 'Probabilidad de mutar a cada hijo',
    'intensidad_mutacion': 'Intercambios al azar de sesiones en conflicto en cada mutación',
    'mejora_local': 'Intercambios al azar que se prueban en cada hijo y se conservan si no empeoran (0 = GA puro)',
}

# GUROBI se usa con gurobipy (modelo_matematico.SolverGurobi), nunca a través de OR-Tools: con una
# DLL de Gurobi incompatible, OR-Tools aborta el proceso al crearlo
SOLVERS = ['GUROBI', 'CP-SAT', 'HIGHS', 'SCIP', 'CBC']
SOLVERS_ORTOOLS = ['CP-SAT', 'HIGHS', 'SCIP', 'CBC']
_solvers_disponibles = None
_gurobi = None


def parametros_de(clase):
    """Parámetros numéricos propios del constructor de un método (sin max_pasos ni tiempo_max)."""
    firma = inspect.signature(clase.__init__)
    ayuda = lambda n: AYUDA_PARAMETROS.get(f'{clase.nombre}.{n}') or AYUDA_PARAMETROS.get(n, '')   # noqa: E731
    return [{'nombre': n, 'defecto': p.default, 'ayuda': ayuda(n)}
            for n, p in firma.parameters.items()
            if n not in ('self', 'max_pasos', 'tiempo_max') and isinstance(p.default, (int, float))
            and not isinstance(p.default, bool)]


def estado_gurobi():
    """
    Gurobi (gurobipy) y su licencia, revisados una vez. La licencia gratuita que trae gurobipy
    solo admite modelos de hasta 2000 variables y el del horario tiene unas 7000, así que se
    prueba con un modelo de 2100 variables: 'completa' (licencia del equipo o WLS), 'limitada'
    o 'sin licencia'.
    """
    global _gurobi
    if _gurobi is None:
        try:
            import gurobipy as gp
        except ImportError:
            _gurobi = {'version': None, 'licencia': None, 'detalle': 'gurobipy no está instalado'}
            return _gurobi
        version = '.'.join(str(n) for n in gp.gurobi.version())
        from modelo_matematico import credenciales_wls, entorno_gurobi
        wls = credenciales_wls() is not None
        try:
            prueba = gp.Model(env=entorno_gurobi())
            x = prueba.addVars(2100, vtype=gp.GRB.BINARY)
            prueba.addConstr(x.sum() >= 1)
            prueba.optimize()
            prueba.dispose()
            _gurobi = {'version': version, 'licencia': 'completa', 'wls': wls, 'detalle': ''}
        except gp.GurobiError as error:
            limitada = getattr(error, 'errno', None) == 10010
            _gurobi = {'version': version, 'licencia': 'limitada' if limitada else 'sin licencia', 'wls': wls,
                       'detalle': ('Solo está la licencia gratuita de gurobipy (hasta 2000 variables) y el modelo '
                                   'tiene unas 7000: pega el contenido de tu gurobi.lic (WLSACCESSID, WLSSECRET y '
                                   'LICENSEID) en las variables de entorno del servidor') if limitada else str(error)}
    return _gurobi


def solvers_disponibles():
    """Solvers del modelo matemático que se pueden usar en esta instalación (se calcula una vez)."""
    global _solvers_disponibles
    if _solvers_disponibles is None:
        try:
            from ortools.linear_solver import pywraplp
            import ortools
            disponibles = [s for s in SOLVERS_ORTOOLS if pywraplp.Solver.CreateSolver(s) is not None]
            version = getattr(ortools, '__version__', 'instalado')
        except ImportError:
            disponibles, version = [], None
        gurobi = estado_gurobi()
        if gurobi['licencia'] == 'completa':
            disponibles.insert(0, 'GUROBI')
        _solvers_disponibles = {'ortools': version, 'solvers': disponibles, 'gurobi': gurobi,
                                'solver_defecto': 'GUROBI' if 'GUROBI' in disponibles else 'CP-SAT'}
    return _solvers_disponibles


def estado_api():
    metodos = []
    for m in METODOS:
        clase = METAHEURISTICAS.get(m['id'])
        metodos.append({**m, 'parametros': parametros_de(clase) if clase else [],
                        'defecto': m['id'] == POR_DEFECTO})
    return {'ok': True, 'version': 2, 'metodos': metodos, **solvers_disponibles(),
            'python': sys.version.split()[0], 'entorno': 'vercel' if EN_VERCEL else 'local',
            'tiempo_max_tope': TIEMPO_MAX_TOPE}


# -----------------------------------------------------------------------------
# Instancia editable
# -----------------------------------------------------------------------------
# JORNADAS y ANIO_HORARIO no se editan, pero la exportación los ajusta al horario que recibe
# (el 2026 tiene las jornadas del Excel) y así también vuelven a su valor al terminar
CAMPOS = ('DEPARTAMENTOS', 'PROFESORES_JEFES', 'FRANJAS_ELECTIVOS', 'ELECTIVOS_OFERTA',
          'HORAS_NO_LECTIVAS', 'FRANJAS_FIJAS', '_malla_cache', 'JORNADAS', 'ANIO_HORARIO')
D.get_malla_curricular()   # llena la caché para copiarla
ORIGINAL = {k: copy.deepcopy(getattr(D, k)) for k in CAMPOS}
SALAS = [nombre for nombre, tipo, _ in EX.ESPACIOS if tipo == 'sala']


class ErrorInstancia(ValueError):
    """La instancia enviada por la página no es válida."""


def instancia_base():
    """Instancia original (datos 2026) en el formato que edita la página."""
    malla = ORIGINAL['_malla_cache']
    return {
        'version': 1,
        'departamentos': [depto for depto, _ in ORIGINAL['DEPARTAMENTOS']],
        'docentes': [{'nombre': d, 'departamento': depto, 'original': d}
                     for depto, nombres in ORIGINAL['DEPARTAMENTOS'] for d in nombres],
        'jefes': dict(ORIGINAL['PROFESORES_JEFES']),
        'malla': {c: [{'asignatura': a, 'horas': h, 'docentes': list(D.docentes_de(doc)), 'espacio': e}
                      for a, h, doc, e in malla[c] if not a.startswith('Formación Diferenciada')]
                  for c in D.todos_los_cursos()},
        'franjas': {nivel: [{'periodos': [{'dia': dia, 'bloque': b} for dia, b in f['periodos']],
                             'grupos': [{'asignatura': a, 'seccion': s, 'docente': doc, 'sala': sala, 'etiqueta': et}
                                        for a, s, doc, sala, et in f['grupos']]}
                            for f in franjas]
                    for nivel, franjas in ORIGINAL['FRANJAS_ELECTIVOS'].items()},
        'franjas_fijas': ORIGINAL['FRANJAS_FIJAS'],
        'salas': SALAS,
    }


def _texto(valor, campo, largo=80):
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorInstancia(f'Falta {campo}')
    valor = ' '.join(valor.split())
    if len(valor) > largo:
        raise ErrorInstancia(f'{campo} es demasiado largo: "{valor[:30]}…"')
    return valor


def _etiqueta(asignatura, seccion):
    """Etiqueta corta para la grilla de una sala: 'ECONOMÍA S.1'."""
    palabra = asignatura.split()[0].rstrip(',')
    return f'{palabra[:12]} {seccion}'


def convertir_instancia(inst):
    """Valida la instancia de la página y retorna los atributos de DatosColegio que reemplaza."""
    if not isinstance(inst, dict):
        raise ErrorInstancia('La instancia debe ser un objeto JSON')

    # Docentes y departamentos
    deptos = [depto for depto, _ in ORIGINAL['DEPARTAMENTOS']]
    por_depto = {depto: [] for depto in deptos}
    nombres, no_lectivas = set(), {}
    for d in inst.get('docentes') or []:
        nombre = _texto(d.get('nombre'), 'el nombre de un docente', 60)
        if nombre in nombres:
            raise ErrorInstancia(f'Docente repetido: {nombre}')
        if d.get('departamento') not in por_depto:
            raise ErrorInstancia(f'Departamento desconocido para {nombre}')
        nombres.add(nombre)
        por_depto[d['departamento']].append(nombre)
        original = d.get('original')
        if original in ORIGINAL['HORAS_NO_LECTIVAS']:
            no_lectivas[nombre] = copy.deepcopy(ORIGINAL['HORAS_NO_LECTIVAS'][original])
    if not nombres:
        raise ErrorInstancia('La instancia no tiene docentes')

    def docente(nombre, donde):
        if nombre not in nombres:
            raise ErrorInstancia(f'{donde}: el docente "{nombre}" no está en la dotación')
        return nombre

    # Profesores jefes
    jefes_in = inst.get('jefes') or {}
    jefes = {c: docente(jefes_in.get(c), f'Jefatura de {c}') for c in D.CURSOS}

    # Mallas: misma estructura que la original; solo cambian los docentes
    malla_in = inst.get('malla') or {}
    malla = {}
    for c in D.todos_los_cursos():
        base = [fila for fila in ORIGINAL['_malla_cache'][c] if not fila[0].startswith('Formación Diferenciada')]
        filas = malla_in.get(c)
        if not isinstance(filas, list) or len(filas) != len(base):
            raise ErrorInstancia(f'La malla de {c} no coincide con la original')
        malla[c] = []
        for fila, (asig, horas, doc0, espacio) in zip(filas, base):
            if fila.get('asignatura') != asig or fila.get('horas') != horas or fila.get('espacio') != espacio:
                raise ErrorInstancia(f'{c}: solo se pueden cambiar los docentes de "{asig}"')
            docs = fila.get('docentes') or []
            if len(docs) != len(D.docentes_de(doc0)):
                raise ErrorInstancia(f'{c} - {asig}: se esperan {len(D.docentes_de(doc0))} docente(s)')
            docs = [docente(x, f'{c} - {asig}') for x in docs]
            if len(set(docs)) != len(docs):
                raise ErrorInstancia(f'{c} - {asig}: la co-docencia necesita dos docentes distintos')
            malla[c].append((asig, horas, docs[0] if len(docs) == 1 else tuple(docs), espacio))

    # Franjas de electivos: mismos periodos; cambian los grupos (asignatura, sección, docente, sala)
    franjas_in = inst.get('franjas') or {}
    franjas, oferta = {}, {}
    for nivel, lista in ORIGINAL['FRANJAS_ELECTIVOS'].items():
        recibidas = franjas_in.get(nivel)
        if not isinstance(recibidas, list) or len(recibidas) != len(lista):
            raise ErrorInstancia(f'Las franjas de {nivel} no coinciden con las originales')
        franjas[nivel] = []
        oferta[nivel] = []
        for k, (franja, recibida) in enumerate(zip(lista, recibidas), 1):
            grupos = recibida.get('grupos') or []
            if not 1 <= len(grupos) <= 10:
                raise ErrorInstancia(f'{nivel}, franja {k}: debe tener entre 1 y 10 electivos')
            usados = set()
            nuevos = []
            for g in grupos:
                asig = _texto(g.get('asignatura'), f'el nombre de un electivo ({nivel}, franja {k})').upper()
                seccion = _texto(g.get('seccion'), f'la sección de {asig}', 12)
                doc = docente(g.get('docente'), f'{asig} ({nivel}, franja {k})')
                if doc in usados:
                    raise ErrorInstancia(f'{nivel}, franja {k}: {doc} no puede dictar dos electivos a la vez')
                usados.add(doc)
                sala = g.get('sala')
                if sala not in SALAS:
                    raise ErrorInstancia(f'{asig} ({nivel}, franja {k}): sala desconocida "{sala}"')
                etiqueta = g.get('etiqueta')
                etiqueta = ' '.join(etiqueta.split())[:24] if isinstance(etiqueta, str) and etiqueta.strip() \
                    else _etiqueta(asig, seccion)
                nuevos.append((asig, seccion, doc, sala, etiqueta))
                if asig not in oferta[nivel]:
                    oferta[nivel].append(asig)
            franjas[nivel].append({'periodos': copy.deepcopy(franja['periodos']),
                                   'etiquetas': copy.deepcopy(franja['etiquetas']),
                                   'grupos': nuevos})
        # Los electivos que ya existían conservan el orden de la tabla de horas original; los nuevos van al final
        orden = ORIGINAL['ELECTIVOS_OFERTA'].get(nivel, [])
        oferta[nivel].sort(key=lambda a: orden.index(a) if a in orden else len(orden))

    # Filas de las franjas en la malla de 3° y 4° medio (como en get_malla_curricular)
    for nivel, lista in franjas.items():
        for k, franja in enumerate(lista, 1):
            docentes = tuple(dict.fromkeys(g[2] for g in franja['grupos']))
            for seccion in ('A', 'B'):
                malla[f'{nivel} {seccion}'].append((D.nombre_franja(k), 6, docentes, 'Salas electivos'))

    return {
        'DEPARTAMENTOS': [(depto, por_depto[depto]) for depto in deptos],
        'PROFESORES_JEFES': jefes,
        'FRANJAS_ELECTIVOS': franjas,
        'ELECTIVOS_OFERTA': oferta,
        'HORAS_NO_LECTIVAS': no_lectivas,
        # False: el solver elige los periodos de cada franja (ver DatosColegio.FRANJAS_FIJAS)
        'FRANJAS_FIJAS': inst.get('franjas_fijas', True) is not False,
        '_malla_cache': malla,
    }


@contextmanager
def instancia_aplicada(inst):
    """Aplica la instancia (None = la original) sobre DatosColegio mientras dura el bloque."""
    with CANDADO:
        valores = convertir_instancia(inst) if inst is not None else copy.deepcopy(ORIGINAL)
        for k, v in valores.items():
            setattr(D, k, v)
        try:
            yield
        finally:
            for k, v in ORIGINAL.items():
                setattr(D, k, copy.deepcopy(v))


# -----------------------------------------------------------------------------
# Resolución
# -----------------------------------------------------------------------------
def _numero(valor, defecto, minimo, maximo, entero=False):
    if valor is None or valor == '':
        return defecto
    try:
        valor = int(valor) if entero else float(valor)
    except (TypeError, ValueError):
        raise ErrorInstancia(f'Valor numérico inválido: {valor!r}')
    return max(minimo, min(maximo, valor))


def ms(segundos):
    return None if segundos is None else round(segundos * 1000, 1)


def desglose(modelo):
    """Violaciones duras por tipo de restricción: D docente, F familia, R sala, G gimnasio."""
    d = {'D': 0, 'F': 0, 'R': 0, 'G': 0}
    for k in modelo.malos:
        d[k[0]] = d.get(k[0], 0) + modelo.costo_clave(k)[1]
    return d


def recortar(historial, maximo=400):
    """Historial de convergencia [(t_ms, paso, costo, duras)] con a lo más 'maximo' puntos."""
    filas = [[ms(t), paso, costo, duras] for t, paso, costo, duras in historial]
    if len(filas) <= maximo:
        return filas
    paso = (len(filas) - 1) / (maximo - 1)
    return [filas[round(i * paso)] for i in range(maximo)]


def auditoria(horario):
    a = EX.exportar_auditoria(horario)
    return {'valido': a['valido'], 'totalErrores': a['totalErrores'], 'errores': a['errores'][:40],
            'metricas': a['metricas'], 'criterios': a['criterios']}


def resolver_heuristico(metodo, semilla, tiempo_max, max_pasos, parametros, peso_ventanas=0):
    validos = {p['nombre']: p['defecto'] for p in parametros_de(METAHEURISTICAS[metodo])}
    extra = {}
    for nombre, valor in (parametros or {}).items():
        if nombre in validos:
            extra[nombre] = _numero(valor, validos[nombre], 0, 10 ** 7, isinstance(validos[nombre], int))
    mejora = crear_metaheuristica(metodo, max_pasos=max_pasos, tiempo_max=tiempo_max, **extra)
    parametros = extra
    motor = MotorHorarios(seed=semilla, max_pasos=max_pasos, metaheuristica=mejora, tiempo_max=tiempo_max,
                          peso_ventanas=peso_ventanas)
    horario = motor.generar()
    e, t = motor.estadisticas, motor.tiempos
    return horario, motor.modelo, {
        'costo_inicial': e['costo_construccion'],
        'duras_iniciales': e['duras_construccion'],
        'costo_final': e['costo_final'],
        'duras_finales': e['duras_finales'],
        'ventanas_iniciales': e['ventanas_construccion'],   # None sin ventanas en f(x)
        'ventanas_finales': e['ventanas_finales'],
        'desglose': desglose(motor.modelo),
        'pasos': e['pasos'],
        'pasos_factibilidad': e.get('pasos_factibilidad'),   # con ventanas: pasos de cada fase
        'pasos_ventanas': e.get('pasos_ventanas'),
        'pasos_por_s': round(e['pasos'] / t['busqueda']) if t['busqueda'] > 0 else None,
        'motivo_parada': e['motivo_parada'],
        'tiempos_ms': {k: ms(v) for k, v in t.items()},
        't_factible_ms': ms(e['t_factible']),
        't_mejor_ms': ms(e['t_mejor']),
        'historial': recortar(e['historial']),
        'parametros': parametros or {},
    }


def resolver_modelo(solver, tiempo_max, peso_ventanas, hilos):
    try:
        from modelo_matematico import ModeloMatematico
        mm = ModeloMatematico(solver, peso_ventanas)
    except SystemExit as error:   # OR-Tools no instalado o solver no disponible
        raise ErrorInstancia(str(error))
    r = mm.resolver(tiempo_max, False, hilos)
    t0 = time.perf_counter()
    horario, inst = None, None
    if r['con_solucion']:
        inst = mm.a_modelo_horario()
        horario = inst.a_horario()
    t_salida = time.perf_counter() - t0
    total = r['t_construccion'] + r['t_resolucion'] + t_salida
    costo = inst.costo if inst else None
    duras = inst.duras if inst else None
    return horario, inst, {
        'costo_inicial': None,
        'duras_iniciales': None,
        'costo_final': costo,
        'duras_finales': duras,
        'ventanas_iniciales': None,
        'ventanas_finales': inst.ventanas if inst and peso_ventanas else None,
        'desglose': desglose(inst) if inst else None,
        'pasos': None,
        'pasos_por_s': None,
        'motivo_parada': r['estado'],
        'tiempos_ms': {'preparacion': ms(r['t_construccion']), 'construccion': None,
                       'busqueda': ms(r['t_resolucion']), 'salida': ms(t_salida), 'total': ms(total)},
        't_factible_ms': ms(r['t_resolucion']) if duras == 0 else None,
        't_mejor_ms': ms(r['t_resolucion']) if inst else None,
        'historial': [[ms(r['t_resolucion']), 0, costo, duras]] if inst else [],
        'parametros': {'solver': r['solver'], 'peso_ventanas': peso_ventanas, 'hilos': hilos},
        'modelo': {k: r[k] for k in ('solver', 'estado', 'objetivo', 'cota', 'gap', 'ventanas_modelo',
                                     'variables', 'restricciones')},
    }


def resolver(cuerpo):
    metodo = cuerpo.get('metodo') or POR_DEFECTO
    if metodo not in IDS_METODOS:
        raise ErrorInstancia(f'Método desconocido: {metodo}')
    semilla = _numero(cuerpo.get('semilla'), 3, 0, 2 ** 31 - 1, entero=True)
    tiempo_max = _numero(cuerpo.get('tiempo_max'), 20, 0.1, TIEMPO_MAX_TOPE)
    max_pasos = _numero(cuerpo.get('max_pasos'), 150000, 1, 10 ** 7, entero=True)
    anio = _numero(cuerpo.get('anio'), D.ANIO_HORARIO, 2000, 2100, entero=True)
    # Interruptor "Minimizar ventanas docentes": f(x) = 1000 · duras + w_V · ventanas en todos los métodos
    peso = ModeloHorario.normalizar_peso(_numero(cuerpo.get('peso_ventanas'), 0, 0, 1000))
    nombre = next(m['nombre'] for m in METODOS if m['id'] == metodo)

    with instancia_aplicada(cuerpo.get('instancia')):
        if metodo == 'modelo':
            solver = str(cuerpo.get('solver') or 'CP-SAT').upper()
            if solver not in SOLVERS:
                raise ErrorInstancia(f'Solver desconocido: {solver}')
            hilos = _numero(cuerpo.get('hilos'), None, 1, 64, entero=True)
            horario, modelo, r = resolver_modelo(solver, tiempo_max, peso, hilos)
            nombre = f'{nombre} · {solver}'
        else:
            horario, modelo, r = resolver_heuristico(metodo, semilla, tiempo_max, max_pasos, cuerpo.get('parametros'),
                                                     peso)

        resultado = {
            'metodo': metodo, 'nombre': nombre,
            'tipo': next(m['tipo'] for m in METODOS if m['id'] == metodo),
            'semilla': None if metodo == 'modelo' else semilla,
            'tiempo_max': tiempo_max, 'max_pasos': max_pasos,
            'peso_ventanas': peso,
            'editada': cuerpo.get('instancia') is not None,
            'franjas_fijas': D.FRANJAS_FIJAS,
            **r,
        }
        if not D.FRANJAS_FIJAS and modelo is not None:
            # Los bloques que eligió el método: los usan la auditoría, el visualizador y la página
            modelo.aplicar_periodos_franjas()
            resultado['franjas'] = {nivel: [[[dia, b] for dia, b in periodos] for periodos in franjas]
                                    for nivel, franjas in modelo.periodos_franjas().items()}
        resultado['auditoria'] = auditoria(horario) if horario else None
        resultado['factible'] = bool(horario) and resultado['auditoria']['valido']
        respuesta = {'ok': True, 'resultado': resultado}

        if horario and cuerpo.get('incluir_horario'):
            meta = EX.meta_base(anio, 'generado', semilla=resultado['semilla'], desarrollador={
                'metodo': metodo, 'nombre': nombre, 'costo': resultado['costo_final'],
                'tiempo_ms': resultado['tiempos_ms']['total'], 'editada': resultado['editada'],
            })
            respuesta['datos'] = EX.construir_datos(horario, meta)
    return respuesta


# -----------------------------------------------------------------------------
# Factibilidad de una instancia editada
# -----------------------------------------------------------------------------
def _lista(textos):
    return textos[0] if len(textos) == 1 else f"{', '.join(textos[:-1])} y {textos[-1]}"


def _cuando(celdas):
    """[('Lunes', 3), ('Lunes', 4), ('Martes', 5)] -> 'lunes bloques 3 y 4; martes bloque 5'."""
    por_dia = defaultdict(list)
    for dia, b in celdas:
        por_dia[dia].append(b)
    partes = []
    for dia in sorted(por_dia, key=D.DIAS.index):
        bloques = sorted(por_dia[dia])
        partes.append(f"{dia.lower()} bloque{'s' if len(bloques) > 1 else ''} {_lista([str(b) for b in bloques])}")
    return '; '.join(partes)


def condiciones_necesarias():
    """
    Revisión rápida, sin solver, de la carga de cada docente: sus clases solo pueden ir en
    bloques de la jornada de sus cursos en que no tenga un electivo fijo, y no puede estar en
    dos a la vez. Si necesita más bloques que esos, ningún horario es factible. (Con franjas
    móviles, sus electivos cuentan como carga en los bloques de 3° o 4° medio.)
    """
    from horarios import ModeloHorario
    inst = ModeloHorario()
    carga, cursos, fijas = defaultdict(int), defaultdict(set), defaultdict(set)
    for sid, s in enumerate(inst.ses):
        for t in s['docs']:
            if s['fijo']:
                fijas[t].update(inst.pos[sid])
            else:
                carga[t] += s['largo']
                cursos[t].update(inst.cursos_de(sid))
    razones = []
    for t, bloques in carga.items():
        libres = set().union(*(inst.celda[c].keys() for c in cursos[t])) - fijas[t]
        if bloques > len(libres):
            razones.append({
                'tipo': 'carga', 'docente': t,
                'texto': f'{t} debe dictar {bloques} bloques de clase, pero sus cursos solo tienen {len(libres)} '
                         f'bloques de jornada en que está libre{" (descontando sus electivos)" if fijas[t] else ""}: '
                         f'le sobran {bloques - len(libres)}.',
            })
    return razones


def explicar_holguras(mm):
    """Convierte las holguras positivas del modelo elástico en razones legibles."""
    inst = mm.instancia
    choques = defaultdict(list)
    otras = []
    for restriccion, clave, n in mm.holguras_activas():
        if restriccion == 'R4':
            t, celda = clave
            choques[t].append((celda, n, mm.fijo[(t, celda)] > 0))
        elif restriccion == 'R3':
            c, fam, dia = clave
            if fam.startswith('Formación Diferenciada'):   # franja móvil de 3° o 4° medio (A y B)
                texto = (f'{D.nivel(c)} A y B: la franja {fam.rsplit(" ", 1)[-1]} quedaría con {n + 1} periodos '
                         f'el {dia.lower()} (debe ser uno por día).')
            else:
                texto = f'{c}: {fam} quedaría con {n + 1} sesiones el {dia.lower()} (debe ser una por día).'
            otras.append({'tipo': 'dia', 'curso': c, 'texto': texto})
        elif restriccion == 'R5':
            sala, (dia, b) = clave
            otras.append({'tipo': 'sala',
                          'texto': f'{sala}: {n + 1} cursos a la vez el {dia.lower()} bloque {b} (capacidad 1).'})
        elif restriccion == 'R6':
            g, (dia, b) = clave
            otras.append({'tipo': 'gimnasio',
                          'texto': f'{g.capitalize()}: {n + 1} cursos de Ed. Física a la vez el {dia.lower()} bloque {b}.'})
    razones = []
    for t, lista in sorted(choques.items(), key=lambda kv: -sum(n for _, n, _ in kv[1])):
        total = sum(n for _, n, _ in lista)
        con_electivo = any(fijo for _, _, fijo in lista)
        razones.append({
            'tipo': 'docente', 'docente': t,
            'texto': f'{t}: {total} choque{"s" if total > 1 else ""} inevitable{"s" if total > 1 else ""} '
                     f'(dos clases a la vez{", contando sus electivos" if con_electivo else ""}); por ejemplo, el '
                     f'{_cuando([c for c, _, _ in lista[:6]])}.',
        })
    del inst
    return razones + otras


def verificar_factibilidad(cuerpo):
    """
    ¿Existe algún horario sin violaciones duras para la instancia? Primero la revisión rápida de
    cargas y después el modelo matemático en modo elástico, que calcula la menor cantidad de
    violaciones duras posible (0 = factible) y dónde quedan si no se pueden evitar.
    """
    tiempo_max = _numero(cuerpo.get('tiempo_max'), 20, 1, 60)
    solver = str(cuerpo.get('solver') or 'CP-SAT').upper()
    if solver not in SOLVERS:
        raise ErrorInstancia(f'Solver desconocido: {solver}')
    t0 = time.perf_counter()
    with instancia_aplicada(cuerpo.get('instancia')):
        razones = condiciones_necesarias()
        try:
            from modelo_matematico import ModeloMatematico
            mm = ModeloMatematico(solver, 0, elastico=True)
        except SystemExit as error:
            raise ErrorInstancia(str(error))
        r = mm.resolver(tiempo_max)
        minimo = r['violaciones_minimas'] if r['con_solucion'] else None
        cota = max(0, round(r['cota'] / 1000 - 1e-6 + 0.4999)) if r['con_solucion'] and r['cota'] is not None else None
        probado = r['estado'] == 'óptimo'
        if minimo == 0:
            factible = True
        elif razones or (cota is not None and cota > 0):
            factible = False
        else:
            factible = None   # no se alcanzó a probar en el tiempo dado
        if factible is False and r['con_solucion']:
            # Un docente con exceso de carga ya está explicado: no se repiten sus choques
            con_carga = {x['docente'] for x in razones}
            razones += [x for x in explicar_holguras(mm) if x.get('docente') not in con_carga]
    return {
        'ok': True,
        'factible': factible,
        'violaciones_minimas': minimo if probado else (cota if factible is False else None),
        'violaciones_encontradas': minimo,
        'probado': probado,
        'razones': razones[:12],
        'total_razones': len(razones),
        'solver': solver,
        'tiempo_ms': ms(time.perf_counter() - t0),
        'editada': cuerpo.get('instancia') is not None,
    }


# -----------------------------------------------------------------------------
# Documentos para descargar (horarios en PDF, Word o Excel; distribución horaria docente)
# -----------------------------------------------------------------------------
# Escudo de los documentos cuando el Excel oficial no está (en Vercel el motor viene como paquete)
ExportadorExcel.RUTAS_ESCUDO.append(os.path.join(AQUI, 'assets', 'escudo.png'))

SALIDAS = os.path.join(RAIZ, 'Outputs')   # en local cada documento queda guardado aquí
FORMATOS = {
    'pdf': 'application/pdf',
    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
}
DOCUMENTOS = {
    'horarios': {'carpeta': 'Horarios', 'prefijo': 'Horarios', 'formatos': ('pdf', 'docx', 'xlsx')},
    'distribucion': {'carpeta': 'Distribucion Horaria Docente', 'prefijo': 'Distribucion_Horaria_Docente',
                     'formatos': ('pdf', 'docx')},
}


def _slug(texto, largo=60):
    """'Gurobi · editada' -> 'Gurobi_editada' (solo letras ASCII, números, '-' y '_')."""
    import unicodedata
    texto = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode()
    limpio = ''.join(c if c.isalnum() or c in '-_' else '_' for c in texto)
    return '_'.join(p for p in limpio.split('_') if p)[:largo].strip('_-')


def nombre_unico(documento, anio, descripcion, formato):
    """Horarios_2027_Gurobi_editada_20261108-213512.pdf; si ya existe en Outputs, agrega _2, _3, …"""
    d = DOCUMENTOS[documento]
    partes = [d['prefijo'], str(anio), _slug(descripcion), time.strftime('%Y%m%d-%H%M%S')]
    base = '_'.join(p for p in partes if p)
    carpeta = os.path.join(SALIDAS, d['carpeta'])
    nombre, n = f'{base}.{formato}', 2
    while os.path.exists(os.path.join(carpeta, nombre)):
        nombre, n = f'{base}_{n}.{formato}', n + 1
    return nombre


def instancia_de_datos(datos):
    """La instancia (formato de la página) con que se armó un horario de datos/horarios_<año>.js."""
    cursos = {c.get('id'): c for c in datos.get('cursos') or [] if isinstance(c, dict)}
    faltan = [c for c in D.todos_los_cursos() if c not in cursos]
    if faltan:
        raise ErrorInstancia(f'Al horario le faltan cursos: {", ".join(faltan[:3])}')
    return {
        'version': 1,
        'docentes': [{'nombre': d.get('nombre'), 'departamento': d.get('departamentoCompleto'),
                      'original': d.get('nombre')} for d in datos.get('docentes') or []],
        'jefes': {c: cursos[c].get('jefe') for c in D.CURSOS},
        'malla': {c: [{'asignatura': f.get('asignatura'), 'horas': f.get('horas'), 'docentes': f.get('docentes'),
                       'espacio': f.get('espacio')}
                      for f in cursos[c].get('malla') or [] if not str(f.get('asignatura')).startswith('Formación Diferenciada')]
                  for c in D.todos_los_cursos()},
        'franjas': {nivel: [{'grupos': f.get('grupos')} for f in lista]
                    for nivel, lista in (datos.get('franjas') or {}).items()},
    }


def horario_de_datos(datos):
    """
    Reconstruye el HorarioEscolar de datos/horarios_<año>.js (o de un resultado del solver), con la
    instancia de esos datos ya aplicada sobre DatosColegio (ver horario_aplicado).
    """
    # Bloques de las franjas tal como quedaron en el horario (con franjas móviles los eligió el solver)
    for nivel, lista in (datos.get('franjas') or {}).items():
        for k, f in enumerate(lista):
            periodos = [(p.get('dia'), int(p.get('bloque'))) for p in f.get('periodos') or []]
            if nivel in D.FRANJAS_ELECTIVOS and k < len(D.FRANJAS_ELECTIVOS[nivel]) and periodos:
                D.FRANJAS_ELECTIVOS[nivel][k]['periodos'] = periodos
    horario = HorarioEscolar()
    for c in datos['cursos']:
        curso = c['id']
        if isinstance(c.get('jornada'), list) and len(c['jornada']) == len(D.DIAS):
            D.JORNADAS[curso] = tuple(int(x) for x in c['jornada'])
        nivel = D.nivel(curso)
        for k in c.get('clases') or []:
            dia, b = k.get('dia'), k.get('bloque')
            if dia not in D.DIAS or not isinstance(b, int) or not 1 <= b <= len(D.HORARIOS_BLOQUES):
                raise ErrorInstancia(f'{curso}: clase con día o bloque inválido ({dia}, {b})')
            docentes = tuple(k.get('docentes') or ())
            franja = k.get('franja')
            if franja:
                grupos = D.FRANJAS_ELECTIVOS[nivel][int(franja) - 1]['grupos']
                detalle = {doc: (et, sala, f'{asig.capitalize()} ({seccion})') for asig, seccion, doc, sala, et in grupos}
                horario.asignar(curso, dia, b, k.get('asignatura'), docentes, k.get('espacio') or 'Salas electivos',
                                etiqueta=k.get('etiqueta'), clave=f'{nivel} A-B', detalle=detalle)
            else:
                horario.asignar(curso, dia, b, k.get('asignatura'), docentes, k.get('espacio') or 'Aula',
                                etiqueta=k.get('etiqueta'))
    # Gimnasio de cada clase de Ed. Física como en los datos (el 2026 sigue la hoja GIMNASIOS del Excel)
    recintos = defaultdict(list)
    for e in datos.get('espacios') or []:
        if e.get('nombre') in D.RECINTOS_DEPORTIVOS:
            for u in e.get('usos') or []:
                for item in u.get('items') or []:
                    if item.get('curso'):
                        recintos[(e['nombre'], u.get('dia'), u.get('bloque'))].append(item['curso'])
    if recintos:
        horario.asignar_recintos = lambda: dict(recintos)
    return horario


def exportar(cuerpo):
    """
    Arma el documento pedido a partir del horario que muestra la página ('datos', con el formato
    de datos/horarios_<año>.js). Retorna (bytes, nombre de archivo, tipo MIME, ruta guardada o None).
    """
    documento, formato = cuerpo.get('documento'), cuerpo.get('formato')
    if documento not in DOCUMENTOS:
        raise ErrorInstancia(f'Documento desconocido: {documento}')
    if formato not in DOCUMENTOS[documento]['formatos']:
        raise ErrorInstancia(f'Formato no disponible para este documento: {formato}')
    datos = cuerpo.get('datos')
    if not isinstance(datos, dict):
        raise ErrorInstancia('Falta el horario (datos)')
    anio = _numero((datos.get('meta') or {}).get('anio'), D.ANIO_HORARIO, 2000, 2100, entero=True)
    descripcion = cuerpo.get('descripcion') or ''

    if documento == 'distribucion':
        departamentos = DOC.distribucion_desde_datos(datos.get('docentes') or [])
        if not departamentos:
            raise ErrorInstancia('El horario no trae la distribución de los docentes')
        contenido = (DOC.distribucion_pdf if formato == 'pdf' else DOC.distribucion_docx)(departamentos, anio)
    else:
        with instancia_aplicada(instancia_de_datos(datos)):
            D.ANIO_HORARIO = anio
            horario = horario_de_datos(datos)
            if formato == 'xlsx':
                salida = io.BytesIO()
                ExportadorExcel.libro_cursos(horario).save(salida)
                contenido = salida.getvalue()
            else:
                paginas = DOC.paginas_cursos(horario)
                contenido = (DOC.horarios_pdf if formato == 'pdf' else DOC.horarios_docx)(paginas, anio, descripcion)

    nombre = nombre_unico(documento, anio, descripcion, formato)
    guardado = None
    if not EN_VERCEL:   # en Vercel el disco es efímero: solo se descarga
        carpeta = os.path.join(SALIDAS, DOCUMENTOS[documento]['carpeta'])
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, nombre), 'wb') as f:
            f.write(contenido)
        guardado = os.path.relpath(os.path.join(carpeta, nombre), RAIZ).replace(os.sep, '/')
    return contenido, nombre, FORMATOS[formato], guardado


# -----------------------------------------------------------------------------
# Servidor HTTP
# -----------------------------------------------------------------------------
class APIMixin:
    """
    La API JSON (/api/estado, /api/instancia, /api/resolver), común al servidor local
    (Manejador, abajo) y a las funciones de Vercel (ManejadorVercel y la carpeta api/).
    """

    permitidos = set()   # orígenes de otras páginas que pueden usar la API (CORS)
    ruta_fija = None     # en Vercel cada archivo de api/ atiende una sola ruta

    def _ruta(self):
        return self.ruta_fija or urlsplit(self.path).path

    def _origen_valido(self):
        # Sin Origin (GET del mismo sitio), la propia página (mismo host) o un origen permitido.
        # El origen 'null' es la página abierta con doble clic (file://)
        origen = self.headers.get('Origin')
        if origen is None or origen in self.permitidos:
            return True
        host = self.headers.get('X-Forwarded-Host') or self.headers.get('Host')
        return bool(host) and urlsplit(origen).netloc == host

    def _cors(self):
        origen = self.headers.get('Origin')
        if origen and origen in self.permitidos:
            self.send_header('Access-Control-Allow-Origin', origen)
            self.send_header('Access-Control-Expose-Headers', 'X-Archivo, X-Guardado')
            self.send_header('Vary', 'Origin')

    def _archivo(self, contenido, nombre, tipo, guardado):
        """Documento para descargar; X-Archivo y X-Guardado (ruta en Outputs) van codificados como URL."""
        from urllib.parse import quote
        self.send_response(200)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(contenido)))
        self.send_header('Content-Disposition', f"attachment; filename*=UTF-8''{quote(nombre)}")
        self.send_header('X-Archivo', quote(nombre))
        if guardado:
            self.send_header('X-Guardado', quote(guardado))
        self._cors()
        self.end_headers()
        self.wfile.write(contenido)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def _json(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(cuerpo)))
        self._cors()
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_OPTIONS(self):
        if not self._origen_valido():
            self.send_error(403)
            return
        self.send_response(204)
        self._cors()
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Max-Age', '600')
        self.end_headers()

    def api_get(self):
        ruta = self._ruta()
        if not self._origen_valido():
            self._json(403, {'ok': False, 'error': 'Origen no permitido'})
        elif ruta == '/api/estado':
            self._json(200, estado_api())
        elif ruta == '/api/instancia':
            self._json(200, {'ok': True, 'instancia': instancia_base()})
        else:
            self._json(404, {'ok': False, 'error': 'Ruta desconocida'})

    def do_POST(self):
        ruta = self._ruta()
        if not self._origen_valido():
            self._json(403, {'ok': False, 'error': 'Origen no permitido'})
            return
        if ruta not in ('/api/resolver', '/api/factibilidad', '/api/exportar'):
            self._json(404, {'ok': False, 'error': 'Ruta desconocida'})
            return
        # Exigir JSON obliga a los sitios de otro origen a pasar por la verificación CORS
        if not self.headers.get('Content-Type', '').startswith('application/json'):
            self._json(415, {'ok': False, 'error': 'Se espera Content-Type: application/json'})
            return
        largo = int(self.headers.get('Content-Length') or 0)
        if largo > MAX_CUERPO:
            self._json(413, {'ok': False, 'error': 'Petición demasiado grande'})
            return
        try:
            cuerpo = json.loads(self.rfile.read(largo) or b'{}')
            t0 = time.perf_counter()
            if ruta == '/api/exportar':
                contenido, nombre, tipo, guardado = exportar(cuerpo)
                print(f"  Documento {nombre} ({len(contenido) // 1024} KB, {(time.perf_counter() - t0):.2f} s)"
                      f"{f' guardado en {guardado}' if guardado else ''}", flush=True)
                self._archivo(contenido, nombre, tipo, guardado)
                return
            if ruta == '/api/factibilidad':
                respuesta = verificar_factibilidad(cuerpo)
                print(f"  Factibilidad ({respuesta['solver']}): {respuesta['factible']}  "
                      f"mín. {respuesta['violaciones_minimas']} violaciones  {respuesta['tiempo_ms']} ms", flush=True)
            else:
                respuesta = resolver(cuerpo)
                r = respuesta['resultado']
                print(f"  {r['nombre']:<34} semilla {str(r['semilla']):>5}  f(x)={r['costo_final']}  "
                      f"{r['tiempos_ms']['total']} ms  ({(time.perf_counter() - t0):.2f} s con la respuesta)", flush=True)
            self._json(200, respuesta)
        except (ErrorInstancia, json.JSONDecodeError) as error:
            self._json(400, {'ok': False, 'error': str(error)})
        except RuntimeError as error:   # p. ej. la construcción voraz no encuentra espacio
            self._json(422, {'ok': False, 'error': str(error)})
        except Exception as error:      # noqa: BLE001 — se informa a la página en vez de cortar la conexión
            self._json(500, {'ok': False, 'error': f'{type(error).__name__}: {error}'})
            raise


class Manejador(APIMixin, SimpleHTTPRequestHandler):
    """Servidor local: archivos estáticos del prototipo + API JSON en /api/."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=AQUI, **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path.startswith('/api/'):
            self.api_get()
        else:
            super().do_GET()

    def log_message(self, formato, *args):
        if '/api/' in self.path and self.command != 'POST':
            super().log_message(formato, *args)


class ManejadorVercel(APIMixin, BaseHTTPRequestHandler):
    """
    Base de las funciones de Vercel (api/estado.py, api/instancia.py, api/resolver.py):
    cada una define 'ruta_fija'. La página se sirve como archivos estáticos (vercel.json).
    """

    def do_GET(self):
        self.api_get()


def main():
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding='utf-8', errors='replace')
        except AttributeError:
            pass
    parser = argparse.ArgumentParser(description='Servidor local del modo desarrollador (Prototipo 2)')
    parser.add_argument('--puerto', type=int, default=PUERTO, help=f'Puerto (default: {PUERTO})')
    parser.add_argument('--abrir', action='store_true', help='Abre la página en el navegador')
    parser.add_argument('--origen', action='append', default=[], metavar='URL',
                        help='Página publicada que puede usar este servidor, p. ej. https://mi-app.vercel.app '
                             '(se puede repetir). Sin esto solo responde a la página local o abierta con doble clic.')
    args = parser.parse_args()

    publicadas = set()
    for origen in args.origen:
        partes = urlsplit(origen.strip())
        if partes.scheme not in ('http', 'https') or not partes.netloc:
            raise SystemExit(f'--origen debe ser una dirección como https://mi-app.vercel.app (recibí "{origen}")')
        publicadas.add(f'{partes.scheme}://{partes.netloc}')   # el navegador envía el origen sin ruta ni "/" final
    Manejador.permitidos = {'null', f'http://localhost:{args.puerto}', f'http://127.0.0.1:{args.puerto}'} | publicadas
    try:
        servidor = ThreadingHTTPServer(('127.0.0.1', args.puerto), Manejador)
    except OSError as error:
        raise SystemExit(f'No se pudo abrir el puerto {args.puerto}: {error}. Prueba con --puerto 9000.')

    url = f'http://localhost:{args.puerto}/?anio={D.ANIO_HORARIO}#/edicion/resolver'
    s = solvers_disponibles()
    print('Servidor del modo desarrollador · Horarios MMDD (Prototipo 2)')
    print(f'  Página:    {url}')
    for origen in sorted(publicadas):
        print(f'  Acepta:    {origen} (página publicada; el navegador puede pedir permiso de red local)')
    print(f"  OR-Tools:  {s['ortools'] or 'no instalado (el modelo matemático no estará disponible)'}"
          + (f" · solvers: {', '.join(s['solvers'])}" if s['solvers'] else ''))
    print('  Ctrl + C para detener.\n')
    if args.abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print('\nServidor detenido.')
    finally:
        servidor.server_close()


if __name__ == '__main__':
    main()
