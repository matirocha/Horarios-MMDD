# Prototipo 2 — Visualizador web de horarios MMDD (2026 y 2027)

Página web interactiva para revisar dos horarios del colegio:

| Año | Origen |
| :--- | :--- |
| **2026** | Horario **oficial**, leído tal cual de `data/Data 2026/HORARIO CURSOS 2026.xlsx`. |
| **2027** | Horario **generado** por el motor de `notebooks/`. Hay varias **instancias generadas** y en **Configuración** se elige cuál se muestra; la predeterminada es el *Horario del 6 de octubre*. |

Los dos horarios son de los 24 cursos de 1° básico a 4° medio: desde noviembre de 2026 no incluyen a
Prekínder A, Kínder A ni Kínder B (antes se programaba su Educación Física).

Funciona abriendo `index.html` directamente en el navegador, sin instalar nada ni levantar un servidor.

## Cómo abrirla

1. Abre `index.html` con doble clic (Chrome, Edge o Firefox).
2. En el **menú de inicio** elige el año: cada tarjeta muestra la semana de 3° Medio A, los totales
   y el resultado de la auditoría. Al entrar, el año queda en la dirección (`index.html?anio=2027`),
   así que al recargar se vuelve directo a ese horario.
3. Para cambiar de año, usa el botón `2026 · Oficial` / `2027 · Generado` de la barra superior: vuelve
   al menú y, al elegir el otro año, se abre la misma vista (por ejemplo, el mismo curso).

### Configuración: instancias generadas del 2027

El botón de la esquina superior derecha de la barra del horario (no está en el menú de inicio) abre **Configuración**, con
el selector de instancias generadas del horario 2027. Cada instancia muestra su método, semilla,
fecha, si es factible, sus ventanas docentes y bloques. La elegida pasa a ser el 2027 de todas las
vistas, de la tarjeta del menú y de los documentos que se descargan, y se recuerda en el navegador.
*Usar la predeterminada* vuelve a la instancia por defecto del catálogo.

| Instancia | Origen | Ventanas |
| :--- | :--- | ---: |
| **Horario del 6 de octubre** (predeterminada) | Semilla 3 con el motor de octubre (commit `253c7d6`), cuando el modelo incluía el Patio Santo Domingo (f(x) = 1000·H + 1·P). Recuperado de git; ese motor lo reproduce exacto. | 118 |
| Horario del 3 de noviembre | Semilla 3 con el motor de noviembre (commits `a554782` a `1159c14`, sin el Patio: f(x) = 1000·H). | 132 |

Las instancias que empiezan con **E1** a **E4** son los 8 horarios del informe de comparación de
metodologías (`Outputs/Comparacion_Metodologias_CPSAT_vs_Metaheuristicas.pdf`, 28 de noviembre de 2026): el
modelo matemático resuelto con CP-SAT y la mejor metaheurística en cada escenario (franjas fijas o móviles, con o sin ventanas en f(x)). Las agrega
`python notebooks/exportar_horarios_comparacion.py`, que también escribe sus Excel en
`Outputs/Horarios Generados Comparacion/`.

Las dos primeras son factibles y se generaron con el método anterior a noviembre de 2026: construcción voraz +
Min-Conflicts con tabú, ruido y reinicios (hoy el motor usa ILS, ITS, SA, VNS, ALNS o GA; las instancias nuevas lo indican). Cambian porque la función objetivo cambió y la búsqueda tomó otro camino con la misma semilla.

Para regenerar los datos y recargar la página:

```bash
python "Prototipos/Prototipo 2/exportar_datos.py"
```

```bash
python "Prototipos/Prototipo 2/exportar_datos.py" --anio 2027 --seed 7 --nombre "Semilla 7"
```

```bash
python "Prototipos/Prototipo 2/exportar_datos.py" --anio 2026
```

```bash
python "Prototipos/Prototipo 2/exportar_datos.py" --importar horario.js --nombre "Gurobi" --defecto
```

Sin `--anio` se exportan los dos años. El 2026 se escribe en `datos/horarios_2026.js` (el horario
completo) y `datos/resumen_2026.js` (lo que muestra la tarjeta del menú). Cada ejecución del 2027
guarda una **instancia** en `datos/instancias/horarios_2027_<id>.js` y la anota en el catálogo
`datos/instancias_2027.js` (instancia predeterminada y, de cada una, archivo, nombre, método y
resumen). Si el horario ya existe en el catálogo (mismas clases), se actualiza esa entrada en vez
de duplicarla. Opciones del 2027: `--metaheuristica` (método de mejora), `--nombre`,
`--descripcion`, `--id` y `--defecto` (dejarla como predeterminada). Con `--importar` se agrega
un horario ya guardado (de una versión anterior o descargado desde *Resolver*), reconstruido con el
formato y la auditoría actuales. El script también escribe `assets/escudo.png` (el escudo se toma
del Excel oficial 2026).

### Cómo se lee el horario oficial 2026

- La asignatura de cada bloque sale de la grilla de cada curso (se corrigen erratas como `LENGAUJE`).
- *English skills* se reconoce por la sala ELECTIVO 1 de la hoja `SALAS ELECTIVOS` o por el relleno amarillo.
- Las franjas de electivos de 3° y 4° medio, por sus etiquetas (`CHP 3AB`, `LE-QU-EC S. 1`, …).
- El recinto de Ed. Física, por la hoja `GIMNASIOS`.
- Las hojas de Prekínder y Kínder no se leen: los párvulos ya no se programan.
- El Excel no indica qué docente dicta cada clase: se asignan según la distribución horaria 2026 del
  motor. Por eso la auditoría 2026 muestra choques de docentes donde esa distribución no calza con la grilla.

## Vistas

| Vista | Qué muestra |
| :--- | :--- |
| **Cursos** | Vista simple de la semana de un curso: se elige con el botón *Horario de*, que abre los cursos ordenados por ciclo (un botón A/B por nivel), cada clase muestra la asignatura y sus docentes, cada día indica su hora de salida y los recreos y la colación aparecen rotulados con su horario en los días que corresponden. Los electivos de 3° y 4° medio aparecen con nombres comunes. El plan de estudios queda plegado al final. |
| **Docentes** | Grilla de los 37 docentes con sus ventanas, carga por día y distribución horaria. |
| **Salas y gimnasios** | Ocupación de los 3 recintos deportivos y las 12 salas, incluidos los bloqueos de pastoral. |
| **Por bloque** | Todo el colegio en un momento de la semana: qué tiene cada curso, docentes sin clase y salas en uso. El botón *Recorrer la semana* avanza bloque a bloque. |
| **Auditoría** | Estado de las restricciones duras, indicadores (bloques asignados y ventanas docentes), horas por docente, mapa de docentes en clase y la tabla **Ventanas por docente y día**: bloques libres entre dos clases de cada docente, de lunes a viernes, con totales por día y por docente. Se ordena por departamento o por más ventanas, puede mostrar solo los docentes con ventanas y, al pasar el cursor por una celda, indica qué bloques son. |

## Uso rápido

- En el menú de inicio, `←` `→` eligen la tarjeta y `Enter` la abre (también `1` = 2026, `2` = 2027); `Esc` vuelve al horario.
- Toca cualquier clase para ver docente(s), sala, horario y las otras sesiones de esa asignatura en la semana; en Cursos esas otras sesiones quedan marcadas en la grilla.
- En Docentes y Salas, pasa el cursor (o toca) un elemento de la leyenda para destacarlo en la grilla.
- La página recuerda el último curso visto.
- Busca cursos, docentes o salas con la barra superior (atajos `/` o `Ctrl + K`).
- Recorre cursos, docentes o salas con las flechas `←` `→` del teclado; `Esc` cierra el detalle.
- En el menú de cursos las flechas mueven la selección, `Enter` abre el curso y `Esc` cierra el menú.
- En el celular la grilla muestra un día a la vez; el detalle aparece desde abajo.
- Botón de tema claro/oscuro.
- Botón **Configuración** (esquina superior derecha): elige la instancia generada del 2027; `Esc` lo cierra y las flechas recorren las instancias.
- En Cursos, Docentes y Salas, **Imprimir** deja el horario de la semana en una sola hoja horizontal
  (con membrete, en tema claro y sin las marcas de "hoy"), y el botón de descarga, junto a él, guarda esa
  misma hoja como PDF de una plana (carta horizontal). El PDF usa html2canvas-pro y jsPDF, que se descargan
  de la CDN al pedir el primero: sin conexión, usa Imprimir y elige *Guardar como PDF*.
- Si el equipo está en horario de clases se marcan el día de hoy y el bloque en curso.

### Descargar documentos

Los documentos son del horario que se está viendo: el oficial 2026, el generado 2027 o un resultado
del solver abierto con *Ver en el visualizador*.

| Dónde | Botón | Formatos |
| :--- | :--- | :--- |
| Cursos | **Descargar horarios** | PDF y Word (una página por curso, con el diseño de las hojas del Excel 2026) y Excel con el formato de `data/Data 2026/HORARIO CURSOS 2026.xlsx` (salas de electivos, gimnasios, una hoja por curso y auditoría). |
| Docentes | **Descargar Distribución Horaria Docente** | PDF y Word con el formato de `data/Data 2026/DISTRIBUCIÓN HORARIA 2026.docx`: una tabla por departamento con profesor, cursos, n° de horas, asignatura y horas lectivas; jefaturas en celeste y English skills en verde. |

Los arma el servidor (`/api/exportar`), así que necesitan `servidor.py` o la página en Vercel. Con
`servidor.py` cada documento además queda guardado en `Outputs/Horarios/` o
`Outputs/Distribucion Horaria Docente/` (en la raíz del repositorio) con un nombre único que dice qué
horario es y cuándo se generó, para comparar instancias, por ejemplo
`Horarios_2027_Modelo_matematico_GUROBI_editada_20261108-215602.pdf`. En Vercel solo se descargan.
En el celular el botón PDF de un curso pasa a ser la primera opción del menú de descarga.

## Modo desarrollador

El botón `</>` de la barra superior activa el modo desarrollador para los dos horarios (se recuerda
entre visitas). Con el modo activo:

- **Auditoría** suma la sección *Función objetivo del horario*: f(x) = 1000 · H(x) calculada sobre la
  grilla con la misma definición que el motor (choques de docentes, asignatura repetida en el día,
  sala English skills y gimnasios), con el desglose por tipo y la lista de violaciones. El horario
  oficial 2026 da f(x) = 33.000 (30 choques de docentes y 3 repeticiones); el 2027, f(x) = 0.
- En **Cursos** y **Docentes**, las clases con conflictos quedan marcadas en rojo y su detalle explica
  qué violación las afecta.
- Aparece la pestaña **Edición**:

| Sección | Qué permite |
| :--- | :--- |
| **Docentes** | Agregar, renombrar, cambiar de departamento y quitar docentes. Al quitar uno se elige quién se queda con sus clases, jefaturas y electivos. Muestra la carga en grilla de cada docente frente a los 42 bloques de la semana. |
| **Asignación** | Por curso, quién dicta cada asignatura (dos docentes en la co-docencia) y el profesor/a jefe; la Orientación sigue a la jefatura. Las horas y jornadas no se editan. |
| **Electivos** | Nombre, sección, docente y sala de cada electivo de las 3 franjas de 3° y 4° medio; agregar o quitar electivos. No deja poner a un docente en dos electivos de la misma franja. El interruptor **Franjas de electivos fijas** decide si las franjas quedan en los bloques del Excel 2026 (encendido, como en la base) o si el solver elige sus 3 bloques dobles (apagado: días distintos y los mismos para A y B). |
| **Resolver** | Resuelve la instancia base o la editada con el método elegido: las metaheurísticas **búsqueda local iterada (ILS)**, **búsqueda tabú iterada (ITS)**, **recocido simulado (SA)**, **búsqueda de vecindario variable (VNS)**, **búsqueda adaptativa en vecindarios grandes (ALNS)** o **algoritmo genético (GA)**, que parten de la heurística constructiva voraz (cada una con sus parámetros), o el modelo matemático (**Gurobi** por defecto; también CP-SAT, HiGHS, SCIP o CBC). Explica qué hace cada método. Con el interruptor **Minimizar ventanas docentes** (también en Comparar), todos los métodos minimizan además las ventanas docentes, con el peso w<sub>V</sub> que se elija (ver más abajo); apagado, minimizan solo las violaciones duras. Con franjas móviles muestra los bloques que eligió el solver. Muestra f(x) inicial y final, tiempos por fase, convergencia y la auditoría, y permite **ver el resultado en el visualizador** (solo en esa pestaña del navegador; desde ahí se descargan sus documentos) o descargarlo con el formato de los datos de la página (luego `exportar_datos.py --importar` lo agrega como instancia de Configuración). En **Ejecuciones de esta sesión** (las de Resolver y las de Comparar) cada fila tiene **Ver en el visualizador**: el horario de cada ejecución queda guardado en el navegador (IndexedDB) mientras la pestaña esté abierta, así que se puede abrir cualquiera aunque se haya recargado la página. Si un horario no quedó guardado, el botón lo vuelve a calcular con la misma configuración y lo abre (con una instancia editada, solo si sigue igual); el botón **Resolver** junto al aviso *Vuelve a resolver…* hace lo mismo con el último resultado. |
| **Comparar** | Ejecuta los métodos elegidos con varias semillas y el mismo presupuesto (el modelo se repite tantas veces como semillas) y compara factibilidad, f(x) inicial y final, tiempo de ejecución (mediana, media ± desviación, hasta factible), pasos, ventanas y % de bloques dobles. Tiene su propio interruptor **Minimizar ventanas docentes**: encendido, la tabla destaca el método con menos ventanas (todos usan el tiempo máximo) y f(x) se grafica en escala logarítmica. Incluye gráficos de tiempos, función objetivo y convergencia, y descarga en CSV. |

**Minimizar ventanas docentes y su peso w<sub>V</sub>.** Con el interruptor encendido, todos los métodos minimizan
f(x) = 1000 · violaciones duras + w<sub>V</sub> · ventanas docentes. Las metaheurísticas lo hacen en dos fases: primero
la búsqueda de siempre hasta el primer horario sin violaciones duras (mismos pasos que con el interruptor apagado) y
después, con el tiempo que queda, bajan las ventanas; como f(x) = 0 exigiría cero ventanas, casi siempre usan todo el
tiempo máximo. El resultado muestra los pasos de cada fase y las ventanas con que partió la búsqueda. En el informe de
comparación (franjas fijas, semillas 1 a 10 con 30 s), el GA deja 31,1 ventanas en promedio, ALNS 35,4 y SA 42,6 (sin
el interruptor, unas 130); el modelo con CP-SAT y 16 hilos, 3,3 (con 1 hilo, 125). En las metaheurísticas el peso solo importa frente a las violaciones
duras, que ahí son penalizaciones: con w<sub>V</sub> = 1 una violación (1000) pesa más que todas las ventanas de un
horario y el resultado no cambia con otro peso mientras w<sub>V</sub> · ventanas < 1000.

En el modelo, con el interruptor apagado (w<sub>V</sub> = 0) solo se busca un horario que
cumpla las restricciones duras (su objetivo es constante), igual que las metaheurísticas, y Gurobi lo resuelve en
menos de un segundo. Encendido, el objetivo pasa a ser min w<sub>V</sub> · Σ v<sub>tdb</sub>, donde
v<sub>tdb</sub> = 1 si el docente t tiene libre el bloque b del día d entre dos de sus clases (una *ventana*, la misma
definición de la Auditoría). Las violaciones duras siguen siendo restricciones (no se cambian por menos ventanas), así
que el peso no compite con nada: **cualquier valor positivo lleva al mismo horario óptimo**, y solo escala el valor del
objetivo (w<sub>V</sub> = 10 informa 10 veces las ventanas). Lo que cambia es la dificultad: el modelo pasa de 6920 a 11 026
variables (1122 son las ventanas posibles v<sub>tdb</sub>; el resto, auxiliares) y de 3384 a 10 104 restricciones, y
deja de ser un problema de factibilidad para ser uno de optimización. Por ejemplo, con Gurobi y 90 s
(noviembre de 2026): w<sub>V</sub> = 0 da un horario factible en 0,6 s con 131 ventanas; w<sub>V</sub> = 1 llega a 19
ventanas y w<sub>V</sub> = 10 a 23 (230 / 10), las dos con cota inferior de 1 ventana y sin probar optimalidad (las
diferencias entre 19 y 23 vienen del camino de búsqueda, no del peso).

Los docentes, departamentos, salas y cursos se eligen con un selector emergente (fichas agrupadas,
búsqueda y teclado), como el menú *Horario de* de Cursos.

**Instancia base y cambios.** La instancia base es la de los datos 2026 con que se generó el horario
2027, y nunca se modifica: los cambios quedan aparte, guardados en el navegador. *Deshacer* revierte el
último cambio, *Volver a la base* descarta todos (también se puede deshacer) y Resolver y Comparar
permiten elegir **Base 2027** o **Editada** sin perder los cambios. La instancia editada se puede exportar
e importar como JSON. Editar no cambia los archivos de `datos/` ni los de `notebooks/`.

**Aviso de factibilidad.** Después de cada cambio, la página pregunta al solver (`/api/factibilidad`)
si todavía existe un horario sin violaciones duras. Si no existe, muestra el aviso *Con estos cambios no
se puede armar un horario factible*, cuántas violaciones son inevitables (f(x) mínima) y por qué: por
ejemplo, un docente con más bloques de clase que bloques libres en sus cursos, o los choques que no se
pueden evitar. Para eso usa el modelo matemático en modo elástico (`--elastico` en
`notebooks/modelo_matematico.py`), que tarda alrededor de 1 a 2 s.

### Servidor local del solver

Resolver y Comparar ejecutan el motor Python de `notebooks/horarios` (y Gurobi u OR-Tools para el
modelo), así que necesitan el servidor local o el de Vercel. Desde la carpeta del repositorio:

```bash
python "Prototipos/Prototipo 2/servidor.py" --abrir
```

Abre `http://localhost:8765` con la pestaña Edición. También funciona con la página abierta con doble
clic, siempre que el servidor esté corriendo (si el navegador bloquea la conexión, usa la dirección
del servidor). `--puerto 9000` cambia el puerto. El servidor solo acepta conexiones del propio equipo,
aplica la instancia editada sobre `DatosColegio` mientras dura cada resolución y la valida antes
(docentes existentes, co-docencia con dos docentes distintos, un docente por electivo en cada franja).

**Gurobi** se usa con `gurobipy` directamente (no a través de OR-Tools, que en algunos equipos cierra el
proceso al cargar Gurobi 13) y queda como solver por defecto cuando hay una licencia completa: la del
equipo (`gurobi.lic`) o una licencia WLS en variables de entorno (ver Vercel, abajo). Con solo la licencia
gratuita de `gurobipy` (hasta 2000 variables) no alcanza para el modelo, que tiene unas 7000, y la página
usa CP-SAT.

### Publicación en Vercel (con el solver en línea)

Vercel solo entrega archivos, así que el solver se publica como funciones de Python. El proyecto de
Vercel usa **esta carpeta** como *Root Directory* (`Prototipos/Prototipo 2`): la página se publica tal
cual, sin paso de build, y las funciones viven en `api/`.

| Archivo | Para qué |
| :--- | :--- |
| `vercel.json` | Configura las funciones (300 s máximo; sin datos ni archivos de la página en su paquete, salvo el escudo de los documentos). |
| `api/estado.py`, `api/instancia.py`, `api/resolver.py`, `api/factibilidad.py`, `api/exportar.py` | Las rutas de la API, con la misma lógica de `servidor.py` (`ManejadorVercel`). |
| `pyproject.toml` | Dependencias de las funciones: OR-Tools, gurobipy, openpyxl, python-docx, reportlab y Pillow (documentos) y el motor de `notebooks/`, instalado como paquete. |
| `../../notebooks/pyproject.toml` | Empaqueta el motor (`horarios`, `generador_horarios`, `modelo_matematico`). |

**Por qué el motor va como paquete:** durante el build Vercel tiene todo el repositorio, pero el
paquete de cada función solo incluye los archivos del Root Directory más las dependencias instaladas.
Por eso `pyproject.toml` instala el motor desde `../../notebooks` (con `uv`, el instalador de Vercel):
queda dentro de la función y siempre es el código del mismo commit. En local, `servidor.py` sigue
usando `notebooks/` directamente.

Configuración del proyecto en Vercel, una sola vez:

1. *Settings → Build and Deployment*: **Root Directory** `Prototipos/Prototipo 2`, **Framework Preset**
   *Other* y sin sobrescribir Build Command ni Output Directory. Mantén activada la opción *Include
   files outside the Root Directory in the Build Step* (viene así por defecto): el build necesita `notebooks/`.
2. *Settings → Functions*: **Fluid Compute** activado (permite funciones de hasta 300 s en el plan Hobby).
3. Para usar **Gurobi** en Vercel: abre tu `gurobi.lic` (en Windows, `notepad $HOME\gurobi.lic`; también
   se descarga desde el portal de Gurobi → *Licenses*), copia todo su contenido y pégalo en *Settings →
   Environment Variables* → *Add New*, en el campo *Key*: Vercel lo separa en `WLSACCESSID`, `WLSSECRET`
   y `LICENSEID` (las líneas con `#` se ignoran). También sirven con el prefijo `GRB_`. Son credenciales
   privadas: van solo en Vercel, **nunca** como archivo en el repositorio (es público y además esta
   carpeta se publica como sitio). Sin ellas, la página usa CP-SAT. Después de agregarlas, vuelve a desplegar.
4. Despliega y abre `https://<tu-proyecto>.vercel.app/api/estado`: debe mostrar un JSON con
   `"entorno":"vercel"` y, con la licencia, `"solver_defecto":"GUROBI"`. La pestaña Edición indicará
   *Solver en Vercel conectado* y la versión de Gurobi.

En Vercel cada ejecución se limita a 240 s, la primera llamada tarda unos segundos (arranque en frío) y
los tiempos son los de los servidores de Vercel, más lentos que un computador personal: para comparar
métodos, compáralos en el mismo entorno. La API acepta solo peticiones de la misma página.

Si el solver en línea no está disponible, la página publicada también puede usar el servidor de tu
computador, aceptando su dirección de forma explícita:

```bash
python "Prototipos/Prototipo 2/servidor.py" --origen https://<tu-proyecto>.vercel.app
```

El navegador pedirá permiso para que la página acceda a la red local (Chrome, Edge o Firefox; Safari
no lo permite desde una página https).

## Archivos

```text
Prototipo 2/
├── index.html               # Estructura de la página (menú de inicio + plataforma)
├── css/estilos.css          # Diseño (tema claro y oscuro, responsivo, impresión)
├── js/menu.js               # Menú de inicio y Configuración: elige el año y la instancia, y carga sus datos y app.js
├── js/app.js                # Lógica de las vistas y animaciones
├── js/desarrollador.js      # Modo desarrollador: pestaña Edición, solver, comparación y diagnóstico de f(x)
├── datos/horarios_2026.js   # Horario oficial 2026 (generado, no editar a mano)
├── datos/resumen_2026.js    # Resumen del 2026 para la tarjeta del menú
├── datos/instancias_2027.js # Catálogo de instancias generadas del 2027 (lo usa Configuración)
├── datos/instancias/        # Una instancia por archivo: horarios_2027_<id>.js (no editar a mano)
├── assets/escudo.png        # Escudo del colegio
├── exportar_datos.py        # Lee el Excel 2026, ejecuta el motor (instancias 2027) y exporta los datos
├── servidor.py              # Servidor local del modo desarrollador (página + API del solver y documentos)
├── api/                     # Funciones de Vercel: estado, instancia, resolver, factibilidad y exportar
├── pyproject.toml           # Dependencias de las funciones de Vercel (OR-Tools, Gurobi, documentos + motor)
└── vercel.json              # Configuración de las funciones de Vercel
```

Las animaciones usan [GSAP](https://gsap.com) desde cdnjs. Sin conexión a internet la página
funciona igual, pero sin animaciones y con tipografías del sistema en lugar de Archivo y
Atkinson Hyperlegible.
