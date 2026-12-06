"""Pruebas de src/integracion.py con datos inventados (nunca datos reales)."""

import pandas as pd
import pytest

from src.integracion import (
    cargar_inscritos,
    cargar_limpias,
    comprobar_columnas,
    comprobar_filas,
    comprobar_sen_persoais,
    cruzar_inscritos,
    nome_completo,
    normalizar_nome,
    perfil_inscritos,
    sen_persoais,
    tokens_ordenados,
)

COLUMNAS = [
    "orden", "evento_id", "carrera", "puesto", "dorsal", "nombre", "apellidos",
    "sexo", "posto_sexo", "categoria", "sexo_categoria", "posto_categoria",
    "grupo_categoria", "sexo_non_coincide", "tempo_estado", "tempo_s",
]


def test_comprobar_columnas_falla_si_falta_algo():
    df = pd.DataFrame({"a": [1]})
    with pytest.raises(ValueError):
        comprobar_columnas(df, ["a", "b"], "prueba")


def test_cargar_limpias_quita_espacios_y_lee_orden_como_numero(tmp_path):
    ruta = tmp_path / "carreiras_limpias.csv"
    pd.DataFrame([{
        "orden": "1", "evento_id": "3210", "carrera": " Carrera A ", "puesto": "1",
        "dorsal": " 100 ", "nombre": " Ana ", "apellidos": " Perez ", "sexo": "F",
        "posto_sexo": "1", "categoria": "SNR", "sexo_categoria": "F",
        "posto_categoria": "1", "grupo_categoria": "Idade", "sexo_non_coincide": "False",
        "tempo_estado": "ok", "tempo_s": "1230",
    }]).to_csv(ruta, index=False)

    df = cargar_limpias(ruta)
    assert df["nombre"].iloc[0] == "Ana"
    assert df["dorsal"].iloc[0] == "100"
    assert df["orden"].iloc[0] == 1
    assert list(df.columns) == COLUMNAS


def test_cargar_limpias_falla_si_falta_una_columna(tmp_path):
    ruta = tmp_path / "mal.csv"
    pd.DataFrame({"orden": [1], "evento_id": [3210]}).to_csv(ruta, index=False)
    with pytest.raises(ValueError):
        cargar_limpias(ruta)


def test_cargar_inscritos_pasa_las_columnas_a_minuscula_y_dorsal_es_texto(tmp_path):
    ruta = tmp_path / "inscritos.csv"
    pd.DataFrame({
        "pagina": ["1"], "Nombre": [" Ana "], "Apellidos": [" Perez "], "Dorsal": ["0100"],
    }).to_csv(ruta, index=False)

    df = cargar_inscritos(ruta)
    assert list(df.columns) == ["pagina", "nombre", "apellidos", "dorsal"]
    assert df["dorsal"].iloc[0] == "0100"


def test_normalizar_nome_quita_tildes_espacios_y_signos():
    serie = pd.Series(["  García   Pérez ", "Núñez", "O'Neil", "Pérez-López", ""])
    assert list(normalizar_nome(serie)) == [
        "GARCIA PEREZ", "NUNEZ", "O NEIL", "PEREZ LOPEZ", "",
    ]


def test_nome_completo_junta_nombre_y_apellidos():
    df = pd.DataFrame({"nombre": ["Ana"], "apellidos": ["Pérez García"]})
    assert nome_completo(df).iloc[0] == "ANA PEREZ GARCIA"


def test_tokens_ordenados_igual_aunque_cambie_el_orden():
    serie = pd.Series(["PEREZ GARCIA", "GARCIA PEREZ"])
    a, b = tokens_ordenados(serie)
    assert a == b == "GARCIA PEREZ"


def test_comprobar_filas_pasa_y_falla():
    assert comprobar_filas(3, 3) == 3
    assert comprobar_filas(pd.DataFrame({"a": [1, 2]}), 2) == 2
    with pytest.raises(ValueError):
        comprobar_filas(3, 4)


def test_sen_persoais_quita_nombres_dorsal_y_normalizados():
    df = pd.DataFrame({
        "orden": [1], "nombre": ["Ana"], "apellidos": ["Perez"], "dorsal": ["1"],
        "nome_norm": ["ANA PEREZ"], "sexo": ["F"],
    })
    limpio = sen_persoais(df)
    assert list(limpio.columns) == ["orden", "sexo"]


def test_comprobar_sen_persoais_falla_si_hay_dorsal():
    with pytest.raises(ValueError):
        comprobar_sen_persoais(pd.DataFrame({"orden": [1], "dorsal": ["1"]}))
    assert comprobar_sen_persoais(pd.DataFrame({"orden": [1], "sexo": ["F"]})) is True


def test_perfil_inscritos_cuenta_los_problemas():
    inscritos = pd.DataFrame({
        "pagina": ["1"] * 6,
        "nombre": ["Ana", "Ana", "Rosa", "Mario", "Maria", "Ana"],
        "apellidos": ["Perez", "Perez", "Diaz", "Diaz", "Lopez", "Perez"],
        "dorsal": ["100", "100", "500", "500", "", "300"],
    })
    p = perfil_inscritos(inscritos)
    assert p["filas"] == 6
    assert p["dorsais_vacios"] == 1
    assert p["dorsais_duplicados"] == 2
    assert p["dorsais_ambiguos"] == 1
    assert p["nomes_duplicados"] == 2


def test_cruzar_inscritos_marca_circuito_proba_y_motivos_de_duda():
    limpias = pd.DataFrame({
        "orden": [1, 1, 2, 2, 3],
        "puesto": ["1", "2", "1", "2", "1"],
        "dorsal": ["100", "200", "300", "999", "500"],
        "nombre": ["Ana", "Luis", "Maria", "Xurxo", "Xiana"],
        "apellidos": ["Perez", "Gomez", "Lopez", "Vazquez", "Vaz"],
        "sexo": ["F", "M", "F", "F", "F"],
    })
    inscritos = pd.DataFrame({
        "pagina": ["1"] * 5,
        "nombre": ["Ana", "Pedro", "Maria", "Rosa", "Mario"],
        "apellidos": ["Perez", "Ruiz", "Lopez", "Diaz", "Diaz"],
        "dorsal": ["100", "200", "400", "500", "500"],
    })

    cruzado = cruzar_inscritos(limpias, inscritos)
    assert len(cruzado) == len(limpias)
    assert list(cruzado["inscricion"]) == ["circuito", "proba", "proba", "proba", "proba"]
    assert list(cruzado["dudoso"].fillna("")) == [
        "", "dorsal_sen_nome", "nome_sen_dorsal", "", "dorsal_ambiguo",
    ]


def test_cruzar_inscritos_no_duplica_filas_con_dorsal_repetido():
    limpias = pd.DataFrame({"dorsal": ["1"], "nombre": ["Ana"], "apellidos": ["Perez"]})
    inscritos = pd.DataFrame({
        "pagina": ["1", "2"],
        "nombre": ["Ana", "Ana"],
        "apellidos": ["Perez", "Perez"],
        "dorsal": ["1", "1"],
    })
    cruzado = cruzar_inscritos(limpias, inscritos)
    assert len(cruzado) == 1
    assert cruzado["inscricion"].iloc[0] == "circuito"
