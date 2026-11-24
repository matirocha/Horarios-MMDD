# -*- coding: utf-8 -*-
"""
METAHEURÍSTICA: BÚSQUEDA ADAPTATIVA EN VECINDARIOS GRANDES
(Adaptive Large Neighborhood Search, ALNS; Ropke y Pisinger, 2006).

En vez de intercambiar sesiones de a una, en cada iteración DESTRUYE una parte del horario
(retira varias sesiones de algunos cursos, dejando sus celdas libres) y la REPARA (vuelve a
ubicarlas en esas celdas). Hay varios operadores de cada tipo y la búsqueda aprende cuáles
funcionan mejor:

    s = construcción voraz                           (heuristicas/construccion_voraz.py)
    repetir hasta f(s) = 0, 'max_pasos' o 'tiempo_max':
        elegir un operador de destrucción d y uno de reparación r por ruleta (según sus pesos)
        s' = r(d(s))
        s  = s'  si f(s') ≤ f(s),  o con probabilidad exp(−Δ / T)          (aceptación de SA)
        puntaje de d y r: 33 si s' es la mejor encontrada, 9 si mejora a s, 13 si se acepta sin mejorar
        cada 'segmento' iteraciones: peso = (1 − 'reaccion') · peso + 'reaccion' · puntaje / usos

Destrucción ('cursos_destruir' cursos, 'sesiones_por_curso' sesiones de cada uno; si una
franja de electivos es móvil, sus cursos A y B se destruyen juntos):
  aleatoria   cursos y sesiones al azar.
  conflictos  cursos con violaciones: primero sus sesiones en conflicto, luego otras al azar.
  docente     un docente en conflicto: sus sesiones en los cursos donde hace clases, más
              otras al azar de esos cursos (para que tengan dónde moverse).

Reparación (franjas móviles primero, luego bloques dobles y al final simples, porque un
doble necesita un par pedagógico libre):
  voraz       cada sesión, en orden aleatorio, en la celda libre de menor costo.
  regret      inserta primero la sesión con mayor "arrepentimiento" (la diferencia entre su
              mejor y su segunda mejor celda): la que más perdería si se posterga.

Las sesiones solo vuelven a celdas libres de su propio curso, así que la carga horaria y la
jornada de cada curso se mantienen, igual que con los intercambios de las demás
metaheurísticas. Cada destrucción + reparación cuenta como un paso (e iteración).

Con las ventanas docentes en f(x) (peso_ventanas = w_V > 0), al llegar a la primera solución
factible la temperatura se reescala por w_V / 1000 (pasa a medirse en ventanas, como en
recocido_simulado.py), y 'conflictos' y 'docente' destruyen las sesiones de los docentes
con ventanas (las de N(x), ver vecindario.py).
"""

import math

from ..mejora import Metaheuristica
from .vecindario import sesiones_del_vecindario

# Puntajes de Ropke y Pisinger (2006): nueva mejor solución, mejora a la actual, aceptada sin mejorar
SIGMA_MEJOR_GLOBAL, SIGMA_MEJORA, SIGMA_ACEPTADA = 33, 9, 13
DESTRUCCION = ('aleatoria', 'conflictos', 'docente')
REPARACION = ('voraz', 'regret')


class BusquedaAdaptativaVecindarioGrande(Metaheuristica):
    """ALNS: destrucción y reparación con operadores elegidos por ruleta adaptativa + aceptación de SA."""

    nombre = 'alns'
    titulo = 'Búsqueda adaptativa en vecindarios grandes (ALNS)'

    # Valores por defecto calibrados con las semillas 1 a 5 (ver notebooks/README.md, "Calibración")
    def __init__(self, max_pasos=150000, tiempo_max=None, cursos_destruir=2, sesiones_por_curso=8, segmento=100,
                 reaccion=0.1, temperatura_inicial=1000.0, enfriamiento=0.999, temperatura_final=10.0):
        super().__init__(max_pasos, tiempo_max)
        self.cursos_destruir = cursos_destruir          # cursos que se destruyen en cada iteración
        self.sesiones_por_curso = sesiones_por_curso    # sesiones que se retiran de cada curso
        self.segmento = segmento                        # iteraciones entre actualizaciones de los pesos
        self.reaccion = reaccion                        # 0 = pesos fijos; 1 = solo cuenta el último segmento
        self.temperatura_inicial = temperatura_inicial  # aceptación de SA, en unidades de f(x)
        self.enfriamiento = enfriamiento                # T = enfriamiento · T en cada iteración
        self.temperatura_final = temperatura_final      # T no baja de este valor

    # ------------------------------------------------------------------
    # Preparación
    # ------------------------------------------------------------------
    def _preparar(self, modelo):
        """Sesiones movibles de cada curso, cursos de cada docente y cursos que se destruyen juntos."""
        self.sids_curso = {c: [] for c in modelo.cursos}
        self.cursos_docente = {}
        self.junto = {c: (c,) for c in modelo.cursos}
        for sid in modelo.movibles():
            cursos = modelo.cursos_de(sid)
            for c in cursos:
                self.sids_curso[c].append(sid)
                for t in modelo.ses[sid]['docs']:
                    self.cursos_docente.setdefault(t, set()).add(c)
            if len(cursos) > 1:   # franja móvil: A y B se destruyen juntos
                for c in cursos:
                    self.junto[c] = tuple(sorted(set(self.junto[c]) | set(cursos)))
        self.con_sesiones = [c for c in modelo.cursos if self.sids_curso[c]]

    # ------------------------------------------------------------------
    # Destrucción: retorna {curso: sesiones que se prefieren retirar}
    # ------------------------------------------------------------------
    def _destruir_aleatoria(self, modelo, rng):
        n = min(self.cursos_destruir, len(self.con_sesiones))
        return {c: [] for c in rng.sample(self.con_sesiones, n)}

    def _destruir_conflictos(self, modelo, rng):
        por_curso = {}
        for sid in sesiones_del_vecindario(modelo, 'conflictos'):
            for c in modelo.cursos_de(sid):
                por_curso.setdefault(c, []).append(sid)
        if not por_curso:
            return self._destruir_aleatoria(modelo, rng)
        cursos = sorted(por_curso)
        return {c: por_curso[c] for c in rng.sample(cursos, min(self.cursos_destruir, len(cursos)))}

    def _destruir_docente(self, modelo, rng):
        en_conflicto = sesiones_del_vecindario(modelo, 'conflictos')
        if not en_conflicto:
            return self._destruir_aleatoria(modelo, rng)
        semilla = rng.choice(en_conflicto)
        docente = rng.choice(modelo.ses[semilla]['docs'])
        otros = sorted(self.cursos_docente.get(docente, set()) - set(modelo.cursos_de(semilla)))
        rng.shuffle(otros)
        cursos = (list(modelo.cursos_de(semilla)) + otros)[:max(1, self.cursos_destruir)]
        return {c: [sid for sid in self.sids_curso[c] if docente in modelo.ses[sid]['docs']] for c in cursos}

    def _sesiones_a_retirar(self, modelo, rng, preferidas):
        """Completa cada curso elegido (y su par de franja móvil) hasta 'sesiones_por_curso' sesiones."""
        r = max(1, int(self.sesiones_por_curso))
        cursos = {}
        for c, sids in preferidas.items():
            for o in self.junto[c]:
                cursos.setdefault(o, []).extend(sids if o == c else [])
        retirar = set()
        for c, sids in cursos.items():
            propias = [sid for sid in dict.fromkeys(sids) if sid not in retirar]
            rng.shuffle(propias)
            elegidas = propias[:r]
            resto = [sid for sid in self.sids_curso[c] if sid not in retirar and sid not in elegidas]
            elegidas += rng.sample(resto, min(len(resto), r - len(elegidas)))
            retirar.update(elegidas)
        return sorted(retirar)

    # ------------------------------------------------------------------
    # Reparación
    # ------------------------------------------------------------------
    @staticmethod
    def _opciones(modelo, sid):
        """Celdas libres donde puede ir la sesión: pares para los dobles, celdas sueltas para los simples."""
        c = modelo.ses[sid]['curso']
        if modelo.ses[sid]['largo'] == 2:
            return [par for par in modelo.pares_de(c) if modelo.libre(c, par)]
        return [(x,) for x, v in modelo.celda[c].items() if v is None]

    @staticmethod
    def _costos(modelo, sid, opciones):
        costos = []
        for celdas in opciones:
            costos.append(modelo.registrar(sid, celdas, +1))
            modelo.registrar(sid, celdas, -1)
        return costos

    @staticmethod
    def _grupos(modelo, sids, rng):
        """Franjas móviles, luego dobles y luego simples; en orden aleatorio dentro de cada grupo."""
        sids = list(sids)
        rng.shuffle(sids)
        grupos = ([], [], [])
        for sid in sids:
            s = modelo.ses[sid]
            grupos[0 if isinstance(s['curso'], tuple) else 1 if s['largo'] == 2 else 2].append(sid)
        return grupos

    def _reparar_voraz(self, modelo, rng, sids):
        for grupo in self._grupos(modelo, sids, rng):
            for sid in grupo:
                opciones = self._opciones(modelo, sid)
                if not opciones:
                    return False
                costos = self._costos(modelo, sid, opciones)
                mejor = min(costos)
                empatadas = [o for o, d in zip(opciones, costos) if d == mejor]
                modelo.ubicar(sid, rng.choice(empatadas))
        return True

    def _reparar_regret(self, modelo, rng, sids):
        for grupo in self._grupos(modelo, sids, rng):
            pendientes = list(grupo)
            while pendientes:
                elegido = None   # (arrepentimiento, -mejor costo, sid, celdas)
                for sid in pendientes:
                    opciones = self._opciones(modelo, sid)
                    if not opciones:
                        return False
                    costos = self._costos(modelo, sid, opciones)
                    orden = sorted(range(len(opciones)), key=costos.__getitem__)
                    d1 = costos[orden[0]]
                    arrepentimiento = costos[orden[1]] - d1 if len(orden) > 1 else math.inf
                    clave = (arrepentimiento, -d1)
                    if elegido is None or clave > elegido[0]:
                        elegido = (clave, sid, opciones[orden[0]])
                _, sid, celdas = elegido
                modelo.ubicar(sid, celdas)
                pendientes.remove(sid)
        return True

    # ------------------------------------------------------------------
    # Bucle principal
    # ------------------------------------------------------------------
    @staticmethod
    def _ruleta(pesos, rng):
        x = rng.random() * sum(pesos)
        for i, p in enumerate(pesos):
            x -= p
            if x < 0:
                return i
        return len(pesos) - 1

    def _buscar(self, modelo, rng, seg):
        self._preparar(modelo)
        destruir = {'aleatoria': self._destruir_aleatoria, 'conflictos': self._destruir_conflictos,
                    'docente': self._destruir_docente}
        reparar = {'voraz': self._reparar_voraz, 'regret': self._reparar_regret}
        pesos_d, pesos_r = [1.0] * len(DESTRUCCION), [1.0] * len(REPARACION)
        puntos_d, puntos_r = [0.0] * len(DESTRUCCION), [0.0] * len(REPARACION)
        usos_d, usos_r = [0] * len(DESTRUCCION), [0] * len(REPARACION)
        total_d, total_r = [0] * len(DESTRUCCION), [0] * len(REPARACION)
        segmento = max(1, int(self.segmento))
        reaccion = min(max(float(self.reaccion), 0.0), 1.0)
        alfa = min(max(float(self.enfriamiento), 0.01), 1.0)
        t_final = max(float(self.temperatura_final), 1e-9)
        temperatura = max(float(self.temperatura_inicial), t_final)
        escala = 1.0              # 1 = T en violaciones duras; w_V / 1000 = T en ventanas (segunda fase)
        fase_ventanas = False
        actual_costo = modelo.costo
        paso = aceptadas = sin_cambio = 0
        motivo = None
        while True:
            motivo = self.parada_comun(modelo, seg)
            if motivo is None and paso >= self.max_pasos:
                motivo = 'max_pasos'
            if motivo:
                break
            if modelo.minimiza_ventanas and not fase_ventanas and modelo.duras == 0:
                # Primera solución factible: desde aquí se minimizan las ventanas
                fase_ventanas = True
                escala = modelo.peso_ventanas / modelo.PESO_DURO
                temperatura = max(float(self.temperatura_inicial), t_final) * escala
            i_d, i_r = self._ruleta(pesos_d, rng), self._ruleta(pesos_r, rng)
            sids = self._sesiones_a_retirar(modelo, rng, destruir[DESTRUCCION[i_d]](modelo, rng))
            originales = {sid: modelo.pos[sid] for sid in sids}
            for sid in sids:
                modelo.retirar(sid)
            reparada = reparar[REPARACION[i_r]](modelo, rng, sids)
            paso += 1
            usos_d[i_d] += 1
            usos_r[i_r] += 1
            total_d[i_d] += 1
            total_r[i_r] += 1
            puntaje = 0
            if reparada and any(modelo.pos[sid] != originales[sid] for sid in sids):
                delta = modelo.costo - actual_costo
                nueva_mejor = seg.registrar(paso - 1, modelo)
                if delta <= 0 or rng.random() < math.exp(-delta / temperatura):
                    puntaje = SIGMA_MEJOR_GLOBAL if nueva_mejor else SIGMA_MEJORA if delta < 0 else SIGMA_ACEPTADA
                    actual_costo = modelo.costo
                    aceptadas += 1
                else:
                    reparada = False   # se rechaza: vuelve a la solución actual
            else:
                sin_cambio += reparada
            if not reparada:
                for sid in sids:
                    if sid in modelo.pos:
                        modelo.retirar(sid)
                for sid, celdas in originales.items():
                    modelo.ubicar(sid, celdas)
            puntos_d[i_d] += puntaje
            puntos_r[i_r] += puntaje
            temperatura = max(temperatura * alfa, t_final * escala)
            if paso % segmento == 0:   # actualización adaptativa de los pesos
                for pesos, puntos, usos in ((pesos_d, puntos_d, usos_d), (pesos_r, puntos_r, usos_r)):
                    for i in range(len(pesos)):
                        if usos[i]:
                            pesos[i] = max(0.05, (1 - reaccion) * pesos[i] + reaccion * puntos[i] / usos[i])
                        puntos[i], usos[i] = 0.0, 0
        return {'pasos': paso, 'motivo_parada': motivo, 'iteraciones': paso, 'aceptadas': aceptadas,
                'sin_cambio': sin_cambio,
                'pesos_destruccion': {n: round(p, 2) for n, p in zip(DESTRUCCION, pesos_d)},
                'pesos_reparacion': {n: round(p, 2) for n, p in zip(REPARACION, pesos_r)},
                'usos_destruccion': dict(zip(DESTRUCCION, total_d)),
                'usos_reparacion': dict(zip(REPARACION, total_r))}
