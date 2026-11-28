#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Guarda los horarios del informe de comparación de metodologías (experimento_metodologias.py):

  - un Excel por horario, con el formato de 'data/Data 2026/HORARIO CURSOS 2026.xlsx'
    (mismas hojas: SALAS ELECTIVOS, GIMNASIOS y una hoja por curso), en
    'Outputs/Horarios Generados Comparacion/';
  - una instancia por horario en el Prototipo 2 (Configuración del horario 2027), sin cambiar
    la instancia predeterminada de la página.

Cada ejecución del experimento guardó la ocupación de cada docente (día, bloque, curso y
asignatura) y los periodos de las franjas. Con eso se reconstruye la posición de cada sesión del
modelo (ModeloHorario) y, desde ahí, el horario completo; la auditoría confirma que el horario
reconstruido es factible y tiene las mismas ventanas que la ejecución original.

El modelo matemático puede venir resuelto con CP-SAT (experimento del 28-11-2026, sin párvulos) o con
Gurobi; se detecta por los archivos de resultados. Las instancias 'comparacion_*' que ya no correspondan
(p. ej. las de Gurobi del experimento anterior) se quitan del catálogo, y lo mismo los Excel viejos.

Uso:
  python notebooks/exportar_horarios_comparacion.py
  python notebooks/exportar_horarios_comparacion.py --sin-prototipo     # solo los Excel
"""

import argparse
import copy
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'Prototipos', 'Prototipo 2'))

from horarios import DatosColegio, ExportadorExcel, ModeloHorario, ValidadorRestricciones  # noqa: E402

RESULTADOS = os.path.join(AQUI, 'resultados', 'experimento_2026-11-28')
SALIDA = os.path.join(RAIZ, 'Outputs', 'Horarios Generados Comparacion')
FRANJAS_ORIGINALES = copy.deepcopy(DatosColegio.FRANJAS_ELECTIVOS)
TITULOS = {'cpsat': 'CP-SAT', 'gurobi': 'Gurobi', 'ils': 'ILS', 'its': 'ITS', 'sa': 'SA', 'vns': 'VNS', 'alns': 'ALNS', 'ga': 'GA'}

EXACTOS = ('cpsat', 'gurobi')
EXACTO = 'cpsat' if any(n.startswith('cpsat_') for n in os.listdir(RESULTADOS)) else 'gurobi'

# Horarios del informe: (escenario, archivo del experimento, por qué se eligió; None = se describe solo)
SELECCION = [
    ('E1', f'{EXACTO}_fijas_w0_T300_h0_s1', 'horario sin ventanas de referencia del informe'),
    ('E1', 'sa_fijas_w0_T30_s1', 'la metaheurística más rápida sin ventanas'),
    ('E2', f'{EXACTO}_fijas_w1_T300_h0_s1', None),
    ('E2', None, 'mejor horario de las metaheurísticas'),
    ('E3', f'{EXACTO}_moviles_w0_T300_h0_s1', 'horario sin ventanas de referencia del informe'),
    ('E3', 'sa_moviles_w0_T30_s1', 'la metaheurística más rápida sin ventanas'),
    ('E4', f'{EXACTO}_moviles_w1_T300_h0_s1', None),
    ('E4', None, 'mejor horario de las metaheurísticas'),
]


def _termino_experimento():
    """Fecha y hora del último resultado del experimento ('2026-11-28 18:40')."""
    tiempos = [os.path.getmtime(os.path.join(RESULTADOS, n)) for n in os.listdir(RESULTADOS)
               if n.endswith('.json') and n != 'horarios_guardados.json']
    return datetime.fromtimestamp(max(tiempos)).strftime('%Y-%m-%d %H:%M')


GENERADO = _termino_experimento()   # término del experimento (experimento_metodologias.py todo)
FECHA_INFORME = '-'.join(reversed(GENERADO[:10].split('-')))   # '28-11-2026'
ESCENARIOS = {'E1': ('fijas', 0), 'E2': ('fijas', 1), 'E3': ('moviles', 0), 'E4': ('moviles', 1)}
TEXTO_ESCENARIO = {'E1': 'franjas fijas, sin ventanas', 'E2': 'franjas fijas, con ventanas',
                   'E3': 'franjas móviles, sin ventanas', 'E4': 'franjas móviles, con ventanas'}


def cargar(nombre):
    with open(os.path.join(RESULTADOS, nombre + '.json'), encoding='utf-8') as archivo:
        return json.load(archivo)


def mejor_metaheuristica(escenario):
    """La ejecución factible de una metaheurística con menos ventanas (empate: la que llegó antes)."""
    franjas, w = ESCENARIOS[escenario]
    candidatos = []
    for nombre in os.listdir(RESULTADOS):
        if nombre.endswith('.json') and not nombre.startswith(EXACTOS) and f'_{franjas}_w{w}_' in nombre:
            r = cargar(nombre[:-5])
            if r.get('factible'):
                candidatos.append((r['ventanas'], r['t_mejor'], nombre[:-5]))
    return min(candidatos)[2]


# ----------------------------------------------------------------------------------------------
# Reconstrucción del horario a partir de la ocupación de los docentes
# ----------------------------------------------------------------------------------------------
def reconstruir(r):
    """ModeloHorario con las posiciones de la ejecución 'r' (y FRANJAS_ELECTIVOS con sus periodos)."""
    DatosColegio.FRANJAS_FIJAS = r['franjas'] == 'fijas'
    DatosColegio.FRANJAS_ELECTIVOS = copy.deepcopy(FRANJAS_ORIGINALES)
    if not DatosColegio.FRANJAS_FIJAS:
        for nivel, franjas in r['periodos_franjas'].items():
            for k, periodos in enumerate(franjas):
                DatosColegio.FRANJAS_ELECTIVOS[nivel][k]['periodos'] = [(d, b) for d, b in periodos]
    modelo = ModeloHorario(r['peso_ventanas'])

    # Celdas de cada lección (curso, asignatura, docentes) según la ocupación de los docentes
    docentes_celda = defaultdict(set)   # (curso, asignatura, día, bloque) -> docentes
    for doc, bloques in r['docentes'].items():
        for dia, b, clave, asig in bloques:
            if clave in DatosColegio.todos_los_cursos():
                docentes_celda[(clave, asig, dia, b)].add(doc)
    celdas_leccion = defaultdict(lambda: defaultdict(list))   # (curso, asig, docs) -> día -> bloques
    for (curso, asig, dia, b), docs in docentes_celda.items():
        celdas_leccion[(curso, asig, frozenset(docs))][dia].append(b)

    pos = {sid: modelo.pos[sid] for sid, s in enumerate(modelo.ses) if s['fijo']}
    sesiones = defaultdict(lambda: {1: [], 2: []})
    for sid, s in enumerate(modelo.ses):
        if s['fijo']:
            continue
        if 'nivel' in s:   # franja móvil: sus 3 periodos, en orden
            periodos = r['periodos_franjas'][s['nivel']][s['franja'] - 1]
            usados = sum(1 for o in pos if modelo.ses[o].get('nivel') == s['nivel']
                         and modelo.ses[o].get('franja') == s['franja'])
            dia, b0 = periodos[usados]
            pos[sid] = ((dia, b0), (dia, b0 + 1))
            continue
        sesiones[(s['curso'], s['asig'], frozenset(s['docs']))][s['largo']].append(sid)

    for clave, por_largo in sesiones.items():
        dias = celdas_leccion.get(clave)
        if dias is None:
            raise ValueError(f'No hay celdas para la lección {clave}')
        dobles, simples = [], []
        for dia, bs in dias.items():
            bs = sorted(bs)
            if len(bs) == 2 and (bs[0], bs[1]) in DatosColegio.PARES:
                dobles.append(((dia, bs[0]), (dia, bs[1])))
            else:
                simples += [((dia, b),) for b in bs]
        if len(dobles) != len(por_largo[2]) or len(simples) != len(por_largo[1]):
            raise ValueError(f'La lección {clave} no calza: {len(dobles)} dobles y {len(simples)} simples')
        for sid, celdas in zip(por_largo[2], dobles):
            pos[sid] = celdas
        for sid, celdas in zip(por_largo[1], simples):
            pos[sid] = celdas
    if len(pos) != len(modelo.ses):
        raise ValueError(f'Faltan sesiones: {len(modelo.ses) - len(pos)}')
    modelo.restaurar(pos)
    return modelo


def verificar(modelo, horario, r):
    auditoria = ValidadorRestricciones.auditar(horario)
    ventanas = auditoria['metricas']['total_ventanas_docentes']
    ocupacion = {(doc, d, b, str(c), a) for doc, bl in horario.docente_ocupado.items() for (d, b), (c, a) in bl.items()}
    original = {(doc, d, b, c, a) for doc, bl in r['docentes'].items() for d, b, c, a in bl}
    if not auditoria['valido'] or modelo.duras or ventanas != r['ventanas'] or ocupacion != original:
        raise ValueError(f"El horario reconstruido no coincide: válido={auditoria['valido']}, "
                         f"ventanas={ventanas} (original {r['ventanas']}), "
                         f"diferencias de ocupación={len(ocupacion ^ original)}")
    return auditoria


# ----------------------------------------------------------------------------------------------
# Salidas
# ----------------------------------------------------------------------------------------------
def describir_metodo(r):
    """'CP-SAT (16 hilos, 300 s)'; sin ventanas la búsqueda termina antes del límite y no se muestra."""
    tiempo = f", {r['tiempo_max']:g} s" if r['peso_ventanas'] else ''
    if r['metodo'] in EXACTOS:
        hilos = '16 hilos' if not r['hilos'] else f"{r['hilos']} hilo{'s' if r['hilos'] > 1 else ''}"
        return f"{TITULOS[r['metodo']]} ({hilos}{tiempo})"
    return f"{TITULOS[r['metodo']]} (semilla {r['semilla']}{tiempo})"


def nombre_archivo(escenario, r):
    franjas = 'Fijas' if r['franjas'] == 'fijas' else 'Moviles'
    ventanas = 'con ventanas' if r['peso_ventanas'] else 'sin ventanas'
    return f"HORARIO CURSOS - {escenario} {franjas} {ventanas} - {TITULOS[r['metodo']]}.xlsx"


_oficial = None


def libro_oficial():
    global _oficial
    if _oficial is None:
        import openpyxl
        _oficial = openpyxl.load_workbook(ExportadorExcel.RUTA_EXCEL_OFICIAL)
    return _oficial


def igualar_formato(libro):
    """
    Deja el libro tal cual el formato de HORARIO CURSOS 2026.xlsx: sin la hoja de auditoría del
    exportador, con los anchos de columna, márgenes y orientación de cada hoja del Excel oficial y
    con la grilla (vacía, como en 2026) del Patio Santo Domingo en la hoja GIMNASIOS.
    """
    import copy as _copy
    from openpyxl.styles import Color, Font
    from openpyxl.utils import get_column_letter
    from openpyxl.utils.indexed_list import IndexedList
    oficial = libro_oficial()
    if 'AUDITORIA' in libro.sheetnames:
        del libro['AUDITORIA']

    # Gimnasios: la grilla del Patio Santo Domingo, vacía como en el Excel 2026
    gimnasios = libro['GIMNASIOS']
    E = ExportadorExcel
    E._combinar(gimnasios, 33, 4, 33, 5, 'PATIO SANTO DOMINGO', negrita=True, tam=10, borde=False, v='center')
    for rango in ('F33:H33', 'D34:E34', 'F34:H34'):
        gimnasios.merge_cells(rango)
    E._grilla(gimnasios, 35, 2, 8, lambda dia, b: (None, None))
    gimnasios.row_dimensions[32].height = 6.75
    gimnasios.row_dimensions[34].height = 2.25

    # Fuente Normal del libro: Calibri 11, como en el Excel 2026. Excel mide los anchos de columna con
    # esta fuente, así que con Cavolini (más ancha) las columnas salen más anchas y la hoja no cabe en
    # una página. Las celdas que usaban la fuente 0 (Cavolini 11) pasan a una copia explícita de ella.
    cavolini = Font(name=E.FUENTE, sz=11, family=2, color=Color(rgb='FF000000'))
    for ws in libro.worksheets:
        for fila in ws.iter_rows():
            for celda in fila:
                if celda.has_style and celda._style.fontId == 0:
                    celda.font = cavolini
    fuentes = list(libro._fonts)
    fuentes[0] = Font(name='Calibri', sz=11, family=2, scheme='minor', color=Color(rgb='FF000000'))
    libro._fonts = IndexedList(fuentes)

    # Anchos de columna, alto de fila por defecto, márgenes y orientación de cada hoja del Excel 2026
    for ws in libro.worksheets:
        ref = oficial[ws.title]
        for dim in ref.column_dimensions.values():
            if dim.width and dim.min and dim.max:
                for i in range(dim.min, dim.max + 1):
                    ws.column_dimensions[get_column_letter(i)].width = dim.width
        ws.sheet_format.baseColWidth = ref.sheet_format.baseColWidth
        ws.sheet_format.defaultColWidth = ref.sheet_format.defaultColWidth
        ws.page_margins = _copy.copy(ref.page_margins)
        ws.page_setup.orientation = ref.page_setup.orientation
    libro.active = 0


def exportar_excel(horario, ruta):
    """Libro con las hojas y el formato del Excel oficial 2026."""
    libro = ExportadorExcel.libro_cursos(horario)
    igualar_formato(libro)
    libro.save(ruta)


def instancia_prototipo(escenario, nombre_resultado, r, horario, motivo):
    import exportar_datos as EX
    metodo = {
        'id': r['metodo'] if r['metodo'] not in EXACTOS else 'modelo',
        'nombre': ('Modelo matemático · ' if r['metodo'] in EXACTOS else 'Voraz + ') + describir_metodo(r),
        'tiempoMs': round(r['t_total'] * 1000),
        # f(x) del horario final; en el modelo, w_V · ventanas auditadas (el objetivo de una solución no
        # óptima de CP-SAT puede contar ventanas de más, porque sus variables auxiliares quedan sueltas)
        'costoFinal': (r['peso_ventanas'] * r['ventanas'] if r['metodo'] in EXACTOS else r.get('costo_final')),
    }
    meta = EX.meta_base(EX.ANIO_GENERADO, 'generado', semilla=None if r['metodo'] in EXACTOS else r['semilla'],
                        metodo=metodo, comparacion={'escenario': escenario, 'franjasFijas': r['franjas'] == 'fijas',
                                                    'pesoVentanas': r['peso_ventanas']})
    # Todas con la fecha del experimento, para que Configuración las ordene por escenario (por su id)
    meta['generado'] = GENERADO
    datos = EX.construir_datos(horario, meta)
    ventanas = datos['auditoria']['metricas']['total_ventanas_docentes']
    nombre = (f"{escenario} · {TEXTO_ESCENARIO[escenario].capitalize()} · {TITULOS[r['metodo']]} "
              f"({ventanas} ventana{'s' if ventanas != 1 else ''})")
    descripcion = (f"Informe de comparación de metodologías ({FECHA_INFORME}), escenario {escenario}: "
                   f"{TEXTO_ESCENARIO[escenario]}. {describir_metodo(r)}; {motivo}.")
    orden = 'a' if r['metodo'] in EXACTOS else 'b'   # el modelo primero dentro de cada escenario
    identificador = f"comparacion_{escenario.lower()}{orden}_{r['metodo']}"
    return EX.guardar_instancia(datos, nombre, descripcion, identificador, defecto=False)


def quitar_instancias_viejas(ids):
    """Quita del catálogo del Prototipo 2 las instancias 'comparacion_*' que no son de este informe."""
    import exportar_datos as EX
    catalogo = EX.leer_catalogo(EX.ANIO_GENERADO)
    viejas = [e for e in catalogo['lista'] if e['id'].startswith('comparacion_') and e['id'] not in ids]
    if not viejas:
        return
    for e in viejas:
        ruta = os.path.join(EX.AQUI, *e['archivo'].split('/'))
        if os.path.exists(ruta):
            os.remove(ruta)
        print(f"Instancia anterior quitada del Prototipo 2: {e['nombre']}")
    catalogo['lista'] = [e for e in catalogo['lista'] if e not in viejas]
    EX.escribir_script(EX.ruta_catalogo(EX.ANIO_GENERADO),
                       [f'Catálogo de instancias del horario {EX.ANIO_GENERADO} (las elige Configuración en la página)'],
                       f'(window.HORARIOS_MMDD_INSTANCIAS = window.HORARIOS_MMDD_INSTANCIAS || {{}})[{EX.ANIO_GENERADO}] = ',
                       catalogo)


def main():
    parser = argparse.ArgumentParser(description='Excel y Prototipo 2 con los horarios del informe de metodologías')
    parser.add_argument('--sin-prototipo', action='store_true', help='Solo escribe los Excel')
    args = parser.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    os.makedirs(SALIDA, exist_ok=True)
    resumen, ids = [], []
    for escenario, nombre_resultado, motivo in SELECCION:
        nombre_resultado = nombre_resultado or mejor_metaheuristica(escenario)
        r = cargar(nombre_resultado)
        if motivo is None:   # el modelo con ventanas: óptimo demostrado o mejor horario encontrado
            v = r['ventanas']
            motivo = (f"óptimo demostrado de {v} ventana{'s' if v != 1 else ''}" if r.get('gap') == 0
                      else f"mejor horario del modelo en {r['tiempo_max']:g} s (sin demostrar el óptimo)")
        try:
            modelo = reconstruir(r)
            horario = modelo.a_horario()
            auditoria = verificar(modelo, horario, r)
            archivo = nombre_archivo(escenario, r)
            exportar_excel(horario, os.path.join(SALIDA, archivo))
            if not args.sin_prototipo:
                ids.append(instancia_prototipo(escenario, nombre_resultado, r, horario, motivo)['id'])
        finally:
            DatosColegio.FRANJAS_ELECTIVOS = copy.deepcopy(FRANJAS_ORIGINALES)
            DatosColegio.FRANJAS_FIJAS = True
        m = auditoria['metricas']
        resumen.append((escenario, describir_metodo(r), m['total_ventanas_docentes'], archivo))
        print(f"{escenario} {describir_metodo(r):32} {m['total_ventanas_docentes']:>4} ventanas  -> {archivo}")
    # Excel de una versión anterior del informe (p. ej. los de Gurobi): se quitan
    nuevos = {a for _, _, _, a in resumen}
    for viejo in os.listdir(SALIDA):
        if viejo.startswith('HORARIO CURSOS - ') and viejo.endswith('.xlsx') and viejo not in nuevos:
            os.remove(os.path.join(SALIDA, viejo))
            print(f'Excel anterior eliminado: {viejo}')
    if not args.sin_prototipo:
        quitar_instancias_viejas(ids)
    # Índice para el informe (tabla de horarios guardados)
    indice = os.path.join(RESULTADOS, 'horarios_guardados.json')
    with open(indice, 'w', encoding='utf-8') as f:
        json.dump([{'escenario': e, 'metodo': m, 'ventanas': v, 'archivo': a} for e, m, v, a in resumen],
                  f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
