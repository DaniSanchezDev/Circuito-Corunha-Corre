"""Integración de las carreras con la lista de inscritos (apartado 4.5).

Lo usa 03_integracion. La unión de las 7 carreras ya la deja 02_calidade en
datos/interim/carreiras_limpas.csv; aquí se comprueba que trae las columnas
esperadas y se cruza con la lista de inscritos.

En esta parte (issue #7) se prepara carreiras.csv. La ligazón de personas y
el HMAC van en la parte de la issue #8.
"""

import hashlib
import hmac
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
from dotenv import dotenv_values

from src.limpeza import sen_persoais as _sen_persoais_limpeza

# Raiz del repositorio: la carpeta que contiene src/
RAIZ = Path(__file__).resolve().parents[1]

# Columnas que tiene que traer carreiras_limpas.csv (las deja 02_calidade)
COLUMNAS_LIMPIAS = [
    "orden", "evento_id", "carrera", "puesto", "dorsal", "nombre", "apellidos",
    "sexo", "posto_sexo", "categoria", "sexo_categoria", "posto_categoria",
    "grupo_categoria", "sexo_non_coincide", "tempo_estado", "tempo_s",
]

# Columnas de la lista de inscritos (las deja 01_obtencion)
COLUMNAS_INSCRITOS = ["pagina", "nombre", "apellidos", "dorsal"]

# Columnas internas con el nombre normalizado: tampoco se muestran
COLUMNAS_NOME = ["nome_norm", "nome_inscrito"]

# Todas las columnas que no se pueden mostrar ni guardar en una entrega
COLUMNAS_PERSOAIS_TODAS = ["nombre", "apellidos", "dorsal"] + COLUMNAS_NOME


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
    """Lee carreiras_limpas.csv y deja el texto limpio de espacios sobrantes.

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


# ---------------------------------------------------------------- nombres

def _normalizar_un_nome(texto):
    """Normaliza un nombre suelto: sin tildes, en mayúsculas y sin espacios dobles."""
    texto = unicodedata.normalize("NFKD", str(texto))
    # NFKD separa la tilde de la letra; se quitan los caracteres combinados
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    for separador in ("-", "'", "\u2019", "."):
        texto = texto.replace(separador, " ")
    return " ".join(texto.upper().split())


def normalizar_nome(serie):
    """Aplica la normalización a toda una columna de texto."""
    return serie.fillna("").map(_normalizar_un_nome)


def nome_completo(df, nome="nombre", apelidos="apellidos"):
    """Nombre y apellidos en una sola columna ya normalizada."""
    xuntos = df[nome].fillna("") + " " + df[apelidos].fillna("")
    return normalizar_nome(xuntos)


def tokens_ordenados(serie):
    """Palabras del nombre en orden alfabético.

    Sirve para ver si dos nombres solo cambian en el orden (PEREZ GARCIA /
    GARCIA PEREZ): una vez ordenadas las palabras, coinciden.
    """
    return serie.map(lambda s: " ".join(sorted(str(s).split())))


# ---------------------------------------------------------------- comprobaciones

def comprobar_filas(antes, despues, etiqueta="merge"):
    """Falla si al unir se pierden o se duplican filas.

    Se le puede pasar la tabla (usa len) o directamente el numero de filas.
    """
    n_antes = antes if isinstance(antes, int) else len(antes)
    n_despues = despues if isinstance(despues, int) else len(despues)
    if n_antes != n_despues:
        raise ValueError(f"{etiqueta}: se esperaban {n_antes} filas y hay {n_despues}")
    return n_despues


def sen_persoais(df):
    """Quita nombres, apellidos, dorsal y los nombres normalizados internos.

    Reutiliza la funcion de limpeza.py y quita tambien nome_norm y nome_inscrito.
    """
    df = _sen_persoais_limpeza(df)
    return df.drop(columns=[c for c in COLUMNAS_NOME if c in df.columns])


def comprobar_sen_persoais(df, etiqueta="tabla"):
    """Falla si la tabla lleva datos personales.

    Se llama antes de mostrar una tabla en el notebook o de guardarla.
    """
    atopadas = [c for c in COLUMNAS_PERSOAIS_TODAS if c in df.columns]
    if atopadas:
        raise ValueError(f"{etiqueta}: no se puede mostrar ni guardar con {atopadas}")
    return True


# ---------------------------------------------------------------- inscritos

def perfil_inscritos(inscritos):
    """Recuentos de calidad de la lista de inscritos (nunca devuelve nombres).

    - dorsais_vacios: inscripciones sin dorsal.
    - dorsais_duplicados: filas con un dorsal que ya aparecia antes.
    - dorsais_ambiguos: dorsales que apuntan a mas de un nombre (no son fiables).
    - nomes_duplicados: filas con un nombre normalizado repetido.
    """
    df = inscritos.copy()
    df["nome_norm"] = nome_completo(df)
    dorsais = df["dorsal"].fillna("")
    nomes = df["nome_norm"]

    con_dorsal = df[dorsais != ""]
    nomes_por_dorsal = con_dorsal.groupby("dorsal")["nome_norm"].nunique()

    return {
        "filas": len(df),
        "dorsais_vacios": int((dorsais == "").sum()),
        "dorsais_duplicados": int(con_dorsal["dorsal"].duplicated().sum()),
        "dorsais_ambiguos": int((nomes_por_dorsal > 1).sum()),
        "nomes_duplicados": int(nomes[nomes != ""].duplicated().sum()),
        "nomes_vacios": int((nomes == "").sum()),
    }


# ---------------------------------------------------------------- cruce

def cruzar_inscritos(limpias, inscritos):
    """Marca cada participacion como 'circuito' o 'proba'.

    Se considera 'circuito' solo si coinciden el dorsal y el nombre normalizado.
    Si coincide una cosa pero no la otra (o el dorsal apunta a dos nombres), se
    marca 'proba' y se anota el motivo en la columna 'dudoso'. Esos casos se
    cuentan y se documentan, no se borran.
    """
    limpias = limpias.copy()
    limpias["nome_norm"] = nome_completo(limpias)

    ins = inscritos.copy()
    ins["nome_norm"] = nome_completo(ins)
    con_dorsal = ins[ins["dorsal"].fillna("") != ""]

    # Un dorsal que apunta a mas de un nombre no sirve para confirmar nada
    nomes_por_dorsal = con_dorsal.groupby("dorsal")["nome_norm"].nunique()
    dorsais_ambiguos = nomes_por_dorsal[nomes_por_dorsal > 1].index

    # Una sola fila por dorsal (los repetidos con el mismo nombre se juntan)
    lookup = (
        con_dorsal[~con_dorsal["dorsal"].isin(dorsais_ambiguos)][["dorsal", "nome_norm"]]
        .drop_duplicates("dorsal")
        .rename(columns={"nome_norm": "nome_inscrito"})
    )

    cruzado = limpias.merge(lookup, on="dorsal", how="left", validate="many_to_one")
    comprobar_filas(limpias, cruzado, "cruce con inscritos")

    dorsal_en_inscritos = (
        cruzado["nome_inscrito"].notna() | cruzado["dorsal"].isin(dorsais_ambiguos)
    )
    nome_en_inscritos = cruzado["nome_norm"].isin(set(ins["nome_norm"]))
    coincide = cruzado["nome_norm"] == cruzado["nome_inscrito"]

    cruzado["inscricion"] = "proba"
    cruzado.loc[coincide, "inscricion"] = "circuito"

    # Motivo del caso dudoso (solo un codigo, sin datos personales)
    dudoso = pd.Series(pd.NA, index=cruzado.index, dtype="string")
    dudoso[dorsal_en_inscritos & ~coincide] = "dorsal_sen_nome"
    dudoso[~dorsal_en_inscritos & nome_en_inscritos] = "nome_sen_dorsal"
    dudoso[cruzado["dorsal"].isin(dorsais_ambiguos)] = "dorsal_ambiguo"
    cruzado["dudoso"] = dudoso

    return cruzado


# ---------------------------------------------------------------- carreiras

def crear_carreiras(regulamento, cruzado, meteoroloxia=None):
    """Una fila por carrera con el reglamento y los recuentos de participacion.

    La meteorologia es opcional: solo se une si se pasa una tabla con columna
    'orden'. Asi no dependemos del formato exacto del fichero de Dani.
    """
    carreiras = regulamento.rename(
        columns={"orde": "orden", "id_evento": "evento_id", "carreira": "carrera"}
    ).copy()
    comprobar_columnas(
        carreiras,
        ["orden", "evento_id", "carrera", "data", "distancia_absoluta_m"],
        "reglamento",
    )

    resumo = (
        cruzado.groupby("orden")
        .agg(
            participantes=("puesto", "size"),
            inscritos=("inscricion", lambda s: int((s == "circuito").sum())),
            por_proba=("inscricion", lambda s: int((s == "proba").sum())),
            mulleres=("sexo", lambda s: int((s == "F").sum())),
            homes=("sexo", lambda s: int((s == "M").sum())),
            sen_sexo=("sexo", lambda s: int(s.isna().sum())),
        )
        .reset_index()
    )

    antes = len(carreiras)
    carreiras = carreiras.merge(resumo, on="orden", how="left", validate="one_to_one")
    comprobar_filas(antes, carreiras, "carreiras")

    if meteoroloxia is not None:
        # El CSV de meteorologia usa 'orde'; se aceptan las dos formas.
        meteo = meteoroloxia.rename(columns={"orde": "orden"}).copy()
        comprobar_columnas(meteo, ["orden"], "meteoroloxia")
        # Solo las columnas nuevas de verdad: fuera los identificadores y los
        # duplicados con otro nombre ('id_evento', 'carreira', 'data').
        repetidas = {"orden", "id_evento", "carreira", "data"}
        novas = [c for c in meteo.columns if c not in repetidas and c not in carreiras.columns]
        antes = len(carreiras)
        carreiras = carreiras.merge(
            meteo[["orden"] + novas], on="orden", how="left", validate="one_to_one"
        )
        comprobar_filas(antes, carreiras, "meteoroloxia")

    return carreiras


def guardar_limpio(df, ruta):
    """Guarda el CSV comprobando antes que no lleva datos personales."""
    comprobar_sen_persoais(df, "fichero a guardar")
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ruta, index=False, encoding="utf-8")
    return ruta


# ---------------------------------------------------------------- clave y HMAC

CHAVE_EXEMPLO = "pon_aqui_la_clave_secreta"


def leer_chave(ruta=None):
    """Lee CHAVE_HMAC del .env (por defecto, el de la raiz del repositorio).

    Falla si no existe, si esta vacia, si sigue el valor de ejemplo o si es
    demasiado corta (menos de 32 caracteres): una clave mala no protege nada.
    """
    ruta = Path(ruta) if ruta is not None else RAIZ / ".env"
    if not ruta.exists():
        raise FileNotFoundError(
            f"No existe {ruta}. Copia .env.example como .env y pon la clave del grupo."
        )
    valores = dotenv_values(ruta)
    chave = (valores.get("CHAVE_HMAC") or "").strip()
    if not chave or chave == CHAVE_EXEMPLO:
        raise ValueError("CHAVE_HMAC esta vacia o es el valor de ejemplo de .env.example")
    if len(chave) < 32:
        raise ValueError("CHAVE_HMAC es demasiado corta: usa al menos 32 caracteres")
    return chave


def pseudonimizar(clave_persoa, chave):
    """Codigo de 12 caracteres con HMAC-SHA256 a partir de la clave de la persona."""
    if not chave:
        raise ValueError("La clave HMAC no puede estar vacia")
    return hmac.new(
        chave.encode("utf-8"), str(clave_persoa).encode("utf-8"), hashlib.sha256
    ).hexdigest()[:12]


def comprobar_colisions(codigos):
    """Cuenta codigos repetidos. Con claves de persona distintas deberia ser 0."""
    return int(pd.Series(list(codigos)).duplicated().sum())


# ---------------------------------------------------------------- dorsal

def comprobar_dorsal(df):
    """Comprueba si el dorsal identifica siempre a la misma persona.

    Devuelve solo recuentos: cuantos dorsales aparecen en varias carreras, cuantos
    apuntan a mas de un nombre y cuantos cambian de sexo (dos sexos con el mismo
    dorsal son seguro dos personas). Tambien cuenta dorsales repetidos dentro de
    una misma carrera.
    """
    df = df.copy()
    df["nome_norm"] = nome_completo(df)
    con_dorsal = df[df["dorsal"].fillna("") != ""]

    por_dorsal = con_dorsal.groupby("dorsal")
    carreiras = por_dorsal["orden"].nunique()
    nomes = por_dorsal["nome_norm"].nunique()
    sexos = por_dorsal["sexo"].nunique()

    return {
        "filas": len(df),
        "dorsais_distintos": int(con_dorsal["dorsal"].nunique()),
        "dorsais_en_varias_carreras": int((carreiras > 1).sum()),
        "dorsais_con_varios_nomes": int((nomes > 1).sum()),
        "dorsais_con_sexo_distinto": int((sexos > 1).sum()),
        "dorsais_repetidos_na_mesma_carrera": int(
            con_dorsal.duplicated(["orden", "dorsal"]).sum()
        ),
    }


# ---------------------------------------------------------------- ligazon

def marcar_ambiguos(df):
    """Marca los nombres que no pueden ser una sola persona.

    - El mismo nombre dos veces en la MISMA carrera: son dos personas.
    - El mismo nombre con dos sexos distintos: son dos personas.
    - Un nombre vacio no identifica a nadie: tambien se marca.
    Devuelve el df con la columna grupo_ambiguo (True/False).
    """
    df = df.copy()
    df["nome_norm"] = nome_completo(df)

    por_nome = df.groupby("nome_norm")
    repetido_na_carrera = por_nome["orden"].apply(lambda s: bool(s.duplicated().any()))
    sexos = por_nome["sexo"].nunique()
    ambiguos = repetido_na_carrera | (sexos > 1)

    df["grupo_ambiguo"] = df["nome_norm"].map(ambiguos).fillna(False).astype(bool)
    # Un nombre vacio no puede compartir codigo con nadie
    df.loc[df["nome_norm"] == "", "grupo_ambiguo"] = True
    return df


def crear_participacions(cruzado, chave):
    """Tabla final: una fila por participacion, sin nombres ni dorsales.

    La clave de persona es siempre el nombre normalizado (no el dorsal), para que
    la San Silvestre (O2) pueda ligar con el mismo criterio. Los nombres vacios se
    quedan sin persoa_id y marcados como ambiguos. Falla si dos nombres distintos
    acaban con el mismo codigo.
    """
    df = marcar_ambiguos(cruzado)
    con_nome = df["nome_norm"] != ""

    codigos = df.loc[con_nome, "nome_norm"].drop_duplicates().map(
        lambda c: pseudonimizar(c, chave)
    )
    if comprobar_colisions(codigos):
        raise ValueError("Dos nombres distintos dan el mismo persoa_id: revisa la clave")

    df["persoa_id"] = pd.NA
    df.loc[con_nome, "persoa_id"] = df.loc[con_nome, "nome_norm"].map(
        lambda c: pseudonimizar(c, chave)
    )

    distintos_id = int(df["persoa_id"].nunique(dropna=True))
    distintos_nome = int(df.loc[con_nome, "nome_norm"].nunique())
    if distintos_id != distintos_nome:
        raise ValueError(
            f"persoa_id distintos ({distintos_id}) != nombres distintos ({distintos_nome})"
        )

    columnas = [
        "persoa_id", "orden", "evento_id", "inscricion", "sexo", "categoria",
        "grupo_categoria", "posto_sexo", "posto_categoria", "puesto",
        "tempo_s", "tempo_estado", "grupo_ambiguo", "dudoso",
    ]
    participacions = df[columnas].copy()
    comprobar_sen_persoais(participacions, "participacions")
    comprobar_filas(cruzado, participacions, "participacions")
    return participacions


def inscritos_sin_correr(inscritos, participacions, chave):
    """Personas inscritas que no aparecen en ninguna carrera (solo persoa_id)."""
    ins = inscritos.copy()
    ins["nome_norm"] = nome_completo(ins)
    ins["persoa_id"] = ins["nome_norm"].map(lambda c: pseudonimizar(c, chave))

    correron = set(participacions["persoa_id"])
    sen_correr = ins.loc[~ins["persoa_id"].isin(correron), ["persoa_id"]]
    return sen_correr.drop_duplicates().reset_index(drop=True)


def candidatos_union(df):
    """Recuento de nombres con las mismas palabras en otro orden.

    El dorsal NO se usa aqui: se reutiliza entre personas distintas (ya hay
    dorsales con mas de un nombre y con sexo distinto), asi que contar "mismo
    dorsal con otro nombre" mediria mal.
    """
    df = df.copy()
    df["nome_norm"] = nome_completo(df)

    nomes = df.drop_duplicates("nome_norm")[["nome_norm"]].copy()
    nomes["tokens"] = tokens_ordenados(nomes["nome_norm"])
    por_tokens = nomes.groupby("tokens")["nome_norm"].nunique()

    return {"nomes_con_palabras_cambiadas": int((por_tokens > 1).sum())}


def comparar_dorsal_sen_nome(cruzado, umbral=0.85):
    """Compara el nombre del resultado con el inscrito cuando el dorsal no cuadra.

    Solo mira las filas con dudoso == 'dorsal_sen_nome': el dorsal esta en la lista
    de inscritos pero con otro nombre. Con difflib se cuentan los pares parecidos
    (ratio >= umbral) y los distintos. Nunca se devuelven nombres.
    """
    df = cruzado.copy()
    if "nome_inscrito" not in df.columns:
        raise ValueError("Falta la columna 'nome_inscrito': usa antes cruzar_inscritos")
    if "nome_norm" not in df.columns:
        df["nome_norm"] = nome_completo(df)

    casos = df.loc[df["dudoso"] == "dorsal_sen_nome", ["nome_norm", "nome_inscrito"]]
    casos = casos.dropna().drop_duplicates()

    parecidos = distintos = 0
    for nome, inscrito in zip(casos["nome_norm"], casos["nome_inscrito"]):
        if SequenceMatcher(None, nome, inscrito).ratio() >= umbral:
            parecidos += 1
        else:
            distintos += 1
    return {"parecidos": parecidos, "distintos": distintos}


def erratas_entre_persoas(df, umbral=0.9):
    """Cuenta pares de nombres muy parecidos entre personas distintas.

    Solo compara dentro del mismo sexo y categoria, y solo personas que aparecen
    en una unica carrera: asi no se compara a la misma persona consigo misma.
    Devuelve recuentos, nunca nombres.
    """
    df = df.copy()
    df["nome_norm"] = nome_completo(df)
    df = df[df["nome_norm"] != ""]

    carreiras = df.groupby("nome_norm")["orden"].nunique()
    unha_vez = set(carreiras[carreiras == 1].index)

    persoas = (
        df[df["nome_norm"].isin(unha_vez)]
        .drop_duplicates("nome_norm")[["nome_norm", "sexo", "categoria"]]
        .dropna(subset=["sexo", "categoria"])
    )

    pares = 0
    for _, grupo in persoas.groupby(["sexo", "categoria"]):
        nomes = sorted(grupo["nome_norm"].tolist())
        for i in range(len(nomes)):
            for j in range(i + 1, len(nomes)):
                if SequenceMatcher(None, nomes[i], nomes[j]).ratio() >= umbral:
                    pares += 1
    return {"pares_parecidos": pares, "persoas_comparadas": int(len(persoas))}


def nomes_con_categoria_distinta(df):
    """Cuenta nombres que aparecen con mas de una categoria (posibles homonimos)."""
    df = df.copy()
    df["nome_norm"] = nome_completo(df)
    por_nome = df[df["nome_norm"] != ""].groupby("nome_norm")["categoria"].nunique()
    return int((por_nome > 1).sum())


def regra_nome_sen_dorsal(cruzado):
    """Cuenta los 'nome_sen_dorsal' antes y despues de la primera carrera como circuito.

    Si una persona tiene una carrera confirmada como circuito, las dudas anteriores
    son de cuando aun no estaba inscrita (se quedan como proba) y las posteriores
    podrian ser un cambio de dorsal. Si nunca aparece como circuito, van a
    'sen_circuito'. Devuelve recuentos por carrera; no reclasifica nada.
    """
    df = cruzado.copy()
    if "nome_norm" not in df.columns:
        df["nome_norm"] = nome_completo(df)

    primeira = df.loc[df["inscricion"] == "circuito"].groupby("nome_norm")["orden"].min()
    dudosos = df.loc[df["dudoso"] == "nome_sen_dorsal"].copy()
    if dudosos.empty:
        return pd.DataFrame(columns=["antes", "despois", "sen_circuito"])

    dudosos["primeira_circuito"] = dudosos["nome_norm"].map(primeira)

    def clasificar(fila):
        if pd.isna(fila["primeira_circuito"]):
            return "sen_circuito"
        if fila["orden"] < fila["primeira_circuito"]:
            return "antes"
        return "despois"

    dudosos["tipo"] = dudosos.apply(clasificar, axis=1)
    taboa = dudosos.groupby(["orden", "tipo"]).size().unstack(fill_value=0)
    for col in ("antes", "despois", "sen_circuito"):
        if col not in taboa.columns:
            taboa[col] = 0
    return taboa[["antes", "despois", "sen_circuito"]]


def inscritos_sin_correr_parecidos(inscritos, participacions, cruzado, chave, umbral=0.9):
    """Cuenta inscritos que no corrieron cuyo nombre se parece a alguien de los resultados.

    Sirve para saber si el numero de inscritos que "no corrieron" esta inflado por
    erratas en el nombre. Solo devuelve recuentos, nunca nombres.
    """
    ins = inscritos.copy()
    ins["nome_norm"] = nome_completo(ins)
    ins["persoa_id"] = ins["nome_norm"].map(lambda c: pseudonimizar(c, chave))

    res = cruzado.copy()
    res["nome_norm"] = nome_completo(res)
    nomes_res = sorted(set(res.loc[res["nome_norm"] != "", "nome_norm"]))

    conxuntos = {}
    por_token = {}
    for nome in nomes_res:
        conxuntos.setdefault(" ".join(sorted(nome.split())), set()).add(nome)
        for token in nome.split():
            por_token.setdefault(token, set()).add(nome)

    correron = set(participacions["persoa_id"].dropna())
    pendentes = ins[(ins["nome_norm"] != "") & (~ins["persoa_id"].isin(correron))]
    pendentes = pendentes.drop_duplicates("nome_norm")

    parecidos = 0
    for nome in pendentes["nome_norm"]:
        if " ".join(sorted(nome.split())) in conxuntos:
            parecidos += 1
            continue
        candidatos = set()
        for token in nome.split():
            candidatos |= por_token.get(token, set())
        if any(SequenceMatcher(None, nome, c).ratio() >= umbral for c in candidatos):
            parecidos += 1

    return {"sen_correr": int(len(pendentes)), "con_nome_parecido": int(parecidos)}
