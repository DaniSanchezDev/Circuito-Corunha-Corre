#!/usr/bin/env bash
# Crea las etiquetas y las 12 issues del reparto en el repositorio de GitHub.
#
# Requisitos: GitHub CLI (gh) con sesión iniciada (gh auth login) y el repo ya creado.
# Uso (desde la raíz del repo, en Git Bash):
#   bash .github/crear_issues.sh
#
# Ejecutar UNA sola vez, con el repo sin issues ni PR, para que queden numeradas #1-#12.
# Antes de ejecutarlo, pon abajo los usuarios de GitHub de cada persona.

set -euo pipefail

GH_DANI="DaniSanchezDev"
GH_ROBERTO=""   # usuario de GitHub de Roberto
GH_MATEO=""     # usuario de GitHub de Mateo
GH_ALEX=""      # usuario de GitHub de Alex

for v in GH_DANI GH_ROBERTO GH_MATEO GH_ALEX; do
  if [ -z "${!v}" ]; then
    echo "Falta el usuario de GitHub en $v. Edita el script antes de ejecutarlo." >&2
    exit 1
  fi
done

# --- Etiquetas ---
crear_etiqueta() { gh label create "$1" --color "$2" --description "$3" --force; }
crear_etiqueta "B1-obtencion"   "1f77b4" "Extracción automática y responsable"
crear_etiqueta "B2-calidad"     "ff7f0e" "Calidad y limpieza de los datos"
crear_etiqueta "B3-integracion" "2ca02c" "Integración y ligazón de personas"
crear_etiqueta "B4-analisis"    "9467bd" "Análisis y gráficas"
crear_etiqueta "B5-proteccion"  "d62728" "Protección de datos según el destinatario"
crear_etiqueta "G-github"       "333333" "Colaboración en GitHub"
crear_etiqueta "documentacion"  "c5def5" "README y documentación"
crear_etiqueta "opcional"       "fbca04" "Partes opcionales"

crear_issue() {  # titulo, responsable, etiquetas, cuerpo
  gh issue create --title "$1" --assignee "$2" --label "$3" --body "$4"
}

# ============================== DANI ==============================

crear_issue "Repositorio, issues, README y legalidad" "$GH_DANI" "G-github,documentacion" "$(cat <<'EOF'
Apartados 4.1, 4.2 y 4.8.

- [ ] Estructura del P1 más `datos/interim/`, `datos/externos/`, `output/` y `presentacion/`
- [ ] `.gitignore` que excluya `datos/raw/`, `datos/interim/`, `datos/clean/` y `.env`; `.env.example` y `requirements.txt`
- [ ] Proteger `main`: sin push directo, PR con 1 aprobación
- [ ] Crear las 12 issues con etiquetas y responsable asignado
- [ ] Revisar robots.txt (si no existe, explicar qué implica), el aviso legal y la protección de datos del reglamento
- [ ] README: fuentes con direcciones y fecha de descarga, sección **Legalidade e protección de datos**, reparto con enlaces a issues y PR, uso de la IA y enlace a la presentación
- [ ] Integrar en el README las secciones que envíe cada persona
EOF
)"

crear_issue "Descarga responsable y scraping de carreras e inscritos" "$GH_DANI" "B1-obtencion" "$(cat <<'EOF'
Apartado 4.3. Notebook `01_obtencion`.

- [ ] Función de descarga con `requests`, User-Agent propio y pausa de al menos 1 s, reutilizable por Roberto (O3) y Mateo (O2)
- [ ] Guardar cada página **en bytes** en `datos/raw/` y no volver a descargarla si ya existe
- [ ] Desde la edición actual, descubrir las carreras y su Absoluta **por el texto del enlace**; excluir la última carrera
- [ ] Recorrer todas las páginas de cada categoría **sin saber cuántas hay**
- [ ] Descargar la lista de inscritos en el circuito
- [ ] Comprobar que las filas de cada carrera cuadran con las páginas y guardar en `datos/interim/`
- [ ] Subir primero una carrera completa para que Roberto pueda empezar
- [ ] Ninguna salida del notebook muestra nombres
EOF
)"

crear_issue "O1 Meteorología" "$GH_DANI" "opcional" "$(cat <<'EOF'
Parte opcional O1.

- [ ] Temperatura y precipitación de cada día de carrera (por ejemplo, MeteoGalicia) en `datos/externos/`
- [ ] Pasárselo a Mateo para que lo integre en `carreiras.csv`
- [ ] Responder si la lluvia influye en la participación (sobre todo de quien corre por prueba) y la temperatura en los tiempos, o explicar por qué no se puede concluir
EOF
)"

# ============================= ROBERTO ============================

crear_issue "Reglamento, perfil e informe de calidad" "$GH_ROBERTO" "B2-calidad,documentacion" "$(cat <<'EOF'
Apartado 4.4. Notebook `02_calidade`.

- [ ] CSV del reglamento en `datos/externos/`: categorías, distancias y orden de las carreras
- [ ] Quitar las columnas de nombres **antes** de inspeccionar
- [ ] Perfil de cada carrera con pandas: vacíos, formatos, duplicados, valores imposibles y valores equivalentes escritos distinto
- [ ] Informe para el README con la tabla: problema · dimensión · carreras afectadas · cuántas filas · cómo se detectó · qué se decidió
EOF
)"

crear_issue "Limpieza: separar columnas, tiempos y categorías especiales" "$GH_ROBERTO" "B2-calidad" "$(cat <<'EOF'
Apartado 4.4. Notebook `02_calidade`.

- [ ] Puesto por sexo `M-3` → sexo y puesto
- [ ] Puesto por categoría `MS2M-1` → categoría, sexo y puesto (comprobar que el sexo coincide)
- [ ] Tiempos a segundos; los que faltan o son imposibles se **marcan**, no se borran, y se explica la decisión
- [ ] Decidir qué hacer con «Especial» o «Sen categoría»
- [ ] Dejar las carreras limpias listas para que Mateo las integre
EOF
)"

crear_issue "Entrega para la Organización, O3 Edición anterior y presentación" "$GH_ROBERTO" "B5-proteccion,opcional" "$(cat <<'EOF'
Apartados 4.7 y 4.9, parte opcional O3.

- [ ] Entrega para la Organización en `output/organizacion/`: quién corrió cada carrera, justificando qué datos son necesarios, cuáles no y que no se pueden reenviar a terceros
- [ ] O3: descargar una edición anterior reutilizando la función de Dani y adaptar la limpieza **sin duplicar código**
- [ ] O3: comparar participación por sexo y categoría, personas que repiten (con el HMAC de Mateo) y evolución de los tiempos
- [ ] Presentación: recoger el resumen y las gráficas de cada uno, montar las 12 diapositivas y exportar a PDF en `presentacion/`
EOF
)"

# ============================== MATEO =============================

crear_issue "Integrar carreras e inscritos" "$GH_MATEO" "B3-integracion" "$(cat <<'EOF'
Apartado 4.5. Notebook `03_integracion`.

- [ ] Unir todas las carreras en una tabla con identificador y orden en el circuito
- [ ] Cruzar con la lista de inscritos: **inscrito en el circuito** o **por prueba**
- [ ] Comprobar que no se pierden ni se duplican filas
- [ ] Integrar en `carreiras.csv` los datos de meteorología de Dani
EOF
)"

crear_issue "Ligazón de personas, HMAC y tablas limpias" "$GH_MATEO" "B3-integracion,documentacion" "$(cat <<'EOF'
Apartado 4.5. Notebook `03_integracion`.

- [ ] Comprobar si el dorsal identifica siempre a la misma persona; si no, usar el nombre normalizado (mayúsculas, sin tildes, sin espacios dobles)
- [ ] Documentar falsos positivos, falsos negativos y los casos dudosos encontrados
- [ ] Pseudonimizar con HMAC-SHA256 y la clave en `.env`, compartida con el grupo por un canal privado
- [ ] Guardar `participacions.csv` (sin nombres ni dorsales) y `carreiras.csv` en `datos/clean/`
- [ ] Texto para el README: decisiones de integración y cómo ejecutar el proyecto
EOF
)"

crear_issue "Entrega para Investigación y O2 San Silvestre" "$GH_MATEO" "B5-proteccion,opcional" "$(cat <<'EOF'
Apartado 4.7, parte opcional O2.

- [ ] Entrega para Investigación en `output/investigacion/`: datos fila a fila con HMAC y cuasi-identificadores generalizados
- [ ] Calcular **k** y explicarlo en el README
- [ ] O2: descargar la clasificación de la San Silvestre con la función de Dani y ligar por nombre normalizado o HMAC
- [ ] O2: responder cuántos corrieron después el circuito, cuántos se inscribieron y cómo son por sexo y edad
EOF
)"

# ============================== ALEX ==============================

crear_issue "Análisis de participación e inscritos (P1-P7)" "$GH_ALEX" "B4-analisis" "$(cat <<'EOF'
Apartado 4.6. Notebook `04_analise`.

- [ ] Mientras llega `participacions.csv`, preparar las funciones de gráficas con datos inventados
- [ ] Cada pregunta: resultado con pandas + gráfica (título, ejes con unidades, leyenda) + frase de interpretación
- [ ] P1-P2 Participación: por sexo y carrera; por categoría de edad y sexo
- [ ] P3-P7 Inscritos frente a corredores por prueba: porcentajes, abandonos, repetidores, diferencias por sexo y categoría, puestos
EOF
)"

crear_issue "Análisis de rendimiento (P8-P9) y revisión final sin nombres" "$GH_ALEX" "B4-analisis,B5-proteccion" "$(cat <<'EOF'
Apartado 4.6 y entrega (apartado 6). Notebook `04_analise`.

- [ ] P8: distribución de los tiempos por categoría y sexo
- [ ] P9: mejora entre la primera y la última carrera usando el **percentil dentro de su sexo**, explicando la medida elegida
- [ ] Elegir los 3 resultados más interesantes y pasar sus gráficas a Roberto con un título que diga la conclusión
- [ ] Revisión final: notebooks ejecutados con salidas visibles, sin nombres ni dorsales, y nada con datos personales en el repositorio
EOF
)"

crear_issue "Entrega para Prensa y O4 Clasificación del circuito" "$GH_ALEX" "B5-proteccion,opcional" "$(cat <<'EOF'
Apartado 4.7, parte opcional O4.

- [ ] Entrega para Prensa en `output/prensa/`: solo tablas agregadas por carrera, sexo y categoría, sin nadie identificable (cuidado con los grupos muy pequeños)
- [ ] O4: calcular la clasificación con las normas de puntuación del reglamento
- [ ] O4: compararla persona a persona con la publicada en la web y explicar las diferencias
EOF
)"

echo "Listo: etiquetas y 12 issues creadas."
