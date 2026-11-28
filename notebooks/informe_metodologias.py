#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Convierte los resultados de experimento_metodologias.py (un JSON por ejecución) en las tablas y
figuras (pgfplots/TikZ) del informe LaTeX de comparación de metodologías, y escribe un resumen en
la consola con las cifras que cita el texto.

Uso:
  python notebooks/informe_metodologias.py \
      --resultados notebooks/resultados/experimento_2026-11-28 \
      --salida "Outputs/Comparacion_Metodologias/generado"
"""

import argparse
import glob
import json
import os
import re
import statistics
import sys
from collections import Counter, defaultdict

DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']
MH = ['ils', 'its', 'sa', 'vns', 'alns', 'ga']
NOMBRE = {'ils': 'ILS', 'its': 'ITS', 'sa': 'SA', 'vns': 'VNS', 'alns': 'ALNS', 'ga': 'GA'}
FRANJAS = ['fijas', 'moviles']
EXACTOS = {'cpsat': 'CP-SAT', 'gurobi': 'Gurobi'}   # solver del modelo matemático en el experimento
SOLVER = {'nombre': 'CP-SAT', 'hilos': 16}          # se ajusta a los resultados en cargar()
CLAVES_EXACTO = ['exacto1', 'exactoN']
TITULO_FRANJAS = {'fijas': 'Franjas fijas', 'moviles': 'Franjas móviles'}


# ----------------------------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------------------------
def num(x, d=2):
    """Número con coma decimal (o '–' si falta)."""
    if x is None:
        return '--'
    return f'{x:.{d}f}'.replace('.', ',')


def seg(x):
    """Segundos con 2 decimales bajo 10 s y 1 decimal desde 10 s."""
    if x is None:
        return '--'
    return num(x, 2 if x < 10 else 1)


def mediana(v):
    return statistics.median(v) if v else None


def media(v):
    return statistics.mean(v) if v else None


def cuartiles(v):
    v = sorted(v)
    if len(v) == 1:
        return v[0], v[0], v[0], v[0], v[0]
    q1, q2, q3 = statistics.quantiles(v, n=4, method='inclusive')
    return v[0], q1, q2, q3, v[-1]


def clave_metodo(r):
    if r['metodo'] in EXACTOS:
        return 'exacto1' if r['hilos'] == 1 else 'exactoN'
    return r['metodo']


def es_exacto(clave):
    return clave in CLAVES_EXACTO


def etiqueta(clave):
    return {'exacto1': f"{SOLVER['nombre']} (1 hilo)",
            'exactoN': f"{SOLVER['nombre']} ({SOLVER['hilos']} hilos)"}.get(clave, NOMBRE.get(clave, clave))


def sin_hilos(texto):
    """'CP-SAT (16 hilos)' -> 'CP-SAT'."""
    return re.sub(r' \(\d+ hilos?\)', '', texto)


def corto(curso):
    """'3° MEDIO A' -> '3M-A'; '3° MEDIO A-B' -> '3M-AB'; '1° BÁSICO B' -> '1B-B'."""
    partes = curso.replace('°', ' ').split()
    if len(partes) >= 3:
        nivel = partes[0] + partes[1][0]
        return nivel + '-' + partes[2].replace('-', '')
    return curso[:4]


def ventanas_detalle(r):
    """Por docente: ventanas totales, días con ventana, ventana más larga."""
    salida = {}
    for doc, bloques in r['docentes'].items():
        total, dias, larga = 0, 0, 0
        for dia in DIAS:
            ocupados = sorted(b for d, b, _, _ in bloques if d == dia)
            huecos = [ocupados[i + 1] - ocupados[i] - 1 for i in range(len(ocupados) - 1)]
            v = sum(huecos)
            total += v
            dias += v > 0
            larga = max([larga] + huecos)
        salida[doc] = (total, dias, larga)
    return salida


def calidad(r):
    det = ventanas_detalle(r)
    return {
        'ventanas': r['ventanas'],
        'docentes_con': sum(1 for t, _, _ in det.values() if t > 0),
        'docentes': len(det),
        'max_docente': max(t for t, _, _ in det.values()),
        'dias_con': sum(d for _, d, _ in det.values()),
        'larga': max(l for _, _, l in det.values()),
        'dobles': r['pct_dobles'],
    }


# ----------------------------------------------------------------------------------------------
# Carga
# ----------------------------------------------------------------------------------------------
def cargar(carpeta):
    filas = []
    for ruta in sorted(glob.glob(os.path.join(carpeta, '*.json'))):
        with open(ruta, encoding='utf-8') as archivo:
            r = json.load(archivo)
        if not isinstance(r, dict) or 'metodo' not in r:   # p. ej. horarios_guardados.json
            continue
        r['clave'] = clave_metodo(r)
        r['w'] = int(r['peso_ventanas'])
        r['T'] = int(r['tiempo_max'])
        filas.append(r)
    exactos = [r for r in filas if r['metodo'] in EXACTOS]
    if exactos:
        SOLVER['nombre'] = EXACTOS[exactos[0]['metodo']]
        varios = [r['hilos'] for r in exactos if r['hilos'] != 1]
        SOLVER['hilos'] = (max(varios) or 16) if varios else 16   # Gurobi guardaba 0 = todos (16)
    return filas


def grupo(filas, franjas, w, T, clave):
    return [r for r in filas if r['franjas'] == franjas and r['w'] == w and r['T'] == T and r['clave'] == clave]


def T_de(clave, w, largo=False):
    """Presupuesto de cada grupo: el modelo sin ventanas corre con 300 s (termina antes)."""
    if es_exacto(clave) and w == 0:
        return 300
    return 300 if largo else 30


# ----------------------------------------------------------------------------------------------
# Tablas
# ----------------------------------------------------------------------------------------------
def destacar(texto):
    """Mejor valor de una columna: negrita sobre fondo verde claro."""
    return r'\cellcolor{cmejor}\textbf{' + texto + '}'


def grupo_filas(titulo, columnas):
    return r'\rowcolor{cgrupo}\multicolumn{' + str(columnas) + r'}{@{}l}{\textit{' + titulo + r'}} \\'


def nota_incompletas(incompletas, contexto):
    """Texto de la nota al pie de una tabla: ejecuciones que no llegaron a un horario válido."""
    if not incompletas:
        return ''
    partes = [f'{etiqueta(c)} con franjas {"fijas" if f == "fijas" else "móviles"}: {k} de {n}'
              for c, f, k, n in incompletas]
    return (r'$^{*}$\,No todas las ejecuciones llegaron a un horario válido ' + contexto + ' (' +
            '; '.join(partes) + ').')


def tabla_tiempos(filas):
    """Sin ventanas: mediana y peor caso del tiempo hasta un horario válido, por método y franjas."""
    claves = CLAVES_EXACTO + MH
    valores, incompletas = {}, []
    for clave in claves:
        for franjas in FRANJAS:
            g = grupo(filas, franjas, 0, T_de(clave, 0), clave)
            fact = [r for r in g if r.get('factible')]
            t = [r['t_factible'] for r in fact if r.get('t_factible') is not None]
            valores[(clave, franjas)] = (mediana(t), max(t) if t else None, len(fact) < len(g))
            if g and len(fact) < len(g):
                incompletas.append((clave, franjas, len(fact), len(g)))
    mejor_col = {f: min(valores[(c, f)][0] for c in claves if valores[(c, f)][0] is not None) for f in FRANJAS}
    lineas = []
    for clave in claves:
        if clave == 'exacto1':
            lineas.append(grupo_filas(f"{SOLVER['nombre']} (modelo exacto)", 5))
        if clave == MH[0]:
            lineas.append(grupo_filas('Metaheurísticas (1 hilo)', 5))
        celdas = [etiqueta(clave)]
        for franjas in FRANJAS:
            med, peor, incompleta = valores[(clave, franjas)]
            texto = seg(med) + (r'$^{*}$' if incompleta else '')
            celdas += [destacar(texto) if med == mejor_col[franjas] else texto, seg(peor)]
        lineas.append(' & '.join(celdas) + r' \\')
    return '\n'.join(lineas) + '\n', nota_incompletas(incompletas, 'en 30\\,s')


def tabla_ventanas(filas):
    """Con ventanas: ventanas del horario final con 30 s y con 300 s, por método y franjas."""
    claves = CLAVES_EXACTO + MH
    columnas = [(30, 'fijas'), (30, 'moviles'), (300, 'fijas'), (300, 'moviles')]
    valores, incompletas = {}, []
    for clave in claves:
        for T, franjas in columnas:
            g = grupo(filas, franjas, 1, T, clave)
            fact = [r for r in g if r.get('factible')]
            if not g:
                valores[(clave, T, franjas)] = (None, '--')
                continue
            if not fact:
                valores[(clave, T, franjas)] = (None, 'sin horario')
                continue
            v = media([r['ventanas'] for r in fact])
            texto = num(v, 1) if len(g) > 1 else str(fact[0]['ventanas'])
            if es_exacto(clave) and len(g) == 1 and fact[0].get('gap') == 0:
                texto += r'\,(óptimo)'
            if len(fact) < len(g):
                texto += r'$^{*}$'
                incompletas.append((clave, franjas, len(fact), len(g)))
            valores[(clave, T, franjas)] = (v, texto)
    mejor_col = {c: min(valores[(k,) + c][0] for k in claves if valores[(k,) + c][0] is not None) for c in columnas}
    lineas = []
    for clave in claves:
        if clave == 'exacto1':
            lineas.append(grupo_filas(f"{SOLVER['nombre']} (modelo exacto)", 5))
        if clave == MH[0]:
            lineas.append(grupo_filas('Metaheurísticas (1 hilo)', 5))
        celdas = [etiqueta(clave)]
        for c in columnas:
            v, texto = valores[(clave,) + c]
            celdas.append(destacar(texto) if v is not None and v == mejor_col[c] else texto)
        lineas.append(' & '.join(celdas) + r' \\')
    return '\n'.join(lineas) + '\n', nota_incompletas(incompletas, 'en 30\\,s')


def tabla_franjas_resumen(filas):
    """Las mismas medidas con franjas fijas y con franjas móviles."""
    def med_t(clave, franjas):
        g = [r for r in grupo(filas, franjas, 0, T_de(clave, 0), clave) if r.get('factible')]
        return mediana([r['t_factible'] for r in g])

    def vent(clave, franjas, T):
        g = [r for r in grupo(filas, franjas, 1, T, clave) if r.get('factible')]
        return g

    def sin_horario(franjas):
        g = [r for r in filas if r['franjas'] == franjas and r['w'] == 0]
        return sum(1 for r in g if not r.get('factible')), len(g)

    filas_tabla = []
    filas_tabla.append([f"Tiempo hasta un horario válido, {etiqueta('exactoN')} (mediana)"] +
                       [seg(med_t('exactoN', f)) + r'\,s' for f in FRANJAS])
    filas_tabla.append(['Tiempo hasta un horario válido, SA (mediana)'] +
                       [seg(med_t('sa', f)) + r'\,s' for f in FRANJAS])
    filas_tabla.append(['Ejecuciones sin horario válido en 30\\,s (sin ventanas)'] +
                       ['{} de {}'.format(*sin_horario(f)) for f in FRANJAS])
    filas_tabla.append(['Ventanas con 30\\,s, GA (promedio)'] +
                       [num(media([r['ventanas'] for r in vent('ga', f, 30)]), 1) for f in FRANJAS])
    celdas = [f"Ventanas con 300\\,s, {etiqueta('exactoN')}"]
    for f in FRANJAS:
        g = vent('exactoN', f, 300)
        celdas.append(f"{g[0]['ventanas']} " + ('(óptimo demostrado)' if g[0].get('gap') == 0 else '(sin demostrar)')
                      if g else '--')
    filas_tabla.append(celdas)
    return '\n'.join(' & '.join(c) + r' \\' for c in filas_tabla) + '\n'


def tabla_guardados(carpeta):
    """Horarios guardados en Excel y en el Prototipo 2 (los escribe exportar_horarios_comparacion.py)."""
    ruta = os.path.join(carpeta, 'horarios_guardados.json')
    if not os.path.exists(ruta):
        return '% sin datos\n'
    with open(ruta, encoding='utf-8') as archivo:
        guardados = json.load(archivo)
    textos = {'E1': 'Fijas, sin ventanas', 'E2': 'Fijas, con ventanas', 'E3': 'Móviles, sin ventanas',
              'E4': 'Móviles, con ventanas'}
    lineas = []
    for g in guardados:
        archivo = g['archivo'].replace('HORARIO CURSOS - ', '').replace('.xlsx', '')
        lineas.append(f"{g['escenario']} & {textos[g['escenario']]} & {g['metodo'].replace(' s)', r'\,s)')} & "
                      f"\\texttt{{\\small {archivo}}} & {g['ventanas']} \\\\")
    return '\n'.join(lineas) + '\n'


def mejor(filas, franjas, w=1):
    fact = [r for r in filas if r['franjas'] == franjas and r['w'] == w and r.get('factible')]
    return min(fact, key=lambda r: (r['ventanas'], r['T'], r.get('t_mejor') or 0)) if fact else None


def representativo_sin(filas, franjas):
    """Horario sin ventanas de referencia: el modelo con todos los hilos, semilla 1."""
    g = [r for r in grupo(filas, franjas, 0, 300, 'exactoN') if r['semilla'] == 1 and r.get('factible')]
    if g:
        return g[0]
    g = [r for r in filas if r['franjas'] == franjas and r['w'] == 0 and r.get('factible')]
    return g[0] if g else None


def tabla_calidad(filas):
    lineas = []
    for franjas in FRANJAS:
        filas_tabla = []
        sin = [r for r in filas if r['franjas'] == franjas and r['w'] == 0 and r.get('factible')]
        con30 = [r for r in filas if r['franjas'] == franjas and r['w'] == 1 and r['T'] == 30 and r.get('factible')]
        b = mejor(filas, franjas)
        for nombre, conjunto, promedio in (
                ('Sin ventanas en $f(x)$ (promedio)', sin, True),
                ('Con ventanas, 30\\,s (promedio)', con30, True),
                (f'Con ventanas, mejor horario ({sin_hilos(etiqueta(b["clave"]))}, '
                 f'{b["T"]}\\,s)' if b else '', [b] if b else [], False)):
            if not conjunto:
                continue
            q = [calidad(r) for r in conjunto]
            def m(k, d=0):
                texto = num(media([x[k] for x in q]), d)
                return texto if promedio else destacar(texto)
            filas_tabla.append(' & '.join([nombre, m('ventanas'), m('docentes_con'), m('max_docente'),
                                           m('larga')]) + r' \\')
        lineas.append(grupo_filas(TITULO_FRANJAS[franjas], 5))
        lineas += filas_tabla
    return '\n'.join(lineas) + '\n'


def tabla_modelo(filas):
    """Tamaño del modelo matemático en cada escenario."""
    lineas = []
    for franjas in FRANJAS:
        for w in (0, 1):
            g = [r for r in filas if r['metodo'] in EXACTOS and r['franjas'] == franjas and r['w'] == w]
            if not g:
                continue
            r = g[0]
            lineas.append(f'{TITULO_FRANJAS[franjas]} & {"con" if w else "sin"} & {r["variables"]:,} & '
                          f'{r["binarias"]:,} & {r["restricciones"]:,} \\\\'.replace(',', '.'))
    return '\n'.join(lineas) + '\n'


# ----------------------------------------------------------------------------------------------
# Figuras (pgfplots)
# ----------------------------------------------------------------------------------------------
def cajas(filas, w, T_mh, valor, claves, xlabel, xlog, nota_vacia, opciones=''):
    """Diagrama de caja horizontal por método, con fijas (arriba) y móviles (abajo)."""
    n = len(claves)
    lineas = [r'\begin{tikzpicture}',
              r'\begin{axis}[caja, height=' + num(0.85 * n + 1.6, 1).replace(',', '.') + 'cm, '
              + ('xmode=log, log basis x=10, ' if xlog else '') + (opciones + ', ' if opciones else '')
              + f'xlabel={{{xlabel}}}, ytick={{1,...,{n}}}, '
              + 'yticklabels={' + ','.join('{' + etiqueta(c) + '}' for c in claves) + '}, '
              + f'ymin=0.4, ymax={n + 0.6}]']
    for i, clave in enumerate(claves, 1):
        for franjas, desplazamiento, color in (('fijas', -0.19, 'cfijas'), ('moviles', 0.19, 'cmoviles')):
            T = T_de(clave, w) if w == 0 else T_mh
            g = [r for r in grupo(filas, franjas, w, T, clave) if r.get('factible')]
            v = [valor(r) for r in g if valor(r) is not None]
            y = i + desplazamiento
            if not v:
                total = len(grupo(filas, franjas, w, T, clave))
                if total:   # ninguna ejecución factible: se indica con texto en vez de una caja
                    lineas.append(f'\\node[nota, anchor=west, text={color}!80!black] at '
                                  f'(axis description cs:0.01,{1 - (y - 0.4) / (n + 0.2):.4f}) '
                                  f'{{{nota_vacia} (0/{total})}};')
                continue
            lo, q1, q2, q3, hi = cuartiles(v)
            lineas.append(f'\\addplot+[forget plot, {color}, solid, fill={color}!22, boxplot prepared={{draw position={y:.2f}, '
                          f'lower whisker={lo:.4f}, lower quartile={q1:.4f}, median={q2:.4f}, '
                          f'upper quartile={q3:.4f}, upper whisker={hi:.4f}, box extend=0.3}}] '
                          f'coordinates {{}};')
            puntos = ' '.join(f'({x:.4f},{y:.2f})' for x in v)
            lineas.append(f'\\addplot[forget plot, only marks, mark=*, mark size=0.9pt, {color}!70!black, '
                          f'fill opacity=0.6, draw opacity=0.6] coordinates {{{puntos}}};')
    lineas += [r'\addlegendimage{area legend, draw=cfijas, fill=cfijas!22}\addlegendentry{Franjas fijas}',
               r'\addlegendimage{area legend, draw=cmoviles, fill=cmoviles!22}\addlegendentry{Franjas móviles}',
               r'\end{axis}', r'\end{tikzpicture}']
    return '\n'.join(lineas) + '\n'


def serie_mh(r, t_fin):
    """Puntos (t, ventanas) factibles de una metaheurística, con el último valor extendido a t_fin."""
    pts = [(t, c) for t, c, d in r['trayectoria'] if d == 0]
    if not pts:
        return []
    return pts + [(t_fin, pts[-1][1])]


def serie_exacto(r, t_fin):
    pts, mejor_v = [], None
    for t, obj, _ in r.get('trayectoria', []):
        if mejor_v is None or obj < mejor_v - 1e-9:
            mejor_v = obj
            pts.append((t, round(obj)))
    return pts + [(t_fin, pts[-1][1])] if pts else []


def convergencia(filas):
    estilos = [('exactoN', 'cgurobi', 'solid', etiqueta('exactoN')),
               ('exacto1', 'cgurobiuno', 'densely dashed', etiqueta('exacto1')),
               ('ga', 'cga', 'solid', 'GA (semilla 1)'),
               ('alns', 'calns', 'densely dotted', 'ALNS (semilla 1)')]
    salida = [r'\begin{tikzpicture}',
              r'\begin{groupplot}[group style={group size=2 by 1, horizontal sep=1.2cm, y descriptions at=edge left},'
              r' conv]']
    for franjas in FRANJAS:
        salida.append(r'\nextgroupplot[title={' + TITULO_FRANJAS[franjas] + '}'
                      + (', legend to name=leyendaconv, legend columns=5' if franjas == 'fijas' else '') + ']')
        for clave, color, linea, nombre in estilos:
            g = [r for r in grupo(filas, franjas, 1, 300, clave) if r['semilla'] == 1]
            if not g:
                continue
            r = g[0]
            if es_exacto(clave) and r.get('objetivo') is not None and round(r['objetivo']) != r['ventanas']:
                # El objetivo de esa ejecución cuenta ventanas de más (variables auxiliares sueltas en una
                # solución no óptima): su curva no serían ventanas reales, así que no se dibuja
                print(f'Convergencia: sin curva de {etiqueta(clave)} ({franjas}): objetivo {r["objetivo"]:g}, '
                      f'ventanas auditadas {r["ventanas"]}')
                continue
            pts = serie_exacto(r, 300) if es_exacto(clave) else serie_mh(r, 300)
            if not pts:
                continue
            coords = ' '.join(f'({max(t, 0.05):.3f},{v})' for t, v in pts)
            salida.append(f'\\addplot[const plot, {color}, {linea}, line width=1.1pt] coordinates {{{coords}}};')
            if franjas == 'fijas':
                salida.append(f'\\addlegendentry{{{nombre}}}')
        # Cota inferior del modelo (todos los hilos)
        g = [r for r in grupo(filas, franjas, 1, 300, 'exactoN') if r['semilla'] == 1]
        if g and g[0].get('cotas'):
            cotas = [(t, b) for t, _, b in g[0]['cotas'] if b is not None]
            if cotas:
                paso = max(1, len(cotas) // 150)   # Gurobi la guardaba cada 0,5 s; CP-SAT, solo cuando cambia
                coords = ' '.join(f'({max(t, 0.05):.3f},{b:.2f})' for t, b in cotas[::paso] + [(300, cotas[-1][1])])
                salida.append(f'\\addplot[const plot, cgurobi!60, densely dash dot, line width=0.8pt] coordinates {{{coords}}};')
                if franjas == 'fijas':
                    salida.append(r'\addlegendentry{Cota inferior de ' + SOLVER['nombre'] + '}')
    salida += [r'\end{groupplot}',
               r'\node[anchor=north] at ($(group c1r1.south)!0.5!(group c2r1.south) + (0,-1.15cm)$) '
               r'{\pgfplotslegendfromname{leyendaconv}};',
               r'\end{tikzpicture}']
    return '\n'.join(salida) + '\n'


def histograma(filas, franjas):
    sin = representativo_sin(filas, franjas)
    con = mejor(filas, franjas)
    if not sin or not con:
        return '% sin datos\n', None, None
    def conteo(r):
        c = Counter(min(t, 10) for t, _, _ in ventanas_detalle(r).values())
        return [c.get(k, 0) for k in range(11)]
    a, b = conteo(sin), conteo(con)
    etiquetas = [str(k) for k in range(10)] + [r'$\geq$10']
    def total(r):
        return f'{r["ventanas"]} ventana' + ('' if r['ventanas'] == 1 else 's')
    lineas = [r'\begin{tikzpicture}',
              r'\begin{axis}[hist, symbolic x coords={' + ','.join(f'k{k}' for k in range(11)) + '}, '
              r'xticklabels={' + ','.join('{' + e + '}' for e in etiquetas) + '}, xtick=data]',
              r'\addplot[ybar, fill=csin, draw=none] coordinates {'
              + ' '.join(f'(k{k},{v})' for k, v in enumerate(a)) + '};',
              r'\addlegendentry{Sin ventanas en $f(x)$: ' + total(sin) + '}',
              r'\addplot[ybar, fill=ccon, draw=none] coordinates {'
              + ' '.join(f'(k{k},{v})' for k, v in enumerate(b)) + '};',
              r'\addlegendentry{Con ventanas en $f(x)$: ' + total(con) + '}',
              r'\end{axis}', r'\end{tikzpicture}']
    return '\n'.join(lineas) + '\n', sin, con


def grilla_docente(r, docente, titulo):
    """Semana de un docente: clases (celdas llenas) y ventanas (celdas rayadas)."""
    ancho, alto = 1.3, 0.43
    bloques = defaultdict(dict)
    for d, b, clave, _ in r['docentes'].get(docente, []):
        bloques[d][b] = clave
    lineas = [r'\begin{tikzpicture}[x=1cm, y=1cm, font=\scriptsize]',
              f'\\node[font=\\small\\bfseries, anchor=south] at ({2.5 * ancho:.2f},0.55) {{{titulo}}};']
    for j, dia in enumerate(DIAS):
        lineas.append(f'\\node[anchor=south] at ({(j + 0.5) * ancho:.2f},0.02) {{{dia[:2]}}};')
    for b in range(1, 11):
        lineas.append(f'\\node[anchor=east, text=gristexto] at (-0.05,{-(b - 0.5) * alto:.2f}) {{{b}}};')
    total = 0
    for j, dia in enumerate(DIAS):
        ocupados = sorted(bloques[dia])
        for b in range(1, 11):
            x0, y0 = j * ancho, -b * alto
            caja = f'({x0:.2f},{y0:.2f}) rectangle ({x0 + ancho:.2f},{y0 + alto:.2f})'
            if b in bloques[dia]:
                lineas.append(f'\\fill[cclase!22] {caja};')
                lineas.append(f'\\node at ({x0 + ancho / 2:.2f},{y0 + alto / 2:.2f}) {{{corto(bloques[dia][b])}}};')
            elif ocupados and ocupados[0] < b < ocupados[-1]:
                total += 1
                lineas.append(f'\\fill[pattern=north east lines, pattern color=cventana] {caja};')
                lineas.append(f'\\draw[cventana, line width=0.8pt] ({x0 + 0.04:.2f},{y0 + 0.04:.2f}) rectangle '
                              f'({x0 + ancho - 0.04:.2f},{y0 + alto - 0.04:.2f});')
            lineas.append(f'\\draw[gris] {caja};')
    lineas.append(f'\\node[anchor=north] at ({2.5 * ancho:.2f},{-10 * alto - 0.08:.2f}) '
                  f'{{{total} {"ventana" if total == 1 else "ventanas"} en la semana}};')
    lineas.append(r'\end{tikzpicture}')
    return '\n'.join(lineas) + '\n'


# ----------------------------------------------------------------------------------------------
# Resumen para el texto
# ----------------------------------------------------------------------------------------------
def resumen(filas):
    print('Ejecuciones:', len(filas))
    for w in (0, 1):
        for T in (30, 300):
            for franjas in FRANJAS:
                for clave in CLAVES_EXACTO + MH:
                    g = grupo(filas, franjas, w, T, clave)
                    if not g:
                        continue
                    fact = [r for r in g if r.get('factible')]
                    tf = [r['t_factible'] for r in fact if r.get('t_factible') is not None]
                    v = [r['ventanas'] for r in fact]
                    extra = ''
                    if es_exacto(clave):
                        extra = ' | ' + '; '.join(f"s{r['semilla']}: {r['estado']} obj={r.get('objetivo')} "
                                                  f"cota={r.get('cota')} gap={r.get('gap')} t={r['t_total']:.2f}"
                                                  for r in g)
                    print(f"w={w} T={T} {franjas:8} {etiqueta(clave):18} fact {len(fact)}/{len(g)} "
                          f"t_fact med={mediana(tf)} media={media(tf)} min={min(tf) if tf else None} "
                          f"max={max(tf) if tf else None} | vent media={media(v)} min={min(v) if v else None} "
                          f"max={max(v) if v else None} | dobles={media([r['pct_dobles'] for r in fact])}"
                          f" | t_total med={mediana([r['t_total'] for r in g])}{extra}")
    for franjas in FRANJAS:
        b = mejor(filas, franjas)
        if b:
            print('Mejor', franjas, etiqueta(b['clave']), b['T'], b['semilla'], b['ventanas'], calidad(b))
        s = representativo_sin(filas, franjas)
        if s:
            print('Sin ventanas ref', franjas, etiqueta(s['clave']), s['ventanas'], calidad(s))


def main():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description='Tablas y figuras del informe de metodologías')
    parser.add_argument('--resultados', default=os.path.join(raiz, 'notebooks', 'resultados', 'experimento_2026-11-28'))
    parser.add_argument('--salida', default=os.path.join(raiz, 'Outputs', 'Comparacion_Metodologias', 'generado'))
    parser.add_argument('--docente', help='Docente del ejemplo de grilla (por defecto, el de más ventanas sin w_V)')
    args = parser.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    filas = cargar(args.resultados)
    os.makedirs(args.salida, exist_ok=True)

    def escribir(nombre, texto):
        with open(os.path.join(args.salida, nombre), 'w', encoding='utf-8') as archivo:
            archivo.write(texto)

    for viejo in ('tabla_sin_ventanas.tex', 'tabla_con_ventanas.tex', 'tabla_largo.tex', 'tabla_franjas.tex',
                  'fig_ventanas.tex', 'fig_histograma_moviles.tex'):   # de la versión larga del informe
        if os.path.exists(os.path.join(args.salida, viejo)):
            os.remove(os.path.join(args.salida, viejo))
    filas_t, nota_t = tabla_tiempos(filas)
    escribir('tabla_tiempos.tex', filas_t)
    escribir('nota_tiempos.tex', nota_t + '\n')
    filas_v, nota_v = tabla_ventanas(filas)
    escribir('tabla_ventanas.tex', filas_v)
    escribir('nota_ventanas.tex', nota_v + '\n')
    escribir('tabla_calidad.tex', tabla_calidad(filas))
    escribir('tabla_franjas_resumen.tex', tabla_franjas_resumen(filas))
    escribir('tabla_guardados.tex', tabla_guardados(args.resultados))
    escribir('tabla_modelo.tex', tabla_modelo(filas))
    claves = CLAVES_EXACTO + MH
    escribir('fig_tiempos.tex', cajas(filas, 0, 30, lambda r: r.get('t_factible'), claves,
                                      'Segundos hasta tener un horario válido (escala logarítmica)', True,
                                      'sin solución',
                                      'xmin=0.08, xmax=40, xtick={0.1,0.3,1,3,10,30}, log ticks with fixed point'))
    escribir('fig_convergencia.tex', convergencia(filas))
    for franjas in ('fijas',):
        texto, sin, con = histograma(filas, franjas)
        escribir(f'fig_histograma_{franjas}.tex', texto)
        if sin and con:
            vs = ventanas_detalle(sin)
            docente = args.docente or max(vs, key=lambda d: (vs[d][0], d))
            escribir('fig_docente_sin.tex', grilla_docente(sin, docente, 'Sin ventanas en $f(x)$'))
            escribir('fig_docente_con.tex', grilla_docente(con, docente, 'Con ventanas en $f(x)$'))
            escribir('docente_ejemplo.tex', '\\newcommand{\\docenteejemplo}{%s}\n' % docente)
            print('Docente del ejemplo:', docente, vs[docente], '->', ventanas_detalle(con)[docente])
    resumen(filas)


if __name__ == '__main__':
    main()
