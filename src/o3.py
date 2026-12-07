"""O3 · Edición anterior del circuito.

Reutiliza sin duplicar código:
  - src.descarga.descargar          (Dani): descarga responsable con caché en datos/raw/
  - src.corunacorre                 (Dani): carreras, Absoluta, páginas y comprobación
  - src.limpeza                     (Roberto): perfil y limpieza
  - src.integracion                 (Mateo): nombre normalizado, clave y HMAC

Lo único nuevo es: localizar otras ediciones en el índice de resultados, poner un
nombre corto común a las carreras de los dos años y añadir el código de persona
(mismo HMAC que Mateo, así los códigos coinciden con participacions.csv).
"""

import re
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup

from src.corunacorre import URL_INDICE, carreras, comprobar_paginas, resultados_carrera
from src.descarga import descargar
from src.integracion import leer_chave, nome_completo, normalizar_nome, pseudonimizar

# Palabra que identifica cada carrera en su nombre, sea cual sea el año
CARREIRAS_CURTAS = {
    "TORRE": "Torre de Hércules",
    "MATOGRANDE": "Matogrande",
    "VISMA": "San Pedro de Visma",
    "ROSALES": "Os Rosales",
    "OZA": "Volta a Oza",
    "VENTORRILLO": "Ventorrillo",
    "MESOIRO": "Novo Mesoiro",
}


def edicions(url_indice=URL_INDICE):
    """Lista los enlaces a ediciones (/resultado/edicion-N) del índice: texto y URL."""
    sopa = BeautifulSoup(descargar(url_indice), "lxml")
    filas, vistas = [], set()
    for a in sopa.find_all("a", href=True):
        if re.search(r"/resultado/edicion-\d+/?$", a["href"]):
            url = urljoin(url_indice, a["href"])
            if url not in vistas:
                vistas.add(url)
                filas.append({"texto": " ".join(a.get_text(" ", strip=True).split()), "url": url})
    return pd.DataFrame(filas)


def url_edicion_por_texto(texto_buscado, url_indice=URL_INDICE):
    """URL de la edición cuyo enlace contiene `texto_buscado` (por ejemplo «2025»)."""
    ed = edicions(url_indice)
    atopadas = ed[ed["texto"].str.contains(texto_buscado, case=False, regex=False)]
    if len(atopadas) != 1:
        raise ValueError(
            f"Se esperaba 1 edición con «{texto_buscado}» y hay {len(atopadas)}. "
            f"Ediciones encontradas:\n{ed.to_string()}"
        )
    return atopadas.iloc[0]["url"]


def descargar_edicion(url_edicion, carpeta):
    """Descarga la Absoluta de todas las carreras de una edición y la guarda en `carpeta`.

    Mismo formato que 01_obtencion (carrera_<orden>_evento_<id>.csv), en una carpeta
    aparte para no mezclarla con la edición actual. Devuelve el resumen de páginas.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    resumen = []
    for c in carreras(url_edicion):
        df = resultados_carrera(c)
        comprobacion = comprobar_paginas(df)
        ruta = carpeta / f"carrera_{c['orden']}_evento_{c['evento_id']}.csv"
        df.to_csv(ruta, index=False, encoding="utf-8")
        resumen.append({"orden": c["orden"], "carrera": c["carrera"], **comprobacion})
    return pd.DataFrame(resumen)


def carreira_curta(nome):
    """Nombre corto común a todas las ediciones ('XIII CARREIRA POPULAR VOLTA A OZA' -> 'Volta a Oza')."""
    texto = normalizar_nome(pd.Series([str(nome)])).iloc[0]
    for clave, curta in CARREIRAS_CURTAS.items():
        if clave in texto:
            return curta
    return str(nome)


# ---------------------------------------------------------------- personas

def engadir_persoa(limpo, chave=None):
    """Añade `persoa`: el HMAC del nombre normalizado, con las funciones de Mateo.

    Misma regla que crear_participacions: un nombre vacío no recibe código.
    Si no se pasa la clave, se lee de .env con leer_chave (falla si falta o es mala).
    """
    chave = chave or leer_chave()
    limpo = limpo.copy()
    nome = nome_completo(limpo)
    limpo["persoa"] = nome.map(lambda c: pseudonimizar(c, chave) if c else pd.NA)
    return limpo
