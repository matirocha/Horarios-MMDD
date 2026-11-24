# Carpeta `notebooks/` — código del generador de horarios

Aquí está todo el código Python del proyecto: el generador de horarios (heurística constructiva y metaheurísticas), el script para comparar métodos y el modelo matemático exacto. Los prototipos web (`Prototipos/`) usan este código para obtener sus datos.

## Metodología

1. **Heurística constructiva voraz** (`heuristicas/construccion_voraz.py`): arma la solución inicial. Ubica cada sesión, de la más restringida a la menos restringida, en la posición que agrega menos costo. El horario queda completo (cada curso cubre su malla y su jornada), pero con violaciones duras: unas 50 con la semilla 3.
2. **Metaheurística de mejora**: repara la solución inicial hasta f(x) = 0. Hay seis, con los mismos movimientos y operadores (`metaheuristicas/vecindario.py`), de modo que la comparación de horarios y tiempos dependa solo de la estrategia de búsqueda:

| Metaheurística | Estrategia | Archivo |
| :--- | :--- | :--- |
| **ILS** · búsqueda local iterada | Descenso de mayor pendiente: aplica el mejor intercambio mientras baje f(x) (con un número limitado de movimientos laterales) y se detiene en el primer óptimo local. | `metaheuristicas/busqueda_local_iterada.py` |
| **ITS** · búsqueda tabú iterada (por defecto) | Búsqueda tabú: aplica el mejor intercambio admisible aunque empeore f(x), con lista tabú y criterio de aspiración, hasta `largo_tabu` pasos sin mejora. | `metaheuristicas/busqueda_tabu_iterada.py` |
| **SA** · recocido simulado | Sin búsqueda local: en cada paso propone UN intercambio al azar de N(x) y lo acepta si no empeora f(x) o, si empeora en Δ, con probabilidad exp(−Δ/T). La temperatura T baja de forma geométrica y, al llegar a `temperatura_final`, se recalienta desde la mejor solución. | `metaheuristicas/recocido_simulado.py` |
| **VNS** · búsqueda de vecindario variable | El descenso de ILS, con una agitación de intensidad variable: k · `intercambios_por_k` intercambios al azar; si el descenso no mejora, k + 1 (hasta `k_max`); si mejora, vuelve a k = 1. | `metaheuristicas/busqueda_vecindario_variable.py` |
| **ALNS** · búsqueda adaptativa en vecindarios grandes | Destrucción (retira `sesiones_por_curso` sesiones de `cursos_destruir` cursos: al azar, las que están en conflicto o las de un docente con choques) y reparación (voraz o *regret*), con operadores elegidos por una ruleta que premia a los que dan mejores soluciones y aceptación de recocido simulado. | `metaheuristicas/busqueda_adaptativa_vecindario_grande.py` |
| **GA** · algoritmo genético | Población de `poblacion` construcciones voraces; selección por torneo, cruce uniforme por curso (el hijo hereda la semana completa de cada curso de uno de sus padres), mutación (intercambios al azar de N(x)), mejora local (ascenso estocástico de `mejora_local` intentos; 0 = GA puro) y reemplazo del peor (estado estacionario). | `metaheuristicas/algoritmo_genetico.py` |

En ILS e ITS el ciclo es: búsqueda local → **perturbación** (k intercambios al azar) → búsqueda local → **aceptación** (la nueva solución reemplaza a la actual si no es peor), hasta f(x) = 0, `max_pasos` o `tiempo_max`. VNS sigue el mismo ciclo, pero cambia la intensidad de la perturbación. SA, ALNS y GA se detienen con los mismos criterios.

- **Movimiento:** intercambio de sesiones dentro de un curso. Un bloque doble se intercambia con otro par pedagógico; un bloque simple, con otra celda simple o libre. Así nunca cambian la carga horaria ni la jornada.
- **Vecindario N(x):** todos los intercambios de las sesiones que participan en alguna violación. ILS, ITS y VNS lo evalúan completo en cada paso y eligen el mejor (los empates se deciden al azar); SA y la mutación y mejora local del GA toman un intercambio al azar de N(x); ALNS retira y vuelve a ubicar varias sesiones de un curso a la vez, siempre dentro de las celdas de ese curso.
- **f(x) = 1000 · violaciones duras + w_V · ventanas docentes:** las violaciones duras son choques de docentes, una asignatura repetida en el día, sala de English skills y gimnasios. Las ventanas (bloques libres entre la primera y la última clase de un docente en el día) solo cuentan con `--peso-ventanas` w_V > 0 (por defecto 0: se informan como criterio de calidad). Con w_V > 0 las metaheurísticas buscan en **dos fases** (`mejora.py`): primero solo con 1000 · violaciones duras, igual que sin ventanas, hasta el primer horario factible; después, con el tiempo que queda, con f(x) completa. SA y ALNS reescalan su temperatura por w_V / 1000 en la fase 2, y el GA sigue con su población. El modelo matemático también las minimiza con `--peso-ventanas` > 0.

### Calibración y resultados

Parámetros por defecto, elegidos con las semillas 1 a 5 y un límite de 30 s:

| Parámetro | ILS | ITS | Qué se probó |
| :--- | :---: | :---: | :--- |
| `perturbaciones` (k) | 15 | 15 | 4, 8 y 15: con k = 4 la ILS a veces no sale de su óptimo local en 30 s. |
| `laterales` | 10 | – | 0, 10, 30 y 100: con 0 la ILS tarda unos 15 s; con 100 se pierde en mesetas. |
| `tabu_min` + U[0, `tabu_rango`] | – | 10 + U[0, 10] | `tabu_min` 5 y 10: diferencias menores. |
| `largo_tabu` | – | 150 | 50 y 150: diferencias menores. |
| `vecindario` | conflictos | conflictos | `completo` (todas las sesiones): 0 de 5 factibles en 30 s, cada paso evalúa ~25 veces más intercambios. |

SA, VNS, ALNS y GA (19-11-2026, semillas 1 a 5, 30 s; tiempos de búsqueda hasta f(x) = 0):

| Método | Parámetros por defecto | Qué se probó |
| :--- | :--- | :--- |
| SA | `temperatura_inicial` 1000, `temperatura_final` 150, `enfriamiento` 0,97, `intentos_por_temperatura` 300 | T0 = 1500: mediana 0,36 s; T0 = 1000: mediana 0,21 s, peor 0,38 s; 100 intentos por temperatura: mediana 0,17 s, pero peor 0,85 s. |
| VNS | `k_max` 10, `intercambios_por_k` 2, `laterales` 10 | (k_max, intercambios) = (8, 3): mediana 6,1 s, peor 15,3 s; (5, 3): 4,9 s y 11,3 s; (10, 2): 6,2 s y 8,5 s, elegido por su peor caso. |
| ALNS | `cursos_destruir` 2, `sesiones_por_curso` 8, `segmento` 100, `reaccion` 0,1, T de 1000 a 10 (× 0,999 por iteración) | (cursos, sesiones) = (3, 6): mediana 7,4 s, peor 26,2 s; (4, 6): 9,2 s y 11,1 s; (3, 8): 5,4 s y 12,4 s; (2, 8): 4,2 s y 6,4 s. |
| GA | `poblacion` 15, `torneo` 3, `prob_cruce` 0,9, `prob_mutacion` 0,9, `intensidad_mutacion` 2, `mejora_local` 100 | `mejora_local` 0 (GA puro): 2 de 5 factibles (la población converge y el cruce deja de producir hijos nuevos); 100: 5 de 5, mediana 2,2 s, peor 29,6 s; 300: 2,5 s y 4,4 s. Con `mejora_local` 100, población 15: 1,2 s y 1,6 s; 50: 3,7 s y 6,1 s. Una mejora local con el descenso completo de ILS (20 movimientos por hijo) no llegó a f(x) = 0 en 30 s con las semillas 1 a 3. |

Comparación final con las semillas 1 a 10 y 30 s (19-11-2026, `python notebooks/comparar_metaheuristicas.py`; CSV en `resultados/comparacion_metaheuristicas_2026-11-19.csv`; la comparación anterior, solo de ILS e ITS, está en `resultados/comparacion_ils_its_2026-11-11.csv`). Las seis llegan a $f(x) = 0$ en 10 de 10; mediana del tiempo de búsqueda (peor caso): **SA** 0,23 s (0,39 s), **GA** 1,16 s (2,75 s), **ITS** 1,28 s (4,9 s), **ALNS** 4,9 s (21 s), **VNS** 6,2 s (29 s) e **ILS** 8,6 s (21 s). SA fue la más rápida en todas las semillas.

**Con las ventanas docentes en f(x)** (`python notebooks/comparar_metaheuristicas.py --peso-ventanas 1`, 19-11-2026; semillas 1 a 10, 30 s, los seis métodos en procesos paralelos; CSV en `resultados/comparacion_ventanas_2026-11-19.csv`):

| Método | Factibles | Ventanas (media de las factibles) | Mín. – máx. | Mejor en | Hasta factible (mediana) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **GA** (algoritmo genético) | 10 / 10 | **31,6** | 26 – 41 | 8 de 10 semillas | 2,3 s |
| **ALNS** (vecindarios grandes adaptativa) | 9 / 10 | 39,3 | 30 – 46 | 2 de 10 | 7,4 s |
| **SA** (recocido simulado) | 10 / 10 | 44,4 | 33 – 58 | 1 de 10 | 0,44 s |
| **VNS** (vecindario variable) | 9 / 10 | 66,7 | 51 – 99 | – | 10,5 s |
| **ITS** (búsqueda tabú iterada) | 10 / 10 | 73,1 | 47 – 85 | – | 2,2 s |
| **ILS** (búsqueda local iterada) | 9 / 10 | 73,7 | 53 – 104 | – | 13,7 s |

Sin el término de ventanas, los mismos horarios tienen 107 a 145 ventanas (las de la construcción voraz, 129 en promedio). Con el mismo límite de 30 s, Gurobi con `--peso-ventanas 1` llega a 40 ventanas (cota inferior 1, gap 97,5 %), así que el GA, ALNS y SA dejan menos ventanas que el modelo con ese tiempo; con 90 s Gurobi llega a 19 y CP-SAT con 120 s a 2. Las tres ejecuciones que no llegaron a un horario factible (ILS y VNS con la semilla 6, ALNS con la 7) son los peores casos de la comparación sin ventanas (20,6 s, 29,4 s y 21,1 s hasta factible): con el conteo de ventanas la fase 1 es ≈ 25 % más lenta y las seis comparaciones corrieron en paralelo, así que pasaron de 30 s. Los tiempos de esta tabla, por eso, no se comparan con los de la tabla sin ventanas.

Por qué dos fases: con las ventanas en f(x) desde la construcción (semilla 1, 30 s), ILS y VNS no llegaron a un horario factible (ILS dio 1443 pasos sin llegar; sin ventanas llega en 1045), porque los intercambios que no cambian las violaciones duras (los que la búsqueda usa para cruzar mesetas) pasan a subir o bajar una ventana. Con dos fases, hasta el primer horario factible cada método da exactamente los mismos pasos que sin ventanas. En la fase 2 de SA se probaron otras temperaturas (semillas 1 a 3, ventanas promedio): T de 1 a 0,15 (la elegida, T0 y Tf divididas por 1000) 46; de 2 a 0,1: 46,3; 5 veces más intentos por temperatura: 49,3; de 0,5 a 0,05: 57,7; de 3 a 0,1 con enfriamiento 0,99: 41,7. Las diferencias están dentro del ruido de 3 semillas, así que se dejó la regla sin parámetros nuevos.

Hasta noviembre de 2026 el motor usaba Min-Conflicts: en cada paso, una sola sesión en conflicto elegida al azar. Con él se generaron las instancias 2027 del *6 de octubre* y del *3 de noviembre*, que siguen guardadas en `Prototipos/Prototipo 2/datos/instancias/`. El código anterior está en el historial de git (por ejemplo, el commit `1159c14`).

> A pesar del nombre, la carpeta no contiene notebooks de Jupyter. Se mantiene el nombre porque los prototipos buscan el generador en `notebooks/`.

## Qué ejecutar

| Script | Para qué sirve | Comando |
| :--- | :--- | :--- |
| `generador_horarios.py` | Genera el horario, escribe los Excel en `Outputs Excel/` y abre la consola de consulta. | `python notebooks/generador_horarios.py` |
| `comparar_metaheuristicas.py` | Compara las metaheurísticas (ILS, ITS, SA, VNS, ALNS y GA): factibilidad, costo, tiempo de ejecución, iteraciones y calidad (ventanas, % de bloques dobles), con varias semillas. Guarda CSV con `--csv` y curvas de convergencia con `--convergencia`; con `--peso-ventanas 1` las ventanas docentes entran en f(x). | `python notebooks/comparar_metaheuristicas.py` |
| `modelo_matematico.py` | Resuelve el problema con un modelo de programación entera (requiere `pip install ortools`; con `--solver GUROBI`, `pip install gurobipy` y licencia). Con `--elastico` calcula la menor cantidad de violaciones duras posible; con `--franjas-moviles` el modelo también elige los bloques de las franjas de electivos. | `python notebooks/modelo_matematico.py --solver GUROBI` |

Las opciones de cada script se ven con `--help`.

## Estructura

```text
notebooks/
├── README.md                        Esta guía
├── generador_horarios.py            Script principal (horario + Excel + consola)
├── comparar_metaheuristicas.py      Script de comparación de métodos
├── modelo_matematico.py             Script del modelo de programación entera
├── resultados/                      CSV de las comparaciones de metaheurísticas (comparar_metaheuristicas.py --csv)
├── Outputs Excel/                   Excel que escribe generador_horarios.py
│   ├── Horario_Cursos_MMDD.xlsx
│   └── Horarios_Docentes_Colegio_MMDD.xlsx
└── horarios/                        Paquete con el código, por fases
    ├── datos.py                     1. Entrada: datos del colegio 2026
    ├── modelo.py                    2. Representación y función objetivo
    ├── heuristicas/                 3. Heurística constructiva
    │   └── construccion_voraz.py       solución inicial
    ├── mejora.py                    4. Clase base de las metaheurísticas + medición de tiempos
    ├── metaheuristicas/             4. Metaheurísticas (una por archivo)
    │   ├── vecindario.py               vecindario, evaluación y perturbación comunes
    │   ├── busqueda_local_iterada.py   ILS
    │   ├── busqueda_tabu_iterada.py    ITS, método por defecto
    │   ├── recocido_simulado.py        SA
    │   ├── busqueda_vecindario_variable.py   VNS
    │   ├── busqueda_adaptativa_vecindario_grande.py   ALNS
    │   └── algoritmo_genetico.py       GA
    ├── motor.py                     5. Encadena las fases y mide sus tiempos
    └── salidas/                     6. Trabajo sobre el horario ya generado
        ├── horario.py                  estructura del horario final
        ├── validador.py                auditoría de restricciones
        ├── exportador_excel.py         libros .xlsx
        ├── documentos.py               Word y PDF (horarios y distribución horaria)
        └── menu.py                     consola
```

## Cómo se genera un horario

```mermaid
flowchart LR
    A["datos.py<br/>datos 2026"] --> B["modelo.py<br/>sesiones y f(x)"]
    B --> C["heuristicas/<br/>construccion_voraz.py"]
    C --> D["metaheuristicas/<br/>ILS, ITS, SA, VNS, ALNS o GA"]
    D --> E["salidas/horario.py<br/>horario final"]
    E --> F["salidas/validador.py<br/>auditoría"]
    E --> G["salidas/exportador_excel.py<br/>Excel"]
    E --> H["Prototipos web"]
```

`motor.py` ejecuta los pasos B a E y mide el tiempo de cada uno. `modelo_matematico.py` parte de la misma instancia (B), pero resuelve con un solver en vez de con heurísticas, y entrega su resultado a E y F.

## Para qué sirve cada archivo

| Archivo | Para qué sirve | Quién lo usa | ¿Se deja? |
| :--- | :--- | :--- | :--- |
| `generador_horarios.py` | Punto de entrada: genera el horario, los Excel y la consola. | Usuario; los prototipos importan clases desde aquí. | **Sí.** Si se borra o renombra, los prototipos dejan de funcionar. |
| `comparar_metaheuristicas.py` | Experimento para comparar las metaheurísticas (horarios, tiempos, factibilidad, calidad). | Usuario. | **Sí.** |
| `modelo_matematico.py` | Modelo exacto: valida que las metaheurísticas llegan al óptimo y sirve de referencia de tiempo y calidad. | Usuario. | **Sí.** |
| `pyproject.toml` | Empaqueta el motor (`horarios`, `generador_horarios`, `modelo_matematico`) para instalarlo como dependencia. | Solver en línea del Prototipo 2 en Vercel. | **Sí.** Si se borra, el solver de la página publicada deja de funcionar; los scripts locales no lo necesitan. |
| `Outputs Excel/*.xlsx` | Entregables para el colegio. Se regeneran en cada ejecución del generador. | Colegio / equipo. | **Sí**, como entregable. Si molesta que cambien en cada ejecución, se pueden sacar del repositorio y agregar a `.gitignore`. |
| `horarios/__init__.py` | Expone las clases del paquete (`from horarios import ...`). | Todos los scripts. | **Sí.** |
| `horarios/datos.py` | Parámetros 2026: bloques, jornadas, docentes, mallas, electivos, recintos y salas. | Todo el paquete. | **Sí.** Es la única fuente de datos del generador. |
| `horarios/modelo.py` | Divide cada asignatura en sesiones y calcula la función objetivo de forma incremental. | Heurísticas, metaheurísticas y modelo matemático. | **Sí.** |
| `horarios/heuristicas/construccion_voraz.py` | Heurística constructiva: arma la solución inicial. | `motor.py`. | **Sí.** |
| `horarios/mejora.py` | Clases base `MetodoMejora` y `Metaheuristica` y medición de tiempo (`Seguimiento`). | Todas las metaheurísticas. | **Sí.** Garantiza que todos los métodos se midan igual. |
| `horarios/metaheuristicas/vecindario.py` | Operadores comunes: vecindario N(x), evaluación incremental, mejor movimiento, perturbación, descenso y movimiento al azar. | Todas las metaheurísticas. | **Sí.** Si cambia, cambia para todos los métodos. |
| `horarios/metaheuristicas/busqueda_local_iterada.py` | Búsqueda local iterada (ILS): descenso + perturbación + aceptación. | `motor.py`, comparación. | **Sí.** |
| `horarios/metaheuristicas/busqueda_tabu_iterada.py` | Búsqueda tabú iterada (ITS): búsqueda tabú + perturbación + aceptación. | `motor.py` (por defecto), comparación. | **Sí.** |
| `horarios/metaheuristicas/recocido_simulado.py` | Recocido simulado (SA): intercambio al azar + criterio de Metropolis + enfriamiento con recalentamiento. | `motor.py`, comparación, Prototipo 2. | **Sí.** |
| `horarios/metaheuristicas/busqueda_vecindario_variable.py` | Búsqueda de vecindario variable (VNS): agitación de intensidad creciente + descenso. | `motor.py`, comparación, Prototipo 2. | **Sí.** |
| `horarios/metaheuristicas/busqueda_adaptativa_vecindario_grande.py` | ALNS: destrucción y reparación con operadores adaptativos. | `motor.py`, comparación, Prototipo 2. | **Sí.** |
| `horarios/metaheuristicas/algoritmo_genetico.py` | Algoritmo genético (GA): población, torneo, cruce por curso, mutación y mejora local. | `motor.py`, comparación, Prototipo 2. | **Sí.** |
| `horarios/metaheuristicas/__init__.py` | Registro de métodos e instrucciones para agregar uno nuevo. | Scripts. | **Sí.** |
| `horarios/motor.py` | Encadena modelo, construcción y mejora; mide tiempos. | Scripts y prototipos. | **Sí.** |
| `horarios/salidas/horario.py` | Estructura del horario final (por curso, docente y recinto). | Validador, exportador, consola, prototipos. | **Sí.** |
| `horarios/salidas/validador.py` | Auditoría independiente de todas las restricciones. | Scripts, Excel, prototipos. | **Sí.** |
| `horarios/salidas/exportador_excel.py` | Escribe los Excel con el diseño oficial del colegio. | Generador, modelo matemático, Prototipo 2. | **Sí.** |
| `horarios/salidas/documentos.py` | Horarios de cursos en Word y PDF (diseño del Excel 2026) y distribución horaria docente en Word y PDF (formato del Word 2026). Requiere `python-docx` y `reportlab`. | Prototipo 2 (`/api/exportar`). | **Sí.** |
| `horarios/salidas/menu.py` | Consola: consultar cursos y docentes, auditar y exportar. | `generador_horarios.py`. | **Sí.** |

## Limpieza realizada

| Eliminado | Motivo |
| :--- | :--- |
| `Outputs Excel/~$Horarios_Docentes_Colegio_MMDD.xlsx` | Archivo temporal de bloqueo que Excel crea mientras un libro está abierto; se subió por error. Ahora `.gitignore` ignora `~$*`. |
| `horarios/metaheuristicas/base.py` | Solo definía una subclase vacía; la clase `Metaheuristica` quedó en `mejora.py`, junto a la base común. |
| `HorarioEscolar.esta_disponible` y `HorarioEscolar.desasignar` | Restos de una versión anterior del algoritmo; nadie los usaba. |
| `ExportadorExcel.exportar_horario` y `MotorHorarios.PESO_DURO` / `PESO_PATIO` (el Patio Santo Domingo ya no es recinto deportivo) | Alias sin uso. |
| Reexportaciones sobrantes en `generador_horarios.py` | Solo quedan las clases que importan los prototipos. |
| `heuristicas/min_conflicts.py`, `metaheuristicas/busqueda_tabu.py` y `metaheuristicas/min_conflicts_tabu.py` (noviembre de 2026) | La metodología pasó a heurística constructiva + ILS/ITS sin Min-Conflicts. Las instancias 2027 generadas con esos métodos siguen guardadas en el Prototipo 2. |

Además, `horario.py`, `validador.py`, `exportador_excel.py` y `menu.py` se agruparon en `horarios/salidas/`. Los horarios generados y los datos que exporta el Prototipo 2 no cambian.
