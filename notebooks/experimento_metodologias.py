#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Experimento: el modelo de programación entera (con CP-SAT por defecto, o con Gurobi) vs.
metaheurísticas en cuatro escenarios del horario MMDD, siempre con los mismos datos del colegio
(datos 2026 de horarios/datos.py; desde el 28-11-2026, los 24 cursos sin párvulos):

  Franjas de electivos   fijas   = periodos del Excel 2026 (DatosColegio.FRANJAS_FIJAS = True)
                         móviles = el método elige los 3 periodos dobles de cada franja
  Ventanas docentes      sin     = w_V = 0: solo se busca un horario factible
                         con     = w_V = 1: f(x) = 1000 · H + V (se minimizan las ventanas)

Cada ejecución corre en su propio proceso (así el cambio de FRANJAS_FIJAS y de los periodos de
las franjas no pasa de una ejecución a otra) y guarda un JSON con tiempos, factibilidad, ventanas
de la auditoría, ventanas por docente, la ocupación de cada docente (para dibujar sus horarios),
los periodos de las franjas y la trayectoria de convergencia.

Uso:
  # una ejecución
  python notebooks/experimento_metodologias.py correr --metodo ga --franjas moviles --peso-ventanas 1 \
         --semilla 1 --tiempo-max 30 --salida ga.json
  python notebooks/experimento_metodologias.py correr --metodo cpsat --franjas fijas --peso-ventanas 0 \
         --semilla 1 --hilos 1 --tiempo-max 300 --salida cpsat.json
  # el experimento completo (retoma las ejecuciones que falten); --exacto gurobi usa Gurobi
  python notebooks/experimento_metodologias.py todo --carpeta notebooks/resultados/experimento_2026-11-28
"""

import argparse
import copy
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

METAHEURISTICAS = ['ils', 'its', 'sa', 'vns', 'alns', 'ga']
EXACTOS = ['cpsat', 'gurobi']   # el modelo matemático, con CP-SAT (OR-Tools) o con Gurobi


# ----------------------------------------------------------------------------------------------
# Descripción del horario obtenido
# ----------------------------------------------------------------------------------------------
def describir(horario, instancia):
    """Auditoría + ocupación y ventanas de cada docente + periodos de las franjas."""
    from horarios import DatosColegio, ValidadorRestricciones
    auditoria = ValidadorRestricciones.auditar(horario)
    m = auditoria['metricas']
    docentes, ventanas = {}, {}
    for doc, bloques in horario.docente_ocupado.items():
        docentes[doc] = [[dia, b, str(clave), asig] for (dia, b), (clave, asig) in bloques.items()]
        total = 0
        for dia in DatosColegio.DIAS:
            ocupados = sorted(b for (d, b) in bloques if d == dia)
            total += sum(ocupados[i + 1] - ocupados[i] - 1 for i in range(len(ocupados) - 1))
        ventanas[doc] = total
    periodos = {nivel: [[[dia, b] for dia, b in franja['periodos']] for franja in franjas]
                for nivel, franjas in DatosColegio.FRANJAS_ELECTIVOS.items()}
    return {
        'factible': auditoria['valido'],
        'errores': auditoria['errores_duros'][:20],
        'ventanas': m['total_ventanas_docentes'],
        'pct_dobles': m['porcentaje_bloques_dobles'],
        'bloques': m['total_bloques_asignados'],
        'ventanas_docente': ventanas,
        'docentes': docentes,
        'periodos_franjas': periodos,
        'duras_modelo': instancia.duras,
    }


# ----------------------------------------------------------------------------------------------
# Una ejecución
# ----------------------------------------------------------------------------------------------
def correr_metaheuristica(metodo, semilla, peso, tiempo_max):
    from horarios import MotorHorarios
    motor = MotorHorarios(seed=semilla, metaheuristica=metodo, tiempo_max=tiempo_max,
                          peso_ventanas=peso, max_pasos=10 ** 9)   # el límite es el tiempo
    motor.generar()
    if not motor.modelo.franjas_fijas:
        motor.modelo.aplicar_periodos_franjas()
    horario = motor.modelo.a_horario()
    e, t = motor.estadisticas, motor.tiempos
    previo = t['preparacion'] + t['construccion']   # el historial se mide desde el inicio de la búsqueda
    fila = {
        't_total': t['total'],
        't_preparacion': t['preparacion'],
        't_construccion': t['construccion'],
        't_busqueda': t['busqueda'],
        't_factible': None if e['t_factible'] is None else previo + e['t_factible'],
        't_mejor': previo + e['t_mejor'],
        'duras_construccion': e['duras_construccion'],
        'ventanas_construccion': e.get('ventanas_construccion'),
        'pasos': e['pasos'],
        'iteraciones': e.get('iteraciones'),
        'motivo_parada': e['motivo_parada'],
        'costo_final': e['costo_final'],
        # (segundos desde el inicio, f(x) completa, violaciones duras)
        'trayectoria': [[round(previo + ti, 4), c, d] for ti, _, c, d in e['historial']],
    }
    fila.update(describir(horario, motor.modelo))
    return fila


def correr_gurobi(semilla, peso, tiempo_max, hilos):
    import gurobipy as gp
    from gurobipy import GRB
    from modelo_matematico import ModeloMatematico

    modelo = ModeloMatematico('GUROBI', peso_ventanas=peso)
    m = modelo.solver.m
    m.Params.TimeLimit = tiempo_max
    m.Params.Seed = semilla
    if hilos:
        m.Params.Threads = hilos
    m.update()
    previo = modelo.t_construccion
    trayectoria, cotas = [], []
    ultimo = [-1.0]

    def callback(model, where):
        if where == GRB.Callback.MIPSOL:
            t = model.cbGet(GRB.Callback.RUNTIME)
            trayectoria.append([round(previo + t, 4), model.cbGet(GRB.Callback.MIPSOL_OBJ),
                                model.cbGet(GRB.Callback.MIPSOL_OBJBND)])
        elif where == GRB.Callback.MIP:
            t = model.cbGet(GRB.Callback.RUNTIME)
            if t - ultimo[0] >= 0.5:   # cota y mejor solución cada medio segundo
                ultimo[0] = t
                mejor = model.cbGet(GRB.Callback.MIP_OBJBST)
                cotas.append([round(previo + t, 4), None if mejor >= GRB.INFINITY else mejor,
                              model.cbGet(GRB.Callback.MIP_OBJBND)])

    t0 = time.perf_counter()
    m.optimize(callback)
    t_resolucion = time.perf_counter() - t0
    estado = {GRB.OPTIMAL: 'optimo', GRB.TIME_LIMIT: 'limite_tiempo', GRB.INFEASIBLE: 'infactible'}.get(
        m.Status, str(m.Status))
    fila = {
        'estado': estado,
        'sol_count': m.SolCount,
        't_construccion_modelo': previo,
        't_resolucion': t_resolucion,
        't_gurobi': m.Runtime,
        't_total': previo + t_resolucion,
        't_factible': trayectoria[0][0] if trayectoria else None,
        'objetivo': m.ObjVal if m.SolCount else None,
        'cota': m.ObjBound if m.SolCount else None,
        'gap': m.MIPGap if m.SolCount else None,
        'variables': m.NumVars,
        'restricciones': m.NumConstrs,
        'binarias': m.NumBinVars,
        'nodos': m.NodeCount,
        'hilos': hilos or 0,
        'trayectoria': trayectoria,
        'cotas': cotas,
    }
    if trayectoria:
        fila['t_mejor'] = min((p for p in trayectoria if abs(p[1] - m.ObjVal) < 1e-6), key=lambda p: p[0])[0]
    if m.SolCount:
        instancia = modelo.a_modelo_horario()
        if not instancia.franjas_fijas:
            instancia.aplicar_periodos_franjas()
        fila.update(describir(instancia.a_horario(), instancia))
    else:
        fila['factible'] = False
    return fila


LINEA_CPSAT = re.compile(r'^#(\d+|Bound|Done)\s+([\d.]+)s(?:\s+best:(\S+))?(?:\s+next:\[([^,\]]*))?')


def _numero_log(texto):
    try:
        valor = float(texto)
    except (TypeError, ValueError):
        return None
    return valor if abs(valor) < 1e300 else None


def correr_cpsat(semilla, peso, tiempo_max, hilos):
    """
    El mismo modelo resuelto con CP-SAT (OR-Tools). pywraplp no tiene callbacks, así que la trayectoria
    (cada solución nueva: segundos, objetivo, cota inferior) se lee del registro de búsqueda de CP-SAT,
    que se captura redirigiendo la salida estándar del proceso mientras resuelve.
    hilos = 0: todos los hilos del equipo (os.cpu_count()).
    """
    import tempfile
    from modelo_matematico import ModeloMatematico

    hilos_reales = hilos or os.cpu_count() or 1
    modelo = ModeloMatematico('CP-SAT', peso_ventanas=peso)
    sv = modelo.solver
    sv.SetTimeLimit(int(tiempo_max * 1000))
    sv.SetSolverSpecificParametersAsString(
        f'log_search_progress: true, random_seed: {semilla}, num_workers: {hilos_reales}')
    previo = modelo.t_construccion

    registro = tempfile.TemporaryFile(mode='w+b')
    sys.stdout.flush()
    sys.stderr.flush()
    copia_out, copia_err = os.dup(1), os.dup(2)
    os.dup2(registro.fileno(), 1)
    os.dup2(registro.fileno(), 2)
    try:
        t0 = time.perf_counter()
        estado_sv = sv.Solve()
        t_resolucion = time.perf_counter() - t0
    finally:
        os.dup2(copia_out, 1)
        os.dup2(copia_err, 2)
        os.close(copia_out)
        os.close(copia_err)
    registro.seek(0)
    lineas = registro.read().decode('utf-8', 'replace').splitlines()

    trayectoria, cotas = [], []
    for linea in lineas:
        m = LINEA_CPSAT.match(linea)
        if not m:
            continue
        tipo, t, mejor, cota = m.group(1), float(m.group(2)), _numero_log(m.group(3)), _numero_log(m.group(4))
        if tipo.isdigit() and mejor is not None:
            trayectoria.append([round(previo + t, 4), mejor, cota])
        if mejor is not None or cota is not None:
            cotas.append([round(previo + t, 4), mejor, cota])

    con_solucion = estado_sv in (sv.OPTIMAL, sv.FEASIBLE)
    estado = {sv.OPTIMAL: 'optimo', sv.FEASIBLE: 'limite_tiempo', sv.INFEASIBLE: 'infactible'}.get(
        estado_sv, 'limite_tiempo' if estado_sv == sv.NOT_SOLVED else str(estado_sv))
    objetivo = sv.Objective().Value() if con_solucion else None
    cota = sv.Objective().BestBound() if con_solucion else None
    if con_solucion and peso == 0:
        # Sin ventanas el objetivo es constante: la primera solución es la final (CP-SAT se detiene ahí)
        trayectoria = [[round(previo + t_resolucion, 4), 0.0, 0.0]]
    fila = {
        'estado': estado,
        'sol_count': len(trayectoria),
        't_construccion_modelo': previo,
        't_resolucion': t_resolucion,
        't_solver': t_resolucion,
        't_total': previo + t_resolucion,
        't_factible': trayectoria[0][0] if trayectoria else None,
        'objetivo': objetivo,
        'cota': cota,
        'gap': (0.0 if abs(objetivo - cota) < 1e-6 else abs(objetivo - cota) / max(abs(objetivo), 1e-9))
               if con_solucion else None,
        'variables': sv.NumVariables(),
        'restricciones': sv.NumConstraints(),
        'binarias': len(modelo.y) + len(modelo.z),
        'hilos': hilos_reales,
        'trayectoria': trayectoria,
        'cotas': cotas,
    }
    if con_solucion and trayectoria:
        iguales = [p for p in trayectoria if abs(p[1] - objetivo) < 1e-6]
        fila['t_mejor'] = min(iguales, key=lambda p: p[0])[0] if iguales else previo + t_resolucion
    if con_solucion:
        instancia = modelo.a_modelo_horario()
        if not instancia.franjas_fijas:
            instancia.aplicar_periodos_franjas()
        fila.update(describir(instancia.a_horario(), instancia))
    else:
        fila['factible'] = False
    return fila


def correr(args):
    from horarios import DatosColegio
    DatosColegio.FRANJAS_FIJAS = args.franjas == 'fijas'
    original = copy.deepcopy(DatosColegio.FRANJAS_ELECTIVOS)
    try:
        if args.metodo == 'gurobi':
            fila = correr_gurobi(args.semilla, args.peso_ventanas, args.tiempo_max, args.hilos)
        elif args.metodo == 'cpsat':
            fila = correr_cpsat(args.semilla, args.peso_ventanas, args.tiempo_max, args.hilos)
        else:
            fila = correr_metaheuristica(args.metodo, args.semilla, args.peso_ventanas, args.tiempo_max)
    finally:
        DatosColegio.FRANJAS_ELECTIVOS = original
    fila.update({'metodo': args.metodo, 'franjas': args.franjas, 'peso_ventanas': args.peso_ventanas,
                 'semilla': args.semilla, 'tiempo_max': args.tiempo_max})
    fila.setdefault('hilos', args.hilos if args.metodo in EXACTOS else 1)
    if args.metodo not in EXACTOS:
        fila['hilos'] = 1
    with open(args.salida, 'w', encoding='utf-8') as archivo:
        json.dump(fila, archivo, ensure_ascii=False)
    print(f"{args.metodo} {args.franjas} w={args.peso_ventanas:g} s={args.semilla} T={args.tiempo_max:g}: "
          f"factible={fila.get('factible')} ventanas={fila.get('ventanas')} t_total={fila['t_total']:.2f} s",
          flush=True)


# ----------------------------------------------------------------------------------------------
# Experimento completo
# ----------------------------------------------------------------------------------------------
def trabajos(exacto='cpsat'):
    """(carril, nombre de archivo, argumentos). Carriles: 'mh' en paralelo, 'g1' y 'gN' (el modelo) en serie."""
    lista = []
    for franjas in ('fijas', 'moviles'):
        for peso in (0, 1):
            for metodo in METAHEURISTICAS:
                for semilla in range(1, 11):
                    lista.append(('mh', f'{metodo}_{franjas}_w{peso}_T30_s{semilla}',
                                  ['--metodo', metodo, '--franjas', franjas, '--peso-ventanas', str(peso),
                                   '--semilla', str(semilla), '--tiempo-max', '30']))
        # Presupuesto largo con ventanas: las dos metaheurísticas que menos ventanas dejan en 30 s
        for metodo in ('ga', 'alns'):
            for semilla in (1, 2, 3):
                lista.append(('mh', f'{metodo}_{franjas}_w1_T300_s{semilla}',
                              ['--metodo', metodo, '--franjas', franjas, '--peso-ventanas', '1',
                               '--semilla', str(semilla), '--tiempo-max', '300']))
        # El modelo (CP-SAT o Gurobi): un hilo (comparable con las metaheurísticas) y todos los hilos (16)
        for hilos, carril in ((1, 'g1'), (0, 'gN')):
            for semilla in range(1, 6):
                lista.append((carril, f'{exacto}_{franjas}_w0_T300_h{hilos}_s{semilla}',
                              ['--metodo', exacto, '--franjas', franjas, '--peso-ventanas', '0',
                               '--semilla', str(semilla), '--tiempo-max', '300', '--hilos', str(hilos)]))
            for semilla in (1, 2, 3):
                lista.append((carril, f'{exacto}_{franjas}_w1_T30_h{hilos}_s{semilla}',
                              ['--metodo', exacto, '--franjas', franjas, '--peso-ventanas', '1',
                               '--semilla', str(semilla), '--tiempo-max', '30', '--hilos', str(hilos)]))
            lista.append((carril, f'{exacto}_{franjas}_w1_T300_h{hilos}_s1',
                          ['--metodo', exacto, '--franjas', franjas, '--peso-ventanas', '1',
                           '--semilla', '1', '--tiempo-max', '300', '--hilos', str(hilos)]))
    return lista


def lanzar(carpeta, nombre, argumentos):
    salida = os.path.join(carpeta, nombre + '.json')
    if os.path.exists(salida):
        return
    entorno = dict(os.environ, PYTHONIOENCODING='utf-8')
    with open(os.path.join(carpeta, 'log.txt'), 'a', encoding='utf-8') as log:
        subprocess.run([sys.executable, os.path.abspath(__file__), 'correr', *argumentos, '--salida', salida],
                       stdout=log, stderr=log, env=entorno, cwd=AQUI)


def todo(args):
    os.makedirs(args.carpeta, exist_ok=True)
    lista = trabajos(args.exacto)
    por_carril = {c: [(n, a) for cc, n, a in lista if cc == c] for c in ('mh', 'g1', 'gN')}
    # Las de presupuesto largo primero, para que el paralelismo termine parejo
    por_carril['mh'].sort(key=lambda t: '_T300_' not in t[0])

    def carril_serie(nombre):
        for n, a in por_carril[nombre]:
            lanzar(args.carpeta, n, a)

    # Fase 1: metaheurísticas (procesos en paralelo, un hilo cada uno) y el modelo con 1 hilo, en serie
    # (con Gurobi, la licencia WLS admite pocas sesiones simultáneas)
    with ThreadPoolExecutor(max_workers=args.procesos + 1) as pool:
        futuros = [pool.submit(carril_serie, 'g1')]
        futuros += [pool.submit(lanzar, args.carpeta, n, a) for n, a in por_carril['mh']]
        for f in futuros:
            f.result()
    # Fase 2: el modelo con todos los hilos, solo (nada más corre en el equipo)
    carril_serie('gN')
    print('Experimento terminado:', args.carpeta)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='orden', required=True)
    p = sub.add_parser('correr', help='Una ejecución')
    p.add_argument('--metodo', required=True, choices=METAHEURISTICAS + EXACTOS)
    p.add_argument('--franjas', required=True, choices=['fijas', 'moviles'])
    p.add_argument('--peso-ventanas', type=float, default=0)
    p.add_argument('--semilla', type=int, default=1)
    p.add_argument('--tiempo-max', type=float, default=30)
    p.add_argument('--hilos', type=int, default=0, help='CP-SAT o Gurobi: 0 = todos los hilos')
    p.add_argument('--salida', required=True)
    t = sub.add_parser('todo', help='Experimento completo')
    t.add_argument('--carpeta', required=True)
    t.add_argument('--procesos', type=int, default=4, help='Metaheurísticas en paralelo (default: 4)')
    t.add_argument('--exacto', choices=EXACTOS, default='cpsat',
                   help='Solver del modelo matemático (default: cpsat; gurobi necesita licencia completa)')
    args = parser.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    correr(args) if args.orden == 'correr' else todo(args)


if __name__ == '__main__':
    main()
