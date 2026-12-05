"""Calidad y limpieza de los resultados de Coruña Corre (apartado 4.4).

Funciones reutilizables: las usa 02_calidade y también el O3 (edición anterior),
para no duplicar código.

Entrada: los CSV de datos/interim/ que genera 01_obtencion, leídos como texto, con
las columnas: orden, evento_id, carrera, pagina, Puesto, Dorsal, Nombre, Apellidos,
P. Sexo, P. Categoria, Tempo.

Ninguna función muestra nombres: el perfil solo devuelve recuentos.
"""

from pathlib import Path

import numpy as np
import pandas as pd

# En los CSV de 01_obtencion van con mayúscula; en la tabla limpia, en minúscula
COLUMNAS_NOMES = ["Nombre", "Apellidos", "nombre", "apellidos"]
COLUMNAS_PERSOAIS = COLUMNAS_NOMES + ["Dorsal", "dorsal"]

# Formatos esperados en la web
RE_PUESTO = r"^\d+$"
RE_SEXO = r"^(?P<sexo>[MF])-(?P<posto>\d+)$"                      # M-3
RE_CATEGORIA = r"^(?P<cat>[A-Z0-9]+?)(?P<sexo>[MF])-(?P<posto>\d+)$"  # MS2M-1
RE_TEMPO = r"^\d{2}:\d{2}:\d{2}$"                                  # 00:17:21

# Categorías de edad de la Absoluta (las del reglamento)
CATEGORIAS_IDADE = ["SUB20", "SUB23", "SNR", "MS1", "MS2", "MS3", "MS4"]

# Ritmos posibles en una carrera popular (segundos por km)
RITMO_MIN_S_KM = 150   # 2:30 min/km: más rápido que el récord del mundo de 5 km
RITMO_MAX_S_KM = 900   # 15 min/km: caminando muy despacio
# Si no conocemos la distancia de una carrera, límites absolutos
TEMPO_MIN_S = 10 * 60
TEMPO_MAX_S = 2 * 60 * 60


# ---------------------------------------------------------------- carga

def cargar_carreiras(carpeta):
    """Junta todos los carrera_*.csv de `carpeta` en una tabla, todo como texto."""
    ficheros = sorted(Path(carpeta).glob("carrera_*.csv"))
    if not ficheros:
        raise FileNotFoundError(f"No hay ficheros carrera_*.csv en {carpeta}")
    df = pd.concat([pd.read_csv(f, dtype="string") for f in ficheros], ignore_index=True)
    df["orden"] = df["orden"].astype(int)
    df["evento_id"] = df["evento_id"].astype(int)
    return df


def sen_nomes(df):
    """Copia sin nombre ni apellidos. Usar SIEMPRE antes de inspeccionar."""
    return df.drop(columns=[c for c in COLUMNAS_NOMES if c in df.columns])


def sen_persoais(df):
    """Copia sin nombre, apellidos ni dorsal: la única que se muestra en pantalla."""
    return df.drop(columns=[c for c in COLUMNAS_PERSOAIS if c in df.columns])


# ---------------------------------------------------------------- utilidades

def normalizar_texto(serie):
    """Quita espacios sobrantes y pasa a mayúsculas (para detectar equivalentes)."""
    return serie.str.strip().str.replace(r"\s+", "", regex=True).str.upper()


def tempo_a_segundos(serie):
    """'HH:MM:SS' (o 'MM:SS') -> segundos. Lo que no se puede leer queda NaN."""
    partes = serie.str.strip().str.split(":", expand=True)
    partes = partes.apply(pd.to_numeric, errors="coerce")
    if partes.shape[1] == 3:
        h, m, s = partes[0], partes[1], partes[2]
        # 'MM:SS' deja la tercera columna vacía: se reinterpreta
        dous = s.isna() & m.notna()
        h, m, s = h.where(~dous, 0), m.where(~dous, partes[0]), s.where(~dous, partes[1])
    elif partes.shape[1] == 2:
        h, m, s = 0, partes[0], partes[1]
    else:
        return pd.Series(np.nan, index=serie.index)
    return (h * 3600 + m * 60 + s).astype("Float64")


def limites_tempo(distancia_m):
    """Tiempo mínimo y máximo razonables (s) para una distancia en metros."""
    if distancia_m is None or pd.isna(distancia_m):
        return TEMPO_MIN_S, TEMPO_MAX_S
    km = float(distancia_m) / 1000
    return RITMO_MIN_S_KM * km, RITMO_MAX_S_KM * km


def _secuencia_incorrecta(numeros):
    """Cuenta huecos y repetidos en una serie que debería ser 1, 2, 3... n."""
    n = numeros.dropna().astype(int)
    repetidos = int(n.duplicated().sum())
    esperados = set(range(1, len(n) + 1))
    huecos = len(esperados - set(n))
    return huecos, repetidos


# ---------------------------------------------------------------- perfil

def perfil_carreira(df, distancia_m=None):
    """Perfil de calidad de UNA carrera. Devuelve un diccionario de recuentos.

    `df` puede llevar el dorsal (se usa para contar duplicados) pero no debe llevar
    nombres. No se devuelve ningún valor personal, solo números.
    """
    p = {"filas": len(df)}

    # Completitud: celdas vacías
    for col in ["Puesto", "Dorsal", "P. Sexo", "P. Categoria", "Tempo"]:
        if col in df.columns:
            vacio = df[col].isna() | (df[col].str.strip() == "")
            p[f"vacio_{col}"] = int(vacio.sum())

    # Validez: formato
    p["formato_mal_Puesto"] = int((~df["Puesto"].fillna("").str.match(RE_PUESTO)).sum())
    p["formato_mal_P. Sexo"] = int((~df["P. Sexo"].fillna("").str.match(RE_SEXO)).sum())
    p["formato_mal_P. Categoria"] = int((~df["P. Categoria"].fillna("").str.match(RE_CATEGORIA)).sum())
    p["formato_mal_Tempo"] = int((~df["Tempo"].fillna("").str.match(RE_TEMPO)).sum())

    # Equivalentes escritos distinto: cambian al normalizar espacios/mayúsculas
    for col in ["P. Sexo", "P. Categoria", "Tempo"]:
        original = df[col].dropna()
        p[f"equivalentes_{col}"] = int((original != normalizar_texto(original)).sum())

    # Unicidad
    sen_pagina = df.drop(columns=[c for c in ["pagina"] if c in df.columns])
    p["filas_duplicadas"] = int(sen_pagina.duplicated().sum())
    if "Dorsal" in df.columns:
        p["dorsal_repetido"] = int(df["Dorsal"].dropna().duplicated().sum())
    huecos, repetidos = _secuencia_incorrecta(pd.to_numeric(df["Puesto"], errors="coerce"))
    p["puesto_huecos"], p["puesto_repetido"] = huecos, repetidos

    # Consistencia: puesto por sexo seguido dentro de cada sexo
    sexo = df["P. Sexo"].str.extract(RE_SEXO)
    huecos_sexo = repetidos_sexo = 0
    for _, grupo in sexo.groupby("sexo"):
        h, r = _secuencia_incorrecta(pd.to_numeric(grupo["posto"]))
        huecos_sexo += h
        repetidos_sexo += r
    p["posto_sexo_huecos"], p["posto_sexo_repetido"] = huecos_sexo, repetidos_sexo

    # Consistencia: el sexo de la categoría coincide con el de P. Sexo
    cat = df["P. Categoria"].str.extract(RE_CATEGORIA)
    ambos = sexo["sexo"].notna() & cat["sexo"].notna()
    p["sexo_non_coincide"] = int((sexo["sexo"][ambos] != cat["sexo"][ambos]).sum())
    p["categorias_fora_idade"] = int((cat["cat"].notna() & ~cat["cat"].isin(CATEGORIAS_IDADE)).sum())

    # Exactitud: tiempos imposibles y desordenados respecto al puesto
    segundos = tempo_a_segundos(df["Tempo"].fillna(""))
    minimo, maximo = limites_tempo(distancia_m)
    p["tempo_cero"] = int((segundos == 0).sum())
    p["tempo_demasiado_rapido"] = int(((segundos > 0) & (segundos < minimo)).sum())
    p["tempo_demasiado_lento"] = int((segundos > maximo).sum())
    por_puesto = pd.DataFrame({"puesto": pd.to_numeric(df["Puesto"], errors="coerce"), "s": segundos})
    por_puesto = por_puesto.dropna().sort_values("puesto")
    p["tempo_menor_que_anterior"] = int((por_puesto["s"].diff() < 0).sum())

    return p


def perfil_todas(df, carreiras_regulamento=None):
    """Aplica perfil_carreira a cada carrera. Devuelve una tabla: una fila por carrera.

    `carreiras_regulamento` (opcional) es el CSV del reglamento con columnas
    orde y distancia_absoluta_m, para afinar los tiempos imposibles.
    """
    distancias = {}
    if carreiras_regulamento is not None:
        distancias = carreiras_regulamento.set_index("orde")["distancia_absoluta_m"].to_dict()
    filas = []
    for orden, grupo in df.groupby("orden"):
        filas.append({"orden": orden, **perfil_carreira(grupo, distancias.get(orden))})
    return pd.DataFrame(filas).set_index("orden")


# ---------------------------------------------------------------- limpieza

def grupo_categoria(cat):
    """Clasifica el código de categoría: edad de la Absoluta, Especial o Sen categoría."""
    if cat is None or pd.isna(cat) or str(cat).strip() == "":
        return "Sen categoría"
    cat = str(cat).upper()
    if cat in CATEGORIAS_IDADE:
        return "Idade"
    if cat.startswith("ESP"):
        return "Especial"
    if cat.startswith(("SC", "SIN", "SEN")):
        return "Sen categoría"
    return "Descoñecida"


def limpar_carreiras(df, carreiras_regulamento=None):
    """Devuelve una tabla limpia, una fila por participación, SIN borrar filas.

    Columnas nuevas:
      puesto, sexo, posto_sexo, categoria, sexo_categoria, posto_categoria,
      grupo_categoria, sexo_non_coincide, tempo_s, tempo_estado.
    Se conservan dorsal, nombre y apellidos para la ligazón de Mateo: esta tabla
    solo se guarda en datos/interim/ (no se sube) y no se muestra.
    """
    limpo = pd.DataFrame(index=df.index)
    limpo["orden"] = df["orden"].astype(int)
    limpo["evento_id"] = df["evento_id"].astype(int)
    limpo["carrera"] = df["carrera"]
    limpo["puesto"] = pd.to_numeric(df["Puesto"], errors="coerce").astype("Int64")
    for orixe, destino in [("Dorsal", "dorsal"), ("Nombre", "nombre"), ("Apellidos", "apellidos")]:
        if orixe in df.columns:
            limpo[destino] = df[orixe].str.strip()

    # M-3 -> sexo, posto_sexo
    sexo = normalizar_texto(df["P. Sexo"].fillna("")).str.extract(RE_SEXO)
    limpo["sexo"] = sexo["sexo"]
    limpo["posto_sexo"] = pd.to_numeric(sexo["posto"]).astype("Int64")

    # MS2M-1 -> categoria, sexo_categoria, posto_categoria
    cat = normalizar_texto(df["P. Categoria"].fillna("")).str.extract(RE_CATEGORIA)
    limpo["categoria"] = cat["cat"]
    limpo["sexo_categoria"] = cat["sexo"]
    limpo["posto_categoria"] = pd.to_numeric(cat["posto"]).astype("Int64")
    limpo["grupo_categoria"] = limpo["categoria"].map(grupo_categoria)
    # Si falta el sexo en P. Sexo, lo tomamos de la categoría
    limpo["sexo"] = limpo["sexo"].fillna(limpo["sexo_categoria"])
    limpo["sexo_non_coincide"] = (
        limpo["sexo"].notna() & limpo["sexo_categoria"].notna()
        & (limpo["sexo"] != limpo["sexo_categoria"])
    ).astype(bool)

    # Tiempos a segundos y marca de estado (no se borra nada)
    distancias = {}
    if carreiras_regulamento is not None:
        distancias = carreiras_regulamento.set_index("orde")["distancia_absoluta_m"].to_dict()
    texto = df["Tempo"].fillna("").str.strip()
    segundos = tempo_a_segundos(texto)
    estado = pd.Series("ok", index=df.index, dtype="string")
    estado[texto == ""] = "falta"
    estado[(texto != "") & segundos.isna()] = "formato_invalido"
    for orden in limpo["orden"].unique():
        minimo, maximo = limites_tempo(distancias.get(orden))
        da_carrera = limpo["orden"] == orden
        estado[da_carrera & (segundos < minimo).fillna(False)] = "imposible"
        estado[da_carrera & (segundos > maximo).fillna(False)] = "imposible"
    limpo["tempo_estado"] = estado
    # Solo los tiempos válidos se usan en el análisis
    limpo["tempo_s"] = segundos.where(estado == "ok")

    return limpo


def resumo_limpeza(limpo):
    """Recuentos de la tabla limpia por carrera, sin datos personales."""
    return (
        limpo.groupby("orden")
        .agg(
            filas=("puesto", "size"),
            mulleres=("sexo", lambda s: int((s == "F").sum())),
            homes=("sexo", lambda s: int((s == "M").sum())),
            sen_sexo=("sexo", lambda s: int(s.isna().sum())),
            especial=("grupo_categoria", lambda s: int((s == "Especial").sum())),
            sen_categoria=("grupo_categoria", lambda s: int((s == "Sen categoría").sum())),
            descoñecida=("grupo_categoria", lambda s: int((s == "Descoñecida").sum())),
            sexo_non_coincide=("sexo_non_coincide", "sum"),
            tempo_non_ok=("tempo_estado", lambda s: int((s != "ok").sum())),
        )
    )
