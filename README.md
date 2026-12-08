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

Solo usamos la categoría **Absoluta** (con sus subcategorías de edad). Incluimos **las 7 carreras** de la edición 2026: el enunciado indicaba que la última aún no se había corrido, pero Novo Mesoiro se disputó el 22/11/2026, ya tiene resultados publicados y el profesor indicó que, cuando hiciéramos el proyecto, ya estaría corrida.

| Fuente | Dirección | Qué contiene | Fecha de descarga |
|---|---|---|---|
| Resultados de las carreras | [corunacorre.com/gl/web/resultado/](https://corunacorre.com/gl/web/resultado/) (edición actual, `edicion-63`) | Puesto, dorsal, nombre, apellidos, puesto por sexo, puesto por categoría y tiempo | 4 de diciembre de 2026 |
| Inscritos en el circuito | [corunacorre.com/gl/web/inscripcion/listado/](https://corunacorre.com/gl/web/inscripcion/listado/) | Nombre, apellidos y dorsal de las personas inscritas en el circuito completo | 4 de diciembre de 2026 |
| Reglamento del circuito | [Reglamento 2026 (PDF)](https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf) | Calendario, categorías, puntuación y protección de datos | Consultado el 4 de diciembre de 2026 |

**Datos obtenidos** (notebook `01_obtencion`):

| Orden | Carrera | Páginas | Participaciones |
|---|---|---|---|
| 1 | Torre de Hércules | 60 | 1.489 |
| 2 | Matogrande-Xuxán | 38 | 929 |
| 3 | San Pedro de Visma | 32 | 795 |
| 4 | Os Rosales | 35 | 875 |
| 5 | Volta a Oza | 27 | 659 |
| 6 | Ventorrillo | 26 | 643 |
| 7 | Novo Mesoiro | 23 | 556 |
| | **Total** | **241** | **5.946** |

Lista de inscritos: 94 páginas, **2.345 personas**.

**Cómo se obtienen:** el código parte del índice de resultados y sigue los enlaces (edición actual → lista de carreras → categoría Absoluta, localizada por el texto del enlace y no por su posición) y recorre todas las páginas siguiendo el enlace «Seguinte», sin saber de antemán cuántas hay. Para cada carrera se comprueba que el número de filas es coherente con el de páginas. Las funciones están en `src/descarga.py` y `src/corunacorre.py`.

## 2. Estructura del repositorio

```
p2-coruna-corre/
├── datos/
│   ├── raw/          # Páginas descargadas, en bytes (no se sube)
│   ├── interim/      # Tablas extraídas, todavía con nombres (no se sube)
│   ├── clean/        # participacions.csv y carreiras.csv (no se sube)
│   └── externos/     # Ficheros propios o de otras fuentes, sin datos personales
├── notebooks/
│   ├── 01_obtencion.ipynb                   # Dani
│   ├── 02_calidade.ipynb                    # Roberto
│   ├── 03_integracion.ipynb                 # Mateo
│   ├── 04_analise.ipynb                     # Alex (P1-P9 y entrega para Prensa)
│   ├── 05_o1_meteoroloxia.ipynb             # Dani (O1)
│   ├── 06_investigacion.ipynb               # Mateo (entrega para Investigación)
│   ├── 07_entrega_organizacion.ipynb        # Roberto (entrega para la Organización)
│   ├── 08_o3_edicion_anterior.ipynb         # Roberto (O3)
│   ├── 09_o2_san_silvestre.ipynb            # Mateo (O2)
│   └── 09_o4_clasificacion_circuito.ipynb   # Alex (O4)
├── src/              # Funciones compartidas entre notebooks
│   ├── descarga.py       # Descarga responsable con caché en datos/raw/
│   ├── corunacorre.py    # Scraping de carreras, Absoluta e inscritos
│   ├── limpeza.py        # Calidad y limpieza de los resultados
│   ├── integracion.py    # Cruce con los inscritos, ligazón y HMAC
│   ├── investigacion.py  # Entrega para Investigación
│   ├── meteogalicia.py   # Datos diarios de MeteoGalicia (O1)
│   ├── o3.py             # Edición anterior del circuito (O3)
│   └── sansilvestre.py   # San Silvestre y ligazón con el circuito (O2)
├── tests/            # Pruebas con pytest sobre datos inventados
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

1. Clonar el repositorio y crear un entorno virtual en la raíz del proyecto:

   ```powershell
   python -m venv .venv
   ```

2. Activarlo:

   - **PowerShell:** si da un error de «ejecución de scripts deshabilitada», permitirlo solo en esa ventana con el primer comando:

     ```powershell
     Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
     .venv\Scripts\Activate.ps1
     ```

   - **Git Bash:**

     ```bash
     source .venv/Scripts/activate
     ```

3. Instalar las dependencias. Usamos `python -m pip` en lugar de `pip` porque en Windows 11 *Smart App Control* puede bloquear `pip.exe`:

   ```powershell
   python -m pip install -r requirements.txt
   ```

   `pandas` está fijado en la versión 3.1.1 porque *Smart App Control* bloquea las DLL de la 3.1.2.

4. En VS Code, al abrir un notebook, elegir el kernel `.venv` (arriba a la derecha).

5. Copiar `.env.example` como `.env` y poner la clave HMAC del grupo, que se comparte por un canal privado. La clave tiene que tener **al menos 32 caracteres**: el código falla si falta, si es la de ejemplo o si es más corta.

   ```bash
   cp .env.example .env
   ```

6. Ejecutar los notebooks en orden: `01_obtencion` → `02_calidade` → `03_integracion` → `04_analise` → `05_o1_meteoroloxia` → `06_investigacion` → `07_entrega_organizacion` → `08_o3_edicion_anterior` → `09_o2_san_silvestre` → `09_o4_clasificacion_circuito`. Los que generan alguna entrega leen `.env` y `datos/`.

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

### San Silvestre (O2)

Revisado el 7 de diciembre de 2026.

- **robots.txt:** la web no tiene (`https://sansilvestrecoruna.com/robots.txt` devuelve 404). Que no exista no autoriza cualquier descarga: solo indica que la web no da instrucciones a los robots. Siguen aplicándose el aviso legal, el RGPD y la obligación de no sobrecargar el servidor.
- **Aviso legal:** el titular del dominio es **MULTISPORTS GALICIA, S.L**. Prohíbe la reproducción, distribución y comunicación pública de los contenidos **con fines comerciales**, pero permite expresamente imprimirlos, copiarlos y **almacenarlos para uso personal y privado**. El mismo aviso recuerda que la información personal de la plataforma solo puede usarse para la gestión deportiva del acto y que no se pueden ceder datos personales para otras finalidades.
- **Política de privacidad:** la responsable es **MULTISPORTS GALICIA, S.L.U.** (CIF B-27266113). Entre las finalidades del tratamiento declara expresamente la **publicación de resultados en las actividades deportivas** y el vídeo de llegadas, con el consentimiento del interesado y la ejecución del contrato como base jurídica. Los resultados se ceden a las entidades organizadoras del evento y no hay cesión a terceros salvo obligación legal. Es decir, los resultados se publican como parte de la propia finalidad prevista, y nosotros **no somos destinatarios**, así que no los cedemos ni los redistribuimos.
- **Conclusión:** uso académico, sin fines comerciales y sin redistribuir datos con nombres. Mismas medidas que con el circuito: User-Agent propio, pausa de 1 s, cada página se descarga una vez y no hay nada con nombres en el repositorio.

## 5. Informe de calidad y decisiones de limpieza

_Responsable: Roberto · Notebook: `notebooks/02_calidade.ipynb` · Funciones: `src/limpeza.py`_

### Cómo lo hicimos

1. **Quitamos nombre y apellidos antes de inspeccionar nada.** El dorsal se usa solo para contar duplicados y nunca se muestra en las salidas.
2. **Perfil de cada carrera con pandas** (`perfil_todas`). Para cada una de las 7 carreras se cuentan:
   - **Completitud:** celdas vacías.
   - **Validez:** formatos con expresiones regulares (`M-3`, `MS2M-1`, `HH:MM:SS`), códigos de categoría fuera de las del reglamento y tiempos imposibles.
   - **Consistencia:** valores equivalentes escritos distinto (espacios, mayúsculas), puestos por sexo seguidos y sexo de la categoría igual al de `P. Sexo`.
   - **Unicidad:** filas duplicadas, dorsales repetidos y puestos sin huecos ni repetidos.
   - **Exactitud:** que nadie más lento quede por delante de alguien más rápido.
3. **Tiempos imposibles:** un ritmo más rápido de 2:30 min/km (más rápido que el récord del mundo) o más lento de 15 min/km, usando la distancia del reglamento (`datos/externos/regulamento_carreiras.csv`). Si no hay distancia, se usan 10 min y 2 h.

### Resultado

Las 7 carreras suman **5.946 filas**. Los datos están bastante limpios: no hay celdas vacías, filas ni dorsales duplicados, tiempos con otro formato, sexos que no coincidan entre columnas ni tiempos desordenados respecto al puesto.

| Problema | Dimensión | Carreras | Filas | Cómo se detectó | Qué se decidió |
|---|---|---|---|---|---|
| Sexo `—` y categoría `NO-n` («SIN CATEGORIA» en la web) | Completitud / validez | 1, 2, 3, 5, 7 | 18 | Regex de formato en `P. Sexo` y `P. Categoria` | Se mantienen; `sexo` vacío y grupo «Sen categoría»; fuera de los análisis por sexo y edad |
| Tiempos de más de 10 h (probablemente la hora de llegada: la carrera salía a las 10:00) | Exactitud | 5 | 3 | Ritmo > 15 min/km con la distancia del reglamento | Se marcan `imposible` y `tempo_s` queda vacío; no se corrigen; su puesto no es fiable |
| Categoría «ESP» (Especial) | Validez | 1, 5, 6, 7 | 4 | Códigos fuera de SUB20…MS4 | Se mantienen; cuentan por sexo, no por categoría de edad |
| Falta un puesto general y uno por sexo | Unicidad | 1, 2, 3 | 1 por carrera (puestos 500, 238 y 182; todos hombres) | Los puestos no van 1…N sin huecos | No se inventan filas ni se renumeran; se usa el puesto publicado |
| Vacíos, duplicados, sexos que no coinciden, tiempos desordenados | Todas | — | 0 | Perfil completo de las 7 carreras | Comprobado, no requiere acción |

### Limpieza

La función `limpar_carreiras` **no borra ninguna fila** (entran 5.946 y salen 5.946):

- `P. Sexo` (`M-3`) se separa en `sexo` y `posto_sexo`.
- `P. Categoria` (`MS2M-1`) se separa en `categoria`, `sexo_categoria` y `posto_categoria`. La columna `sexo_non_coincide` marca si no cuadra con `sexo` (no hay ningún caso).
- `Tempo` se convierte a segundos en `tempo_s`, con una columna `tempo_estado` que vale `ok`, `falta`, `formato_invalido` o `imposible`.
- `grupo_categoria` vale `Idade` (SUB20, SUB23, SNR, MS1–MS4), `Especial` o `Sen categoría`.

### Decisiones

- **No se borra ninguna fila:** todas las personas corrieron, así que cuentan para la participación y para la ligazón entre carreras.
- **Tiempos que faltan o son imposibles:** se marcan y no se borran. `tempo_s` queda vacío, así que no entran en las preguntas de tiempos (P8 y P9). Los tres tiempos de más de 10 h no se corrigen restando la hora de salida porque es una hipótesis que no podemos confirmar.
- **«Sen categoría» (`NO`):** cuentan en la participación total de cada carrera, pero no en los análisis por sexo ni por categoría de edad, porque no sabemos ninguna de las dos cosas.
- **«Especial»:** cuenta por sexo, pero no dentro de las categorías de edad.
- **Puestos que faltan:** lo más probable es que alguien fuese retirado o descalificado después de publicarse la clasificación. Usamos el puesto tal como lo publica la web.

La tabla limpia se guarda en `datos/interim/carreiras_limpas.csv`. Lleva nombres y dorsal porque Mateo los necesita para ligar a las personas, y por eso esa carpeta no se sube al repositorio. Las funciones están en `src/limpeza.py` para reutilizarlas en el O3 sin duplicar código.

## 6. Decisiones de integración

Todo el proceso está en `03_integracion.ipynb` y las funciones en `src/integracion.py`.

### Unión de carreras

`02_calidade` deja las 7 carreras en `datos/interim/carreiras_limpas.csv` con `orden` (orden en el circuito), `evento_id` y `carrera`. La integración comprueba que están las 16 columnas esperadas, que las columnas se eligen por nombre y no por posición, y que hay 7 carreras.

### Inscrito en el circuito o por prueba

Una participación se marca `circuito` solo si coinciden **el dorsal y el nombre normalizado** con una persona de la lista de inscritos. Si coincide una cosa pero no la otra, se marca `proba` y se anota el motivo. Resultado sobre las 5.946 participaciones:

| Inscripción | Participaciones |
|---|---|
| `circuito` | 4.254 |
| `proba` | 1.692 |
| Dudas (`nome_sen_dorsal`) | 78 |
| Dudas (`dorsal_sen_nome`) | 16 |

### ¿El dorsal identifica siempre a la misma persona?

No. En los resultados hay 1.918 dorsales distintos:

| Comprobación | Dorsales |
|---|---|
| Aparecen en varias carreras | 1.283 |
| Apuntan a más de un nombre | 316 |
| Cambian de sexo (dos personas seguro) | 218 |
| Repetidos dentro de la misma carrera | 0 |

Por eso **el dorsal no se usa como identificador**: quien está inscrito mantiene su dorsal en todas las carreras (lo mantienen los 978 inscritos que corren dos o más), pero quien corre por prueba recibe uno distinto en cada una (225 de los 228 que repiten cambian de dorsal).

### Clave de cada persona y errores posibles

La clave es el **nombre completo normalizado**: mayúsculas, sin tildes, guiones y apóstrofos convertidos en espacio y sin espacios dobles. Es el mismo criterio para todo el mundo, así que el O2 puede ligar la San Silvestre por nombre.

- **Falsos positivos** (dos personas tomadas como una): si el mismo nombre aparece dos veces en una carrera o con dos sexos distintos, se marca `grupo_ambiguo`. Son **29 participaciones**. Además, **5** nombres aparecen con más de una categoría de edad (posibles homónimos): no se marcan, solo se cuentan. Las filas no se borran: Alex las excluye solo en las preguntas por persona (P4, P5 y P9).
- **Falsos negativos** (la misma persona tomada como dos): **2** nombres con las mismas palabras en otro orden y **6** pares de nombres casi iguales dentro del mismo sexo y categoría (posibles erratas). De los **16** `dorsal_sen_nome`, ninguno tiene un nombre parecido al del inscrito y **15** son distintos: el dorsal coincide pero la persona no. No se unen a mano: quedan contados.
- **Casos dudosos del cruce con inscritos:** **94** (78 `nome_sen_dorsal` y 16 `dorsal_sen_nome`), que se tratan como `proba`.
- **Los 78 `nome_sen_dorsal`:** **32** son anteriores a la primera carrera de esa persona como circuito (se inscribió después, así que se quedan como `proba`), **29** son posteriores (posible cambio de dorsal) y **17** son de personas sin ninguna carrera confirmada como circuito. No se reclasifica nada.

### Pseudonimización y comprobaciones

Cada persona se sustituye por `persoa_id`, un **HMAC-SHA256 de 12 caracteres** calculado con la clave de `.env`. La clave no se comparte con quien recibe los datos.

- `carreiras.csv`: una fila por carrera (7) con el reglamento, la distancia y la meteorología de cada día.
- `participacions.csv`: **5.946 filas** (una por participación), **2.502 personas distintas**, sin nombres ni dorsales.
- **1.114 personas inscritas** no corrieron ninguna carrera; se dejan en una tabla aparte (solo `persoa_id`) para el P4. De ellas, **6** tienen un nombre parecido al de alguien de los resultados, así que la cifra puede estar algo inflada por erratas; parte del resto pueden ser categorías que no son Absoluta.
- El cruce y las dos tablas conservan las 5.946 filas: no se pierde ni se duplica ninguna.

## 7. Análisis

Cada pregunta se responde en `04_analise.ipynb` con un resultado, una gráfica y una interpretación. Los análisis se realizan sobre las participaciones disponibles, excluyendo los datos ausentes cuando la pregunta requiere una variable concreta y las identidades ambiguas cuando es necesario identificar personas.

| Pregunta | Respuesta breve |
|---|---|
| P1. Participantes por sexo en cada carrera y evolución | Se contabilizan 5.928 participaciones con sexo informado: 4.003 masculinas (67,5 %) y 1.925 femeninas (32,5 %). Torre de Hércules registra la mayor participación de ambos sexos y Novo Mesoiro la menor. La participación disminuye en términos generales a lo largo del circuito, aunque aumenta en Os Rosales respecto a San Pedro de Visma. |
| P2. Distribución por categorías de edad y diferencia entre sexos | SNR es la categoría con más participaciones (1.803), seguida de MS1 (1.510) y MS2 (1.486). La participación masculina supera a la femenina en todas las categorías. SUB23 presenta la distribución más equilibrada, con un 45,37 % de mujeres. |
| P3. Porcentaje de inscritos en el circuito y corredores por prueba en cada carrera | Predominan las participaciones de inscritos en el circuito en las siete carreras. San Pedro de Visma presenta el mayor porcentaje de participación del circuito (82,77 %) y Torre de Hércules el menor (58,09 %), donde también se registra la mayor proporción de inscripciones individuales (41,91 %). |
| P4. Carreras de media por inscrito, quién las corre todas y abandonos | Se identifican 1.209 personas con participación en el circuito, que realizan una media de 3,51 carreras. 121 personas (10,01 %) participan en las siete pruebas y 1.088 no completan el circuito. De estas últimas, 797 dejan de participar antes de la última carrera y 291 sí participan en ella, pero faltan a alguna anterior. |
| P5. ¿Repiten los corredores por prueba? | Se identifican 1.336 personas con inscripciones individuales. 1.109 (83,01 %) participan en una sola carrera y 227 (16,99 %) repiten en dos o más pruebas. Por tanto, la inscripción individual está asociada mayoritariamente a participaciones puntuales. |
| P6. Diferencias por sexo y categoría entre inscritos y por prueba | Predomina la inscripción al circuito en casi todas las combinaciones de sexo y categoría. Las diferencias son especialmente visibles en SNR y SUB20: las mujeres presentan una mayor proporción de inscripciones individuales que los hombres. En SUB20 femenino, estas representan el 66,67 %. |
| P7. ¿Quedan mejor los inscritos en el circuito? | La posición relativa media es del 46,82 % para las participaciones del circuito y del 58,11 % para las individuales. Como un porcentaje menor indica una posición más cercana a los primeros puestos, el grupo del circuito obtiene mejores resultados en esta comparación. Se trata de una asociación descriptiva, no de una relación causal. |
| P8. Distribución de los tiempos por categoría y sexo | Se analizan 5.928 participaciones con tiempo válido. SUB20 presenta las menores medianas de tiempo en ambos sexos. Entre las mujeres, la mediana más alta corresponde a SUB23 (2.356 s); entre los hombres, a MS4 (2.039 s), seguida de MS3 (1.975 s). En todas las categorías la mediana masculina es inferior a la femenina. Las diferencias son especialmente amplias en SUB23 (551 s) y SUB20 (475,5 s). Los resultados de ESP deben interpretarse con cautela, ya que solo cuenta con 4 participaciones. |
| P9. ¿Quién mejora más? ¿Mejoran más los inscritos? | Se comparan 1.205 personas con al menos dos participaciones con tiempo válido, utilizando su posición relativa dentro de su sexo y carrera. La variación media es de −2,61 puntos y la mediana de −2,19. Un 39,00 % mejora su posición relativa, un 60,83 % empeora y un 0,17 % la mantiene. Por tipo de inscripción, las mujeres inscritas por prueba mejoran una media de 2,87 puntos, mientras que las mujeres y los hombres inscritos en el circuito presentan variaciones negativas (−3,25 y −3,49 puntos, respectivamente). Los hombres inscritos por prueba presentan una variación prácticamente nula (−0,06 puntos). Los resultados describen cambios relativos, no mejoras o empeoramientos de tiempos absolutos, y no permiten establecer relaciones causales. |


## 8. Entregas para cada destinatario

| Destinatario | Fichero | Qué contiene | Técnicas aplicadas | Responsable |
|---|---|---|---|---|
| Prensa / web municipal | `output/prensa/` | Cuatro tablas agregadas: resumen de las siete carreras, participación por sexo y carrera, participación por categoría y sexo, e inscripciones por carrera según modalidad. Sin nombres, dorsales ni identificadores personales. | Agregación por carrera, sexo, categoría y modalidad de inscripción; supresión de la categoría ESP por su reducido tamaño muestral | Alex |
| Equipo de investigación | `output/investigacion/` | Una fila por participación, sin nombres ni dorsales: `persoa_id`, carrera, sexo, banda de edad, inscripción y tramos de 5 minutos. Antes se quitan 29 filas de homónimos y después se suprimen las filas con k < 5 (513 de 5.917 filas, 8,7 %). | HMAC-SHA256 (12 caracteres), generalización de la edad por bandas y del tiempo en tramos de 5 minutos, **k = 5** (fila, tras suprimir) y **k = 1** (persona) | Mateo |
| Organización del circuito | `output/organizacion/participantes_por_carreira.csv` (no se sube) | Quién corrió cada carrera (5.946 participaciones): puesto, tiempo, sexo, categoría, si estaba inscrito en el circuito o corrió por prueba, y un aviso en las 94 filas a revisar | Minimización | Roberto |

**Riesgo residual de `persoa_id`.** Es un HMAC-SHA256 con la clave de `.env`: sin la clave no se puede volver al nombre, pero **sí enlaza todas las carreras de la misma persona**, así que sigue siendo un dato personal. Por eso la entrega no lleva nombres, dorsales ni puestos, la edad va por bandas, el tiempo en tramos de 5 minutos, las filas con k < 5 se suprimen y la clave no se comparte con el equipo de investigación. El k de persona es 1 porque el perfil exacto (sexo, banda, número de carreras e inscripción) deja casos únicos; lo que se entrega es fila a fila, con k = 5.

**Organización.** La Organización (Concello da Coruña) es la responsable del tratamiento y ya tiene estos datos por la inscripción, así que la entrega lleva nombre, apellidos y dorsal: entregárselos no amplía quién los conoce. Aplicamos minimización: solo van las columnas para gestionar el circuito y su clasificación, y no van el código HMAC, los nombres normalizados, los códigos internos ni nuestros análisis. Lo que aportamos es qué participaciones son de inscritos en el circuito (4.254, el 71,5 %) y cuáles por prueba (1.692), y un aviso en 94 filas para revisar (inscripciones donde el dorsal y el nombre no coinciden con la lista, y 3 tiempos imposibles). El fichero lleva nombres, así que no se sube al repositorio, se entrega por un canal privado y no se puede reenviar a terceros. Notebook: `07_entrega_organizacion.ipynb`.

**Prensa / web municipal.** Esta entrega contiene exclusivamente información agregada para facilitar la elaboración de noticias, resúmenes y visualizaciones sobre el circuito. Incluye datos generales de las carreras y desgloses de participación por sexo, categoría y modalidad de inscripción. No se entregan nombres, dorsales ni identificadores pseudonimizados, ya que no son necesarios para la finalidad informativa. Los recuentos representan participaciones y no necesariamente personas únicas, porque una misma persona puede correr varias carreras. Además, se excluye la categoría ESP del desglose por categoría debido a su reducido tamaño muestral. Los cuatro CSV y su documentación se encuentran en `output/prensa/`.

## 9. Partes opcionales

| Parte | Responsable | Estado | Qué descubrimos |
|---|---|---|---|
| O1. Meteorología | Dani | Hecho ([`05_o1_meteoroloxia.ipynb`](notebooks/05_o1_meteoroloxia.ipynb)) | Con 7 carreras no se puede concluir. La lluvia no cambia la participación total (pesa más el momento de la temporada), pero la carrera más lluviosa tiene el menor porcentaje de corredores por prueba: una pista que depende casi de una sola carrera. El ritmo apenas varía con la temperatura. Datos: MeteoGalicia, estación Coruña-Torre de Hércules |
| O2. San Silvestre | Mateo | Hecho ([`09_o2_san_silvestre.ipynb`](notebooks/09_o2_san_silvestre.ipynb)) | 5.366 participaciones y 5.354 personas en la carrera principal de 2025. Entre 730 y 734 (13,6 %–13,7 %) corrieron después alguna carrera del circuito y entre 549 y 551 estaban inscritas. Pasan más los hombres (15,0 %) que las mujeres (11,6 %), y por categoría tiende a subir con la edad deportiva (VTD 20,6 %, VTC 18,2 %, SN 12,5 %), con un descenso en VTB (15,8 %); JV1 y JV2 casi no pasan. La prueba mezcla carrera y andaina, así que son datos de participación |
| O3. Edición anterior del circuito | Roberto | Hecho ([`08_o3_edicion_anterior.ipynb`](notebooks/08_o3_edicion_anterior.ipynb)) | Participación casi igual (+1,5 %) con menos personas distintas, que corren más carreras. El 41,1 % de 2026 ya corrió en 2025 (46 % de los hombres, 33 % de las mujeres). Los tiempos apenas cambian salvo por cambios de recorrido: Ventorrillo, unos 5 min más lenta, y Novo Mesoiro, más rápida |
| O4. Clasificación del circuito | Alex | Hecho ([`09_o4_clasificacion_circuito.ipynb`](notebooks/09_o4_clasificacion_circuito.ipynb)) | Se calcula una clasificación propia de las categorías adultas con las siete carreras y se compara con la clasificación oficial. Se obtienen 396 personas en la clasificación propia frente a 409 en la oficial. De las 396 personas comparadas, todas coinciden en categoría, 394 en puntuación y 238 en puesto exacto. Las diferencias restantes se analizan teniendo en cuenta las participaciones individuales, los criterios de desempate y las personas que aparecen únicamente en la clasificación oficial. |

**Nota sobre O4.** La clasificación propia es una aproximación basada en los criterios del reglamento. Las discrepancias respecto a la clasificación oficial se explican principalmente por las diferencias en el cómputo de participaciones individuales, los criterios de desempate y las personas que no cumplen los requisitos de participación del circuito. Por tanto, no se afirma que la clasificación propia reproduzca exactamente el procedimiento interno de la organización.

**Límites de la ligazón de la San Silvestre.** El rango 730–734 recoge solo los homónimos que se ven dentro de cada prueba, así que **no es toda la incertidumbre**:

- **Falsos positivos entre pruebas:** el mínimo descarta los nombres repetidos dentro de la San Silvestre y las personas marcadas como ambiguas en el circuito, pero dos personas distintas con el mismo nombre, una en cada prueba, no se detectan. Con nombre y dos apellidos es poco probable, pero el mínimo no es un límite absoluto.
- **Falsos negativos:** hay 29 nombres de la San Silvestre casi iguales a alguno del circuito (posibles erratas) y 2 con las palabras en otro orden. Si todos fueran la misma persona, la cifra subiría como mucho hasta unas **765**.
- Los códigos de categoría (`SN`, `VTA`…`VTD`, `JV1`, `JV2`) se usan tal como los publica la web: **no se traducen** a las categorías del circuito.

## 10. Presentación

[Presentación en PDF](presentacion/Coruna_Corre_presentacion.pdf) · [Presentación en PPTX](presentacion/Coruna_Corre_presentacion.pptx) · 12 diapositivas, unos 8 minutos.
| Persona | Diapositivas |
|---|---|
| Dani | 1 Portada · 3 Pipeline · 4 Obtención · 12 Trabajo en equipo |
| Roberto | 2 El reto · 5 Calidad y limpieza · 11 Partes opcionales |
| Mateo | 6 Ligazón de personas · 10 Protección de datos |
| Alex | 7–9 Los tres resultados |

Ninguna diapositiva muestra nombres, dorsales ni códigos de persona.

## 11. Reparto del trabajo

| Persona | Parte | Issues | Pull requests |
|---|---|---|---|
| Dani | Repositorio, README, obtención y legalidad (B1), O1 | [#1](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/1), [#2](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/2), [#3](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/3) | [#13](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/13), [#14](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/14), [#16](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/16), [#17](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/17), [#20](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/20) |
| Roberto | Calidad y limpieza (B2), entrega para la Organización, O3, presentación | [#4](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/4), [#5](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/5), [#6](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/6) | [#15](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/15), [#21](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/21), [#22](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/22), [#24](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/24) |
| Mateo | Integración, ligazón y HMAC (B3), entrega para Investigación, O2 | [#7](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/7), [#8](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/8), [#9](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/9) | [#18](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/18), [#19](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/19), [#23](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/23), [#28](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/28) |
| Alex | Análisis (B4), entrega para Prensa, revisión final, O4 | [#10](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/10), [#11](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/11), [#12](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/issues/12) | [#25](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/25), [#26](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/26), [#27](https://github.com/DaniSanchezDev/Circuito-Corunha-Corre/pull/27) |

**Revisiones:** cada PR la revisa la persona siguiente del pipeline: Dani → Roberto → Mateo → Alex → Dani.

## 12. Uso de la IA

- **Herramientas usadas:** Claude y ChatGPT, sobre todo para entender fragmentos de código y resolver dudas puntuales.
- **Para qué:**
  - Planificar el reparto del trabajo y redactar las issues.
  - Crear la estructura inicial del repositorio, el `.gitignore`, las plantillas de issues y PR y el script para crear las issues.
  - Hacer los primeros commits y configurar y comprobar la protección de la rama `main`.
  - Entender el código de los compañeros antes de reutilizarlo o revisar sus pull requests.
  - Resolver errores durante el desarrollo y proponer mejoras en el código.
- **Cómo verificamos los resultados:**
  - Ejecutamos todos los notebooks en orden y comprobamos que las cifras coinciden con las de la web (número de participaciones por carrera, inscritos y clasificación oficial del circuito).
  - Cada pull request la revisa otra persona del grupo antes de unirla a `main`.
  - Contrastamos con el enunciado, el reglamento y la documentación oficial lo que nos explicaba la IA, y no usamos ningún resultado que no entendiéramos.
  - Las funciones de integración, investigación y San Silvestre tienen pruebas con datos inventados en `tests/`.
