# -*- coding: utf-8 -*-
"""
Modelo de sesiones del horario y función objetivo (costo incremental).

Es el estado compartido sobre el que trabajan la solución inicial
(heuristicas/construccion_voraz.py) y las metaheurísticas de mejora (metaheuristicas/:
ILS, ITS, SA, VNS, ALNS y GA). Cada curso se descompone en sesiones (bloques dobles de 90 min o
simples de 45 min). Los dobles ocupan siempre un par pedagógico (1-2, 3-4, 5-6, 7-8, 9-10),
por lo que nunca cruzan un recreo, y la jornada de cada curso queda completa sin huecos.
Las franjas de electivos son sesiones compartidas por las secciones A y B: fijas en sus
periodos del Excel 2026 o, si DatosColegio.FRANJAS_FIJAS es False, móviles (sesiones dobles
cuyo 'curso' es la tupla (A, B), que se mueven en los dos cursos a la vez).

FUNCIÓN OBJETIVO (se minimiza; el valor actual está en self.costo)

    f(x) = PESO_DURO · H(x) + w_V · V(x) = 1000 · H(x) + w_V · V(x)

  H(x) = número de violaciones duras (self.duras), suma de:
    'D' docente:  por cada (docente, día, bloque), grupos que atiende a la vez − 1.
    'F' familia:  por cada (curso, día, asignatura), sesiones ese día − 1.
    'R' sala:     por cada (sala, día, bloque), cursos sobre su capacidad (English skills: 1).
    'G' recintos: por cada (día, bloque) y gimnasio, cursos en Ed. Física sobre uno
                  (cada curso usa el gimnasio de su ciclo, ver DatosColegio.zona_deportiva).

  V(x) = ventanas docentes (self.ventanas), criterio blando; solo cuenta si w_V
  ('peso_ventanas') > 0, que por defecto es 0:
    'V' ventanas: por cada (docente, día), bloques libres entre su primera y su última
                  clase (la misma definición de la auditoría y del modelo matemático).

  Con w_V = 0, f(x) = 0 es un horario factible. Con w_V > 0, f(x) = w_V · V(x) en un
  horario factible, y f(x) = 0 exigiría que ningún docente tenga ventanas. Como las reglas
  duras son penalizaciones (no restricciones), el peso decide cuántas ventanas "vale" una
  violación dura: con w_V · V(x) < 1000 (p. ej. w_V = 1 y menos de 1000 ventanas) una sola
  violación dura pesa más que todas las ventanas, así que la búsqueda nunca cambia
  factibilidad por ventanas. Con un peso mayor, sí podría.

  Con w_V > 0 las metaheurísticas minimizan f(x) en dos fases (ver mejora.py): mientras
  'solo_duras' es True, self.costo = 1000 · H(x) (la búsqueda de siempre, hasta el primer
  horario factible) y después self.costo = f(x) completa. self.costo_total es siempre f(x)
  completa: es la que se informa. Las ventanas se cuentan en las dos fases.
  Las demás reglas (carga horaria, jornada completa, bloques dobles en pares, electivos
  sincronizados, jefaturas) se cumplen por construcción de la representación.

Cada criterio se representa con una clave ('D', 'F', 'G', 'R', 'V') cuyo costo se actualiza
al registrar o retirar una sesión, así un movimiento se evalúa sin recorrer el horario.
Para agregar otro criterio a la función objetivo hay que definir su clave en
claves_sesion() y su costo en costo_clave().
"""

from collections import defaultdict

from .datos import DatosColegio
from .salidas.horario import HorarioEscolar


class ModeloHorario:
    """Sesiones, celdas movibles de cada curso y costo incremental de las restricciones."""

    PESO_DURO = 1000   # Costo de cada violación dura

    def __init__(self, peso_ventanas=0):
        malla = DatosColegio.get_malla_curricular()
        self.cursos = DatosColegio.todos_los_cursos()
        self.peso_ventanas = self.normalizar_peso(peso_ventanas)   # w_V: 0 = las ventanas no están en f(x)
        self.ses = []                                 # sesiones (movibles y fijas)
        self.pos = {}                                 # sid -> tupla de celdas (dia, bloque)
        self.celda = {c: {} for c in self.cursos}     # celdas movibles: (dia, bloque) -> sid | None
        self.pares = {c: [] for c in self.cursos}     # pares pedagógicos completos y movibles
        self.par_de = {c: {} for c in self.cursos}    # celda -> par que la contiene
        self.occ = defaultdict(set)                   # clave de restricción -> sids
        self.clases_bloque = defaultdict(lambda: defaultdict(int))   # clave 'V' -> {bloque: clases del docente}
        self.mascara = defaultdict(int)               # clave 'V' -> bits de los bloques ocupados del docente
        self.malos = set()                            # claves con violación dura
        self.blandos = set()                          # claves con ventanas
        self.duras = 0
        self.ventanas = 0                             # solo se cuentan si peso_ventanas > 0
        self.solo_duras = False                       # True: self.costo ignora las ventanas (fase 1)
        self.franjas_fijas = DatosColegio.FRANJAS_FIJAS
        self.hay_compartidas = not self.franjas_fijas   # sesiones de dos cursos a la vez (franjas móviles)

        # Franjas de electivos: sesiones compartidas por A y B. Fijas: en sus periodos del Excel.
        # Móviles: sesiones dobles cuyo 'curso' es la tupla (A, B); se mueven en los dos cursos a la
        # vez y su familia impide dos periodos de la misma franja el mismo día.
        fijas = defaultdict(set)
        for nivel, franjas in DatosColegio.FRANJAS_ELECTIVOS.items():
            cursos_nivel = tuple(f'{nivel} {seccion}' for seccion in ('A', 'B'))
            for k, franja in enumerate(franjas, 1):
                docentes = tuple(dict.fromkeys(g[2] for g in franja['grupos']))
                for dia, b0 in franja['periodos']:
                    if not self.franjas_fijas:
                        self._nueva_sesion(cursos_nivel, DatosColegio.nombre_franja(k), docentes, 'Salas electivos',
                                           2, clave=f'ELECTIVOS {nivel}', nivel=nivel, franja=k)
                        continue
                    celdas = ((dia, b0), (dia, b0 + 1))
                    sid = self._nueva_sesion(None, DatosColegio.nombre_franja(k), docentes, 'Salas electivos',
                                             2, fijo=True, clave=f'ELECTIVOS {nivel}', nivel=nivel, franja=k)
                    self.pos[sid] = celdas
                    for seccion in ('A', 'B'):
                        fijas[f'{nivel} {seccion}'].update(celdas)

        # Celdas y pares movibles de cada curso
        for c in self.cursos:
            for dia in DatosColegio.DIAS:
                permitidos = DatosColegio.get_bloques_permitidos(c, dia)
                for b in permitidos:
                    if (dia, b) not in fijas[c]:
                        self.celda[c][(dia, b)] = None
                for b1, b2 in DatosColegio.PARES:
                    if (dia, b1) in self.celda[c] and (dia, b2) in self.celda[c]:
                        par = ((dia, b1), (dia, b2))
                        self.pares[c].append(par)
                        self.par_de[c][(dia, b1)] = par
                        self.par_de[c][(dia, b2)] = par

        # Sesiones de cada curso: dobles para las horas pares y un simple para el resto
        for c in self.cursos:
            for asig, horas, doc, espacio in malla[c]:
                if asig.startswith('Formación Diferenciada'):
                    continue
                docentes = DatosColegio.docentes_de(doc)
                if DatosColegio.es_parvulo(c):
                    largos = [1] * horas
                else:
                    largos = [2] * (horas // 2) + [1] * (horas % 2)
                for largo in largos:
                    self._nueva_sesion(c, asig, docentes, espacio, largo)

        for sid, s in enumerate(self.ses):
            if s['fijo']:
                self.registrar(sid, self.pos[sid], +1)

    @staticmethod
    def normalizar_peso(peso):
        """w_V como entero si lo es (1.0 -> 1), para que f(x) no tenga decimales innecesarios."""
        peso = max(0.0, float(peso or 0))
        return int(peso) if peso.is_integer() else peso

    def _nueva_sesion(self, curso, asig, docentes, espacio, largo, fijo=False, clave=None, **extra):
        sesion = {
            'curso': curso,
            'asig': asig,
            'fam': None if fijo else DatosColegio.familia(asig),
            'docs': docentes,
            'espacio': espacio,
            'recurso': espacio if espacio in DatosColegio.RECURSOS_CAPACIDAD else None,
            'zona': DatosColegio.zona_deportiva(curso) if espacio == 'Gimnasio' else None,
            'largo': largo,
            'fijo': fijo,
            'clave': clave or curso,
        }
        sesion.update(extra)
        self.ses.append(sesion)
        return len(self.ses) - 1

    def movibles(self):
        """Ids de las sesiones que se pueden ubicar y mover (todas salvo los electivos fijos)."""
        return [i for i, s in enumerate(self.ses) if not s['fijo']]

    @staticmethod
    def como_tupla(c):
        """Un curso o la tupla de cursos de una franja móvil, siempre como tupla."""
        return c if isinstance(c, tuple) else (c,)

    def cursos_de(self, sid):
        """Cursos en que está la sesión 'sid' (dos para una franja móvil)."""
        return self.como_tupla(self.ses[sid]['curso'])

    def pares_de(self, c):
        """Pares pedagógicos de un curso o, para una tupla de cursos, los que tienen todos."""
        if not isinstance(c, tuple):
            return self.pares[c]
        resto = [set(self.pares[o]) for o in c[1:]]
        return [p for p in self.pares[c[0]] if all(p in r for r in resto)]

    def libre(self, c, celdas):
        """Si las celdas están vacías en el curso (o en todos los cursos de la tupla)."""
        return all(self.celda[o][x] is None for o in self.como_tupla(c) for x in celdas)

    def _compartida(self, c, celdas):
        """Si alguna de las celdas del curso la ocupa una franja móvil (no se puede mover sola)."""
        cel = self.celda[c]
        return any(cel[x] is not None and isinstance(self.ses[cel[x]]['curso'], tuple) for x in celdas)

    def periodos_franjas(self):
        """Celda inicial de cada periodo de las franjas en la solución: {nivel: [[(dia, b), ...] por franja]}."""
        por_nivel = defaultdict(lambda: defaultdict(list))
        for sid, s in enumerate(self.ses):
            if 'nivel' in s:
                por_nivel[s['nivel']][s['franja']].append(self.pos[sid][0])
        orden = lambda x: (DatosColegio.DIAS.index(x[0]), x[1])   # noqa: E731
        return {nivel: [sorted(franjas[k], key=orden) for k in sorted(franjas)] for nivel, franjas in por_nivel.items()}

    def aplicar_periodos_franjas(self):
        """
        Con franjas móviles, copia a DatosColegio.FRANJAS_ELECTIVOS los periodos de la solución,
        para que la auditoría (bloqueos de pastoral) y las salidas usen los bloques elegidos.
        """
        for nivel, franjas in self.periodos_franjas().items():
            for k, periodos in enumerate(franjas):
                DatosColegio.FRANJAS_ELECTIVOS[nivel][k]['periodos'] = list(periodos)

    # ------------------------------------------------------------------
    # Costos incrementales
    # ------------------------------------------------------------------
    @property
    def costo(self):
        """
        Costo que minimiza la búsqueda: f(x) = PESO_DURO · H(x) + w_V · V(x), o solo PESO_DURO · H(x)
        mientras 'solo_duras' (fase 1). Se calcula con los contadores enteros (sin acumular redondeos).
        """
        if self.peso_ventanas and not self.solo_duras:
            return self.PESO_DURO * self.duras + self.peso_ventanas * self.ventanas
        return self.PESO_DURO * self.duras

    @property
    def costo_total(self):
        """f(x) completa (con las ventanas si w_V > 0), también durante la fase 1: la que se informa."""
        return self.PESO_DURO * self.duras + (self.peso_ventanas * self.ventanas if self.peso_ventanas else 0)

    @property
    def minimiza_ventanas(self):
        """Si la búsqueda está minimizando las ventanas (w_V > 0 y fase 2)."""
        return bool(self.peso_ventanas) and not self.solo_duras

    def costo_clave(self, k):
        """Retorna (costo, violaciones duras, ventanas) de una clave de restricción."""
        s = self.occ.get(k)
        if not s or len(s) < 2:   # una sola sesión no choca ni deja ventanas (sus bloques son seguidos)
            return 0, 0, 0
        tipo = k[0]
        if tipo == 'V':
            n = self.ventanas_de(self.mascara[k])
            return self.peso_ventanas * n, 0, n
        if tipo == 'D':
            n = len({self.ses[i]['clave'] for i in s}) - 1
            return n * self.PESO_DURO, n, 0
        if tipo == 'F':
            n = len(s) - 1
            return n * self.PESO_DURO, n, 0
        if tipo == 'R':
            n = max(0, len(s) - DatosColegio.RECURSOS_CAPACIDAD[k[1]])
            return n * self.PESO_DURO, n, 0
        # tipo 'G': un curso por gimnasio (A y B)
        zona_b = sum(1 for i in s if self.ses[i]['zona'] == 'GIMNASIO B')
        n = max(0, zona_b - 1) + max(0, len(s) - zona_b - 1)
        return n * self.PESO_DURO, n, 0

    @staticmethod
    def ventanas_de(m):
        """
        Ventanas de un docente en un día, a partir de los bits de sus bloques ocupados: bloques entre
        el primero y el último (bit más alto − bit más bajo + 1) menos los ocupados.
        """
        if not m:
            return 0
        return m.bit_length() - (m & -m).bit_length() + 1 - m.bit_count()

    def claves_sesion(self, sid, celdas):
        """Claves de restricción que toca la sesión 'sid' si ocupa 'celdas'."""
        s = self.ses[sid]
        claves = []
        for (dia, b) in celdas:
            for doc in s['docs']:
                claves.append(('D', doc, dia, b))
            if s['zona']:
                claves.append(('G', dia, b))
            if s['recurso']:
                claves.append(('R', s['recurso'], dia, b))
        if s['fam'] is not None:
            # Una franja móvil usa su clave de texto ('ELECTIVOS 3° MEDIO'): las claves se ordenan
            curso = s['clave'] if isinstance(s['curso'], tuple) else s['curso']
            claves.append(('F', curso, celdas[0][0], s['fam']))
        if self.peso_ventanas:
            # Las celdas de una sesión son de un mismo día
            for doc in s['docs']:
                claves.append(('V', doc, celdas[0][0]))
        return claves

    def registrar(self, sid, celdas, signo):
        """Agrega (+1) o quita (-1) una sesión de sus celdas y retorna la variación de costo."""
        dd = dv = 0   # variación de violaciones duras y de ventanas
        for k in self.claves_sesion(sid, celdas):
            if signo > 0:
                if k[0] == 'V':
                    dv += self._registrar_ventanas(k, sid, celdas, +1)
                    continue
                _, d0, _ = self.costo_clave(k)
                self.occ[k].add(sid)
            else:
                if k[0] == 'V':
                    dv += self._registrar_ventanas(k, sid, celdas, -1)
                    continue
                _, d0, _ = self.costo_clave(k)
                self.occ[k].discard(sid)
            _, d1, _ = self.costo_clave(k)
            if d1 != d0:
                dd += d1 - d0
            if d1 > 0:
                self.malos.add(k)
            else:
                self.malos.discard(k)
        self.duras += dd
        if dv:
            self.ventanas += dv
            if not self.solo_duras:
                return self.PESO_DURO * dd + self.peso_ventanas * dv
        return self.PESO_DURO * dd

    def _registrar_ventanas(self, k, sid, celdas, signo):
        """Actualiza la clave 'V' (docente, día) al agregar o quitar la sesión; retorna la variación de ventanas."""
        if signo > 0:
            self.occ[k].add(sid)
        else:
            self.occ[k].discard(sid)
        clases = self.clases_bloque[k]
        m0 = m = self.mascara[k]
        for _, b in celdas:
            n = clases[b] + signo
            clases[b] = n
            if n == 0:
                m &= ~(1 << b)
            elif n == 1 and signo > 0:
                m |= 1 << b
        if m == m0:
            return 0
        self.mascara[k] = m
        v1 = self.ventanas_de(m)
        if v1 > 0:
            self.blandos.add(k)
        else:
            self.blandos.discard(k)
        return v1 - self.ventanas_de(m0)

    def ubicar(self, sid, celdas):
        """Ubica una sesión aún no ubicada en celdas libres de su curso y retorna la variación de costo."""
        for c in self.cursos_de(sid):
            for x in celdas:
                self.celda[c][x] = sid
        self.pos[sid] = celdas
        return self.registrar(sid, celdas, +1)

    def retirar(self, sid):
        """
        Saca una sesión ubicada de sus celdas (quedan libres) y retorna la variación de costo.
        Es lo inverso de ubicar(): lo usan la destrucción de ALNS y la población inicial del GA.
        """
        celdas = self.pos.pop(sid)
        for c in self.cursos_de(sid):
            for x in celdas:
                self.celda[c][x] = None
        return self.registrar(sid, celdas, -1)

    def vaciar(self):
        """Retira todas las sesiones movibles (las franjas fijas se quedan en sus bloques)."""
        for sid in self.movibles():
            if sid in self.pos:
                self.retirar(sid)

    def mover(self, c, mapa):
        """
        Permuta el contenido de las celdas de un curso según 'mapa' y retorna la variación de costo.
        'c' puede ser una tupla de cursos (franja móvil): la misma permutación se aplica en todos.
        """
        cursos = self.como_tupla(c)
        sids = []
        for cur in cursos:
            cel = self.celda[cur]
            for x in mapa:
                sid = cel[x]
                if sid is not None and sid not in sids:
                    sids.append(sid)
        antes = self.costo   # la variación se calcula con los contadores (sin sumar redondeos de w_V)
        nuevas = {}
        for sid in sids:
            self.registrar(sid, self.pos[sid], -1)
            nuevas[sid] = tuple(sorted(mapa[x] for x in self.pos[sid]))
        for cur in cursos:
            cel = self.celda[cur]
            contenido = {x: cel[x] for x in mapa}
            for x, y in mapa.items():
                cel[y] = contenido[x]
        for sid in sids:
            self.pos[sid] = nuevas[sid]
            self.registrar(sid, nuevas[sid], +1)
        return self.costo - antes

    # ------------------------------------------------------------------
    # Vecindario
    # ------------------------------------------------------------------
    def vecinos(self, sid):
        """
        Intercambios válidos que mueven la sesión 'sid' dentro de su curso. Una franja móvil
        cambia de par pedagógico en sus dos cursos a la vez; las demás sesiones no pueden
        intercambiarse con un par que ocupa una franja móvil (la desincronizarían).
        """
        s = self.ses[sid]
        c = s['curso']
        celdas = self.pos[sid]
        if isinstance(c, tuple):
            propio = tuple(celdas)
            return [{propio[0]: otro[0], propio[1]: otro[1], otro[0]: propio[0], otro[1]: propio[1]}
                    for otro in self.pares_de(c) if otro != propio]
        cel = self.celda[c]
        movimientos = []
        propio = self.par_de[c].get(celdas[0])
        if propio is not None:
            for otro in self.pares[c]:
                if otro != propio and not (self.hay_compartidas and self._compartida(c, otro)):
                    movimientos.append({propio[0]: otro[0], propio[1]: otro[1], otro[0]: propio[0], otro[1]: propio[1]})
        if s['largo'] == 1:
            u = celdas[0]
            for v, sv in cel.items():
                if v != u and (sv is None or self.ses[sv]['largo'] == 1):
                    movimientos.append({u: v, v: u})
        return movimientos

    def restaurar(self, posiciones):
        """
        Reconstruye todas las estructuras a partir de una asignación de posiciones (también
        sirve para recalcular f(x) después de cambiar peso_ventanas).
        """
        self.occ = defaultdict(set)
        self.clases_bloque = defaultdict(lambda: defaultdict(int))
        self.mascara = defaultdict(int)
        self.malos = set()
        self.blandos = set()
        self.duras = 0
        self.ventanas = 0
        self.pos = dict(posiciones)
        for c in self.cursos:
            for x in self.celda[c]:
                self.celda[c][x] = None
        for sid, s in enumerate(self.ses):
            if not s['fijo']:
                for c in self.cursos_de(sid):
                    for x in self.pos[sid]:
                        self.celda[c][x] = sid
            self.registrar(sid, self.pos[sid], +1)

    # ------------------------------------------------------------------
    # Salida
    # ------------------------------------------------------------------
    def a_horario(self):
        """Convierte las posiciones de las sesiones en un HorarioEscolar."""
        horario = HorarioEscolar()
        for sid, s in enumerate(self.ses):
            if 'nivel' not in s:   # sesión de un curso (las franjas, fijas o móviles, van abajo)
                for dia, b in self.pos[sid]:
                    horario.asignar(s['curso'], dia, b, s['asig'], s['docs'], s['espacio'])
                continue
            franja = DatosColegio.FRANJAS_ELECTIVOS[s['nivel']][s['franja'] - 1]
            detalle = {}
            for asig, seccion, doc, sala, etiqueta in franja['grupos']:
                detalle[doc] = (etiqueta, sala, f"{asig.capitalize()} ({seccion})")
            for i, (dia, b) in enumerate(self.pos[sid]):
                for seccion in ('A', 'B'):
                    curso = f"{s['nivel']} {seccion}"
                    etiqueta = DatosColegio.etiquetas_franja(franja, curso)[i]
                    horario.asignar(curso, dia, b, s['asig'], s['docs'], s['espacio'], etiqueta=etiqueta,
                                    clave=f"{s['nivel']} A-B", detalle=detalle)
        return horario
