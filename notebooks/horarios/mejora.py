# -*- coding: utf-8 -*-
"""
Fase de mejora: clases base y medición del tiempo de ejecución.

  MetodoMejora    base de todo método que mejora una solución completa.
  Metaheuristica  base de las metaheurísticas (metaheuristicas/: ILS, ITS, SA, VNS, ALNS y GA).
  Seguimiento     cronómetro y memoria de la mejor solución de cada búsqueda.

Cada metaheurística hereda de Metaheuristica. La clase base se encarga de lo que debe
medirse igual en todos los métodos para poder compararlos:

  - el cronómetro de la búsqueda y el límite de tiempo opcional ('tiempo_max');
  - la mejor solución encontrada (costo y posiciones) y su restauración al final;
  - el instante y el paso en que se alcanzó la primera solución factible y la mejor;
  - el historial de convergencia: (segundos, paso, f(x), violaciones duras) cada vez
    que mejora la mejor solución;
  - con las ventanas docentes en f(x) (modelo.peso_ventanas > 0), las dos fases de la
    búsqueda (ver MetodoMejora.buscar).

Cada método solo implementa _buscar(modelo, rng, seg) y llama a seg.registrar(paso, modelo)
después de cada movimiento.
"""

import time

# Contadores de los métodos que se suman cuando la búsqueda tiene dos fases
SUMABLES = ('pasos', 'iteraciones', 'intentos', 'aceptados_peores', 'aceptadas', 'sin_cambio', 'reemplazos')


class Seguimiento:
    """Cronómetro de la búsqueda y memoria de la mejor solución encontrada."""

    def __init__(self, modelo, tiempo_max=None):
        self.inicio = time.perf_counter()
        self.tiempo_max = tiempo_max
        self.fase = None            # None: sin ventanas; 1: solo violaciones duras; 2: f(x) completa
        self.paso0 = 0              # pasos de la fase 1 (los de la fase 2 se cuentan a continuación)
        self.mejor_costo = modelo.costo
        self.mejor_pos = dict(modelo.pos)
        self.t_mejor, self.paso_mejor = 0.0, 0
        factible = modelo.duras == 0
        self.t_factible = 0.0 if factible else None
        self.paso_factible = 0 if factible else None
        self.historial = [(0.0, 0, modelo.costo_total, modelo.duras)]

    def transcurrido(self):
        """Segundos desde el inicio de la búsqueda."""
        return time.perf_counter() - self.inicio

    def tiempo_agotado(self):
        return self.tiempo_max is not None and self.transcurrido() >= self.tiempo_max

    def registrar(self, paso, modelo):
        """
        Se llama después de cada movimiento (paso = índice del paso, desde 0).
        Guarda la solución si mejora la mejor encontrada y retorna True en ese caso.
        """
        paso += self.paso0
        if self.t_factible is None and modelo.duras == 0:
            self.t_factible, self.paso_factible = self.transcurrido(), paso + 1
        if modelo.costo < self.mejor_costo:
            t = self.transcurrido()
            self.mejor_costo = modelo.costo
            self.mejor_pos = dict(modelo.pos)
            self.t_mejor, self.paso_mejor = t, paso + 1
            self.historial.append((t, paso + 1, modelo.costo_total, modelo.duras))
            return True
        return False

    def nueva_fase(self, modelo, paso0):
        """
        Empieza la fase 2: la solución actual (la primera factible) pasa a ser la mejor, medida
        ahora con f(x) completa. El historial sigue, porque siempre guarda f(x) completa.
        """
        self.fase = 2
        self.paso0 = paso0
        self.mejor_costo = modelo.costo
        self.mejor_pos = dict(modelo.pos)

    def restaurar_mejor(self, modelo):
        """Deja en 'modelo' la mejor solución encontrada."""
        if modelo.costo > self.mejor_costo:
            modelo.restaurar(self.mejor_pos)

    def resumen(self):
        return {
            't_busqueda': self.transcurrido(),
            't_factible': self.t_factible,
            'paso_factible': self.paso_factible,
            't_mejor': self.t_mejor,
            'paso_mejor': self.paso_mejor,
            'historial': self.historial,
        }


class MetodoMejora:
    """
    Recibe un ModeloHorario con una solución completa (la de la construcción voraz)
    y lo modifica en el lugar para bajar su costo (modelo.costo, ver modelo.py).

    Para moverse puede usar modelo.vecinos(sid), modelo.mover(curso, mapa) y
    modelo.restaurar(posiciones), y los operadores de metaheuristicas/vecindario.py.

    Criterios de parada comunes: costo 0 (óptimo: no hay nada que mejorar),
    'max_pasos' pasos o 'tiempo_max' segundos (None = sin límite de tiempo).
    """

    nombre = None
    titulo = None   # nombre legible (p. ej. 'Búsqueda tabú iterada (ITS)')
    tipo = None     # 'metaheurística'

    def __init__(self, max_pasos=150000, tiempo_max=None):
        self.max_pasos = max_pasos
        self.tiempo_max = tiempo_max

    def buscar(self, modelo, rng):
        """
        Mejora 'modelo' usando el generador aleatorio 'rng'. Retorna las estadísticas de
        la búsqueda: 'pasos', 'motivo_parada', los tiempos de Seguimiento.resumen() y las
        que agregue cada método.

        Con las ventanas docentes en f(x) (modelo.peso_ventanas > 0) la búsqueda tiene dos fases,
        que es la forma de minimizar f(x) = 1000 · H + w_V · V cuando una violación dura pesa más
        que todas las ventanas (minimización lexicográfica, primero H y después V):
          1. Factibilidad: el mismo método minimiza solo 1000 · H (modelo.solo_duras), igual que
             sin ventanas, hasta el primer horario factible. Si las ventanas estuvieran en f(x)
             desde el principio, los intercambios que hoy no cambian las violaciones duras (y que
             la búsqueda usa para cruzar mesetas) subirían o bajarían una ventana, y la búsqueda
             perdería esa movilidad: en la prueba, ILS y VNS dejaron de llegar a f(x) sin
             violaciones duras en 30 s.
          2. Ventanas: desde ese horario, el método vuelve a empezar con f(x) completa y el
             tiempo y los pasos que quedan. Como una violación dura cuesta 1000, en esta fase
             casi nunca se pierde la factibilidad.
        Así, hasta el primer horario factible cada método da exactamente los mismos pasos que
        sin ventanas. Las ventanas se cuentan en las dos fases (el historial guarda f(x) completa).
        """
        seg = Seguimiento(modelo, self.tiempo_max)
        if not modelo.peso_ventanas:
            resultado = self._buscar(modelo, rng, seg)
            seg.restaurar_mejor(modelo)
            resultado.update(seg.resumen())
            return resultado

        # Fase 1: solo las violaciones duras
        resultado = {'pasos': 0, 'motivo_parada': None}
        if modelo.duras > 0:
            seg.fase = 1
            modelo.solo_duras = True
            seg.mejor_costo = modelo.costo
            try:
                resultado = self._buscar(modelo, rng, seg)
                seg.restaurar_mejor(modelo)
            finally:
                modelo.solo_duras = False
        pasos_fase1 = resultado['pasos']

        # Fase 2: f(x) completa, desde el primer horario factible y con el tiempo y los pasos que quedan
        if modelo.duras == 0 and not seg.tiempo_agotado() and pasos_fase1 < self.max_pasos:
            seg.nueva_fase(modelo, pasos_fase1)
            max_pasos = self.max_pasos
            self.max_pasos = max_pasos - pasos_fase1
            try:
                fase2 = self._buscar(modelo, rng, seg)
            finally:
                self.max_pasos = max_pasos
            seg.restaurar_mejor(modelo)
            for k, v in fase2.items():
                resultado[k] = resultado.get(k, 0) + v if k in SUMABLES and k in resultado else v
        resultado['pasos_factibilidad'] = pasos_fase1
        resultado['pasos_ventanas'] = resultado['pasos'] - pasos_fase1
        resultado.update(seg.resumen())
        return resultado

    def _buscar(self, modelo, rng, seg):
        """Bucle de búsqueda de cada método. Retorna al menos {'pasos', 'motivo_parada'}."""
        raise NotImplementedError

    @staticmethod
    def parada_comun(modelo, seg):
        """Motivo de parada común a todos los métodos, o None si la búsqueda sigue."""
        if modelo.costo == 0:
            return 'costo_cero'
        if seg.tiempo_agotado():
            return 'tiempo_max'
        return None


class Metaheuristica(MetodoMejora):
    """
    Método de mejora que guía a una búsqueda local para escapar de óptimos locales
    (perturbaciones, memoria tabú, temperatura, vecindarios variables, destrucción y
    reparación, o una población).
    Para crear una nueva, ver las instrucciones en metaheuristicas/__init__.py.
    """

    tipo = 'metaheurística'
