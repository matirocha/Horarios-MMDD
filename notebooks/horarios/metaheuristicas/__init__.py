# -*- coding: utf-8 -*-
"""
Metaheurísticas de mejora. Todas parten de la solución de la heurística constructiva
(heuristicas/construccion_voraz.py) y usan los mismos movimientos (intercambios de sesiones
dentro de un curso, vecindario.py); se diferencian en su estrategia de búsqueda:

  ils   Búsqueda local iterada (busqueda_local_iterada.py): descenso de mayor pendiente + perturbación.
  its   Búsqueda tabú iterada (busqueda_tabu_iterada.py): búsqueda tabú + perturbación (por defecto).
  sa    Recocido simulado (recocido_simulado.py): un intercambio al azar por paso, criterio de
        Metropolis y enfriamiento geométrico con recalentamiento.
  vns   Búsqueda de vecindario variable (busqueda_vecindario_variable.py): agitación de
        intensidad creciente k = 1 … k_max + descenso; vuelve a k = 1 cuando mejora.
  alns  Búsqueda adaptativa en vecindarios grandes (busqueda_adaptativa_vecindario_grande.py):
        destrucción y reparación de varios cursos, con operadores elegidos por ruleta adaptativa.
  ga    Algoritmo genético (algoritmo_genetico.py): población de horarios, torneo, cruce
        uniforme por curso, mutación y reemplazo del peor (estado estacionario).

El tiempo de cada búsqueda se mide en la clase base (mejora.py). Para comparar horarios y
tiempos de ejecución entre ellas, ver notebooks/comparar_metaheuristicas.py.

CÓMO AGREGAR UNA METAHEURÍSTICA NUEVA
  1. Crear un archivo en esta carpeta con una subclase de Metaheuristica (mejora.py) que
     defina 'nombre' y 'titulo' e implemente _buscar(modelo, rng, seg). Su constructor debe
     aceptar 'max_pasos' y 'tiempo_max' y pasarlos a super().__init__.
  2. En el bucle de búsqueda: revisar self.parada_comun(modelo, seg) antes de cada paso y
     llamar a seg.registrar(paso, modelo) después de cada movimiento. Así el tiempo, la
     mejor solución y la curva de convergencia se miden igual que en las demás.
     El vecindario, la evaluación de movimientos y la perturbación están en vecindario.py.
  3. Registrarla en METAHEURISTICAS (abajo). Queda disponible en
     'generador_horarios.py --metaheuristica <nombre>' y en 'comparar_metaheuristicas.py'.
"""

from ..mejora import Metaheuristica
from .algoritmo_genetico import AlgoritmoGenetico
from .busqueda_adaptativa_vecindario_grande import BusquedaAdaptativaVecindarioGrande
from .busqueda_local_iterada import BusquedaLocalIterada
from .busqueda_tabu_iterada import BusquedaTabuIterada, ListaTabu
from .busqueda_vecindario_variable import BusquedaVecindarioVariable
from .recocido_simulado import RecocidoSimulado

# Registro: nombre -> clase. Agregar aquí cada metaheurística nueva.
METAHEURISTICAS = {
    BusquedaLocalIterada.nombre: BusquedaLocalIterada,
    BusquedaTabuIterada.nombre: BusquedaTabuIterada,
    RecocidoSimulado.nombre: RecocidoSimulado,
    BusquedaVecindarioVariable.nombre: BusquedaVecindarioVariable,
    BusquedaAdaptativaVecindarioGrande.nombre: BusquedaAdaptativaVecindarioGrande,
    AlgoritmoGenetico.nombre: AlgoritmoGenetico,
}
POR_DEFECTO = BusquedaTabuIterada.nombre


def crear_metaheuristica(nombre, **parametros):
    """Instancia la metaheurística registrada con ese nombre."""
    if nombre not in METAHEURISTICAS:
        raise ValueError(f"Metaheurística desconocida: '{nombre}'. Disponibles: {', '.join(sorted(METAHEURISTICAS))}")
    return METAHEURISTICAS[nombre](**parametros)


__all__ = ['Metaheuristica', 'BusquedaLocalIterada', 'BusquedaTabuIterada', 'ListaTabu', 'RecocidoSimulado',
           'BusquedaVecindarioVariable', 'BusquedaAdaptativaVecindarioGrande', 'AlgoritmoGenetico',
           'METAHEURISTICAS', 'POR_DEFECTO', 'crear_metaheuristica']
