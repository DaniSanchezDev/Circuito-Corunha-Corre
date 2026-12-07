"""O2 · San Silvestre da Coruña (parte opcional).

Descarga la clasificación de la última edición, la limpia y la liga con el
circuito usando el mismo HMAC que participacions.csv, para no duplicar código:

  - src.descarga.descargar             (Dani): descarga responsable con caché en datos/raw/
  - src.corunacorre.paginas/tabla      (Dani): recorrer páginas y extraer la tabla
  - src.corunacorre.comprobar_paginas  (Dani): comprobar que las filas cuadran
  - src.limpeza.RE_SEXO/RE_CATEGORIA   (Roberto): separar puesto por sexo y categoría
  - src.limpeza.tempo_a_segundos       (Roberto): tiempos a segundos
  - src.integracion.nome_completo, leer_chave, pseudonimizar (Mateo): la ligazón

Ninguna función devuelve nombres ni dorsales: la tabla limpia solo lleva el
código HMAC de cada persona.
"""

import re
from difflib import SequenceMatcher
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup

from src.corunacorre import comprobar_paginas, paginas, tabla
from src.descarga import descargar
from src.integracion import leer_chave, nome_completo, pseudonimizar, tokens_ordenados
from src.limpeza import RE_CATEGORIA, RE_SEXO, normalizar_texto, tempo_a_segundos

URL_INDICE = "https://sansilvestrecoruna.com/gl/web/resultado/"

# Ediciones que se pueden descargar (evento-N). No se fija el número a mano.
RE_EDICION = r"/resultado/evento-(\d+)/?$"

# Texto con el que se localiza la carrera de adultos (la que se compara)
TEXTO_CARRERA = "carrera principal"

# Filas sin categoría: en la web vienen como NO-1, NO-2... (igual que en el circuito)
RE_SEN_CATEGORIA = r"^NO-(?P<posto>\d+)$"

# Columnas que no pueden salir de este módulo
COLUMNAS_PROHIBIDAS = ["Nombre", "Apellidos", "Dorsal", "nombre", "apellidos", "dorsal"]


def _texto(etiqueta):
    """Texto de una etiqueta sin espacios repetidos."""
    return " ".join(etiqueta.get_text(" ", strip=True).split())


def _nomes_completos(df, nome, apelidos):
    """Nombre completo normalizado, con las columnas pasadas antes a texto.

    Se convierte a texto porque, si la tabla llega vacía, esas columnas son
    numéricas y la suma de cadenas fallaría.
    """
    texto = df[[nome, apelidos]].astype("string")
    return nome_completo(texto, nome=nome, apelidos=apelidos)


def edicions(url_indice=URL_INDICE):
    """Lista las ediciones enlazadas en el índice: texto del enlace y URL.

    Se descubren por el enlace (evento-N), no por un número fijado a mano.
    """
    sopa = BeautifulSoup(descargar(url_indice), "lxml")
    filas, vistas = [], set()
    for a in sopa.find_all("a", href=True):
        if re.search(RE_EDICION, a["href"]):
            url = urljoin(url_indice, a["href"])
            if url not in vistas:
                vistas.add(url)
                filas.append({"texto": _texto(a), "url": url})
    return pd.DataFrame(filas)


def url_edicion(texto_buscado, url_indice=URL_INDICE):
    """URL de la edición cuyo texto contiene `texto_buscado` (por ejemplo «2025»).

    Falla si hay cero o más de una: es mejor parar que descargar la edición equivocada.
    """
    ed = edicions(url_indice)
    atopadas = ed[ed["texto"].str.contains(texto_buscado, case=False, regex=False)]
    if len(atopadas) != 1:
        raise ValueError(
            f"Se esperaba 1 edición con «{texto_buscado}» y hay {len(atopadas)}. "
            f"Ediciones encontradas:\n{ed.to_string()}"
        )
    return atopadas.iloc[0]["url"]


def url_carrera(url_edicion_completa):
    """URL de la carrera de adultos de una edición, localizada por el texto del enlace."""
    candidatas = [
        urljoin(url_edicion_completa, a["href"])
        for a in BeautifulSoup(descargar(url_edicion_completa), "lxml").find_all("a", href=True)
        if "/resultado/competicion-" in a["href"]
        and _texto(a).casefold().startswith(TEXTO_CARRERA)
    ]
    if len(candidatas) != 1:
        raise ValueError(
            f"Se esperaba 1 enlace «{TEXTO_CARRERA}» en {url_edicion_completa} y hay {len(candidatas)}"
        )
    return candidatas[0]


def descargar_carrera(url_competicion):
    """Descarga todas las páginas de una carrera y comprueba que las filas cuadran."""
    trozos = []
    for numero, _, html in paginas(url_competicion):
        df = tabla(html)
        df.insert(0, "pagina", numero)
        trozos.append(df)
    df = pd.concat(trozos, ignore_index=True)
    comprobar_paginas(df)
    return df


def codigos_categoria(df):
    """Recuento de códigos de categoría (sin el sexo ni el puesto): para ver si hay andaina."""
    cats = normalizar_texto(df["P. Categoria"].fillna("")).str.extract(RE_CATEGORIA)["cat"]
    return cats.value_counts()


def limpar_san_silvestre(df):
    """Separa las columnas compuestas y pasa los tiempos a segundos, SIN datos personales.

    Se reutilizan las expresiones regulares y la conversión de tiempos de src/limpeza.
    No se usa `limpar_carreiras` porque allí `grupo_categoria` traduce los códigos del
    circuito: las categorías de la San Silvestre no son esas y no se traducen.
    """
    limpo = pd.DataFrame(index=df.index)
    limpo["pagina"] = df["pagina"]

    sexo = normalizar_texto(df["P. Sexo"].fillna("")).str.extract(RE_SEXO)
    limpo["sexo"] = sexo["sexo"]
    limpo["posto_sexo"] = pd.to_numeric(sexo["posto"]).astype("Int64")

    cat = normalizar_texto(df["P. Categoria"].fillna("")).str.extract(RE_CATEGORIA)
    limpo["categoria"] = cat["cat"]
    limpo["sexo_categoria"] = cat["sexo"]
    limpo["posto_categoria"] = pd.to_numeric(cat["posto"]).astype("Int64")
    limpo["sexo"] = limpo["sexo"].fillna(limpo["sexo_categoria"])

    # Sin categoría: "NO-3" no trae sexo ni código de edad, pero sí puesto
    sen_cat = normalizar_texto(df["P. Categoria"].fillna("")).str.extract(RE_SEN_CATEGORIA)
    falta = limpo["categoria"].isna() & sen_cat["posto"].notna()
    limpo.loc[falta, "categoria"] = "NO"
    limpo.loc[falta, "posto_categoria"] = pd.to_numeric(sen_cat.loc[falta, "posto"]).astype("Int64")

    limpo["puesto"] = pd.to_numeric(df["Puesto"], errors="coerce").astype("Int64")

    texto = df["Tempo"].fillna("").str.strip()
    segundos = tempo_a_segundos(texto)
    estado = pd.Series("ok", index=df.index, dtype="string")
    estado[texto == ""] = "falta"
    estado[(texto != "") & segundos.isna()] = "formato_invalido"
    limpo["tempo_estado"] = estado
    limpo["tempo_s"] = segundos.where(estado == "ok")
    return limpo


def preparar_ss(df, chave=None, nome="Nombre", apelidos="Apellidos"):
    """Tabla limpia de la San Silvestre con `persoa` y SIN nombres ni dorsales.

    Devuelve (tabla, resumo). El resumen cuenta los nombres repetidos dentro de la
    propia carrera: no se puede saber si es la misma persona apuntada dos veces o
    dos homónimos, así que se marcan y se quedan fuera del mínimo del cruce.
    """
    chave = chave or leer_chave()
    nomes = _nomes_completos(df, nome, apelidos)

    limpo = limpar_san_silvestre(df)
    limpo["persoa"] = nomes.map(lambda c: pseudonimizar(c, chave) if c else pd.NA)

    con_nome = nomes != ""
    repetido = pd.Series(False, index=df.index)
    repetido[con_nome] = nomes[con_nome].duplicated(keep=False)
    limpo["repetido"] = repetido

    resumo = {
        "filas": len(limpo),
        "sen_nome": int((~con_nome).sum()),
        "nomes_repetidos": int(nomes[con_nome].duplicated().sum()),
        "persoas_con_nome_repetido": int(repetido.sum()),
        "persoas_distintas": int(limpo["persoa"].nunique()),
    }
    comprobar_sen_persoais(limpo, "san silvestre")
    return limpo, resumo


def persoas_inscritas(inscritos, chave=None, nome="nombre", apelidos="apellidos"):
    """Set de `persoa` de la lista de inscritos en el circuito, con el mismo HMAC.

    Incluye a quien se inscribió y no llegó a correr ninguna carrera.
    """
    chave = chave or leer_chave()
    nomes = _nomes_completos(inscritos, nome, apelidos)
    return set(nomes[nomes != ""].map(lambda c: pseudonimizar(c, chave)))


def cruzar_circuito(ss, participacions, inscritos, chave=None):
    """Rango de personas de la San Silvestre que están en el circuito.

    - **Mínimo**: solo coincidencias seguras: en la San Silvestre ese nombre no se
      repite y en el circuito la persona no está marcada como `grupo_ambiguo`.
    - **Máximo**: el mínimo más las coincidencias dudosas (nombres repetidos dentro
      de la San Silvestre y personas ambiguas del circuito).

    Se da como rango porque la ligazón es por nombre: no hay forma de saber si dos
    homónimos son la misma persona. Devuelve recuentos, nunca nombres.
    """
    chave = chave or leer_chave()
    if "grupo_ambiguo" in participacions.columns:
        amb = participacions["grupo_ambiguo"].fillna(False).astype(bool)
    else:
        amb = pd.Series(False, index=participacions.index)

    circ_seguro = set(participacions.loc[~amb, "persoa_id"].dropna())
    circ_ambiguo = set(participacions.loc[amb, "persoa_id"].dropna())
    circ_todos = circ_seguro | circ_ambiguo

    ins = persoas_inscritas(inscritos, chave)

    ss_todos = set(ss["persoa"].dropna())
    ss_unicos = set(ss.loc[~ss["repetido"].fillna(False), "persoa"].dropna())

    seguras = ss_unicos & circ_seguro
    dudosas = (ss_todos & circ_todos) - seguras

    total = len(ss_todos)
    minimo = len(seguras)
    maximo = minimo + len(dudosas)
    return {
        "persoas_ss": total,
        "correu_circuito_min": minimo,
        "correu_circuito_max": maximo,
        "pct_correu_min": round(100 * minimo / total, 1) if total else 0.0,
        "pct_correu_max": round(100 * maximo / total, 1) if total else 0.0,
        "inscrito_circuito_min": len(ss_unicos & ins),
        "inscrito_circuito_max": len(ss_todos & ins),
        "inscritos_circuito": len(ins),
    }


def pares_parecidos(nomes_a, nomes_b, umbral=0.9):
    """Nombres de `nomes_a` que se parecen a alguno de `nomes_b` sin ser iguales.

    Sirve para estimar los falsos negativos de la ligazón (erratas o el mismo nombre
    escrito de otra forma). Se compara con difflib y un prefiltro por palabra
    compartida, igual que con los inscritos que no corrieron. Solo devuelve recuentos.
    """
    a = sorted({str(n) for n in nomes_a if str(n).strip()})
    b = sorted({str(n) for n in nomes_b if str(n).strip()})
    if not a or not b:
        return {"comparados": len(a), "parecidos": 0}

    b_set = set(b)
    por_palabra = {}
    for nome in b:
        for palabra in nome.split():
            por_palabra.setdefault(palabra, set()).add(nome)

    parecidos = 0
    for nome in a:
        if nome in b_set:
            continue
        candidatos = set()
        for palabra in nome.split():
            candidatos |= por_palabra.get(palabra, set())
        if any(SequenceMatcher(None, nome, c).ratio() >= umbral for c in candidatos):
            parecidos += 1
    return {"comparados": len(a), "parecidos": parecidos}


def nomes_coas_mesmas_palabras(nomes_a, nomes_b):
    """Nombres de las dos listas con las mismas palabras en otro orden (falsos negativos)."""
    a = {tokens_ordenados(pd.Series([str(n)])).iloc[0] for n in nomes_a if str(n).strip()}
    b = {tokens_ordenados(pd.Series([str(n)])).iloc[0] for n in nomes_b if str(n).strip()}
    return len(a & b)


def cruce_por_grupo(ss, participacions, columnas):
    """Personas de la San Silvestre que pasan al circuito, agrupadas (sexo, categoría...).

    Devuelve personas, mínimo y máximo por grupo y sus porcentajes. El mínimo y el
    máximo se calculan igual que en `cruzar_circuito`: lo seguro primero y luego se
    añaden los nombres repetidos o ambiguos.
    """
    if "grupo_ambiguo" in participacions.columns:
        amb = participacions["grupo_ambiguo"].fillna(False).astype(bool)
    else:
        amb = pd.Series(False, index=participacions.index)
    circ_seguro = set(participacions.loc[~amb, "persoa_id"].dropna())
    circ_todos = circ_seguro | set(participacions.loc[amb, "persoa_id"].dropna())

    persoas = ss.dropna(subset=["persoa"]).drop_duplicates("persoa").copy()
    persoas["no_circuito_min"] = persoas["persoa"].isin(circ_seguro) & ~persoas["repetido"].fillna(False)
    persoas["no_circuito_max"] = persoas["persoa"].isin(circ_todos)

    taboa = (
        persoas.groupby(columnas, dropna=False)
        .agg(
            persoas_ss=("persoa", "size"),
            circuito_min=("no_circuito_min", "sum"),
            circuito_max=("no_circuito_max", "sum"),
        )
        .reset_index()
    )
    taboa["pct_min"] = (100 * taboa["circuito_min"] / taboa["persoas_ss"]).round(1)
    taboa["pct_max"] = (100 * taboa["circuito_max"] / taboa["persoas_ss"]).round(1)
    return taboa.sort_values("persoas_ss", ascending=False).reset_index(drop=True)


def comprobar_sen_persoais(df, etiqueta="tabla"):
    """Falla si la tabla lleva nombres, apellidos o dorsal."""
    atopadas = [c for c in COLUMNAS_PROHIBIDAS if c in df.columns]
    if atopadas:
        raise ValueError(f"{etiqueta}: no se puede mostrar ni guardar con {atopadas}")
    return True
