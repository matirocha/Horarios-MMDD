# -*- coding: utf-8 -*-
"""
Motor de generación de horarios: encadena el modelo de sesiones, la solución
inicial (heurística constructiva) y una metaheurística de mejora (ILS, ITS, SA, VNS, ALNS o GA), y mide
el tiempo de cada fase.
"""

import random
import time

from .heuristicas import ConstruccionVoraz
from .metaheuristicas import POR_DEFECTO, crear_metaheuristica
from .modelo import ModeloHorario


class MotorHorarios:
    """
    Motor heurístico para resolver el School Timetabling Problem del Colegio MMDD.

    1. Modelo de sesiones (ModeloHorario): bloques dobles de 90 min o simples de 45 min,
       con las franjas de electivos fijas y compartidas por las secciones A y B.
    2. Solución inicial (heuristicas/construccion_voraz.py): sesiones dobles y luego simples,
       de la más restringida a la menos restringida, en la posición de menor costo.
    3. Metaheurística de mejora (metaheuristicas/): ILS, ITS (por defecto), SA, VNS, ALNS o GA.
       Repara las violaciones intercambiando sesiones
       dentro de cada curso.

    Las tres fases comparten un mismo generador aleatorio con semilla 'seed', así cada
    ejecución con la misma semilla da el mismo horario. Tras generar(), 'tiempos' guarda
    la duración de cada fase en segundos y 'estadisticas' el resultado de la búsqueda
    (pasos, motivo de parada, tiempo hasta la primera solución factible y hasta la mejor,
    e historial de convergencia).

    'tiempo_max' (segundos) limita la duración de la búsqueda; None = sin límite.
    'peso_ventanas' (w_V) agrega las ventanas docentes a f(x): 1000 · H + w_V · V (ver modelo.py);
    con 0 (por defecto) f(x) = 1000 · H. Con w_V > 0 la construcción y la búsqueda hasta el primer
    horario factible son las mismas que sin ventanas, y después la metaheurística minimiza f(x)
    completa (ver MetodoMejora.buscar); f(x) = 0 exigiría cero ventanas, así que la búsqueda
    suele terminar por 'tiempo_max' o 'max_pasos'.
    """

    def __init__(self, seed=42, max_pasos=150000, metaheuristica=POR_DEFECTO, construccion=None,
                 tiempo_max=None, peso_ventanas=0):
        self.seed = seed
        self.peso_ventanas = peso_ventanas
        self.max_pasos = max_pasos
        self.tiempo_max = tiempo_max
        if isinstance(metaheuristica, str):
            metaheuristica = crear_metaheuristica(metaheuristica, max_pasos=max_pasos, tiempo_max=tiempo_max)
        self.metaheuristica = metaheuristica
        self.construccion = construccion or ConstruccionVoraz()
        self.modelo = None
        self.tiempos = {}
        self.estadisticas = {}

    def generar(self):
        """
        Ejecuta la construcción y optimización de horarios.
        Busca 0 colisiones duras, 0 repeticiones de asignaturas por día y bloques dobles.
        """
        rng = random.Random(self.seed)
        t0 = time.perf_counter()
        self.modelo = ModeloHorario(self.peso_ventanas)
        t1 = time.perf_counter()
        # La construcción solo mira las violaciones duras, como sin ventanas (es la fase 1, ver mejora.py)
        self.modelo.solo_duras = True
        self.construccion.construir(self.modelo, rng)
        self.modelo.solo_duras = False
        t2 = time.perf_counter()
        costo_construccion, duras_construccion = self.modelo.costo_total, self.modelo.duras
        ventanas_construccion = self.modelo.ventanas
        resultado = self.metaheuristica.buscar(self.modelo, rng)
        t3 = time.perf_counter()
        horario = self.modelo.a_horario()
        t4 = time.perf_counter()

        self.tiempos = {'preparacion': t1 - t0, 'construccion': t2 - t1, 'busqueda': t3 - t2,
                        'salida': t4 - t3, 'total': t4 - t0}
        self.estadisticas = dict(resultado,
                                 metaheuristica=self.metaheuristica.nombre,
                                 tipo=self.metaheuristica.tipo,
                                 costo_construccion=costo_construccion,
                                 duras_construccion=duras_construccion,
                                 ventanas_construccion=ventanas_construccion if self.modelo.peso_ventanas else None,
                                 peso_ventanas=self.modelo.peso_ventanas,
                                 costo_final=self.modelo.costo,
                                 duras_finales=self.modelo.duras,
                                 ventanas_finales=self.modelo.ventanas if self.modelo.peso_ventanas else None)
        return horario
