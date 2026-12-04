# P2 - Coruña Corre

Proyecto en grupo de Sistemas de Big Data (UD1). Descargamos de forma automática y responsable los resultados del circuito de carreras populares **Coruña Corre**, los limpiamos, ligamos a las personas entre carreras, analizamos la participación y el rendimiento, y preparamos una versión distinta de los datos para cada destinatario, según el RGPD.

**Grupo:** Dani, Roberto, Mateo y Alex.

> Las secciones marcadas con _Pendiente_ las completa la persona responsable indicada, y Dani las integra en este README.

## Índice

1. [Descripción del proyecto y fuentes](#1-descripción-del-proyecto-y-fuentes)
2. [Estructura del repositorio](#2-estructura-del-repositorio)
3. [Cómo ejecutar el proyecto](#3-cómo-ejecutar-el-proyecto)
4. [Legalidade e protección de datos](#4-legalidade-e-protección-de-datos)
5. [Informe de calidad y decisiones de limpieza](#5-informe-de-calidad-y-decisiones-de-limpieza)
6. [Decisiones de integración](#6-decisiones-de-integración)
7. [Análisis](#7-análisis)
8. [Entregas para cada destinatario](#8-entregas-para-cada-destinatario)
9. [Partes opcionales](#9-partes-opcionales)
10. [Presentación](#10-presentación)
11. [Reparto del trabajo](#11-reparto-del-trabajo)
12. [Uso de la IA](#12-uso-de-la-ia)

## 1. Descripción del proyecto y fuentes

Coruña Corre son siete carreras de distancia parecida repartidas a lo largo del año. Cada carrera publica sus resultados por separado; juntándolas podemos responder cuántas personas siguen el circuito hasta el final, quién mejora más y qué diferencia hay entre quien se inscribe en el circuito y quien corre una prueba suelta.

Solo usamos la categoría **Absoluta** (con sus subcategorías de edad) de las carreras ya disputadas. La última carrera del circuito no se incluye porque aún no se ha corrido.

| Fuente | Dirección | Qué contiene | Fecha de descarga |
|---|---|---|---|
| Resultados de las carreras | _Pendiente (Dani)_ | Puesto, dorsal, nombre, apellidos, puesto por sexo, puesto por categoría y tiempo | _Pendiente_ |
| Inscritos en el circuito | _Pendiente (Dani)_ | Personas inscritas en el circuito completo | _Pendiente_ |
| Reglamento del circuito | _Pendiente (Dani)_ | Categorías, distancias y normas | _Pendiente_ |

## 2. Estructura del repositorio

```
p2-coruna-corre/
├── datos/
│   ├── raw/          # Páginas descargadas, en bytes (no se sube)
│   ├── interim/      # Tablas extraídas, todavía con nombres (no se sube)
│   ├── clean/        # participacions.csv y carreiras.csv (no se sube)
│   └── externos/     # Ficheros propios o de otras fuentes, sin datos personales
├── notebooks/
│   ├── 01_obtencion.ipynb     # Dani
│   ├── 02_calidade.ipynb      # Roberto
│   ├── 03_integracion.ipynb   # Mateo
│   └── 04_analise.ipynb       # Alex
├── src/              # Funciones compartidas entre notebooks (descarga, normalización, HMAC...)
├── output/
│   ├── prensa/           # Tablas agregadas (se sube)
│   ├── investigacion/    # Datos pseudonimizados (no se sube)
│   └── organizacion/     # Datos con nombres (no se sube)
├── presentacion/     # Presentación en PDF
├── .env.example
├── requirements.txt
└── README.md
```

`datos/raw/`, `datos/interim/`, `datos/clean/`, `.env` y las entregas que permiten identificar a alguien están excluidos en `.gitignore`.

## 3. Cómo ejecutar el proyecto

_Pendiente (Mateo): completar con los pasos definitivos._

1. Clonar el repositorio y crear un entorno virtual:

   ```bash
   python -m venv .venv
   source .venv/Scripts/activate   # Windows (Git Bash)
   pip install -r requirements.txt
   ```

2. Copiar `.env.example` como `.env` y poner la clave HMAC del grupo, que se comparte por un canal privado:

   ```bash
   cp .env.example .env
   ```

3. Ejecutar los notebooks en orden: `01_obtencion` → `02_calidade` → `03_integracion` → `04_analise`.

## 4. Legalidade e protección de datos

### Antes de descargar

Revisado el 4 de diciembre de 2026.

- **robots.txt:** la web no tiene (`https://corunacorre.com/robots.txt` devuelve 404). Que no exista no autoriza cualquier descarga: solo indica que la web no da instrucciones a los robots. Siguen aplicándose el aviso legal, el RGPD y la obligación de no sobrecargar el servidor.
- **[Nota legal](https://corunacorre.com/gl/web/nota/legal/):** la web pertenece a MULTISPORTS GALICIA, S.L. Prohíbe la reproducción y distribución de los contenidos con fines comerciales y permite almacenarlos para uso personal y privado. Nuestro uso es académico, sin fines comerciales, y no redistribuimos los datos con nombres.
- **[Política de privacidad](https://corunacorre.com/gl/web/politica/privacidad/):** entre sus finalidades está la publicación de resultados de las actividades deportivas.
- **[Reglamento, art. 13](https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf):** el responsable del tratamiento es el Concello da Coruña. Los datos se tratan para gestionar el circuito y pueden difundirse en internet para su promoción, no para otros fines.

### Qué datos personales hay

| Fuente | Datos que publica la web | Datos que guardamos |
|---|---|---|
| Resultados | Puesto, dorsal, nombre, apellidos, puesto por sexo, puesto por categoría (incluye sexo y franja de edad) y tiempo | Todos, porque son necesarios para limpiar, ligar personas y analizar |
| Inscritos en el circuito | Nombre, apellidos, dorsal, pagado y estado | Nombre, apellidos y dorsal. No guardamos «pagado» ni «estado» porque no hacen falta para saber quién está inscrito |

### Para qué los usamos

Únicamente para este proyecto académico: ligar a cada persona entre carreras y analizar la participación y el rendimiento de forma agregada. No los usamos para contactar con nadie ni con fines comerciales.

### Medidas que aplicamos

- **Descarga responsable:** User-Agent propio que identifica el proyecto, al menos 1 s de pausa entre peticiones y cada página se descarga una sola vez (se guarda en `datos/raw/`).
- **Minimización:** solo la categoría Absoluta, sin las columnas de inscritos que no necesitamos, y quitamos las columnas de nombres antes de inspeccionar los datos.
- **Nada con nombres en el repositorio:** `datos/raw/`, `datos/interim/` y `datos/clean/` están en `.gitignore`, y ninguna salida de los notebooks muestra nombres ni dorsales.
- **Pseudonimización:** cada persona se sustituye por un código HMAC-SHA256 con una clave secreta que no se sube al repositorio.
- **Entregas según el destinatario:** a cada uno le damos solo lo que necesita (apartado 8).

## 5. Informe de calidad y decisiones de limpieza

_Pendiente (Roberto)._

| Problema | Dimensión | Carreras afectadas | Filas | Cómo se detectó | Qué se decidió |
|---|---|---|---|---|---|
| | | | | | |

Decisiones de limpieza:

- **Puesto por sexo** (`M-3`): _cómo se separa._
- **Puesto por categoría** (`MS2M-1`): _cómo se separa y comprobación del sexo._
- **Tiempos**: _conversión a segundos y cómo se marcan los que faltan o son imposibles._
- **Categorías especiales** («Especial», «Sen categoría»): _qué se decidió._

## 6. Decisiones de integración

_Pendiente (Mateo)._

- **Unión de carreras:** _identificador y orden en el circuito._
- **Inscritos en el circuito o por prueba:** _cómo se cruzan._
- **¿El dorsal identifica siempre a la misma persona?:** _qué se comprobó._
- **Clave de cada persona:** _dorsal o nombre normalizado (mayúsculas, sin tildes, sin espacios dobles)._
- **Errores posibles:** _falsos positivos, falsos negativos y número de casos dudosos._
- **Pseudonimización:** HMAC-SHA256 con la clave de `.env`.
- **Comprobaciones:** _no se pierden ni se duplican filas al unir._

## 7. Análisis

_Pendiente (Alex)._ Cada pregunta se responde en `04_analise.ipynb` con un resultado, una gráfica y una frase de interpretación.

| Pregunta | Respuesta breve |
|---|---|
| P1. Participantes por sexo en cada carrera y evolución | |
| P2. Distribución por categorías de edad y diferencia entre sexos | |
| P3. Porcentaje de inscritos y de corredores por prueba en cada carrera | |
| P4. Carreras de media por inscrito, quién las corre todas y abandonos | |
| P5. ¿Repiten los corredores por prueba? | |
| P6. Diferencias por sexo y categoría entre inscritos y por prueba | |
| P7. ¿Quedan mejor los inscritos en el circuito? | |
| P8. Distribución de los tiempos por categoría y sexo | |
| P9. ¿Quién mejora más? ¿Mejoran más los inscritos? | |

## 8. Entregas para cada destinatario

| Destinatario | Fichero | Qué contiene | Técnicas aplicadas | Responsable |
|---|---|---|---|---|
| Prensa / web municipal | `output/prensa/` | _Pendiente_ | Agregación | Alex |
| Equipo de investigación | `output/investigacion/` | _Pendiente_ | HMAC, generalización, k = _?_ | Mateo |
| Organización del circuito | `output/organizacion/` | _Pendiente_ | Minimización | Roberto |

_Pendiente: justificación de cada entrega._

## 9. Partes opcionales

| Parte | Responsable | Estado | Qué descubrimos |
|---|---|---|---|
| O1. Meteorología | Dani | Pendiente | |
| O2. San Silvestre | Mateo | Pendiente | |
| O3. Edición anterior del circuito | Roberto | Pendiente | |
| O4. Clasificación del circuito | Alex | Pendiente | |

## 10. Presentación

_Pendiente: [presentación en PDF](presentacion/)._

## 11. Reparto del trabajo

| Persona | Parte | Issues | Pull requests |
|---|---|---|---|
| Dani | Repositorio, README, obtención y legalidad (B1), O1 | _#1, #2, #3_ | _Pendiente_ |
| Roberto | Calidad y limpieza (B2), entrega para la Organización, O3, presentación | _#4, #5, #6_ | _Pendiente_ |
| Mateo | Integración, ligazón y HMAC (B3), entrega para Investigación, O2 | _#7, #8, #9_ | _Pendiente_ |
| Alex | Análisis (B4), entrega para Prensa, revisión final, O4 | _#10, #11, #12_ | _Pendiente_ |

**Revisiones:** cada PR la revisa la persona siguiente del pipeline: Dani → Roberto → Mateo → Alex → Dani.

## 12. Uso de la IA

- **Herramientas usadas:** Claude (Anthropic), mediante Claude Code.
- **Para qué:**
  - Planificar el reparto del trabajo y redactar las issues.
  - Crear la estructura inicial del repositorio, el `.gitignore`, las plantillas de issues y PR y el script para crear las issues.
  - Hacer los primeros commits y configurar y comprobar la protección de la rama `main`.
  - Revisar el aviso legal, la política de privacidad y el reglamento, y redactar la sección de legalidad.
  - Los commits en los que ha participado lo indican con la línea `Co-Authored-By: Claude`.
- **Cómo verificamos los resultados:** _Pendiente (cada persona añade cómo ha usado la IA en su parte y cómo lo ha comprobado)._
