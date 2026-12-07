"""Pruebas de src/investigacion.py con datos inventados."""

import pandas as pd
import pytest

from src.investigacion import (
    CUASI_FILA,
    CUASI_PERSOA,
    UMBRAL_K,
    bandas_idade,
    calcular_k,
    comprobar_entrega,
    contar_suprimidas,
    generalizar_idade,
    generalizar_tempo,
    perfil_persoa,
    preparar_entrega,
    suprimir_k_bajo,
)

BANDAS = {
    "SUB20": "Sub",
    "SUB23": "Sub",
    "SNR": "Senior",
    "MS1": "Master 1-2",
    "MS2": "Master 1-2",
    "MS3": "Master 3-4",
    "MS4": "Master 3-4",
    "ESPECIAL": "Especial",
}


def test_bandas_idade_lee_el_regulamento(tmp_path):
    reg = pd.DataFrame({
        "codigo": ["SUB20", "SUB23", "SNR", "MS1", "MS2", "MS3", "MS4", "ESPECIAL", "SC"],
        "nome": [
            "Sub 20", "Sub 23", "Sénior", "Máster 1", "Máster 2",
            "Máster 3", "Máster 4", "Especial", "Sen categoría",
        ],
    })
    ruta = tmp_path / "regulamento_categorias.csv"
    reg.to_csv(ruta, index=False)

    bandas = bandas_idade(ruta)
    assert bandas["SUB20"] == bandas["SUB23"] == "Sub"
    assert bandas["SNR"] == "Senior"
    assert bandas["MS1"] == bandas["MS2"] == "Master 1-2"
    assert bandas["MS3"] == bandas["MS4"] == "Master 3-4"
    assert bandas["ESPECIAL"] == "Especial"
    assert bandas["SC"] == "Descoñecida"


def test_generalizar_idade_usa_las_bandas():
    serie = pd.Series(["SUB20", "SNR", "MS2", "MS4", "ESPECIAL", None, "RARO"])
    assert list(generalizar_idade(serie, BANDAS)) == [
        "Sub", "Senior", "Master 1-2", "Master 3-4", "Especial", "Descoñecida", "Descoñecida",
    ]


def test_generalizar_tempo_en_minutos_y_tramos():
    serie = pd.Series([0, 59, 60, 119, 300, None], dtype="Float64")

    uno = generalizar_tempo(serie, 1)
    assert list(uno.iloc[:5]) == [0, 0, 1, 1, 5]
    assert pd.isna(uno.iloc[5])

    dos = generalizar_tempo(serie, 2)
    assert list(dos.iloc[:5]) == [0, 0, 0, 0, 4]

    cinco = generalizar_tempo(serie, 5)
    assert list(cinco.iloc[:5]) == [0, 0, 0, 0, 5]


def test_preparar_entrega_quita_vacios_y_solo_columnas_permitidas():
    participacions = pd.DataFrame({
        "persoa_id": ["p1", "p2", None],
        "orden": [1, 2, 3],
        "evento_id": [3210, 3211, 3212],
        "inscricion": ["circuito", "proba", "proba"],
        "sexo": ["F", "M", "F"],
        "categoria": ["SUB20", "MS2", "SNR"],
        "grupo_categoria": ["Idade", "Idade", "Idade"],
        "posto_sexo": [1, 1, 1],
        "posto_categoria": [1, 1, 1],
        "puesto": [1, 1, 1],
        "tempo_s": [1230.0, 1300.0, None],
        "tempo_estado": ["ok", "ok", "falta"],
        "grupo_ambiguo": [False, False, False],
        "dudoso": [None, None, None],
    })

    entrega, quitadas = preparar_entrega(participacions, tramo_min=1, bandas=BANDAS)

    assert quitadas == 1
    assert list(entrega.columns) == ["persoa_id", "orden", "sexo", "banda_edad", "inscricion", "tramo_min"]
    assert list(entrega["persoa_id"]) == ["p1", "p2"]
    assert list(entrega["banda_edad"]) == ["Sub", "Master 1-2"]
    assert list(entrega["tramo_min"]) == [20, 21]


def test_perfil_persoa_excluye_vacios_y_ambiguos():
    participacions = pd.DataFrame({
        "persoa_id": ["p1", "p1", "p2", "p3", None],
        "orden": [1, 2, 1, 1, 1],
        "inscricion": ["circuito", "circuito", "proba", "circuito", "circuito"],
        "sexo": ["F", "F", "M", "M", "F"],
        "categoria": ["SUB20", "SUB20", "MS2", "MS3", "SNR"],
        "grupo_ambiguo": [False, False, False, True, False],
    })

    perfil, resumo = perfil_persoa(participacions, bandas=BANDAS)

    assert resumo == {"excluidas_vacias": 1, "excluidas_ambiguas": 1}
    assert len(perfil) == 2
    fila = perfil.set_index("persoa_id").loc["p1"]
    assert fila["n_carreiras"] == 2
    assert fila["inscricion"] == "circuito"
    assert fila["sexo"] == "F"
    assert fila["banda_edad"] == "Sub"


def test_calcular_k_es_el_grupo_mas_pequeno():
    df = pd.DataFrame({"a": ["x", "x", "x", "y"], "b": [1, 1, 1, 1]})
    assert calcular_k(df, ["a"]) == 1
    assert calcular_k(df, ["b"]) == 4


def test_suprimir_k_bajo_quita_grupos_pequenos():
    df = pd.DataFrame({
        "orden": [1, 1, 1, 1, 1, 2],
        "grupo": ["g1", "g1", "g1", "g1", "g1", "g2"],
    })
    resultado = suprimir_k_bajo(df, ["grupo"], umbral=UMBRAL_K)
    assert len(resultado) == 5
    assert set(resultado["orden"]) == {1}


def test_contar_suprimidas_por_carrera():
    df = pd.DataFrame({
        "orden": [1, 1, 1, 1, 1, 2],
        "grupo": ["g1", "g1", "g1", "g1", "g1", "g2"],
    })
    conteo = contar_suprimidas(df, ["grupo"], umbral=UMBRAL_K)
    assert conteo.to_dict() == {2: 1}


def test_comprobar_entrega_falla_con_columnas_prohibidas():
    assert comprobar_entrega(pd.DataFrame({"persoa_id": ["p1"]})) is True
    for col in ["nombre", "apellidos", "dorsal", "puesto", "posto_sexo", "posto_categoria"]:
        with pytest.raises(ValueError):
            comprobar_entrega(pd.DataFrame({col: ["x"]}))


def test_generalizar_idade_reconoce_esp():
    serie = pd.Series(["ESP", "ESPECIAL", "NO"])
    assert list(generalizar_idade(serie, BANDAS)) == ["Especial", "Especial", "Descoñecida"]
