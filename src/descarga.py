"""Descarga responsable de páginas web.

Cada página se guarda en bytes en datos/raw/ y no se vuelve a descargar si ya existe.
Entre dos peticiones reales al servidor pasa al menos PAUSA_SEGUNDOS.

Uso desde un notebook:
    from src.descarga import descargar
    contenido = descargar("https://corunacorre.com/gl/web/resultado/")
"""

import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

# Raíz del repositorio: la carpeta que contiene src/
RAIZ = Path(__file__).resolve().parents[1]
CARPETA_RAW = RAIZ / "datos" / "raw"

USER_AGENT = (
    "p2-coruna-corre/1.0 "
    "(proyecto académico; contacto: danielsanchezmasteria@gmail.com)"
)
PAUSA_SEGUNDOS = 1.0
TIMEOUT_SEGUNDOS = 30

# Momento de la última petición real al servidor (None si aún no hubo ninguna)
_ultima_peticion = None


def nombre_fichero(url):
    """Convierte una URL en un nombre de fichero único y estable.

    Incluye el dominio, la ruta y los parámetros, para que dos URL distintas
    nunca den el mismo nombre. Por ejemplo:
        https://corunacorre.com/gl/web/resultado/evento-3216?page=2
        -> corunacorre_com_gl_web_resultado_evento_3216_page_2.html
    """
    partes = urlsplit(url)
    texto = partes.netloc + partes.path
    if partes.query:
        texto += "_" + partes.query
    texto = re.sub(r"[^A-Za-z0-9]+", "_", texto).strip("_")
    return texto + ".html"


def _esperar_turno():
    """Espera lo necesario para que pase al menos PAUSA_SEGUNDOS desde la última petición."""
    if _ultima_peticion is not None:
        transcurrido = time.monotonic() - _ultima_peticion
        if transcurrido < PAUSA_SEGUNDOS:
            time.sleep(PAUSA_SEGUNDOS - transcurrido)


def descargar(url, carpeta=CARPETA_RAW):
    """Devuelve los bytes de una página, descargándola solo si no está ya guardada.

    - Si la página existe en `carpeta`, se lee del disco: no hay petición ni pausa.
    - Si no existe, se descarga con nuestro User-Agent, respetando la pausa,
      y se guarda tal cual (en bytes) antes de devolverla.
    - Si el servidor responde con un error (404, 500...), se lanza una excepción
      y no se guarda nada.
    """
    global _ultima_peticion

    ruta = Path(carpeta) / nombre_fichero(url)
    if ruta.exists():
        return ruta.read_bytes()

    _esperar_turno()
    try:
        respuesta = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT_SEGUNDOS,
        )
    finally:
        # La pausa cuenta aunque la petición falle: el servidor sí recibió la petición
        _ultima_peticion = time.monotonic()
    respuesta.raise_for_status()

    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(respuesta.content)
    return respuesta.content
