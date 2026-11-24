# -*- coding: utf-8 -*-
"""
METAHEURÍSTICA: ALGORITMO GENÉTICO (Genetic Algorithm, GA; Holland, 1975), de estado
estacionario (steady-state) y con cruce por curso.

Trabaja con una POBLACIÓN de horarios en vez de una sola solución:

    P = {construcción voraz de la semilla} ∪ {'poblacion' − 1 construcciones voraces más,
         cada una con otro orden aleatorio}               (heuristicas/construccion_voraz.py)
    repetir hasta f = 0, 'max_pasos' o 'tiempo_max':
        padres p1, p2 = selección por torneo              el mejor de 'torneo' individuos al azar
        hijo = Cruce(p1, p2)       con probabilidad 'prob_cruce' (si no, copia de p1)
        hijo = Mutación(hijo)      con probabilidad 'prob_mutacion'
        hijo = MejoraLocal(hijo)   'mejora_local' intercambios al azar que no empeoran (0 = GA puro)
        el hijo reemplaza al peor de P si no es peor que él y no está repetido

Cromosoma: el horario completo; cada GEN es la semana de un curso (qué sesión va en cada
celda). Si una franja de electivos es móvil, sus cursos A y B forman un solo gen.

Cruce uniforme por curso: el hijo hereda la semana completa de cada curso de uno de sus
padres, al azar (50 %). Así cada curso sigue cubriendo su malla y su jornada, y solo pueden
aparecer choques entre cursos (docentes, gimnasios, sala de English skills).

Mutación: 'intensidad_mutacion' intercambios al azar de sesiones de N(x) (las que están en
alguna violación; vecindario.py).

Mejora local: ascenso estocástico de 'mejora_local' intentos por hijo (cada intento es un
intercambio al azar de N(x) que se conserva si no empeora f(x)). Con mejora_local > 0 el GA
es un algoritmo memético (GA + búsqueda local), la forma habitual de usarlo en horarios
escolares; con 0 es un GA puro. En la calibración (semillas 1 a 5, 30 s) el GA puro se
estanca a unas pocas violaciones, porque la población converge y el cruce deja de producir
hijos distintos, mientras que con 100 intentos por hijo llega a f(x) = 0 en pocos segundos.
Se usa un ascenso estocástico y no el descenso completo de ILS porque los hijos del cruce
tienen muchos conflictos y evaluar todo su vecindario es lento.

Cada hijo evaluado cuenta como un paso; la población inicial no cuenta.

Con las ventanas docentes en f(x), la fase 2 (ver mejora.py) sigue con la población con que
terminó la fase 1, evaluada de nuevo con f(x) completa, en vez de construir otra.
"""

from ..heuristicas import ConstruccionVoraz
from ..mejora import Metaheuristica
from .vecindario import movimiento_aleatorio, sesiones_del_vecindario


class AlgoritmoGenetico(Metaheuristica):
    """GA de estado estacionario: torneo + cruce uniforme por curso + mutación + reemplazo del peor."""

    nombre = 'ga'
    titulo = 'Algoritmo genético (GA)'

    # Valores por defecto calibrados con las semillas 1 a 5 (ver notebooks/README.md, "Calibración")
    def __init__(self, max_pasos=150000, tiempo_max=None, poblacion=15, torneo=3, prob_cruce=0.9,
                 prob_mutacion=0.9, intensidad_mutacion=2, mejora_local=100, vecindario='conflictos'):
        super().__init__(max_pasos, tiempo_max)
        self.poblacion = poblacion                       # individuos de la población
        self.torneo = torneo                             # individuos que compiten en cada selección
        self.prob_cruce = prob_cruce                     # probabilidad de cruzar los padres
        self.prob_mutacion = prob_mutacion               # probabilidad de mutar al hijo
        self.intensidad_mutacion = intensidad_mutacion   # intercambios al azar de cada mutación
        self.mejora_local = mejora_local                 # intentos de ascenso estocástico por hijo (0 = GA puro)
        self.vecindario = vecindario                     # 'conflictos' o 'completo' (ver vecindario.py)

    @staticmethod
    def _genes(modelo):
        """Sesiones movibles de cada gen: un curso, o los cursos A y B si comparten una franja móvil."""
        grupo = {c: c for c in modelo.cursos}

        def raiz(c):
            while grupo[c] != c:
                c = grupo[c]
            return c

        for sid in modelo.movibles():
            cursos = modelo.cursos_de(sid)
            for c in cursos[1:]:
                grupo[raiz(c)] = raiz(cursos[0])
        genes = {}
        for sid in modelo.movibles():
            genes.setdefault(raiz(modelo.cursos_de(sid)[0]), []).append(sid)
        return list(genes.values())

    def _individuo(self, modelo):
        huella = hash(tuple(modelo.pos[sid] for sid in self.movibles))
        return {'pos': dict(modelo.pos), 'costo': modelo.costo, 'huella': huella}

    def _mejora_local(self, modelo, rng, intentos):
        """Ascenso estocástico: 'intentos' intercambios al azar de N(x); se queda con los que no empeoran f(x)."""
        candidatos = sesiones_del_vecindario(modelo, self.vecindario)
        for _ in range(intentos):
            if not candidatos:
                return
            movimiento = movimiento_aleatorio(modelo, rng, candidatos)
            if movimiento is None:
                continue
            c, mapa = movimiento
            delta = modelo.mover(c, mapa)
            if delta > 0:
                modelo.mover(c, {y: x for x, y in mapa.items()})
            elif delta < 0:
                candidatos = sesiones_del_vecindario(modelo, self.vecindario)

    def _buscar(self, modelo, rng, seg):
        self.movibles = modelo.movibles()
        genes = self._genes(modelo)
        n = max(2, int(self.poblacion))
        torneo = max(1, int(self.torneo))
        intensidad = max(0, int(self.intensidad_mutacion))
        mejora_local = max(0, int(self.mejora_local))

        # Población inicial: la solución recibida y n − 1 construcciones voraces más. En la fase 2 de
        # la búsqueda con ventanas, la población de la fase 1 con su costo nuevo (f(x) completa)
        poblacion = [self._individuo(modelo)]
        previa = getattr(self, '_poblacion', None)
        if seg.fase == 2 and previa and previa[0] is seg:
            actual = dict(modelo.pos)
            vistos = {poblacion[0]['huella']}
            for ind in previa[1]:
                if ind['huella'] not in vistos:
                    vistos.add(ind['huella'])
                    modelo.restaurar(ind['pos'])
                    poblacion.append(self._individuo(modelo))
            modelo.restaurar(actual)
        construccion = ConstruccionVoraz()
        motivo = None
        while len(poblacion) < n:
            motivo = self.parada_comun(modelo, seg)
            if motivo:
                break
            modelo.vaciar()
            construccion.construir(modelo, rng)
            seg.registrar(0, modelo)
            poblacion.append(self._individuo(modelo))
        huellas = {ind['huella'] for ind in poblacion}

        def seleccionar():
            return min(rng.sample(poblacion, min(torneo, len(poblacion))), key=lambda ind: ind['costo'])

        paso = reemplazos = 0
        while motivo is None:
            motivo = self.parada_comun(modelo, seg)
            if motivo is None and paso >= self.max_pasos:
                motivo = 'max_pasos'
            if motivo:
                break
            p1, p2 = seleccionar(), seleccionar()
            if p1 is not p2 and rng.random() < self.prob_cruce:
                hijo = dict(p1['pos'])
                for gen in genes:   # cruce uniforme: cada curso viene de p1 o de p2
                    if rng.random() < 0.5:
                        for sid in gen:
                            hijo[sid] = p2['pos'][sid]
            else:
                hijo = p1['pos']
            modelo.restaurar(hijo)
            if intensidad and rng.random() < self.prob_mutacion:
                for _ in range(intensidad):
                    candidatos = sesiones_del_vecindario(modelo, self.vecindario) or self.movibles
                    movimiento = movimiento_aleatorio(modelo, rng, candidatos)
                    if movimiento is not None:
                        modelo.mover(*movimiento)
            if mejora_local:
                self._mejora_local(modelo, rng, mejora_local)
            seg.registrar(paso, modelo)
            paso += 1
            # Reemplazo del peor (estado estacionario), sin individuos repetidos
            peor = max(range(len(poblacion)), key=lambda i: poblacion[i]['costo'])
            if modelo.costo <= poblacion[peor]['costo']:
                nuevo = self._individuo(modelo)
                if nuevo['huella'] not in huellas:
                    huellas.discard(poblacion[peor]['huella'])
                    huellas.add(nuevo['huella'])
                    poblacion[peor] = nuevo
                    reemplazos += 1
        self._poblacion = (seg, poblacion)   # para la fase 2 de la búsqueda con ventanas
        costos = sorted(ind['costo'] for ind in poblacion)
        return {'pasos': paso, 'motivo_parada': motivo, 'iteraciones': paso, 'reemplazos': reemplazos,
                'poblacion_mejor': costos[0], 'poblacion_peor': costos[-1]}
