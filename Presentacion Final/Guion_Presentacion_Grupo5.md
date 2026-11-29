# Guion de Presentación Final — Herramienta Algorítmica de Horarios Escolares

- **Asignatura:** Taller de Gestión de Operaciones — Semestre 2026-2 (Universidad de Concepción, DII)
- **Integrantes (Grupo 5):** Carlos Pacheco · Ignacio Valenzuela · Matías Rocha
- **Profesor:** Eduardo Salazar Hornig
- **Archivo asociado:** `Presentacion_Final_Grupo5.html` (16 diapositivas · 25 estados)
- **Duración estimada:** 14 a 15 minutos (+ preguntas)
- **Controles en vivo:** `→` o `Espacio` para avanzar · `←` para retroceder · `F` para pantalla completa

---

## Mapa rápido de distribución sugerida y controles

| Bloque | Diapositivas | Expositor sugerido | Tiempo aprox. | Controles (`→`) dentro del bloque |
| :--- | :--- | :--- | :---: | :--- |
| **1. Problema, arquitectura y modelo exacto** | 1 a 5 | Integrante 1 | ~4,5 min | Solo D4 tiene 3 clics `→` (D1, D2, D3 y D5 son automáticas) |
| **2. Motor heurístico propio y simulación en vivo** | 6 a 9 | Integrante 2 | ~3,5 min | D6, D7 y D8 son **automáticas** · D9 corre en vivo (`Velocidad ×3` opcional) |
| **3. Experimento, resultados, Prototipo 2 y cierre** | 10 a 16 | Integrante 3 | ~7,0 min | D10, D11, D12, D13 y D16 son automáticas · D14 (3 `→`) · D15 (3 `→`) |

> **Consejo de puesta en escena:** En las diapositivas **automáticas** (1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13 y 16) basta entrar y hablar con naturalidad mientras la animación corre sola; conviene acompañar la voz con lo que va apareciendo en pantalla. Solo D4, D14 y D15 requieren presionar `→` entre subpasos. Varias animaciones duran entre 10 y 20 segundos (D5, D6, D7, D11 y D12): no avances antes de que terminen.

---

## Diapositiva 1 · Portada (`~0:35`)
- **Animación:** `[Automática]` Aparecen los datos del proyecto y a la derecha se construye bloque a bloque la semana real propuesta 2027 de *3° Medio A* (42 bloques, 0 conflictos).
- **Qué decir:**
  > «Buenos días profesor y compañeros. Somos el Grupo 5 —Carlos Pacheco, Ignacio Valenzuela y Matías Rocha— y presentamos nuestra herramienta algorítmica de generación y gestión de horarios escolares, desarrollada para el Colegio Madres Dominicas de Concepción.
  >
  > Lo que ven armándose a la derecha no es un ejemplo ficticio: es el horario semanal real propuesto para 3° Medio A en 2027, con 42 bloques, cero conflictos y apenas una ventana docente en todo el establecimiento. Veamos primero por qué este problema es tan difícil de resolver a mano.»
- **Acción:** `[→]` Pasar a Diapositiva 2.

---

## Diapositiva 2 · El problema (`~1:00`)
- **Animación:** `[Automática]` Suben los contadores (`24`, `37`, `930`, `33`, `120`), se despliega la jornada de 10 bloques con recreos (`15'`, `15'`, `10'`, `30'`) y llaves de pares de 90 min, y aparecen los 3 mini-diagramas animados (choque `+1000`, construcción `0 huecos`, ventanas `+1 / +1`).
- **Qué decir:**
  > «Hoy la Unidad Técnico-Pedagógica construye la malla en Excel por prueba y error durante semanas. Estamos hablando de **24 cursos** desde 1° básico hasta 4° medio, **37 docentes** y **930 bloques semanales**. Al auditar el horario oficial 2026 con reglas estrictas, detectamos **33 conflictos duros** —principalmente choques de docentes— y **120 ventanas docentes** repartidas en la semana.
  >
  > La jornada se organiza en bloques de 45 minutos agrupados en **pares pedagógicos de 90 minutos** que no pueden cruzar recreos, con bloques 9 y 10 solo los lunes en 3° y 4° medio.
  >
  > Para modelar el problema separamos las reglas en tres niveles, tal como muestran los esquemas de abajo:
  > 1. **Reglas duras** (penalizadas con **1000 puntos**): ningún profesor puede estar en dos cursos a la vez —como el choque de Lenguaje 1—, los gimnasios A y B y la sala de *English skills* tienen capacidad 1, y cada asignatura se dicta a lo más una vez al día.
  > 2. **Reglas garantizadas por construcción**, que nunca se rompen: carga curricular exacta, cero huecos en el día de cada curso, pares de 90 minutos y electivos sincronizados entre 3° y 4° A/B.
  > 3. **Calidad docente**: cada bloque libre entre clases de un mismo profesor suma **1 punto** (`w_V = 1`). Como 1 es mil veces menor que 1000, compactar ventanas nunca sacrifica la factibilidad.»
- **Acción:** `[→]` Pasar a Diapositiva 3.

---

## Diapositiva 3 · Propuesta de solución y arquitectura (`~0:50`)
- **Animación:** `[Automática]` Pipeline de 3 etapas con conectores de pulso de datos (`01` barra 392 dobles / 74 simples → `02` bifurcación PLE vs. motor Python con 6 MH → `03` auditoría y exportación `.xlsx / .pdf / .docx`).
- **Qué decir:**
  > «Nuestra arquitectura se basa en un principio clave: **una única instancia común** alimenta todos los métodos y todos se validan con el **mismo auditor independiente**, asegurando comparaciones justas.
  >
  > En la **etapa 1**, consolidamos las planillas 2026 en 282 lecciones y **466 sesiones semanales** (392 dobles y 74 simples) más 6 franjas de electivos.
  >
  > En la **etapa 2**, esa misma instancia alimenta dos motores: un **modelo exacto de programación lineal entera** resuelto con CP-SAT de OR-Tools (o Gurobi) y un **motor propio en Python** con construcción voraz y seis metaheurísticas (SA, ITS, GA, ALNS, VNS e ILS).
  >
  > Y en la **etapa 3**, todo pasa por un validador independiente y se entrega al colegio en el **Prototipo 2**, una plataforma web interactiva que permite revisar, editar contingencias con diagnóstico en 1 a 2 segundos y exportar directo a Excel, PDF y Word, con **costo cero en licencias**.»
- **Acción:** `[→]` Pasar a Diapositiva 4.

---

## Diapositiva 4 · Cómo se representa el horario (`~0:55`)
- **Controles:** 4 estados (`Inicial` + 3 clics `→`).
- **Estado inicial (`Física` en Jue 1 resaltada):**
  > «Antes de entrar al modelo matemático, veamos la representación sobre un extracto real de 3° Medio A. La unidad mínima es una **celda lectiva** `x = (d, b)`, un bloque de 45 minutos, como esta hora simple de Física el jueves en el bloque 1.»
- **`[→]` Clic 1 (resalta par `MAT` en Mié 5–6):**
  > «Las sesiones dobles de 90 minutos —que representan más del 90 % de las horas— se asignan directamente como un **par pedagógico** `p`, por ejemplo miércoles 5–6 en Matemática, evitando cruzar recreos por diseño.»
- **`[→]` Clic 2 (resalta franjas oscuras `EL1–EL3`):**
  > «En 3° y 4° medio existen **tres franjas sincronizadas de electivos** (`EL1`, `EL2` y `EL3`), de 6 horas cada una, que deben coincidir exactamente entre las secciones A y B y bloquean a los docentes que dictan esos electivos (`F_tdb`).»
- **`[→]` Clic 3 (resalta `ART` en Vie 5–6):**
  > «Por último, 26 lecciones del colegio tienen **co-docencia simultánea** (`|T_l| = 2`), como Artes y Música en media o *English skills*, donde dos profesores deben coincidir libres exactamente en el mismo bloque.»
- **Acción:** `[→]` Pasar a Diapositiva 5.

---

## Diapositiva 5 · Modelo matemático PLE (`~1:10`)
- **Propósito de la diapositiva:** Explicar el **primer enfoque de solución** (optimización exacta): las reglas del colegio escritas como ecuaciones con variables binarias, y cómo la restricción `R7` detecta una ventana docente.
- **Animación:** `[Automática · ~17 s]`
  1. A la izquierda aparecen las variables (`y_lp` = par de 90 min, `z_lx` = bloque de 45 min) y la función objetivo; debajo se subraya el modo `w_V = 1`.
  2. Entran una por una las restricciones `R1` a `R7`, cada una con su explicación en gris, y se resaltan el objetivo y `R7`.
  3. A la derecha, en el día de un docente, se marcan sus clases (B2, B3 y B6), crece la barra azul `a` hacia la derecha y la verde `e` hacia la izquierda.
  4. Un marco recorre los bloques B1 a B8 mostrando la ecuación con números (por ejemplo `v ≥ 1 + 1 − 1 − 0 = 1`) y se encienden las ventanas en **B4 y B5**.
  5. Abajo crecen las barras del tamaño del modelo: variables `6 920 → 11 026` y restricciones `3 384 → 10 104`.
- **Qué decir:**
  > «Nuestro primer enfoque es un **modelo exacto de Programación Lineal Entera**. Las decisiones son dos interruptores binarios: `y_lp = 1` pone un par de 90 minutos y `z_lx = 1` pone un bloque simple de 45 minutos.
  >
  > El objetivo es minimizar el total de ventanas docentes, y funciona en tres modos: `w_V = 0` solo busca un horario válido, `w_V = 1` minimiza ventanas, y el **modo elástico** sirve para diagnosticar ediciones en la web.
  >
  > Las restricciones se leen casi como las reglas del colegio: **R1** carga horaria exacta, **R2** jornada sin huecos, **R3** una sesión diaria por ramo, **R4** sin choques docentes, **R5** la sala de *English skills* y **R6** los gimnasios con capacidad 1.
  >
  > La más interesante es **R7**, porque contar huecos *entre* la primera y la última clase no es lineal. A la derecha está el día de un docente: la barra azul `a` se enciende desde su primera clase y la verde `e` hasta su última. Donde ambas se superponen y no hay clase, la ecuación obliga a `v = 1`. Al recorrer los bloques, la ecuación da 1 justo en **B4 y B5**: esas son sus ventanas.
  >
  > Abajo ven el costo de medir esa calidad: el modelo pasa de 6 920 a 11 026 variables y de 3 384 a 10 104 restricciones.»
- **Acción:** `[→]` Pasar a Diapositiva 6.

---

## Diapositiva 6 · Motor heurístico · Fase 1: Construcción voraz (`~0:45`)
- **Animación:** `[Automática · ~12 s]`
  1. Aparece la cola de sesiones de *3° Medio A*, de más difícil a más fácil (`ART · EFI · ING · MAT · LEN · …`).
  2. Las tres primeras se ubican en la grilla real (las franjas EL ya estaban fijas).
  3. Le toca a Matemática: se marcan sus huecos libres, tres con `+1000` (Lun 5–6, Mar 1–2 y Mar 3–4) y uno con `0` (Mié 5–6).
  4. Matemática se fija en Mié 5–6 y aparece abajo: `12 ms · 24 cursos completos · 49 choques iniciales`.
  - A la izquierda se encienden los tres pasos (*Ordenar → Probar los huecos libres → Quedarse con el más barato*) a medida que ocurren en el ejemplo.
- **Qué decir:**
  > «En paralelo al modelo exacto desarrollamos un motor heurístico propio en dos fases. La **Fase 1** es una construcción voraz con una idea simple: ubicar primero lo más difícil de acomodar y poner cada sesión en el hueco libre que menos conflictos genera.
  >
  > En el ejemplo de 3° Medio A, la cola parte con Artes y Música, que tiene co-docencia; Ed. Física, que comparte gimnasio; e Inglés. Cuando le toca a Matemática, se prueban sus huecos libres: tres chocan con otro curso del mismo docente y suman 1000, y **miércoles 5–6 cuesta cero**, así que queda ahí.
  >
  > Repitiendo esto para las 466 sesiones, en **12 milisegundos** tenemos los 24 cursos completos. No es perfecto: quedan 49 choques, y de corregirlos se encarga la Fase 2.»
- **Acción:** `[→]` Pasar a Diapositiva 7.

---

## Diapositiva 7 · Fase 2: el movimiento que comparten las 6 metaheurísticas (`~1:00`)
- **Animación:** `[Automática · ~14 s]`
  1. Arriba se arma la franja de contexto: *Fase 1 Voraz (49 choques) → **Fase 2 Metaheurística** → Resultado (0 choques)*.
  2. A la derecha aparecen 3° Medio A y 4° Medio B con el choque de *Lenguaje 1* el jueves 1–2 (en rojo).
  3. **Paso 1 del ciclo** (izquierda): un marco punteado propone cambiar Jue 1–2 por Vie 1–2 en 3° Medio A.
  4. **Paso 2:** aparece el desglose del costo: docente `−1000`, salas y gimnasios `0`, ventanas `0` → `Δ = −1000`.
  5. **Paso 3:** se acepta y las celdas se cruzan en arco; todo queda en verde y el anillo del ciclo se completa.
- **Qué decir:**
  > «Esta diapositiva conecta las dos fases. La voraz entrega un horario con 49 choques, y la **Fase 2** lo mejora con una metaheurística. Las seis que comparamos hacen lo mismo en cada paso: **intercambiar dos sesiones del mismo largo dentro de un curso**. Así cambian los días, pero la malla queda intacta.
  >
  > Ese paso es un ciclo de tres etapas. Primero se **elige un intercambio**, pero solo entre sesiones que están en conflicto, lo que reduce los vecinos unas 25 veces. Luego se **calcula el cambio de costo Δ** revisando solo los recursos que el cambio toca —docente, salas, gimnasios y ventanas—, en tiempo constante. Y por último se decide si **se acepta**: aquí es donde cada metaheurística tiene su propia regla.
  >
  > En el ejemplo, *Lenguaje 1* tiene clase en dos cursos a la vez. Al cambiar jueves 1–2 por viernes 1–2 en 3° Medio A, el choque desaparece, Δ vale −1000 y se acepta. Las metaheurísticas repiten este ciclo miles de veces por segundo.»
- **Acción:** `[→]` Pasar a Diapositiva 8.

---

## Diapositiva 8 · Paisaje de búsqueda y 6 metaheurísticas (`~0:55`)
- **Animación:** `[Automática · ~9 s]` Se dibuja la curva de costo; la bola roja baja hasta el *óptimo local*, intenta salir hacia ambos lados y vuelve (queda atrapada), cambia a ámbar para subir la barrera (*escape controlado*) y desciende en verde hasta `f(x) = 0 (factible)`. Al final se revelan las tarjetas con las 6 metaheurísticas (botón opcional `↺ Repetir recorrido`).
- **Qué decir:**
  > «Si solo aceptáramos intercambios que bajan el costo, la búsqueda se estancaría en un óptimo local: ningún intercambio mejora aunque todavía haya conflictos, como la bola que intenta salir y vuelve al fondo.
  >
  > La diferencia entre las seis metaheurísticas está justamente en cómo deciden aceptar movimientos para escapar: listas tabú, aceptación de Metropolis, perturbaciones, destrucción y reparación, o cruce de una población. Comparamos **SA**, **ITS**, **GA memético**, **ALNS**, **VNS** e **ILS**. Veamos ahora ITS resolviendo en vivo la instancia real del colegio.»
- **Acción:** `[→]` Pasar a Diapositiva 9.

---

## Diapositiva 9 · Simulación en vivo: Traza real de ITS (`~0:50`)
- **Animación:** `[En vivo]` Corre automáticamente la traza real de `MotorHorarios(seed=3, metaheuristica='its')`, mostrando los 24 cursos en mosaico y dibujando suavemente la curva desde `49` hasta `0` violaciones en 87 pasos (`709 ms` reales).
- **Tip en vivo:** Puedes dejarla correr unos segundos en `×1` para mostrar cómo los cursos pasan de rojo a verde y la curva cae suavemente, y luego presionar **`Velocidad ×3`** para llegar rápido a `0` violaciones (`✓ Horario 100 % factible alcanzado en 87 pasos`) mientras hablas.
- **Qué decir:**
  > «Esta es la traza real ejecutada sobre los datos 2026 con nuestra Búsqueda Tabú Iterada. A la izquierda están los **24 cursos** con sus conflictos activos y a la derecha el descenso real de violaciones `H(x)` paso a paso.
  >
  > Fíjense cómo al principio cada intercambio elimina 2 o 3 conflictos a la vez y los cursos se van limpiando en verde; hacia el final la búsqueda recorre mesetas con la lista tabú hasta eliminar el último choque en el **paso 87**, lo que en ejecución real tomó solo **709 milisegundos**.»
- **Acción:** `[→]` Pasar a Diapositiva 10.

---

## Diapositiva 10 · Diseño del experimento: cuatro escenarios (`~0:45`)
- **Animación:** `[Automática · ~7 s]` Se arma una matriz de 2 × 2: columnas *franjas electivas fijas* / *móviles*, filas *solo factibilidad* (`w_V = 0`) / *minimizar ventanas* (`w_V = 1`). Aparecen las celdas E1, E3, E2 y E4, cada una con dos carriles animados:
  - **Electivos:** el bloque `EL` queda *fijo* (E1, E2) o se desplaza de un lado a otro (E3, E4).
  - **Un docente:** en la fila de arriba la ventana queda marcada y *no se cuenta*; en la de abajo la segunda clase se acerca hasta que la ventana desaparece (*0 ventanas*).
- **Qué decir:**
  > «Para comparar los métodos con rigor corrimos un experimento de **288 ejecuciones** sobre los datos 2026, cruzando dos preguntas.
  >
  > La primera: ¿se respetan los bloques de electivos actuales, o el método puede moverlos? Esas son las dos columnas. La segunda: ¿basta con un horario válido, o además queremos minimizar las ventanas de los profesores? Esas son las dos filas.
  >
  > Así salen cuatro escenarios: **E1** y **E3** solo buscan un horario válido, con electivos fijos o móviles, y en ellos medimos el tiempo. **E2** y **E4** además minimizan ventanas, y en ellos medimos cuántas ventanas quedan. Todos usan los mismos datos y el mismo auditor. Partamos por la fila de arriba.»
- **Acción:** `[→]` Pasar a Diapositiva 11.

---

## Diapositiva 11 · Resultados: tiempo hasta un horario válido (E1 y E3) (`~0:55`)
- **Animación:** `[Automática · ~12 s]`
  1. Primero aparece el muro rojo del **límite de 30 s por ejecución** (el eje tiene un corte después de los 10 s).
  2. Crecen las barras de mediana en E1 (franjas fijas), de la más rápida a la más lenta: SA `0,22 s`, CP-SAT 16 hilos `0,40 s`, GA `0,83 s`, ITS `1,08 s`, CP-SAT 1 hilo `1,23 s`, ALNS `4,01 s`, VNS `5,11 s`, ILS `8,52 s`.
  3. Se marca la zona verde de **menos de 1 segundo** y aparecen los contornos de E3 (franjas móviles).
  4. Una barra rayada de *ILS · 3 de 20* choca contra el muro: **✕ tiempo agotado**.
  5. Al final, el *Horario manual 2026* se sale de la escala con la etiqueta **semanas**.
- **Qué decir:**
  > «Cada ejecución tenía como máximo **30 segundos**. Las barras muestran la mediana hasta el primer horario válido: **SA** es el más rápido, con **0,22 segundos**, porque evalúa un solo intercambio al azar por paso, y **CP-SAT con 16 hilos** le sigue con **0,40 segundos** y casi sin variación. Los dos quedan en la zona de menos de un segundo.
  >
  > Los contornos muestran que, si los electivos se pueden mover, casi todos tardan algo más, porque el problema es más grande.
  >
  > Siete de los ocho métodos encontraron siempre un horario válido. La excepción es **ILS**: en 3 de sus 20 ejecuciones chocó contra el límite de 30 segundos sin lograrlo.
  >
  > Y la comparación que importa: lo que en Excel toma semanas, aquí toma segundos.»
- **Acción:** `[→]` Pasar a Diapositiva 12.

---

## Diapositiva 12 · Resultados: ventanas docentes en 30 s (E2 y E4) (`~0:55`)
- **Animación:** `[Automática · ~9 s]`
  1. Aparece la línea roja del **horario manual 2026: 120 ventanas**.
  2. Crecen las barras de E2 (franjas fijas), de mejor a peor: CP-SAT 16 hilos `3,3` · GA `31,1` · ALNS `35,4` · SA `42,6` · ILS `56,6` · VNS `65,3` · ITS `70,9` · CP-SAT 1 hilo `125,0` (cruza la línea de 2026).
  3. Se marca en verde el **óptimo probado: 1 ventana**.
  4. Aparecen los contornos de E4 (franjas móviles) y cada fila muestra los dos valores; el asterisco indica ejecuciones que no lograron un horario válido en 30 s.
- **Qué decir:**
  > «Ahora la fila de abajo: ¿cuántas ventanas quedan si minimizamos con solo 30 segundos? Como referencia, la línea roja marca las **120 ventanas** del horario manual 2026.
  >
  > **CP-SAT con 16 hilos** deja en promedio **3,3 ventanas** en todo el colegio, muy cerca del óptimo de 1 marcado en verde. La mejor metaheurística, **GA**, queda en **31**, y luego ALNS y SA: todas mejoran mucho el manual, pero con un orden de magnitud de diferencia.
  >
  > Fíjense en la última barra: CP-SAT con **un solo hilo** ni siquiera alcanza a mejorar el horario manual en 30 segundos. La ventaja del solver viene del paralelismo.
  >
  > *(Comentario oral, ya no está en pantalla)* Si le damos **300 segundos**, CP-SAT con 16 hilos llega a **1 sola ventana** y **demuestra en 127 segundos** que no se puede hacer mejor; con un hilo se queda en 102.»
- **Acción:** `[→]` Pasar a Diapositiva 13.

---

## Diapositiva 13 · Impacto docente y contraste frente a 2026 (`~0:55`)
- **Animación:** `[Automática · ~8 s]` Suben `−119` ventanas y `0 / 33` conflictos y entran las filas de la tabla, resaltando *Ventanas docentes totales*. En la grilla de *Ed. Física 1*:
  1. **Paso 1:** pulsan las **11 ventanas** del horario solo factible (E1).
  2. Las ventanas se desvanecen.
  3. **Paso 2:** cada una de las 17 clases se desliza a su nueva posición del horario óptimo (E2) y se pone verde; el contador baja `11 → 0`.
- **Qué decir:**
  > «¿Cómo se traduce esto para un profesor real? Miren la jornada de *Ed. Física 1*: un horario **solo factible** (E1) cumple todas las reglas duras, pero le deja **11 ventanas**, que ahora pulsan en rojo. Al optimizar (E2), las mismas clases se reubican, como ven deslizarse, y queda con **0 ventanas**.
  >
  > En la tabla frente al horario oficial 2026 se ve el impacto completo: de **33 conflictos duros a 0**, y de **120 ventanas a solo 1**, lo que equivale a **89,25 horas semanales** de espera docente ahorradas, con **36 de los 37 profesores en jornada continua** y el 92 % de bloques dobles intacto.
  >
  > Un hallazgo clave: un horario solo factible tiene 128 ventanas —incluso peor que el manual—, así que la calidad aparece solo cuando se incluye explícitamente en el objetivo.»
- **Acción:** `[→]` Pasar a Diapositiva 14.

---

## Diapositiva 14 · Demostración Prototipo 2: Consulta, auditoría y descargas (`~1:20`)
- **Controles:** 4 estados (`Inicial` + 3 clics `→`). *(Nota: los selectores de curso, docente, bloques y botones de descarga también responden a clic real si quieres mostrar algo extra).*
- **Estado inicial (`1 · Menú y selector de cursos`):**
  > «Para transferir esto a la UTP construimos el **Prototipo 2**, una aplicación web sin instalación que abre directo en el navegador. Al entrar, el menú permite comparar 2026 frente a la propuesta 2027. Una vez dentro de *Cursos*, el selector despliega los 24 cursos —por ejemplo cambiando de 3° Medio A a **8° Básico A**— y al tocar cualquier bloque se muestra su asignatura, horario y docente sin choques.»
- **`[→]` Clic 1 (`2 · Docentes, salas y por bloque`):**
  > «En la vista de *Docentes*, el selector permite recorrer a los 37 profesores —como pasar de *Ed. Física 1* a **Matemática 3**, con sus 33 horas compactas y 0 ventanas—, mientras que la vista *Por bloque* recorre la semana bloque a bloque para verificar qué curso ocupa cada gimnasio, la sala de *English skills* y los electivos en tiempo real.»
- **`[→]` Clic 2 (`3 · Auditoría independiente`):**
  > «La pestaña de *Auditoría* valida automáticamente los 930 bloques frente a las 8 familias de restricciones duras y desglosa las ventanas de los 37 docentes, dando total transparencia a la dirección del colegio.»
- **`[→]` Clic 3 (`4 · Descarga en formatos oficiales`):**
  > «Y desde *Descargar horarios* se exporta en un clic el libro **Excel con el formato oficial 2026 del colegio**, fichas en **PDF** (una página por curso) y la Distribución Horaria Docente en **Word**, lista para entrega oficial.»
- **Acción:** `[→]` Pasar a Diapositiva 15.

---

## Diapositiva 15 · Demostración Prototipo 2: Modo desarrollador y solver (`~1:20`)
- **Controles:** 4 estados (`Inicial` + 3 clics `→`).
- **Estado inicial (`1 · Cambio docente y factibilidad`):**
  > «Pero en un colegio real surgen licencias y cambios durante el año. Por eso incorporamos un **Modo Desarrollador (`</>`)** que edita una copia en memoria sin tocar nunca los datos base.
  >
  > Aquí simulamos una licencia de *Matemática 3*: al reasignar 3° Medio A a *Matemática 1* (que sube a 41/42 bloques), el servidor ejecuta automáticamente nuestro **modelo elástico** y en **1,1 segundos** avisa en rojo que ese cambio genera 2 choques inevitables. Al probar en cambio con *Matemática 4*, en **1,2 segundos** confirma en verde que la instancia sigue siendo factible.»
- **`[→]` Clic 1 (`2 · Editar electivos y docentes`):**
  > «También incluimos una pestaña dedicada a **Electivos** para las franjas sincronizadas de 3° y 4° medio: desde aquí la UTP puede renombrar directamente un electivo —por ejemplo cambiando *Economía y Sociedad* a *Taller de Economía Aplicada*— y reasignar su profesor desde el selector sin tener que tocar planillas.»
- **`[→]` Clic 2 (`3 · Resolver en línea`):**
  > «Una vez validada la edición, en *Resolver* se elige el motor —CP-SAT o cualquiera de las 6 metaheurísticas—, se activa *Minimizar ventanas (`w_V = 1`)* y se genera el nuevo horario desde la misma web.»
- **`[→]` Clic 3 (`4 · Comparar y publicar`):**
  > «Finalmente, *Comparar* permite contrastar métodos en paralelo y presionar **Ver horario** para cargar la malla elegida directo en el visualizador y exportarla en Excel, PDF o Word.»
- **Acción:** `[→]` Pasar a Diapositiva 16.

---

## Diapositiva 16 · Conclusiones (`~0:40`)
- **Animación:** `[Automática · ~5 s]` Diapositiva oscura con tres gráficos animados:
  - **Ventanas docentes:** una cuadrícula de 120 cuadraditos que se desvanecen hasta dejar uno solo (`120 → 1`).
  - **Conflictos duros:** 33 círculos rojos con ✕ que pasan a ✓ verdes (`33 → 0`).
  - **Tiempo de elaboración:** un reloj que pasa de *semanas* a una astilla verde de **0,4 s**.
  - Debajo, la línea con los tres componentes: modelo exacto, seis metaheurísticas y Prototipo 2.
- **Qué decir:**
  > «Para cerrar, estos tres números resumen el proyecto. Las ventanas docentes bajan de **120 a 1**, y ese 1 es el óptimo demostrado: equivale a ahorrar **89 horas semanales** de espera. Los **33 conflictos** del horario 2026 desaparecen. Y lo que antes tomaba semanas en Excel ahora toma **menos de medio segundo**.
  >
  > Detrás hay tres piezas que trabajan sobre la misma instancia: un **modelo exacto** que demuestra el óptimo en 127 segundos, **seis metaheurísticas** propias que logran un horario válido en 0,22 segundos sin licencias, y el **Prototipo 2**, donde el colegio puede consultar, auditar y exportar su horario.
  >
  > Muchas gracias, quedamos atentos a sus preguntas.»

---

## Anexo rápido · Respuestas clave para preguntas de la comisión

1. **¿Qué significa `w_V = 1` y por qué no rompe reglas duras?**
   - En las metaheurísticas el costo es $f(x) = 1000\cdot H(x) + w_V\cdot V(x)$. Con $w_V = 1$, incluso 120 ventanas (120 pts) pesan mucho menos que 1 sola violación dura (1000 pts), y además la búsqueda corre en dos fases (primero $H=0$, luego minimiza $V$ sin aceptar soluciones infactibles). En el PLE las reglas duras son restricciones estrictas y $w_V = 1$ hace que el objetivo sea directamente el número de ventanas.
2. **¿Conviene mantener las franjas de electivos fijas o dejarlas móviles?**
   - Con 300 s, CP-SAT con 16 hilos llega a 1 ventana tanto con franjas fijas (E2) como móviles (E4), así que mover los electivos no mejora el resultado final y sí obliga a reorganizar las 6 franjas compartidas de 3° y 4° medio A/B. Por eso las franjas fijas son la opción natural para el colegio.
3. **¿Por qué el mínimo con franjas fijas es 1 ventana y no 0?**
   - El docente *Lenguaje 1* dicta cuatro franjas de electivos fijas que le dejan cuatro bloques libres intermedios: martes 5–6 y miércoles 3–4. Sus otros cursos son 3°A, 3°B y 4°B, pero 3°A y 3°B tienen su tercera franja electiva justo en esos bloques. Solo 4°B podría cubrirlos, y su Lenguaje tiene 3 horas (una doble y una simple en días distintos por R3), así que cubre a lo más 3 de los 4 bloques. Siempre queda 1 ventana, que coincide con la cota inferior que certifica CP-SAT.
4. **¿Por qué CP-SAT con 16 hilos rinde tanto mejor que con 1 hilo?**
   - CP-SAT usa un portafolio paralelo de estrategias de búsqueda (SAT, relajación lineal, búsqueda local y corte de simetrías) que comparten cotas entre hilos. En 30 s, 1 hilo queda en 125 ventanas (peor que el manual) y en 300 s en 102, mientras 16 hilos prueban el óptimo global (`1`) en 127,3 s.
5. **¿Por qué Recocido Simulado (SA) es más rápido en factibilidad que ITS o GA?**
   - ITS, VNS y GA evalúan todo el vecindario en conflicto en cada iteración (~150 pasos/s), mientras SA muestrea un único vecino aleatorio por paso en $O(1)$ (~10 000 evaluaciones/s), llegando antes a $H(x)=0$ (`0,22 s`), aunque luego GA y ALNS optimizan mejor ventanas (en 300 s quedan entre 16 y 21 ventanas, con un mejor registro de 12 de ALNS).
6. **¿Por qué falla ILS?**
   - ILS aplica una perturbación de tamaño fijo seguida de descenso local; en esta instancia a veces no alcanza a eliminar los últimos choques antes del límite de 30 s (3 de 20 ejecuciones en E1/E3: 1 en E1 y 2 en E3). No es un error del método, sino falta de tiempo con ese presupuesto.
7. **¿Cómo funciona el aviso elástico de factibilidad en 1–2 segundos?**
   - El endpoint `/api/factibilidad` resuelve una versión relajada del PLE con variables de holgura no negativas $s_k$ sobre las restricciones duras y objetivo $\min \sum s_k$. Si el óptimo es `0`, garantiza que existe horario factible; si es `> 0`, reporta el mínimo número de conflictos inevitables antes de gastar tiempo buscando un horario completo.
8. **¿Se requieren licencias pagadas para usar el sistema en el colegio?**
   - No. Todo opera con Python, OR-Tools (CP-SAT, licencia Apache 2.0) y navegador web estándar (`$0` en licencias). Gurobi fue incluido solo como referencia académica opcional.
