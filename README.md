# Timetabling Colegio Madres Dominicas (MMDD)
### Herramienta de Apoyo Algorítmico para la Programación de Horarios Escolares — Año Escolar 2026

[![Universidad de Concepción](https://img.shields.io/badge/UdeC-Ingenier%C3%ADa%20Civil%20Industrial-003366?style=flat-square)](https://www.udec.cl)
[![Curso](https://img.shields.io/badge/Asignatura-Taller%20de%20Gesti%C3%B3n%20de%20Operaciones%20(TGOP)-A32638?style=flat-square)](#-créditos-y-equipo)
[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Estado-En%20Desarrollo%20/%20Calibraci%C3%B3n-2F7A54?style=flat-square)](#-metodología-de-solución)

Este repositorio contiene el desarrollo, formulación matemática, algoritmos de optimización (metaheurísticas) y plataforma de visualización para la **generación y programación automatizada de horarios semanales** del **Colegio Madres Dominicas** (Concepción, Chile). El modelo está parametrizado con los **datos oficiales del año escolar 2026** (`data/Data 2026`).

---

## 📋 Tabla de Contenidos
1. [Introducción y Contexto del Proyecto](#-introducción-y-contexto-del-proyecto)
2. [Fuentes de Datos y Cambios respecto de 2024](#-fuentes-de-datos-y-cambios-respecto-de-2024)
3. [Estructura de Cursos y Niveles](#-estructura-de-cursos-y-niveles)
4. [Parámetros del Sistema: Dotación Docente 2026](#-parámetros-del-sistema-dotación-docente-2026)
5. [Cargas Horarias Curriculares por Nivel](#-cargas-horarias-curriculares-por-nivel)
6. [Estructura de Bloques Horarios y Jornadas](#-estructura-de-bloques-horarios-y-jornadas)
7. [Formación Diferenciada: Franjas de Electivos](#-formación-diferenciada-franjas-de-electivos)
8. [Recintos Deportivos y Salas](#-recintos-deportivos-y-salas)
9. [Restricciones del Modelo de Optimización](#-restricciones-del-modelo-de-optimización)
10. [Supuestos e Inconsistencias de los Datos 2026](#-supuestos-e-inconsistencias-de-los-datos-2026)
11. [Arquitectura y Estructura del Repositorio](#-arquitectura-y-estructura-del-repositorio)
12. [Metodología de Solución](#-metodología-de-solución)
13. [Plataforma de Ejecución y Salidas Excel](#-plataforma-de-ejecución-y-salidas-excel)
14. [Créditos y Equipo](#-créditos-y-equipo)

---

## 🏫 Introducción y Contexto del Proyecto

El **Colegio Madres Dominicas** es un establecimiento educacional con más de 130 años de historia ubicado en Concepción, Chile, que imparte enseñanza desde preescolar hasta 4° año de enseñanza media con jornada escolar completa.

### La Problemática: School Timetabling Problem (STP)
Tradicionalmente, la construcción de la malla horaria escolar se realiza de manera **manual**, basándose en métodos de prueba y error sobre planillas de cálculo. Esta tarea enfrenta una complejidad combinatoria crítica debido a:
* **Heterogeneidad de jornadas:** Cada curso termina su jornada en bloques distintos según el día de la semana (incluso cursos paralelos A y B pueden diferir).
* **Recursos compartidos:** Profesores de asignaturas especializadas, gimnasios y salas de especialidad compartidos entre múltiples niveles.
* **Co-docencia:** Las horas de *English skills* y el bloque de Artes/Música de enseñanza media requieren **dos docentes en el mismo bloque**.
* **Electivos de formación diferenciada en 3° y 4° medio:** Los estudiantes de los cursos A y B se mezclan en secciones electivas simultáneas, obligando a coordinar bloques idénticos y sin solapamiento con el plan común.

### Objetivo General
Diseñar e implementar una **herramienta algorítmica basada en Python y metaheurísticas de optimización combinatoria** capaz de generar mallas horarias factibles, libres de colisiones y que optimicen la distribución de carga académica tanto para estudiantes como para docentes.

---

## 🗂️ Fuentes de Datos y Cambios respecto de 2024

El modelo se alimenta de dos documentos oficiales del colegio para el año 2026:

| Archivo | Contenido utilizado |
| :--- | :--- |
| `data/Data 2026/HORARIO CURSOS 2026.xlsx` | Bloques y horarios, jornada de cada curso, horas por asignatura, franjas de electivos, gimnasios, salas, bloqueos de pastoral y diseño de las planillas (incluido el escudo del colegio). |
| `data/Data 2026/DISTRIBUCIÓN HORARIA 2026.docx` | Dotación docente (37 docentes) y asignación profesor–curso–asignatura, jefaturas, *English skills*, intervención y ACLE. |

Los datos de 2024 (`data/Data 2024`) se conservan como referencia histórica. Principales cambios incorporados al modelo:

| Parámetro | 2024 | 2026 |
| :--- | :---: | :---: |
| Duración de los bloques | 45 min (bloques 6 a 10 de 40 min) | **45 min todos** |
| Fin de jornada (bloque 8) / lunes 3°–4° medio | 14:20 / 16:10 | **14:40 / 16:40** |
| Carga 1° a 4° básico | 36 h (Matemática 6 h) | **38 h (Matemática 8 h)** |
| Carga 5° básico | 37 h (Matemática 6 h) | **38 h (Matemática 7 h)** |
| Dotación docente | 46 registros (con duplicados en 5° y 6°) | **37 docentes** |
| *English skills* (2 docentes) | Implícito, sin marcar | **2° básico a 2° medio, 2 de las 6 h de inglés** |
| Electivos de 4° medio | Taller de Literatura | **Diseño y Arquitectura** (sale Taller de Literatura) |
| Uso de gimnasios | Mixto | **Gimnasio A: 5° básico–4° medio · Gimnasio B: 1°–4° básico y párvulos** |
| Salas registradas | 8 | **12** (se suman las salas de 3°A, 3°B, 4°A y 4°B) |

---

## 🎓 Estructura de Cursos y Niveles

El modelo programa formalmente **24 cursos regulares** (2 cursos paralelos, A y B, por cada nivel desde 1° básico hasta 4° medio):

| Ciclo Educativo | Niveles Comprendidos | N° Cursos por Nivel | Total Cursos |
| :--- | :--- | :---: | :---: |
| **Primer Ciclo Básico** | 1° Básico, 2° Básico, 3° Básico, 4° Básico | 2 (A y B) | **8 cursos** |
| **Segundo Ciclo Básico (Inicial)** | 5° Básico, 6° Básico | 2 (A y B) | **4 cursos** |
| **Segundo Ciclo Básico (Superior)** | 7° Básico, 8° Básico | 2 (A y B) | **4 cursos** |
| **Enseñanza Media (Inicial)** | 1° Medio, 2° Medio | 2 (A y B) | **4 cursos** |
| **Enseñanza Media (Diferenciada)** | 3° Medio, 4° Medio | 2 (A y B) | **4 cursos** |
| **Total Global del Modelo** | **1° Básico a 4° Medio** | **2 por nivel** | **24 cursos** |

> **Nota sobre Educación Parvularia:**
> El colegio cuenta además con **Prekínder A, Kínder A y Kínder B**. El motor programa únicamente su **Educación Física** (2 bloques simples semanales en días distintos, con *Ed. Física 2*), porque comparte docente y Gimnasio B con 1° a 4° básico. El resto de la jornada parvularia no forma parte del modelo.

---

## 👥 Parámetros del Sistema: Dotación Docente 2026

La planta docente de `DISTRIBUCIÓN HORARIA 2026.docx` contempla **37 docentes**, identificados por su área tal como en el documento oficial:

| Departamento | N° | Docentes | Cobertura y funciones |
| :--- | :---: | :--- | :--- |
| **Lenguaje y Filosofía** | 5 | `Lenguaje 1` a `Lenguaje 5` | Lenguaje de 5° básico a 4° medio; electivos *Lectura y Escritura Especializada* (3°) y *Participación y Argumentación en Democracia* (4°). `Lenguaje 5` dicta **Filosofía** en 3° y 4° medio. |
| **Matemática** | 4 | `Matemática 1` a `Matemática 4` | Matemática de 5° básico a 4° medio; electivos *Probabilidades y Estadística* (3°) y *Límites, Derivadas e Integrales* (4°). `Matemática 2` tiene además 24 h de intervención en media y 2 h de ACLE. |
| **Inglés** | 5 | `Inglés 1` a `Inglés 5` | Inglés de 1° básico a 4° medio y co-docencia de *English skills*. |
| **Historia** | 3 | `Historia 1` a `Historia 3` | Historia de 5° básico a 2° medio, Educación Ciudadana en 3° y 4° medio, electivos *Comprensión Histórica del Presente*, *Economía y Sociedad* (3°) y *Geografía, Territorio y Problemas Socioambientales* (4°). |
| **Ciencias y Religión** | 6 | `Química`, `Biología`, `C. Naturales y Religión`, `C. Naturales`, `Física`, `Religión` | Ciencias Naturales de 5° a 8° básico, Biología, Química y Física en media, Ciencias para la Ciudadanía, electivos de ciencias. `C. Naturales y Religión` combina Ciencias (7° y 8°A) con Religión de 7° básico a 4° medio; `Religión` dicta de 1° a 6° básico. |
| **Artes, Tecnología y Música** | 3 | `Artes y Tecnología 1`, `Artes y Tecnología 2`, `Música` | Los dos docentes mixtos se reparten Artes y Tecnología de 5° básico a 4° medio y el electivo *Diseño y Arquitectura* (4°A y 4°B); `Música` dicta de 5° básico a 4° medio. |
| **Educación Física** | 3 | `Ed. Física 1` a `Ed. Física 3` | Desde párvulos hasta 4° medio. |
| **Educación General Básica** | 8 | `Básica 1` a `Básica 8` | 1° a 4° básico: cada docente dicta Matemática **o** Lenguaje en los cursos A y B de un nivel, más C. Sociales, C. Naturales, Artes, Música y Orientación/Tecnología de su curso de jefatura. Siete de ellas tienen 6–7 h de intervención. |
| **Total** | **37** | | |

### Profesores Jefes 2026

| Curso | Jefatura | Curso | Jefatura | Curso | Jefatura |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1° Básico A | Básica 1 | 5° Básico A | Historia 2 | 1° Medio A | Química |
| 1° Básico B | Básica 2 | 5° Básico B | Inglés 1 | 1° Medio B | Inglés 5 |
| 2° Básico A | Básica 3 | 6° Básico A | Inglés 4 | 2° Medio A | Matemática 1 |
| 2° Básico B | Básica 4 | 6° Básico B | C. Naturales | 2° Medio B | Lenguaje 4 |
| 3° Básico A | Básica 5 | 7° Básico A | C. Naturales y Religión | 3° Medio A | Matemática 3 |
| 3° Básico B | Básica 6 | 7° Básico B | Inglés 3 | 3° Medio B | Lenguaje 1 |
| 4° Básico A | Básica 7 | 8° Básico A | Historia 1 | 4° Medio A | Lenguaje 3 |
| 4° Básico B | Básica 8 | 8° Básico B | Matemática 2 | 4° Medio B | Inglés 2 *(supuesto)* |

---

## 📚 Cargas Horarias Curriculares por Nivel

Cada curso cuenta con una exigencia semanal de horas pedagógicas (bloques de 45 minutos), validada con las tablas de horas de `HORARIO CURSOS 2026.xlsx`. La carga de cada curso coincide exactamente con su jornada, por lo que **no quedan bloques libres**.

> **English skills:** de 2° básico a 2° medio, **2 de las 6 horas de Inglés** se dictan con **dos docentes simultáneos** (marcadas en amarillo en las planillas). 1° básico y 3°–4° medio no tienen *English skills*.

### 1. Primer Ciclo Básico: 1°, 2°, 3° y 4° Básico
> **Carga Semanal Total:** 38 horas pedagógicas

* **Lenguaje y Comunicación:** 8 horas
* **Educación Matemática:** 8 horas *(sube desde 6 h en 2024)*
* **Idioma Extranjero Inglés:** 6 horas *(2° a 4°: 4 h + 2 h de English skills)*
* **Ciencias Sociales / Historia:** 3 horas
* **Ciencias Naturales:** 3 horas
* **Artes Visuales:** 2 horas
* **Música:** 2 horas
* **Educación Física y Salud:** 3 horas
* **Religión:** 2 horas
* **Orientación y Tecnología (Integrada):** 1 hora *(bloque `ORIEN/TEC.` a cargo del profesor/a jefe; equivale a 0,5 h de Orientación + 0,5 h de Tecnología)*

### 2. Segundo Ciclo Básico: 5° y 6° Básico
> **Carga Semanal Total:** 38 horas en 5° básico · 37 horas en 6° básico

* **Lenguaje y Comunicación:** 6 horas
* **Educación Matemática:** 7 horas en 5° básico · 6 horas en 6° básico
* **Idioma Extranjero Inglés:** 6 horas (4 h + 2 h de English skills)
* **Historia, Geografía y Ciencias Sociales:** 4 horas
* **Ciencias Naturales:** 4 horas
* **Educación Tecnológica:** 2 horas
* **Artes Visuales:** 2 horas
* **Música:** 2 horas
* **Educación Física y Salud:** 2 horas
* **Orientación:** 1 hora
* **Religión:** 2 horas

### 3. Segundo Ciclo Básico Superior: 7° y 8° Básico
> **Carga Semanal Total:** 37 horas pedagógicas

* **Lenguaje y Comunicación:** 6 horas
* **Educación Matemática:** 6 horas
* **Idioma Extranjero Inglés:** 6 horas (4 h + 2 h de English skills)
* **Historia, Geografía y Ciencias Sociales:** 4 horas
* **Ciencias Naturales:** 4 horas
* **Física:** 1 hora
* **Educación Tecnológica:** 1 hora
* **Artes Visuales:** 2 horas
* **Música:** 2 horas
* **Educación Física y Salud:** 2 horas
* **Orientación:** 1 hora
* **Religión:** 2 horas

### 4. Enseñanza Media Inicial: 1° y 2° Medio
> **Carga Semanal Total:** 40 horas pedagógicas

* **Lenguaje y Comunicación:** 6 horas
* **Educación Matemática:** 7 horas
* **Idioma Extranjero Inglés:** 6 horas (4 h + 2 h de English skills)
* **Historia, Geografía y Ciencias Sociales:** 4 horas
* **Biología:** 4 horas
* **Química:** 2 horas
* **Física:** 2 horas
* **Educación Tecnológica:** 2 horas
* **Artes Visuales / Música:** 2 horas *(bloque `ARTES-MÚSICA`: el curso se divide y ambos docentes dictan en simultáneo)*
* **Educación Física y Salud:** 2 horas
* **Orientación:** 1 hora
* **Religión:** 2 horas

### 5. Enseñanza Media Superior: 3° y 4° Medio
> **Carga Semanal Total:** 42 horas pedagógicas (24 horas Plan Común + 18 horas de Formación Diferenciada)

**Plan Común (24 horas pedagógicas):** Lenguaje 3, Matemática 3, Inglés 4, Educación Ciudadana 2, Ciencias para la Ciudadanía 2, Filosofía 2, Física 1, Artes Visuales / Música 2 *(co-docencia)*, Educación Física 2, Orientación 1 y Religión 2.

**Formación Diferenciada (18 horas pedagógicas):** 3 franjas de 6 horas, cada una con varios electivos dictados en paralelo (ver sección siguiente).

---

## ⏱️ Estructura de Bloques Horarios y Jornadas

Todos los bloques duran **45 minutos**. Los bloques dobles (90 minutos) se forman con los pares 1-2, 3-4, 5-6, 7-8 y 9-10, que nunca cruzan un recreo:

| Bloque | Horario | | Bloque | Horario |
| :---: | :---: | :---: | :---: | :---: |
| 1 | 08:00 - 08:45 | | 6 | 12:15 - 13:00 |
| 2 | 08:45 - 09:30 | | *Recreo* | *13:00 - 13:10* |
| *Recreo* | *09:30 - 09:45* | | 7 | 13:10 - 13:55 |
| 3 | 09:45 - 10:30 | | 8 | 13:55 - 14:40 |
| 4 | 10:30 - 11:15 | | *Colación* | *14:40 - 15:10* |
| *Recreo* | *11:15 - 11:30* | | 9 | 15:10 - 15:55 |
| 5 | 11:30 - 12:15 | | 10 | 15:55 - 16:40 |

Jornada de cada curso (último bloque lectivo de cada día), según las mallas 2026:

| Curso | Lunes | Martes | Miércoles | Jueves | Viernes | Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1° a 4° Básico** (A y B) | 1–8 | 1–8 | 1–7 | 1–8 | 1–7 | **38** |
| **5° Básico A** | 1–8 | 1–8 | 1–8 | 1–6 | 1–8 | **38** |
| **5° Básico B** | 1–8 | 1–8 | 1–8 | 1–8 | 1–6 | **38** |
| **6° y 7° Básico** (A y B) | 1–8 | 1–8 | 1–7 | 1–8 | 1–6 | **37** |
| **8° Básico A** | 1–6 | 1–8 | 1–7 | 1–8 | 1–8 | **37** |
| **8° Básico B** | 1–8 | 1–8 | 1–7 | 1–8 | 1–6 | **37** |
| **1° y 2° Medio** | 1–8 | 1–8 | 1–8 | 1–8 | 1–8 | **40** |
| **3° y 4° Medio** | 1–10 *(tarde)* | 1–8 | 1–8 | 1–8 | 1–8 | **42** |
| **Párvulos** *(supuesto, solo Ed. Física)* | 1–6 | 1–6 | 1–6 | 1–6 | 1–6 | 2 |

> Los bloques 9 y 10 (posteriores a la colación) se usan **solo los lunes en 3° y 4° medio**.

---

## 🎯 Formación Diferenciada: Franjas de Electivos

Las 18 horas de electivos de cada nivel se organizan en **3 franjas institucionales de 6 horas** (3 periodos dobles), fijas según la grilla oficial 2026 y compartidas por los cursos A y B. En cada franja se dicta un electivo propio de la franja y tres electivos que rotan en 3 secciones (S.1, S.2 y S.3). Las franjas de 3° y 4° medio nunca se superponen, por lo que un mismo docente puede dictar en ambos niveles.

### 3° Medio

| Franja | Periodos dobles | Electivos (docente → sala) |
| :---: | :--- | :--- |
| **1** | Lun 3-4 · Mar 7-8 · Jue 5-6 | Comprensión Histórica del Presente 3AB (Historia 3 → Sala 3°A) · Lectura y Escritura S.1 (Lenguaje 1 → Sala 3°B) · Química S.1 (Química → Electivo 2) · Economía S.1 (Historia 1 → Electivo 3) |
| **2** | Lun 7-8 · Mié 1-2 · Jue 3-4 | Probabilidades y Estadística 3AB (Matemática 1 → Sala 3°A) · Lectura y Escritura S.2 (Lenguaje 1 → Sala 3°B) · Química S.2 (Química → Electivo 2) · Economía S.2 (Historia 1 → Electivo 3) |
| **3** | Mar 5-6 · Mié 3-4 · Jue 7-8 | Biología Celular y Molecular 3AB (Biología → Sala 3°A) · Lectura y Escritura S.3 (Lenguaje 4 → Sala 3°B) · Química S.3 (Química → Electivo 2) · Economía S.3 (Historia 2 → Electivo 3) |

### 4° Medio

| Franja | Periodos dobles | Electivos (docente → sala) |
| :---: | :--- | :--- |
| **1** | Mar 1-2 · Mié 7-8 · Vie 1-2 | Diseño y Arquitectura 4A (Artes y Tecnología 1 → Sala 4°A) y 4B (Artes y Tecnología 2 → Sala 4°B) · Límites S.1 (Matemática 3 → Electivo 2) · Participación y Argumentación S.1 (Lenguaje 1 → Sala de Tecnología) · Geografía S.1 (Historia 3 → Electivo 3) |
| **2** | Mar 3-4 · Mié 5-6 · Vie 3-4 | Biología de los Ecosistemas 4A (Biología → Sala 4°A) y 4B (C. Naturales → Electivo 3) · Límites S.2 (Matemática 1 → Electivo 2) · Participación y Argumentación S.2 (Lenguaje 1 → Sala de Tecnología) · Geografía S.2 (Historia 3 → Sala 4°B) |
| **3** | Lun 1-2 · Jue 1-2 · Vie 5-6 | Ciencias para la Salud 4AB (C. Naturales → Sala 4°B) · Límites S.3 (Matemática 1 → Electivo 2) · Participación y Argumentación S.3 (Lenguaje 2 → Sala 4°A) · Geografía S.3 (Historia 3 → Electivo 3) |

---

## 🏟️ Recintos Deportivos y Salas

* **Recintos deportivos (un curso por bloque en cada uno; no hay recinto de desborde):**
  * **Gimnasio A:** Educación Física de 5° básico a 4° medio.
  * **Gimnasio B:** Educación Física de 1° a 4° básico y párvulos.
* **Salas registradas (12):** *Electivo 1* (English skills, un curso por bloque), *Electivo 2*, *Electivo 3*, *Sala de Tecnología*, *Sala Padre Cueto*, *Sala Madre Pilar*, *Sala de Artes* (Artes de media), *Sala de Música* (Música de 5° básico a 4° medio) y las salas de *3°A, 3°B, 4°A y 4°B* para electivos.
* **Bloqueos de pastoral:** Sala de Tecnología, Electivos 2 y 3, Sala Padre Cueto, Sala Madre Pilar, Sala de Artes y párvulos tienen franjas reservadas (principalmente colación y bloques 9-10 de martes y jueves; además martes 1-2 y jueves 1-4 en Madre Pilar y jueves 7-8 en Padre Cueto).

---

## 🔒 Restricciones del Modelo de Optimización

El problema de asignación diferencia estrictamente entre restricciones duras (factibilidad) y blandas (calidad de servicio). Todas las restricciones duras se verifican de forma independiente en la auditoría (`ValidadorRestricciones`).

### 1. Restricciones Duras (Hard Constraints)
Deben cumplirse en el 100% de los casos para que un horario sea considerado factible:

1. **Asignación docente oficial:** Cada asignatura de cada curso la dicta el docente indicado en `DISTRIBUCIÓN HORARIA 2026.docx` (ver tabla de dotación).
2. **No Solapamiento Docente (Clash-Free Teacher):** Un docente no puede atender más de un curso o grupo en un mismo bloque. En las lecciones con co-docencia, todos los docentes involucrados deben estar libres; un electivo compartido por A y B cuenta como un solo grupo.
3. **Ocupación Única y Jornada Completa:** Cada curso recibe exactamente una actividad por bloque de su jornada, sin huecos y sin bloques fuera de ella.
4. **Cumplimiento Estricto de Cargas Horarias:** Las horas asignadas por asignatura coinciden exactamente con la malla (38 h en 1°–5° básico, 37 h en 6°–8° básico, 40 h en 1°–2° medio y 42 h en 3°–4° medio).
5. **Orientación y Jefatura:** La Orientación (y el bloque `ORIEN/TEC.` de 1° a 4° básico) está a cargo del profesor/a jefe de cada curso.
6. **Franjas de Electivos Sincronizadas (3° y 4° Medio):** Las 3 franjas de cada nivel ocupan bloques idénticos en las secciones A y B, sin choques con el plan común.
7. **Recintos Deportivos:** Un curso por gimnasio y bloque; cada curso usa el gimnasio de su ciclo (Gimnasio A o B).
8. **English skills:** Se dicta con sus dos docentes simultáneos, en la sala *Electivo 1*, que admite un curso por bloque.
9. **Una Sesión Diaria por Asignatura:** Ninguna asignatura se reparte en dos sesiones el mismo día (las English skills cuentan como Inglés).
10. **Bloques Pedagógicos Dobles:** Las asignaturas se programan en pares de 90 minutos dentro de un par pedagógico; solo las horas impares (p. ej. 3 h de Ciencias Naturales o 7 h de Matemática) agregan un bloque simple en otro día. Las troncales (Matemática, Lenguaje y Ciencias) nunca quedan partidas en el mismo día.
11. **Bloqueos de Pastoral:** Ninguna actividad programada ocupa una sala en una franja reservada para pastoral.

### 2. Restricciones Blandas / Criterios de Calidad (Soft Constraints)
* **Porcentaje de bloques dobles y ventanas docentes** *(medidos en la auditoría)*: proporción de horas en pares de 90 minutos y bloques libres intermedios en la jornada de cada docente.
* **Ventanas docentes en la optimización (opcional):** con `--peso-ventanas` > 0 (o el interruptor **Minimizar ventanas docentes** del Prototipo 2) todos los métodos minimizan además las ventanas docentes (ver "Función objetivo").
* **Pendiente de incorporar a la optimización:** distribuir las asignaturas de alta carga cognitiva a lo largo de la semana y balancear la carga diaria de cada curso.

---

## ⚠️ Supuestos e Inconsistencias de los Datos 2026

Los documentos oficiales contienen algunas inconsistencias. El modelo adopta los siguientes supuestos, que conviene **confirmar con el colegio**:

| Situación en los datos | Supuesto adoptado |
| :--- | :--- |
| `Matemática 4` aparece dos veces con "7A" y 7° básico B queda sin profesor de Matemática. | La segunda fila corresponde a **7° básico B**. |
| `Biología` aparece dos veces con "1A" y 1° medio B queda sin profesor de Biología. | La segunda fila corresponde a **1° medio B**. |
| La jefatura de 4° medio A está asignada a `Lenguaje 3` y a `Inglés 2`; 4° medio B no tiene jefatura. | 4°A → `Lenguaje 3`; **4°B → `Inglés 2`**. |
| `Lenguaje 4` figura con "3A-B s. 2" en Lectura y Escritura, sección que ya dicta `Lenguaje 1`. | Corresponde a la **sección 3**. |
| La fila "ACLE 2 h" no indica docente. | Pertenece a `Matemática 2` (su total declarado es 39 h). |
| La hoja de 8° básico B no marca las English skills en amarillo. | Se modelan igual que en el resto de los cursos, según el documento de distribución. |
| La jornada de párvulos no figura en los datos. | Su Educación Física se programa entre los bloques 1 y 6. |
| Las horas de intervención (básica y media) y ACLE no tienen curso ni horario definidos. | Se informan en la distribución docente, pero **no se programan** en la grilla. |

---

## 📁 Arquitectura y Estructura del Repositorio

```text
Horarios-MMDD/
├── data/
│   ├── Data 2024/                              # Datos históricos (referencia)
│   │   ├── HORARIO CURSOS (1).xlsx
│   │   └── PROPUESTA HORARIA_MATIAS (1).xls
│   └── Data 2026/                              # Datos oficiales vigentes del modelo
│       ├── HORARIO CURSOS 2026.xlsx            # Mallas, jornadas, electivos, gimnasios, salas y diseño
│       └── DISTRIBUCIÓN HORARIA 2026.docx      # Dotación docente y asignación profesor-curso
├── notebooks/                                  # Código Python (guía de cada archivo en notebooks/README.md)
│   ├── generador_horarios.py                   # Punto de entrada: genera el horario, Excel y consola
│   ├── comparar_metaheuristicas.py             # Compara horarios y tiempos de las metaheurísticas
│   ├── modelo_matematico.py                    # Modelo de programación entera (OR-Tools: CP-SAT, SCIP...)
│   ├── horarios/                               # Paquete con el código del motor, por fases
│   │   ├── datos.py                            # 1. DatosColegio: parámetros y mallas 2026
│   │   ├── modelo.py                           # 2. ModeloHorario: sesiones y función objetivo (costo incremental)
│   │   ├── heuristicas/                        # 3. Heurística constructiva
│   │   │   └── construccion_voraz.py           #    Construcción voraz: solución inicial
│   │   ├── mejora.py                           # 4. Clase base de las metaheurísticas y medición de tiempos
│   │   ├── metaheuristicas/                    # 4. Metaheurísticas de mejora (una por archivo)
│   │   │   ├── vecindario.py                   #    Vecindario, evaluación y perturbación comunes
│   │   │   ├── busqueda_local_iterada.py       #    Búsqueda local iterada (ILS)
│   │   │   ├── busqueda_tabu_iterada.py        #    Búsqueda tabú iterada (ITS, por defecto)
│   │   │   ├── recocido_simulado.py            #    Recocido simulado (SA)
│   │   │   ├── busqueda_vecindario_variable.py #    Búsqueda de vecindario variable (VNS)
│   │   │   ├── busqueda_adaptativa_vecindario_grande.py  # Vecindarios grandes adaptativa (ALNS)
│   │   │   └── algoritmo_genetico.py           #    Algoritmo genético (GA)
│   │   ├── motor.py                            # 5. MotorHorarios: encadena las fases y mide tiempos
│   │   └── salidas/                            # 6. Trabajo sobre el horario ya generado
│   │       ├── horario.py                      #    HorarioEscolar: estructura del horario final
│   │       ├── validador.py                    #    ValidadorRestricciones: auditoría de restricciones
│   │       ├── exportador_excel.py             #    ExportadorExcel: libros .xlsx con el diseño oficial
│   │       └── menu.py                         #    MenuInteractivo: consola
│   └── Outputs Excel/                          # Libros generados automáticamente
│       ├── Horario_Cursos_MMDD.xlsx            # Mismo formato que HORARIO CURSOS 2026.xlsx
│       └── Horarios_Docentes_Colegio_MMDD.xlsx # Distribución horaria y grilla de cada docente
├── papers/                                     # Bibliografía de timetabling
├── Actas/                                      # Actas y planificación del grupo
├── Presentacion de avance/                     # Documentación de entregas académicas
├── tgop_syllabus.pdf · tgop_informes.pdf       # Documentos de la asignatura
└── README.md                                   # Documentación integral del repositorio
```

---

## 🔬 Metodología de Solución

El proyecto avanza a través de 5 etapas estructuradas:

```mermaid
flowchart LR
    A["1. Recolección y Consolidación"] --> B["2. Formalización de Reglas"]
    B --> C["3. Diseño y Codificación en Python"]
    C --> D["4. Calibración y Ajuste Metaheurístico"]
    D --> E["5. Validación y Despliegue Web"]
```

1. **Recolección y Consolidación:** Verificación y cruce de datos oficiales con la contraparte del colegio (dotación definitiva, electivos y disponibilidad).
2. **Formalización de Reglas:** Modelamiento formal del problema de programación entera / optimización combinatoria.
3. **Diseño y Codificación:** Implementación en Python de una heurística constructiva y de seis metaheurísticas de mejora: Búsqueda Local Iterada (ILS), Búsqueda Tabú Iterada (ITS), Recocido Simulado (SA), Búsqueda de Vecindario Variable (VNS), Búsqueda Adaptativa en Vecindarios Grandes (ALNS) y Algoritmo Genético (GA).
4. **Calibración y Ajuste:** Afinamiento de parámetros computacionales y ponderaciones de la función de aptitud frente a la escala combinatoria real.
5. **Validación y Despliegue:** Contraste de horarios generados versus horarios manuales históricos y despliegue en la plataforma web interactiva.

### Motor actual (`MotorHorarios`)
Cada fase está en su propio módulo de `notebooks/horarios/`: el modelo de sesiones en `modelo.py`, la heurística constructiva en `heuristicas/`, las metaheurísticas de mejora en `metaheuristicas/` (una por archivo, con su vecindario común en `vecindario.py`) y la auditoría, los Excel y la consola en `salidas/`. La guía de cada archivo está en [`notebooks/README.md`](notebooks/README.md).

1. **Modelo de sesiones:** cada asignatura se descompone en sesiones dobles (90 min, siempre dentro de un par pedagógico) y, si sus horas son impares, una sesión simple. Las franjas de electivos se fijan primero y se comparten entre A y B.
2. **Construcción voraz:** se ubican primero las sesiones dobles y luego las simples, de la más restringida (co-docencia, docentes con mayor carga, Educación Física) a la menos restringida, en la posición de menor costo.
3. **Metaheurística de mejora: ILS, ITS (por defecto), SA, VNS, ALNS o GA.** Todas usan los mismos movimientos (intercambios de sesiones dentro de un curso) y la misma $f(x)$ (con o sin ventanas docentes, ver "Función objetivo"). ILS e ITS repiten el ciclo *búsqueda local → perturbación (k intercambios al azar) → aceptación (la nueva solución reemplaza a la actual si no es peor)* hasta $f(x) = 0$ o el límite de tiempo. Usan el mismo vecindario: todos los intercambios dentro del curso (par por par o bloque por bloque, lo que mantiene la jornada completa) de las sesiones que participan en alguna violación. Se evalúa completo en cada paso. Solo cambia la búsqueda local:
   * **ILS:** descenso de mayor pendiente; aplica el mejor intercambio mientras baje $f(x)$, con algunos movimientos laterales, y se detiene en el primer óptimo local.
   * **ITS:** búsqueda tabú; aplica el mejor intercambio admisible aunque empeore $f(x)$, con lista tabú de permanencia aleatoria y criterio de aspiración, hasta varios pasos sin mejora.
   * **SA (recocido simulado):** en cada paso prueba un intercambio al azar de una sesión en conflicto y lo acepta si no empeora $f(x)$ o, si empeora en $\Delta$, con probabilidad $e^{-\Delta/T}$; la temperatura baja de forma geométrica y se recalienta al llegar al mínimo.
   * **VNS (vecindario variable):** el descenso de ILS con una agitación de $k$ · 2 intercambios al azar; si no mejora, $k + 1$ (hasta $k_{máx} = 10$); si mejora, $k = 1$.
   * **ALNS (vecindarios grandes adaptativa):** destruye (retira 8 sesiones de 2 cursos: al azar, en conflicto o de un docente con choques) y repara (voraz o *regret*), con operadores elegidos por una ruleta que aprende cuáles funcionan mejor y aceptación de recocido simulado.
   * **GA (algoritmo genético):** población de 15 construcciones voraces, torneo, cruce uniforme por curso (el hijo hereda la semana completa de cada curso de uno de sus padres), mutación, mejora local de cada hijo (100 intercambios al azar que no empeoran; con 0 es un GA puro) y reemplazo del peor.

Hasta noviembre de 2026 la mejora usaba la heurística Min-Conflicts (una sesión en conflicto al azar por paso) con tabú, ruido y reinicios. Con ese método se generaron las instancias 2027 del 6 de octubre y del 3 de noviembre, que el Prototipo 2 sigue mostrando.

#### Heurísticas y metaheurísticas identificadas

| Archivo (`notebooks/horarios/`) | Tipo | Técnica |
| :--- | :--- | :--- |
| `heuristicas/construccion_voraz.py` | Heurística constructiva | Ubica cada sesión, de la más a la menos restringida, en la posición de menor costo. Genera la solución inicial. |
| `metaheuristicas/vecindario.py` | Operadores comunes | Vecindario $N(x)$ (intercambios de las sesiones en conflicto), evaluación incremental, mejor movimiento y perturbación. |
| `metaheuristicas/busqueda_local_iterada.py` | Metaheurística | **ILS** (Lourenço et al., 2003): descenso de mayor pendiente + perturbación + aceptación "mejor o igual". |
| `metaheuristicas/busqueda_tabu_iterada.py` | Metaheurística (por defecto) | **ITS** (Misevicius, 2005): búsqueda tabú (lista tabú + aspiración) + perturbación + aceptación "mejor o igual". |
| `metaheuristicas/recocido_simulado.py` | Metaheurística | **SA** (Kirkpatrick et al., 1983): intercambio al azar + criterio de Metropolis + enfriamiento geométrico con recalentamiento. |
| `metaheuristicas/busqueda_vecindario_variable.py` | Metaheurística | **VNS** básica (Mladenović y Hansen, 1997): agitación en $N_k$ + descenso + cambio de vecindario. |
| `metaheuristicas/busqueda_adaptativa_vecindario_grande.py` | Metaheurística | **ALNS** (Ropke y Pisinger, 2006): destrucción y reparación con pesos adaptativos + aceptación de SA. |
| `metaheuristicas/algoritmo_genetico.py` | Metaheurística | **GA** de estado estacionario (Holland, 1975): torneo + cruce por curso + mutación + mejora local + reemplazo del peor. |

#### Función objetivo
Todos los métodos minimizan la misma función, calculada de forma incremental en `modelo.py`:

$$f(x) = 1000 \cdot H(x) + w_V \cdot V(x)$$

* $H(x)$: violaciones duras (choques de docentes, asignatura repetida en el día, sala de English skills sobre su capacidad y más de un curso de Educación Física en el mismo gimnasio).
* $V(x)$: ventanas docentes (bloques libres entre la primera y la última clase de cada docente cada día, la misma definición de la auditoría y del modelo matemático). Solo cuentan si $w_V$ (`--peso-ventanas`) es mayor que 0; por defecto es 0.
* Con $w_V = 0$, $f(x) = 0$ es un horario factible. Las demás restricciones (cargas, jornada completa, bloques dobles, electivos y jefaturas) se cumplen por construcción.
* Con $w_V > 0$: en las metaheurísticas las reglas duras son penalizaciones, así que el peso decide cuántas ventanas "vale" una violación dura. Con $w_V = 1$ una violación (1000) pesa más que todas las ventanas de un horario, y minimizar $f(x)$ equivale a minimizar primero $H$ y después $V$. Por eso las metaheurísticas buscan en **dos fases** (`mejora.py`): primero la misma búsqueda de siempre, solo con $1000 \cdot H$, hasta el primer horario factible (mismos pasos que sin ventanas), y después, con el tiempo que queda, $f(x)$ completa. Con las ventanas desde el principio, los intercambios que no cambian $H$ (los que la búsqueda usa para cruzar mesetas) subían o bajaban una ventana: en la prueba, ILS y VNS dejaron de llegar a un horario factible en 30 s. SA y ALNS miden su temperatura en unidades de $f(x)$, así que en la fase 2 la reescalan por $w_V / 1000$. Como $f(x) = 0$ exigiría cero ventanas, con $w_V > 0$ la búsqueda casi siempre usa todo el tiempo máximo.

#### Modelo matemático (`notebooks/modelo_matematico.py`)
Formulación de programación lineal entera del mismo problema y con la misma instancia: variables binarias $y_{lp}$ (sesión doble de la lección $l$ en el par $p$) y $z_{lx}$ (sesión simple en la celda $x$), restricciones duras como restricciones y objetivo $\min\, w_V \sum v_{tdb}$ (ventanas docentes, opcional; con $w_V = 0$ solo busca un horario factible). La formulación completa está en el encabezado del archivo. Se resuelve con OR-Tools; la solución se vuelve a evaluar con la función objetivo de las metaheurísticas y con `ValidadorRestricciones`.

| Solver (4 núcleos) | Resultado ($w_V = 0$) | Tiempo |
| :--- | :---: | :---: |
| CP-SAT (por defecto) | factible | ≈ 0,4 s (≈ 0,8 s con `--hilos 1`) |
| HiGHS | factible | ≈ 0,4 s |
| SCIP | factible | ≈ 46 s |

Con `--peso-ventanas 1 --tiempo-max 120`, CP-SAT encuentra un horario con **2 ventanas docentes** (cota inferior 1, sin probar optimalidad), contra 107–145 de los horarios de las metaheurísticas sin ventanas en $f(x)$ y 26–104 con `--peso-ventanas 1` y 30 s (ver "Comparar metaheurísticas"). Con Gurobi (19-11-2026): sin ventanas da un horario factible en 0,6 s (131 ventanas); con `--peso-ventanas 1 --tiempo-max 90` llega a 19 ventanas, y con `--peso-ventanas 10` a 23 (objetivo 230), las dos con cota inferior de 1 ventana. Con 30 s llega a 40 ventanas. Como las restricciones duras son restricciones, el objetivo es solo $w_V \sum v$: multiplicarlo por un número positivo no cambia qué horario tiene menos ventanas, así que cualquier $w_V > 0$ tiene el mismo óptimo. La diferencia entre 19 y 23 viene del camino de búsqueda (ninguno de los dos es óptimo), no del peso. En las metaheurísticas, en cambio, el peso sí podría cambiar el resultado, porque compite con las violaciones duras (que ahí son penalizaciones); con $w_V \cdot V < 1000$ tampoco cambia.

---

## 📊 Plataforma de Ejecución y Salidas Excel

### Requisitos e instrucciones
* Python 3.9 o superior.
* `openpyxl` para generar los Excel y `Pillow` para insertar el escudo del colegio (si falta Pillow, las hojas se generan sin escudo).

```bash
pip install openpyxl pillow
pip install ortools        # solo para notebooks/modelo_matematico.py
```

```bash
python notebooks/generador_horarios.py
```

Opciones de línea de comandos (los Excel se generan siempre al iniciar):

| Opción | Descripción |
| :--- | :--- |
| *(sin opciones)* | Menú interactivo en consola. |
| `--export` | Genera los Excel y termina. |
| `--audit` | Muestra la auditoría de restricciones. |
| `--curso "3° MEDIO A"` | Muestra el horario de un curso. |
| `--docente "Inglés 1"` | Muestra el horario de un docente. |
| `--seed N` | Cambia la semilla del generador (por defecto 3). |
| `--metaheuristica NOMBRE` | Metaheurística de mejora: `its` (búsqueda tabú iterada, por defecto), `ils` (búsqueda local iterada), `sa` (recocido simulado), `vns` (vecindario variable), `alns` (vecindarios grandes adaptativa) o `ga` (algoritmo genético). |
| `--tiempo-max S` | Límite de segundos de la búsqueda (por defecto, sin límite; 30 s con `--peso-ventanas`). |
| `--peso-ventanas W` | Agrega las ventanas docentes a la función objetivo: $f(x) = 1000 \cdot H + W \cdot V$ (por defecto 0, sin ventanas). |

### Comparar metaheurísticas
`comparar_metaheuristicas.py` ejecuta las metaheurísticas (por defecto, las seis) con varias semillas (por defecto 1 a 10) y el mismo presupuesto (por defecto 30 s por búsqueda). Para cada semilla todas parten de la misma solución inicial (la de la heurística constructiva) y usan los mismos movimientos. No genera Excel.

```bash
python notebooks/comparar_metaheuristicas.py
python notebooks/comparar_metaheuristicas.py --semillas 1 2 3 4 5 --tiempo-max 10 --csv resultados.csv
python notebooks/comparar_metaheuristicas.py --convergencia convergencia.csv   # curvas costo vs. tiempo
python notebooks/comparar_metaheuristicas.py --peso-ventanas 1 --csv ventanas.csv   # + ventanas docentes en f(x)
```

Por ejecución informa si el horario quedó factible, el costo final $f(x)$, los pasos (movimientos aplicados), las iteraciones (perturbaciones, agitaciones, recalentamientos, destrucciones o hijos, según el método), el **tiempo de búsqueda**, el **tiempo hasta la primera solución factible**, el tiempo hasta la mejor solución y los indicadores de la auditoría (ventanas docentes y % de bloques dobles). El resumen ordena los métodos por % de ejecuciones factibles, costo final medio y mediana del tiempo hasta factible. El tiempo se mide en la clase base (`mejora.py`), igual para todos los métodos.

Resultados de referencia (19-11-2026; semillas 1 a 10, límite de 30 s, un núcleo; CSV en `notebooks/resultados/comparacion_metaheuristicas_2026-11-19.csv`; la comparación anterior de ILS e ITS, del 11-11-2026, está en `comparacion_ils_its_2026-11-11.csv`):

| Método | Factibles | Mediana de búsqueda | Media ± desv. | Peor caso | Pasos prom. | Ventanas prom. |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **SA** (recocido simulado) | 10 / 10 | 0,23 s | 0,26 ± 0,07 s | 0,39 s | 2 466 | 126,9 |
| **GA** (algoritmo genético) | 10 / 10 | 1,16 s | 1,33 ± 0,55 s | 2,75 s | 272 hijos | 123,5 |
| **ITS** (búsqueda tabú iterada) | 10 / 10 | 1,28 s | 1,76 ± 1,19 s | 4,90 s | 234 | 125,9 |
| **ALNS** (vecindarios grandes adaptativa) | 10 / 10 | 4,87 s | 6,31 ± 5,51 s | 21,1 s | 2 484 destrucciones | 130,2 |
| **VNS** (vecindario variable) | 10 / 10 | 6,17 s | 7,99 ± 7,74 s | 29,4 s | 1 305 | 132,8 |
| **ILS** (búsqueda local iterada) | 10 / 10 | 8,58 s | 9,57 ± 5,22 s | 20,6 s | 1 400 | 132,2 |

Para cada semilla todas parten de la misma solución inicial de la heurística constructiva (53 a 67 violaciones duras) y todas llegan a $f(x) = 0$. **SA** fue la más rápida en las 10 semillas: cada paso prueba un solo intercambio al azar (≈ 10 000 pasos por segundo), mientras que ILS, ITS y VNS evalúan todo el vecindario de conflictos en cada paso (≈ 150 pasos por segundo). El **GA** fue más rápido que ITS en 6 de 10 semillas y con menor dispersión; **ALNS** fue más rápida que ILS en 9 de 10 y **VNS** en 7 de 10, pero con peores casos de 21 y 29 s. ITS casi siempre llega a $f(x) = 0$ en su primera búsqueda tabú (perturbó en 2 de las 10 semillas) e ILS necesita en promedio 60 ciclos de descenso + perturbación. Todas dejan 92 % de las horas en bloques dobles. Sus ventanas docentes (107 a 145) no se comparan como calidad, porque no están en $f(x)$: ninguna metaheurística las minimiza.

Con las ventanas docentes en $f(x)$ (`--peso-ventanas 1`, 19-11-2026; semillas 1 a 10, 30 s, las seis comparaciones en paralelo; CSV en `notebooks/resultados/comparacion_ventanas_2026-11-19.csv`):

| Método | Factibles | Ventanas (media de las factibles) | Mín. – máx. | Mejor en | Hasta factible (mediana) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **GA** (algoritmo genético) | 10 / 10 | **31,6** | 26 – 41 | 8 de 10 semillas | 2,3 s |
| **ALNS** (vecindarios grandes adaptativa) | 9 / 10 | 39,3 | 30 – 46 | 2 de 10 | 7,4 s |
| **SA** (recocido simulado) | 10 / 10 | 44,4 | 33 – 58 | 1 de 10 | 0,44 s |
| **VNS** (vecindario variable) | 9 / 10 | 66,7 | 51 – 99 | – | 10,5 s |
| **ITS** (búsqueda tabú iterada) | 10 / 10 | 73,1 | 47 – 85 | – | 2,2 s |
| **ILS** (búsqueda local iterada) | 9 / 10 | 73,7 | 53 – 104 | – | 13,7 s |

Sin el término de ventanas, los mismos horarios tienen 107 a 145 ventanas (las de la construcción voraz, 129 en promedio). Con el mismo límite de 30 s, Gurobi con `--peso-ventanas 1` llega a 40 ventanas (cota inferior 1, gap 97,5 %), así que el GA, ALNS y SA dejan menos ventanas que el modelo con ese tiempo; con 90 s Gurobi llega a 19 y CP-SAT con 120 s a 2. Las tres ejecuciones que no llegaron a un horario factible (ILS y VNS con la semilla 6, ALNS con la 7) son los peores casos de la comparación sin ventanas (20,6 s, 29,4 s y 21,1 s hasta factible): con el conteo de ventanas la fase 1 es ≈ 25 % más lenta y las seis comparaciones corrieron en paralelo, así que pasaron de 30 s. Los tiempos de esta tabla, por eso, no se comparan con los de la tabla sin ventanas.

Cómo decidir qué método es mejor:
1. **Eficacia:** % de semillas que llegan a 0 violaciones duras y costo final medio (con el mismo límite de tiempo).
2. **Eficiencia:** mediana del tiempo hasta la primera solución factible (la mediana resiste ejecuciones atípicas) y peor caso.
3. **Robustez:** desviación estándar de los tiempos entre semillas.
4. **Calidad secundaria:** ventanas docentes y % de bloques dobles. Las ventanas solo se comparan como calidad con `--peso-ventanas` > 0 (si no, no están en $f(x)$ y sus diferencias son casuales); el % de bloques dobles, para compararlo, habría que agregarlo a $f(x)$ (`modelo.py`).
5. Con 10 a 30 semillas, las diferencias por semilla se pueden contrastar con una prueba pareada de Wilcoxon (`scipy.stats.wilcoxon`) y las curvas de `--convergencia` muestran cuál baja el costo más rápido.

Para agregar una metaheurística nueva: crear un archivo en `notebooks/horarios/metaheuristicas/` con una subclase de `Metaheuristica` (`horarios/mejora.py`; instrucciones en `metaheuristicas/__init__.py`) que implemente `_buscar(modelo, rng, seg)` usando los operadores de `metaheuristicas/vecindario.py`, revisar `self.parada_comun(modelo, seg)` en cada paso, llamar a `seg.registrar(paso, modelo)` después de cada movimiento, y registrarla en `METAHEURISTICAS` de `metaheuristicas/__init__.py`. Queda disponible en `--metaheuristica` y en el script de comparación, con sus tiempos medidos igual que los demás.

### Modelo matemático
```bash
python notebooks/modelo_matematico.py                          # CP-SAT, busca un horario factible
python notebooks/modelo_matematico.py --hilos 1                # 1 hilo, comparable con las metaheurísticas
python notebooks/modelo_matematico.py --solver SCIP --tiempo-max 600
python notebooks/modelo_matematico.py --peso-ventanas 1        # minimiza además las ventanas docentes
python notebooks/modelo_matematico.py --excel "Outputs Modelo" # Excel del horario obtenido
```
Informa el estado (óptimo o factible), el objetivo, la cota inferior y el gap, el tiempo de construcción y de resolución, y la validación de la solución. `--lp modelo.lp` exporta el modelo en formato LP.

### 1. `Horario_Cursos_MMDD.xlsx` (Horario por Cursos)
Replica la estructura y el diseño de `HORARIO CURSOS 2026.xlsx`: fuente Cavolini, encabezados y recreos en amarillo, bloques y horarios en crema, bordes naranjos y el escudo del colegio.
* **SALAS ELECTIVOS:** grilla de las 12 salas (English skills, electivos por sección, Artes y Música de media, bloqueos de pastoral).
* **GIMNASIOS:** Gimnasio A y Gimnasio B, con los pares libres marcados como *GIMNASIO / DISPONIBLE*.
* **PREKINDER A, KINDER A y KINDER B:** Educación Física de párvulos.
* **24 hojas de cursos:** grilla semanal (English skills en amarillo) y tabla de horas por asignatura con el docente asignado y el profesor/a jefe.
* **AUDITORIA:** verificación de todas las restricciones duras e indicadores de calidad.

### 2. `Horarios_Docentes_Colegio_MMDD.xlsx` (Horario por Docente)
* **DISTRIBUCIÓN HORARIA:** tablas por departamento con el formato de `DISTRIBUCIÓN HORARIA 2026.docx` (profesor, cursos, n° de horas, asignatura y horas lectivas), calculadas desde el horario generado; jefaturas en celeste, English skills en verde y Orientación/Tecnología en azul.
* **37 hojas individuales:** grilla semanal de cada docente con el mismo diseño de las hojas de curso, y su tabla de asignaturas y cursos (incluidas las horas de intervención y ACLE no programadas en grilla).

---

## 👥 Créditos y Equipo

Proyecto desarrollado en el marco de la carrera de **Ingeniería Civil Industrial**, Universidad de Concepción.

* **Asignatura:** Taller de Gestión de Operaciones (TGOP) — Semestre 2026-2
* **Profesor Guía:** Eduardo Salazar Hornig
* **Estudiantes (Grupo 5):**
  * Carlos Pacheco
  * Ignacio Valenzuela(https://github.com/ignaciovalenzm)
  * Matías Rocha

---
*“Saber más para servir mejor”* — Colegio Madres Dominicas, Concepción.
