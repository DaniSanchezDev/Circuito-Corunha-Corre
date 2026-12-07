"""Pruebas de src/sansilvestre.py con datos inventados (nunca datos reales)."""

import pandas as pd
import pytest

from src.integracion import pseudonimizar
from src.sansilvestre import (
    codigos_categoria,
    comprobar_sen_persoais,
    cruce_por_grupo,
    cruzar_circuito,
    limpar_san_silvestre,
    nomes_coas_mesmas_palabras,
    pares_parecidos,
    persoas_inscritas,
    preparar_ss,
)

CHAVE = "clave-de-pruebas-para-los-tests-1234567890"

# Tabla bruta como la que devuelve la web (columnas de la San Silvestre)
SS_BRUTO = pd.DataFrame({
    "pagina": [1, 1, 1, 1, 2],
    "Puesto": ["1", "2", "3", "4", "5"],
    "Dorsal": ["139", "1", "94", "136", "3"],
    "Nombre": ["Ana", "Luis", "Ana", "Marta", ""],
    "Apellidos": ["López", "Pérez", "López", "Gil", ""],
    "P. Sexo": ["F-1", "M-1", "F-2", "F-3", "M-2"],
    "P. Categoria": ["SNF-1", "SNM-1", "SNF-2", "VTBF-1", "SNM-2"],
    "Tempo": ["00:23:07", "00:23:17", "", "xx:yy", "00:30:00"],
})


def _persoa(nome):
    """Código HMAC del nombre ya normalizado, con la clave de pruebas."""
    return pseudonimizar(nome, CHAVE)


def test_limpar_san_silvestre_separa_sexo_categoria_y_tiempos():
    limpo = limpar_san_silvestre(SS_BRUTO)

    assert list(limpo["sexo"]) == ["F", "M", "F", "F", "M"]
    assert list(limpo["posto_sexo"]) == [1, 1, 2, 3, 2]
    assert list(limpo["categoria"]) == ["SN", "SN", "SN", "VTB", "SN"]
    assert list(limpo["sexo_categoria"]) == ["F", "M", "F", "F", "M"]
    assert list(limpo["posto_categoria"]) == [1, 1, 2, 1, 2]
    assert list(limpo["puesto"]) == [1, 2, 3, 4, 5]

    assert list(limpo["tempo_estado"]) == ["ok", "ok", "falta", "formato_invalido", "ok"]
    assert limpo["tempo_s"].iloc[0] == 23 * 60 + 7
    assert pd.isna(limpo["tempo_s"].iloc[2])
    assert pd.isna(limpo["tempo_s"].iloc[3])


def test_preparar_ss_quita_nombres_y_dorsal():
    limpo, resumo = preparar_ss(SS_BRUTO, chave=CHAVE)

    # Ninguna columna con datos personales puede sobrevivir
    for col in ("Nombre", "Apellidos", "Dorsal", "nombre", "apellidos", "dorsal"):
        assert col not in limpo.columns

    assert limpo["persoa"].iloc[0] == _persoa("ANA LOPEZ")
    assert limpo["persoa"].iloc[1] == _persoa("LUIS PEREZ")
    # Un nombre vacío no recibe código: no se pueden juntar todos los vacíos
    assert pd.isna(limpo["persoa"].iloc[4])

    assert resumo["filas"] == 5
    assert resumo["sen_nome"] == 1


def test_preparar_ss_marca_los_nombres_repetidos():
    limpo, resumo = preparar_ss(SS_BRUTO, chave=CHAVE)

    # Ana López aparece dos veces: no se puede asegurar que sea la misma persona
    assert list(limpo["repetido"]) == [True, False, True, False, False]
    assert resumo["nomes_repetidos"] == 1
    assert resumo["persoas_con_nome_repetido"] == 2
    assert resumo["persoas_distintas"] == 3


def test_limpar_san_silvestre_reconoce_sen_categoria():
    """En la web las personas sin categoría vienen como NO-1, NO-2... y sí tienen puesto."""
    df = pd.DataFrame({
        "pagina": [1, 1],
        "Puesto": ["300", "301"],
        "Dorsal": ["77", "78"],
        "Nombre": ["Ana", "Luis"],
        "Apellidos": ["López", "Pérez"],
        "P. Sexo": ["F-1", "M-1"],
        "P. Categoria": ["NO-7", "SNM-1"],
        "Tempo": ["00:40:00", "00:41:00"],
    })
    limpo = limpar_san_silvestre(df)

    assert limpo["categoria"].iloc[0] == "NO"
    assert limpo["posto_categoria"].iloc[0] == 7
    assert pd.isna(limpo["sexo_categoria"].iloc[0])
    # El sexo del puesto por sexo se mantiene
    assert limpo["sexo"].iloc[0] == "F"


def test_comprobar_sen_persoais_falla_con_dorsal():
    assert comprobar_sen_persoais(pd.DataFrame({"persoa": ["abc"]})) is True
    for col in ("Nombre", "Apellidos", "Dorsal", "nombre", "dorsal"):
        with pytest.raises(ValueError):
            comprobar_sen_persoais(pd.DataFrame({col: ["x"]}))


def test_codigos_categoria_cuenta_sin_sexo_ni_puesto():
    conteo = codigos_categoria(SS_BRUTO)
    assert conteo["SN"] == 4
    assert conteo["VTB"] == 1


def test_persoas_inscritas_usa_el_mismo_hmac():
    inscritos = pd.DataFrame({
        "pagina": [1, 1, 2],
        "nombre": ["Luis", "Ana", ""],
        "apellidos": ["Pérez", "López", ""],
        "dorsal": ["1", "139", "3"],
    })
    persoas = persoas_inscritas(inscritos, chave=CHAVE)

    assert persoas == {_persoa("LUIS PEREZ"), _persoa("ANA LOPEZ")}


def test_cruzar_circuito_da_un_rango_con_los_dudosos():
    """El mínimo cuenta solo lo seguro; el máximo añade los nombres repetidos."""
    limpo, _ = preparar_ss(SS_BRUTO, chave=CHAVE)

    participacions = pd.DataFrame({
        # Luis y Marta corrieron el circuito; "Ana" solo aparece como grupo ambiguo
        "persoa_id": [_persoa("LUIS PEREZ"), _persoa("MARTA GIL"), _persoa("ANA LOPEZ")],
        "grupo_ambiguo": [False, False, True],
    })
    inscritos = pd.DataFrame({
        "pagina": [1, 1],
        "nombre": ["Luis", "Ana"],
        "apellidos": ["Pérez", "López"],
        "dorsal": ["1", "139"],
    })

    rango = cruzar_circuito(limpo, participacions, inscritos, chave=CHAVE)

    # Personas de la San Silvestre: Ana, Luis y Marta (el nombre vacío no cuenta)
    assert rango["persoas_ss"] == 3
    # Seguro: Luis (nombre único y no ambiguo en el circuito). Marta es segura también.
    assert rango["correu_circuito_min"] == 2
    # Dudoso: Ana está repetida en la San Silvestre y es ambigua en el circuito
    assert rango["correu_circuito_max"] == 3
    assert rango["inscrito_circuito_min"] == 1
    assert rango["inscrito_circuito_max"] == 2
    assert rango["inscritos_circuito"] == 2


def test_cruzar_circuito_sin_participacions_devuelve_ceros():
    limpo, _ = preparar_ss(SS_BRUTO, chave=CHAVE)
    participacions = pd.DataFrame({"persoa_id": pd.Series(dtype="object")})
    inscritos = pd.DataFrame({"nombre": [], "apellidos": [], "dorsal": [], "pagina": []})

    rango = cruzar_circuito(limpo, participacions, inscritos, chave=CHAVE)

    assert rango["correu_circuito_min"] == 0
    assert rango["correu_circuito_max"] == 0
    assert rango["pct_correu_min"] == 0.0


def test_pares_parecidos_cuenta_erratas_sin_nombres():
    resultado = pares_parecidos(["MARTA GILL", "ANA LOPEZ"], ["MARTA GIL", "ANA LOPEZ"])
    # "ANA LOPEZ" coincide exacto (no cuenta como errata); "MARTA GILL" es una errata
    assert resultado == {"comparados": 2, "parecidos": 1}


def test_pares_parecidos_sin_listas():
    assert pares_parecidos([], ["ANA LOPEZ"]) == {"comparados": 0, "parecidos": 0}


def test_nomes_coas_mesmas_palabras_detecta_el_orden_cambiado():
    assert nomes_coas_mesmas_palabras(["PEREZ LUIS"], ["LUIS PEREZ"]) == 1
    assert nomes_coas_mesmas_palabras(["PEREZ LUIS"], ["LUIS GIL"]) == 0


def test_cruce_por_grupo_da_minimo_y_maximo_por_sexo():
    limpo, _ = preparar_ss(SS_BRUTO, chave=CHAVE)
    participacions = pd.DataFrame({
        "persoa_id": [_persoa("LUIS PEREZ"), _persoa("MARTA GIL"), _persoa("ANA LOPEZ")],
        "grupo_ambiguo": [False, False, True],
    })

    tabla = cruce_por_grupo(limpo, participacions, ["sexo"]).set_index("sexo")

    # Mujeres: Marta (segura) y Ana (nombre repetido -> solo cuenta en el máximo)
    assert tabla.loc["F", "persoas_ss"] == 2
    assert tabla.loc["F", "circuito_min"] == 1
    assert tabla.loc["F", "circuito_max"] == 2
    assert tabla.loc["F", "pct_min"] == 50.0
    assert tabla.loc["F", "pct_max"] == 100.0
    # Hombres: Luis, que sí es una coincidencia segura
    assert tabla.loc["M", "circuito_min"] == 1
    assert tabla.loc["M", "circuito_max"] == 1

