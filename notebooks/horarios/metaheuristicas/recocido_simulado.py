# -*- coding: utf-8 -*-
"""
METAHEURÍSTICA: RECOCIDO SIMULADO (Simulated Annealing, SA; Kirkpatrick, Gelatt y Vecchi, 1983).

Parte de la solución de la heurística constructiva y, en vez de revisar todo el vecindario
como ILS o ITS, en cada paso propone UN intercambio al azar de N(x) (vecindario.py):

    s = construcción voraz                           (heuristicas/construccion_voraz.py)
    T = 'temperatura_inicial'
    repetir hasta f(s) = 0, 'max_pasos' o 'tiempo_max':
        s' = intercambio al azar de una sesión en conflicto
        Δ  = f(s') − f(s)
        s  = s'  si Δ ≤ 0,  o con probabilidad exp(−Δ / T) si Δ > 0      (criterio de Metropolis)
        cada 'intentos_por_temperatura' propuestas:  T = 'enfriamiento' · T  (enfriamiento geométrico)
        si T < 'temperatura_final': recalentamiento, T = 'temperatura_inicial' desde la mejor solución

Con T alta acepta casi cualquier intercambio (diversifica); a medida que T baja solo acepta
los que empeoran poco y al final se comporta como un descenso (intensifica). Las unidades
de T son las de f(x): con T = 1000 un intercambio que agrega una violación dura (Δ = 1000)
se acepta con probabilidad e⁻¹ ≈ 0,37; con T = 200, con 0,7 %.

El recalentamiento aprovecha el tiempo que queda cuando un ciclo de enfriamiento termina
sin llegar a f(x) = 0. Cada intercambio aceptado cuenta como un paso; cada ciclo de
enfriamiento, como una iteración.

Con las ventanas docentes en f(x) (peso_ventanas = w_V > 0, ver modelo.py) la búsqueda tiene
dos fases. Mientras haya violaciones duras, T se mide en violaciones (como arriba). Al llegar
a la primera solución factible, los Δ pasan a ser de ventanas (w_V por ventana), así que la
temperatura se reescala por w_V / 1000 y el ciclo se reinicia: con w_V = 1, T va de 1 a 0,15
(una ventana más se acepta con probabilidad 0,37 al principio y 0,13 % al final). Con T ≤ 1
una violación dura (Δ ≥ 1000) ya no se acepta, así que la segunda fase sigue factible.
"""

import math

from ..mejora import Metaheuristica
from .vecindario import movimiento_aleatorio, sesiones_del_vecindario


class RecocidoSimulado(Metaheuristica):
    """SA: intercambio al azar + criterio de Metropolis + enfriamiento geométrico con recalentamiento."""

    nombre = 'sa'
    titulo = 'Recocido simulado (SA)'

    # Valores por defecto calibrados con las semillas 1 a 5 (ver notebooks/README.md, "Calibración")
    def __init__(self, max_pasos=150000, tiempo_max=None, temperatura_inicial=1000.0, temperatura_final=150.0,
                 enfriamiento=0.97, intentos_por_temperatura=300, vecindario='conflictos'):
        super().__init__(max_pasos, tiempo_max)
        self.temperatura_inicial = temperatura_inicial     # T0, en unidades de f(x)
        self.temperatura_final = temperatura_final         # bajo esta T se recalienta
        self.enfriamiento = enfriamiento                   # T = enfriamiento · T (0 < enfriamiento < 1)
        self.intentos_por_temperatura = intentos_por_temperatura   # propuestas con la misma T
        self.vecindario = vecindario                       # 'conflictos' o 'completo' (ver vecindario.py)

    def _buscar(self, modelo, rng, seg):
        t0 = max(float(self.temperatura_inicial), 1e-9)
        t_final = min(max(float(self.temperatura_final), 1e-9), t0)
        alfa = min(max(float(self.enfriamiento), 0.01), 0.9999)
        por_temperatura = max(1, int(self.intentos_por_temperatura))
        temperatura = t0
        escala = 1.0              # 1 = T en violaciones duras; w_V / 1000 = T en ventanas (segunda fase)
        fase_ventanas = False
        paso = intentos = peores = ciclos = 0
        candidatos = sesiones_del_vecindario(modelo, self.vecindario)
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
                temperatura = t0 * escala
            if not candidatos:
                motivo = 'sin_candidatos'
                break
            intentos += 1
            movimiento = movimiento_aleatorio(modelo, rng, candidatos)
            if movimiento is not None:
                c, mapa = movimiento
                delta = modelo.mover(c, mapa)
                if delta <= 0 or rng.random() < math.exp(-delta / temperatura):
                    peores += delta > 0
                    seg.registrar(paso, modelo)
                    paso += 1
                    candidatos = sesiones_del_vecindario(modelo, self.vecindario)
                else:
                    modelo.mover(c, {y: x for x, y in mapa.items()})   # se rechaza: se deshace
            if intentos % por_temperatura == 0:
                temperatura *= alfa
                if temperatura < t_final * escala:
                    # Recalentamiento: nuevo ciclo desde la mejor solución encontrada
                    ciclos += 1
                    temperatura = t0 * escala
                    seg.restaurar_mejor(modelo)
                    candidatos = sesiones_del_vecindario(modelo, self.vecindario)
        return {'pasos': paso, 'motivo_parada': motivo, 'iteraciones': ciclos, 'intentos': intentos,
                'aceptados_peores': peores, 'temperatura_final': round(temperatura, 4)}
