"""Scraping de los resultados de corunacorre.com.

La web organiza los resultados en tres niveles: edición -> carreras -> categorías.
Todo se descubre siguiendo los enlaces, sin números fijados a mano:

    índice de ediciones  /gl/web/resultado/
      -> edición actual   /gl/web/resultado/edicion-63
        -> carreras        /gl/web/resultado/edicion-63/eventos
          -> categorías     /gl/web/resultado/evento-3210
            -> Absoluta      /gl/web/resultado/competicion-17059?page=N

Todas las páginas se piden con src.descarga.descargar, así que se respetan
el User-Agent, la pausa y la caché en datos/raw/.
"""

import re
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup

from src.descarga import descargar

URL_INDICE = "https://corunacorre.com/gl/web/resultado/"


def _sopa(url):
    """Descarga (o lee de datos/raw/) una página y la devuelve analizada."""
    return BeautifulSoup(descargar(url), "lxml")


def _texto(etiqueta):
    """Texto de una etiqueta sin espacios repetidos."""
    return " ".join(etiqueta.get_text(" ", strip=True).split())


def url_edicion_actual(url_indice=URL_INDICE):
    """Busca en el índice el enlace cuyo texto es «Edición actual»."""
    for a in _sopa(url_indice).find_all("a", href=True):
        if "/resultado/edicion-" in a["href"] and _texto(a).casefold() == "edición actual":
            return urljoin(url_indice, a["href"])
    raise ValueError("No se encontró el enlace a la edición actual")


def carreras(url_edicion):
    """Lista las carreras de una edición, en el orden en que aparecen (el del circuito).

    Devuelve una lista de diccionarios con: orden, evento_id, carrera y url.
    """
    # La edición enlaza a su lista de carreras («POR EVENTO»)
    sopa = _sopa(url_edicion)
    enlace = sopa.find("a", href=re.compile(r"/eventos/?$"))
    if enlace is None:
        raise ValueError(f"No se encontró la lista de carreras en {url_edicion}")
    url_eventos = urljoin(url_edicion, enlace["href"])

    lista = []
    vistos = set()
    for a in _sopa(url_eventos).find_all("a", href=True):
        encontrado = re.search(r"/resultado/evento-(\d+)", a["href"])
        if encontrado and encontrado.group(1) not in vistos:
            vistos.add(encontrado.group(1))
            lista.append({
                "orden": len(lista) + 1,
                "evento_id": int(encontrado.group(1)),
                "carrera": _texto(a),
                "url": urljoin(url_eventos, a["href"]),
            })
    return lista


def url_absoluta(url_carrera):
    """Busca la categoría Absoluta de una carrera por el texto del enlace, no por su posición."""
    candidatas = [
        urljoin(url_carrera, a["href"])
        for a in _sopa(url_carrera).find_all("a", href=True)
        if "/resultado/competicion-" in a["href"] and _texto(a).casefold().startswith("absoluta")
    ]
    if len(candidatas) != 1:
        raise ValueError(f"Se esperaba 1 enlace Absoluta en {url_carrera} y hay {len(candidatas)}")
    return candidatas[0]


def paginas(url_categoria):
    """Recorre todas las páginas de una categoría siguiendo el enlace «Seguinte».

    No necesita saber cuántas páginas hay: se para cuando la página no tiene «Seguinte».
    Devuelve (número de página, url, html) de cada una.
    """
    url = url_categoria
    numero = 1
    while url:
        html = descargar(url)
        yield numero, url, html
        seguinte = BeautifulSoup(html, "lxml").select_one(".pagination li.next a")
        url = urljoin(url, seguinte["href"]) if seguinte else None
        numero += 1


def tabla(html):
    """Extrae la tabla de una página a un DataFrame.

    Se quitan las columnas sin cabecera: en los resultados es una casilla de
    selección sin datos; la tabla de inscritos no tiene ninguna.
    Todo se lee como texto: la limpieza de tipos se hace en 02_calidade.
    """
    sopa = BeautifulSoup(html, "lxml")
    tablas = sopa.find_all("table")
    if len(tablas) != 1:
        raise ValueError(f"Se esperaba 1 tabla y hay {len(tablas)}")

    cabeceras = [_texto(th) for th in tablas[0].find_all("th")]
    con_cabecera = [i for i, nombre in enumerate(cabeceras) if nombre]
    filas = []
    for tr in tablas[0].find_all("tr"):
        celdas = tr.find_all("td")
        if celdas:  # la fila de cabecera no tiene <td>
            filas.append([_texto(celdas[i]) for i in con_cabecera])
    return pd.DataFrame(filas, columns=[cabeceras[i] for i in con_cabecera], dtype="string")


def _todas_las_paginas(url):
    """Junta en un DataFrame la tabla de todas las páginas, con una columna `pagina`."""
    trozos = []
    for numero, _, html in paginas(url):
        df = tabla(html)
        df.insert(0, "pagina", numero)
        trozos.append(df)
    return pd.concat(trozos, ignore_index=True)


def comprobar_paginas(df):
    """Comprueba que el número de filas es coherente con el número de páginas.

    Todas las páginas menos la última deben tener el mismo número de filas,
    y la última entre 1 y ese número. Si algo no cuadra, lanza un error.
    Devuelve un resumen: páginas, filas por página, filas de la última y total.
    """
    por_pagina = df.groupby("pagina").size().sort_index()
    paginas_seguidas = list(por_pagina.index) == list(range(1, len(por_pagina) + 1))
    if not paginas_seguidas:
        raise ValueError("Faltan páginas: la numeración no es 1, 2, 3...")

    completas = por_pagina.iloc[:-1]
    ultima = int(por_pagina.iloc[-1])
    tamano = int(completas.iloc[0]) if len(completas) else ultima
    if not (completas == tamano).all():
        raise ValueError("Hay páginas intermedias con distinto número de filas")
    if not 1 <= ultima <= tamano:
        raise ValueError(f"La última página tiene {ultima} filas y las demás {tamano}")

    return {
        "paginas": len(por_pagina),
        "filas_por_pagina": tamano,
        "filas_ultima": ultima,
        "filas": len(df),
    }


def resultados_carrera(carrera):
    """Descarga y junta todas las páginas de la Absoluta de una carrera.

    `carrera` es un diccionario de los que devuelve carreras().
    Devuelve un DataFrame con todas las filas y columnas para identificar la carrera.
    """
    df = _todas_las_paginas(url_absoluta(carrera["url"]))
    df.insert(0, "carrera", carrera["carrera"])
    df.insert(0, "evento_id", carrera["evento_id"])
    df.insert(0, "orden", carrera["orden"])
    return df


URL_INSCRITOS = "https://corunacorre.com/gl/web/inscripcion/listado/"
COLUMNAS_INSCRITOS = ["pagina", "Nombre", "Apellidos", "Dorsal"]


def inscritos(url=URL_INSCRITOS):
    """Descarga la lista de inscritos en el circuito.

    Solo se guardan nombre, apellidos y dorsal: «Pagado» (fecha y hora del pago)
    y «Estado» (siempre vacío) no hacen falta para saber quién está inscrito.
    """
    return _todas_las_paginas(url)[COLUMNAS_INSCRITOS]
