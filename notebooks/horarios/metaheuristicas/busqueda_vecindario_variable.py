# -*- coding: utf-8 -*-
"""
METAHEURÍSTICA: BÚSQUEDA DE VECINDARIO VARIABLE (Variable Neighborhood Search, VNS;
Mladenović y Hansen, 1997). Versión básica (BVNS).

Usa una familia de vecindarios de agitación N_1 ⊂ N_2 ⊂ … ⊂ N_kmax, donde N_k son las
soluciones a k · 'intercambios_por_k' intercambios al azar de la actual, y cambia de
vecindario de forma sistemática:

    s = BúsquedaLocal(construcción voraz)            (heuristicas/construccion_voraz.py)
    k = 1
    repetir hasta f(s) = 0, 'max_pasos' o 'tiempo_max':
        s'  = Agitación(s, N_k)                      k · 'intercambios_por_k' intercambios al azar
        s'' = BúsquedaLocal(s')
        si f(s'') < f(s):  s = s'',  k = 1            mejora: se vuelve al vecindario más chico
        si no:             k = k + 1  (k_max → 1)     no mejora: se agita más fuerte
                           (s = s'' si f(s'') = f(s), para recorrer mesetas)

BúsquedaLocal: el mismo descenso de mayor pendiente de ILS (vecindario.descenso), con hasta
'laterales' movimientos laterales seguidos.

Diferencia con ILS: ILS perturba siempre con la misma intensidad; VNS parte con una
agitación chica y la agranda solo mientras no encuentra mejoras (intensifica cerca de las
buenas soluciones y diversifica cuando se estanca).

Cada movimiento aplicado cuenta como un paso; cada agitación + búsqueda local, como una
iteración.
"""

from ..mejora import Metaheuristica
from .vecindario import descenso, perturbar


class BusquedaVecindarioVariable(Metaheuristica):
    """VNS básica: agitación en N_k + descenso + cambio de vecindario (k = 1 si mejora, k + 1 si no)."""

    nombre = 'vns'
    titulo = 'Búsqueda de vecindario variable (VNS)'

    # Valores por defecto calibrados con las semillas 1 a 5 (ver notebooks/README.md, "Calibración")
    def __init__(self, max_pasos=150000, tiempo_max=None, k_max=10, intercambios_por_k=2, laterales=10,
                 vecindario='conflictos'):
        super().__init__(max_pasos, tiempo_max)
        self.k_max = k_max                             # vecindarios de agitación N_1 … N_kmax
        self.intercambios_por_k = intercambios_por_k   # N_k = k · intercambios_por_k intercambios al azar
        self.laterales = laterales                     # movimientos laterales seguidos permitidos en el descenso
        self.vecindario = vecindario                   # 'conflictos' o 'completo' (ver vecindario.py)

    def _buscar(self, modelo, rng, seg):
        k_max = max(1, int(self.k_max))
        por_k = max(1, int(self.intercambios_por_k))
        paso, motivo = descenso(self, modelo, rng, seg, 0, self.laterales, self.vecindario)
        actual_pos, actual_costo = dict(modelo.pos), modelo.costo
        k = 1
        iteraciones = mejoras = 0
        usos_k = [0] * (k_max + 1)
        while motivo is None:
            iteraciones += 1
            usos_k[k] += 1
            perturbar(modelo, rng, k * por_k)   # agitación en N_k
            seg.registrar(paso, modelo)
            paso, motivo = descenso(self, modelo, rng, seg, paso, self.laterales, self.vecindario)
            if modelo.costo < actual_costo:
                actual_pos, actual_costo = dict(modelo.pos), modelo.costo
                mejoras += 1
                k = 1
            else:
                if modelo.costo == actual_costo:
                    actual_pos = dict(modelo.pos)   # misma f(x): se acepta para recorrer la meseta
                elif motivo is None:
                    modelo.restaurar(actual_pos)
                k = k + 1 if k < k_max else 1
        return {'pasos': paso, 'motivo_parada': motivo, 'iteraciones': iteraciones, 'mejoras': mejoras,
                'usos_por_k': usos_k[1:]}
