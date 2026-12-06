"""Datos meteorológicos diarios de MeteoGalicia.

Usa el servicio JSON oficial de datos diarios de estaciones, que MeteoGalicia
ofrece para consumir sus datos de forma automática:
    https://www.meteogalicia.gal/web/rss-georss-json
Documentación del servicio:
    https://meteo-estaticos.xunta.gal/datosred/infoweb/meteo/docs/rss/JSON_EstacionsDiarios_gl.pdf

Condiciones de uso (aviso legal de MeteoGalicia): uso libre citando como fuente a
MeteoGalicia y a la Consellería de Medio Ambiente e Cambio Climático (Xunta de Galicia).

La petición se hace con src.descarga.descargar, así que se respetan el User-Agent,
la pausa y la caché en datos/raw/.
"""

import json
from urllib.parse import urlencode

import pandas as pd

from src.descarga import descargar

URL_DIARIOS = "https://servizos.meteogalicia.gal/mgrss/observacion/datosDiariosEstacionsMeteo.action"

# Estación Coruña-Torre de Hércules (A Coruña, 21 m de altitud)
ESTACION_CORUNA = 10157

# Código del parámetro en MeteoGalicia -> nombre de la columna en nuestra tabla
PARAMETROS = {
    "TA_AVG_1.5m": "temperatura_media_c",
    "TA_MAX_1.5m": "temperatura_max_c",
    "TA_MIN_1.5m": "temperatura_min_c",
    "PP_SUM_1.5m": "chuvia_mm",  # L/m2 = mm
}

# Códigos de validación que aceptamos: 1 = válido original, 5 = válido interpolado.
# Los demás (0 sin validar, 2 sospechoso, 3 erróneo, 9 no registrado) se dejan vacíos.
VALIDACION_OK = {1, 5}


def datos_diarios(data_ini, data_fin, id_estacion=ESTACION_CORUNA, parametros=PARAMETROS):
    """Pide en una sola petición los datos diarios de una estación entre dos fechas.

    `data_ini` y `data_fin` son fechas (datetime.date o pandas.Timestamp).
    Devuelve un DataFrame con una fila por día: la columna `data` y una
    columna por parámetro, con los nombres de `parametros`.
    """
    consulta = urlencode({
        "idEst": id_estacion,
        "idParam": ",".join(parametros),
        "dataIni": data_ini.strftime("%d/%m/%Y"),
        "dataFin": data_fin.strftime("%d/%m/%Y"),
    })
    respuesta = json.loads(descargar(f"{URL_DIARIOS}?{consulta}"))

    filas = []
    for dia in respuesta["listDatosDiarios"]:
        fila = {"data": pd.Timestamp(dia["data"]).normalize()}
        for estacion in dia["listaEstacions"]:
            for medida in estacion["listaMedidas"]:
                codigo = medida["codigoParametro"]
                if codigo in parametros:
                    valido = medida["lnCodigoValidacion"] in VALIDACION_OK
                    fila[parametros[codigo]] = medida["valor"] if valido else None
        filas.append(fila)

    return pd.DataFrame(filas, columns=["data", *parametros.values()])
