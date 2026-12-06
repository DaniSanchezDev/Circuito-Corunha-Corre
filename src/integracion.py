"""Integración de las carreras con la lista de inscritos (apartado 4.5).

Lo usa 03_integracion. La unión de las 7 carreras ya la deja 02_calidade en
datos/interim/carreiras_limpias.csv; aquí se comprueba que trae las columnas
esperadas y se cruza con la lista de inscritos.

En esta parte (issue #7) se prepara carreiras.csv. La ligazón de personas y
el HMAC van en la parte de la issue #8.
"""

import pandas as pd

# Columnas que tiene que traer carreiras_limpias.csv (las deja 02_calidade)
COLUMNAS_LIMPIAS = [
    "orden", "evento_id", "carrera", "puesto", "dorsal", "nombre", "apellidos",
    "sexo", "posto_sexo", "categoria", "sexo_categoria", "posto_categoria",
    "grupo_categoria", "sexo_non_coincide", "tempo_estado", "tempo_s",
]

# Columnas de la lista de inscritos (las deja 01_obtencion)
COLUMNAS_INSCRITOS = ["pagina", "nombre", "apellidos", "dorsal"]


def comprobar_columnas(df, columnas, etiqueta="tabla"):
    """Falla con un mensaje claro si a la tabla le falta alguna columna."""
    faltan = [c for c in columnas if c not in df.columns]
    if faltan:
        raise ValueError(
            f"{etiqueta}: faltan las columnas {faltan}. Columnas que hay: {list(df.columns)}"
        )
    return True


def _minusculas(df):
    """Copia la tabla con los nombres de columna en minúscula y sin espacios."""
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def cargar_limpias(ruta):
    """Lee carreiras_limpias.csv y deja el texto limpio de espacios sobrantes.

    Se leen todas las columnas como texto porque el dorsal es texto (no un número).
    Las columnas se eligen por nombre, no por posición.
    """
    df = _minusculas(pd.read_csv(ruta, dtype="string"))
    comprobar_columnas(df, COLUMNAS_LIMPIAS, "carreras limpias")
    for col in ("carrera", "nombre", "apellidos", "dorsal"):
        df[col] = df[col].str.strip()
    df["orden"] = pd.to_numeric(df["orden"], errors="raise").astype(int)
    df["evento_id"] = pd.to_numeric(df["evento_id"], errors="raise").astype(int)
    return df


def cargar_inscritos(ruta):
    """Lee inscritos.csv (viene con Nombre, Apellidos y Dorsal en mayúscula)."""
    df = _minusculas(pd.read_csv(ruta, dtype="string"))
    comprobar_columnas(df, COLUMNAS_INSCRITOS, "inscritos")
    for col in ("nombre", "apellidos", "dorsal"):
        df[col] = df[col].str.strip()
    return df
