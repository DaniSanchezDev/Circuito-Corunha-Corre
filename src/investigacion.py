"""Entrega para Investigación (apartado 4.7).

Genera una versión fila a fila de participacions.csv con persoa_id (HMAC) y
cuasi-identificadores generalizados, y calcula k-anonimato. Las columnas con
nombres, dorsales o puestos no salen nunca de datos/clean/.
"""

import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
RUTA_REGULAMENTO = RAIZ / "datos" / "externos" / "regulamento_categorias.csv"

# Columnas que permiten re-identificar a una persona: no pueden ir en la entrega
COLUMNAS_PROHIBIDAS = [
    "nombre", "apellidos", "dorsal", "puesto", "posto_sexo", "posto_categoria",
]

# Cuasi-identificadores de la entrega fila a fila
CUASI_FILA = ["sexo", "banda_edad", "orden", "inscricion", "tramo_min"]

# Cuasi-identificadores del perfil por persona
CUASI_PERSOA = ["sexo", "banda_edad", "n_carreiras", "inscricion"]

UMBRAL_K = 5


def _sen_acentos(texto):
    """Quita las tildes para poder comparar los nombres de categoría."""
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )


def bandas_idade(ruta=RUTA_REGULAMENTO):
    """Lee el CSV del reglamento y devuelve codigo -> banda, por nombre (sin edades)."""
    reg = pd.read_csv(ruta)
    mapa = {}
    for _, fila in reg.iterrows():
        codigo = str(fila["codigo"]).strip().upper()
        nome = _sen_acentos(str(fila.get("nome", "")).strip().lower())
        if "sub" in nome:
            banda = "Sub"
        elif "senior" in nome:
            banda = "Senior"
        elif "master 1" in nome or "master 2" in nome:
            banda = "Master 1-2"
        elif "master 3" in nome or "master 4" in nome:
            banda = "Master 3-4"
        elif "especial" in nome:
            banda = "Especial"
        else:
            banda = "Descoñecida"
        mapa[codigo] = banda
    return mapa


def generalizar_idade(categoria, bandas=None):
    """Mapea el código de categoría a su banda de edad (nombres, sin edades)."""
    if bandas is None:
        bandas = bandas_idade()

    def banda(c):
        if not isinstance(c, str) or not c.strip():
            return "Descoñecida"
        codigo = c.strip().upper()
        if codigo in bandas:
            return bandas[codigo]
        # El reglamento usa ESPECIAL, pero en los resultados aparece como ESP
        if codigo.startswith("ESP"):
            return "Especial"
        return "Descoñecida"

    return categoria.map(banda)


def generalizar_tempo(tempo_s, tramo_min=1):
    """Minutos enteros agrupados en tramos de `tramo_min` minutos. NaN queda NaN."""
    minutos = pd.to_numeric(tempo_s, errors="coerce") // 60
    if tramo_min > 1:
        minutos = (minutos // tramo_min) * tramo_min
    return minutos.astype("Int64")


def preparar_entrega(participacions, tramo_min=1, bandas=None):
    """Devuelve las columnas de la entrega y el número de filas con persoa_id vacío."""
    df = participacions.copy()
    quitadas = int(df["persoa_id"].isna().sum())
    df = df[df["persoa_id"].notna()].copy()
    df["banda_edad"] = generalizar_idade(df["categoria"], bandas)
    df["tramo_min"] = generalizar_tempo(df["tempo_s"], tramo_min)
    entrega = df[["persoa_id", "orden", "sexo", "banda_edad", "inscricion", "tramo_min"]]
    return entrega, quitadas


def perfil_persoa(participacions, bandas=None):
    """Una fila por persona; excluye persoa_id vacío y grupo_ambiguo (y los cuenta)."""
    df = participacions.copy()
    amb = df["grupo_ambiguo"] if "grupo_ambiguo" in df.columns else pd.Series(False, index=df.index)
    amb = amb.fillna(False).astype(bool)
    vacias = int(df["persoa_id"].isna().sum())
    ambiguas = int(amb.sum())

    df = df[df["persoa_id"].notna() & ~amb]
    df = df.sort_values(["persoa_id", "orden"])
    df["banda_edad"] = generalizar_idade(df["categoria"], bandas)

    perfil = (
        df.groupby("persoa_id")
        .agg(
            sexo=("sexo", lambda s: s.dropna().iloc[0] if s.dropna().any() else pd.NA),
            banda_edad=("banda_edad", lambda s: s.dropna().iloc[0] if s.dropna().any() else pd.NA),
            n_carreiras=("orden", "nunique"),
            inscricion=("inscricion", lambda s: "circuito" if (s == "circuito").any() else "proba"),
        )
        .reset_index()
    )
    return perfil, {"excluidas_vacias": vacias, "excluidas_ambiguas": ambiguas}


def _tamanos_por_fila(df, cuasi):
    """Tamaño del grupo de cuasi-identificadores al que pertenece cada fila."""
    cols = [cuasi] if isinstance(cuasi, str) else list(cuasi)
    return df.groupby(cols, dropna=False)[cols[0]].transform("size")


def calcular_k(df, cuasi):
    """k = tamaño del grupo más pequeño según las columnas `cuasi`."""
    return int(_tamanos_por_fila(df, cuasi).min())


def suprimir_k_bajo(df, cuasi, umbral=UMBRAL_K):
    """Filtra las filas cuya combinación de cuasi-identificadores tiene menos de `umbral` filas."""
    return df[_tamanos_por_fila(df, cuasi) >= umbral].reset_index(drop=True)


def contar_suprimidas(df, cuasi, umbral=UMBRAL_K):
    """Cuenta, por carrera, las filas que quedarían suprimidas por k < umbral."""
    pequenas = df[_tamanos_por_fila(df, cuasi) < umbral]
    return pequenas.groupby("orden").size().rename("suprimidas")


def comprobar_entrega(df, etiqueta="entrega"):
    """Falla si la tabla lleva columnas que permiten re-identificar a una persona."""
    atopadas = [c for c in COLUMNAS_PROHIBIDAS if c in df.columns]
    if atopadas:
        raise ValueError(f"{etiqueta}: no se puede entregar con {atopadas}")
    return True
