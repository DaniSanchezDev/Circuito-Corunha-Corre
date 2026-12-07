"""Pruebas de src/integracion.py con datos inventados (nunca datos reales)."""

import pandas as pd
import pytest

from src.integracion import (
    candidatos_union,
    cargar_inscritos,
    cargar_limpias,
    comparar_dorsal_sen_nome,
    comprobar_colisions,
    comprobar_columnas,
    comprobar_dorsal,
    comprobar_filas,
    comprobar_sen_persoais,
    crear_carreiras,
    crear_participacions,
    cruzar_inscritos,
    erratas_entre_persoas,
    guardar_limpio,
    inscritos_sin_correr,
    inscritos_sin_correr_parecidos,
    leer_chave,
    marcar_ambiguos,
    nome_completo,
    nomes_con_categoria_distinta,
    normalizar_nome,
    perfil_inscritos,
    pseudonimizar,
    regra_nome_sen_dorsal,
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
    ruta = tmp_path / "carreiras_limpas.csv"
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


def _regulamento_inventado():
    return pd.DataFrame({
        "orde": [1, 2], "id_evento": [3210, 3211], "carreira": ["Carrera A", "Carrera B"],
        "data": ["2026-03-14", "2026-04-12"], "distancia_absoluta_m": [6625, 6540],
        "url_evento": ["u1", "u2"], "observacions": ["", ""],
    })


def _cruzado_inventado():
    return pd.DataFrame({
        "orden": [1, 1, 2],
        "puesto": ["1", "2", "1"],
        "dorsal": ["1", "2", "3"],
        "nombre": ["Ana", "Luis", "Rosa"],
        "apellidos": ["Perez", "Gomez", "Diaz"],
        "sexo": ["F", "M", "F"],
        "inscricion": ["circuito", "proba", "circuito"],
    })


def test_crear_carreiras_renombra_y_cuenta_sin_cambiar_filas():
    carreiras = crear_carreiras(_regulamento_inventado(), _cruzado_inventado())
    assert len(carreiras) == 2
    assert "orden" in carreiras.columns and "orde" not in carreiras.columns
    assert list(carreiras["participantes"]) == [2, 1]
    assert list(carreiras["inscritos"]) == [1, 1]
    assert list(carreiras["por_proba"]) == [1, 0]
    assert list(carreiras["mulleres"]) == [1, 1]
    assert list(carreiras["homes"]) == [1, 0]


def test_crear_carreiras_une_meteorologia_solo_si_se_pasa():
    meteo = pd.DataFrame({
        "orden": [1, 2], "temperatura_c": [12.5, 15.0], "precipitacion_mm": [0.0, 3.2],
    })
    carreiras = crear_carreiras(_regulamento_inventado(), _cruzado_inventado(), meteo)
    assert "temperatura_c" in carreiras.columns
    assert len(carreiras) == 2

    with pytest.raises(ValueError):
        crear_carreiras(_regulamento_inventado(), _cruzado_inventado(), pd.DataFrame({"dia": [1, 2]}))


def test_crear_carreiras_une_meteorologia_con_orde_y_sin_duplicar_columnas():
    meteo = pd.DataFrame({
        "orde": [1, 2],
        "carreira": ["Otra A", "Otra B"],
        "data": ["2026-03-14", "2026-04-12"],
        "temperatura_media_c": [12.0, 15.0],
        "chuvia_mm": [0.0, 3.2],
    })
    carreiras = crear_carreiras(_regulamento_inventado(), _cruzado_inventado(), meteo)
    assert "temperatura_media_c" in carreiras.columns
    assert "chuvia_mm" in carreiras.columns
    assert "orde" not in carreiras.columns
    assert "id_evento" not in carreiras.columns
    assert "carreira" not in carreiras.columns
    assert len(carreiras) == 2


def test_guardar_limpio_escribe_y_falla_con_datos_personales(tmp_path):
    ruta = guardar_limpio(pd.DataFrame({"orden": [1], "sexo": ["F"]}), tmp_path / "carreiras.csv")
    assert ruta.exists()

    with pytest.raises(ValueError):
        guardar_limpio(pd.DataFrame({"orden": [1], "dorsal": ["1"]}), tmp_path / "mal.csv")


# ---------------------------------------------------------------- clave y HMAC

def test_leer_chave_lee_y_valida(tmp_path):
    ruta = tmp_path / ".env"
    ruta.write_text("CHAVE_HMAC=clave_de_prueba_0123456789abcdef\n", encoding="utf-8")
    assert leer_chave(ruta) == "clave_de_prueba_0123456789abcdef"

    ruta.write_text("CHAVE_HMAC=corta\n", encoding="utf-8")
    with pytest.raises(ValueError):
        leer_chave(ruta)

    ruta.write_text("CHAVE_HMAC=pon_aqui_la_clave_secreta\n", encoding="utf-8")
    with pytest.raises(ValueError):
        leer_chave(ruta)

    ruta.write_text("CHAVE_HMAC=\n", encoding="utf-8")
    with pytest.raises(ValueError):
        leer_chave(ruta)

    ruta.write_text("OTRA_COSA=1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        leer_chave(ruta)

    with pytest.raises(FileNotFoundError):
        leer_chave(tmp_path / "no_existe.env")


def test_pseudonimizar_es_estable_y_distinto():
    a = pseudonimizar("ANA PEREZ", "clave1")
    b = pseudonimizar("ANA PEREZ", "clave1")
    c = pseudonimizar("LUIS GOMEZ", "clave1")
    d = pseudonimizar("ANA PEREZ", "clave2")
    assert a == b
    assert a != c
    assert a != d
    assert len(a) == 12
    with pytest.raises(ValueError):
        pseudonimizar("ANA PEREZ", "")


def test_comprobar_colisions_cuenta_repetidos():
    assert comprobar_colisions(["a", "b", "c"]) == 0
    assert comprobar_colisions(["a", "a", "b"]) == 1


def test_comprobar_dorsal_detecta_conflictos():
    df = pd.DataFrame({
        "orden": [1, 2, 1, 2, 1, 2, 1, 1],
        "dorsal": ["1", "1", "2", "2", "3", "3", "4", "4"],
        "nombre": ["Ana", "Ana", "Luis", "Maria", "Rosa", "Rosa", "Mario", "Mario"],
        "apellidos": ["Perez", "Perez", "Gomez", "Lopez", "Diaz", "Diaz", "Vaz", "Vaz"],
        "sexo": ["F", "F", "M", "F", "F", "M", "M", "M"],
    })
    d = comprobar_dorsal(df)
    assert d["filas"] == 8
    assert d["dorsais_distintos"] == 4
    assert d["dorsais_en_varias_carreras"] == 3
    assert d["dorsais_con_varios_nomes"] == 1
    assert d["dorsais_con_sexo_distinto"] == 2
    assert d["dorsais_repetidos_na_mesma_carrera"] == 1


# ---------------------------------------------------------------- ligazon

def test_marcar_ambiguos_detecta_homonimos_y_sexo_distinto():
    df = pd.DataFrame({
        "orden": [1, 1, 2, 3, 4, 5],
        "dorsal": ["1", "2", "3", "4", "5", "6"],
        "nombre": ["Ana", "Ana", "Luis", "Rosa", "Rosa", ""],
        "apellidos": ["Perez", "Perez", "Gomez", "Diaz", "Diaz", ""],
        "sexo": ["F", "F", "M", "F", "M", "F"],
    })
    marcado = marcar_ambiguos(df)
    assert list(marcado["grupo_ambiguo"]) == [True, True, False, True, True, True]


def test_crear_participacions_sin_datos_personales_y_sin_perder_filas():
    cruzado = pd.DataFrame({
        "orden": [1, 2, 3],
        "evento_id": [3210, 3211, 3212],
        "dorsal": ["1", "2", "3"],
        "nombre": ["Ana", "Luis", ""],
        "apellidos": ["Perez", "Gomez", ""],
        "sexo": ["F", "M", None],
        "categoria": ["SNR", "MS1", None],
        "grupo_categoria": ["Idade", "Idade", "Sen categoría"],
        "posto_sexo": [1, 1, None],
        "posto_categoria": [1, 1, None],
        "puesto": [1, 1, 3],
        "tempo_s": [1230.0, 1300.0, None],
        "tempo_estado": ["ok", "ok", "falta"],
        "inscricion": ["circuito", "proba", "proba"],
        "dudoso": [None, "nome_sen_dorsal", None],
    })
    part = crear_participacions(cruzado, "clave1")
    assert len(part) == 3
    for prohibida in ("nombre", "apellidos", "dorsal", "nome_norm"):
        assert prohibida not in part.columns
    assert "dudoso" in part.columns
    assert part["persoa_id"].iloc[0] == pseudonimizar("ANA PEREZ", "clave1")
    assert part["persoa_id"].iloc[1] == pseudonimizar("LUIS GOMEZ", "clave1")
    # un nombre vacio no puede compartir codigo
    assert pd.isna(part["persoa_id"].iloc[2])
    assert bool(part["grupo_ambiguo"].iloc[2]) is True


def test_inscritos_sin_correr_devuelve_solo_persoa_id():
    inscritos = pd.DataFrame({
        "pagina": ["1", "1"],
        "nombre": ["Ana", "Luis"],
        "apellidos": ["Perez", "Gomez"],
        "dorsal": ["1", "2"],
    })
    participacions = pd.DataFrame({"persoa_id": [pseudonimizar("ANA PEREZ", "clave1")]})
    sin = inscritos_sin_correr(inscritos, participacions, "clave1")
    assert list(sin.columns) == ["persoa_id"]
    assert list(sin["persoa_id"]) == [pseudonimizar("LUIS GOMEZ", "clave1")]


def test_candidatos_union_cuenta_palabras_cambiadas_y_no_usa_el_dorsal():
    df = pd.DataFrame({
        "orden": [1, 2, 3],
        "dorsal": ["7", "8", "7"],
        "nombre": ["Ana", "Ana", "Rosa"],
        "apellidos": ["Perez Garcia", "Garcia Perez", "Diaz"],
        "sexo": ["F", "F", "F"],
    })
    c = candidatos_union(df)
    assert c == {"nomes_con_palabras_cambiadas": 1}


def test_comparar_dorsal_sen_nome_cuenta_parecidos_y_distintos():
    cruzado = pd.DataFrame({
        "nome_norm": ["ANA PEREZ", "LUIS GOMEZ", "ROSA DIAZ"],
        "nome_inscrito": ["ANA PERES", "PEDRO RUIZ", None],
        "dudoso": ["dorsal_sen_nome", "dorsal_sen_nome", "nome_sen_dorsal"],
    })
    c = comparar_dorsal_sen_nome(cruzado)
    assert c["parecidos"] == 1
    assert c["distintos"] == 1


def test_erratas_entre_persoas_solo_mismo_sexo_categoria_y_una_carrera():
    df = pd.DataFrame({
        "orden": [1, 1, 1, 2, 3, 3],
        "nombre": ["Luis", "Luis", "Ana", "Marta", "Marta", "Rosa"],
        "apellidos": ["Gomez", "Gomes", "Perez", "Lopez", "Lopez", "Diaz"],
        "sexo": ["M", "M", "F", "F", "F", "F"],
        "categoria": ["SNR", "SNR", "SNR", "MS2", "MS2", "MS2"],
    })
    e = erratas_entre_persoas(df)
    assert e["pares_parecidos"] == 1
    assert e["persoas_comparadas"] == 4


def test_nomes_con_categoria_distinta_cuenta_homonimos():
    df = pd.DataFrame({
        "nombre": ["Ana", "Ana", "Luis"],
        "apellidos": ["Perez", "Perez", "Gomez"],
        "categoria": ["SNR", "MS1", "SNR"],
    })
    assert nomes_con_categoria_distinta(df) == 1


def test_regra_nome_sen_dorsal_cuenta_antes_despues_y_sen_circuito():
    cruzado = pd.DataFrame({
        "orden": [1, 2, 3, 2],
        "nome_norm": ["ANA PEREZ", "ANA PEREZ", "ANA PEREZ", "LUIS GOMEZ"],
        "inscricion": ["proba", "circuito", "proba", "proba"],
        "dudoso": ["nome_sen_dorsal", None, "nome_sen_dorsal", "nome_sen_dorsal"],
    })
    t = regra_nome_sen_dorsal(cruzado)
    assert t.loc[1, "antes"] == 1
    assert t.loc[3, "despois"] == 1
    assert t.loc[2, "sen_circuito"] == 1


def test_crear_participacions_falla_si_dos_nombres_dan_el_mismo_codigo(monkeypatch):
    import src.integracion as integracion

    cruzado = pd.DataFrame({
        "orden": [1, 2],
        "evento_id": [3210, 3211],
        "dorsal": ["1", "2"],
        "nombre": ["Ana", "Luis"],
        "apellidos": ["Perez", "Gomez"],
        "sexo": ["F", "M"],
        "categoria": ["SNR", "MS1"],
        "grupo_categoria": ["Idade", "Idade"],
        "posto_sexo": [1, 1],
        "posto_categoria": [1, 1],
        "puesto": [1, 1],
        "tempo_s": [1230.0, 1300.0],
        "tempo_estado": ["ok", "ok"],
        "inscricion": ["circuito", "proba"],
        "dudoso": [None, None],
    })
    monkeypatch.setattr(integracion, "pseudonimizar", lambda clave, chave: "codigo_fijo")
    with pytest.raises(ValueError):
        integracion.crear_participacions(cruzado, "clave1")


def test_inscritos_sin_correr_parecidos_cuenta_nombres_similares():
    inscritos = pd.DataFrame({
        "nombre": ["Ana", "Luis", "Rosa", "Mario"],
        "apellidos": ["Perez", "Gomez", "Diaz", "Vaz"],
    })
    cruzado = pd.DataFrame({
        "nombre": ["Ana", "Luis", "Rosa"],
        "apellidos": ["Perez", "Gomes", "Diaz"],
    })
    participacions = pd.DataFrame({"persoa_id": [pseudonimizar("ANA PEREZ", "clave1")]})
    r = inscritos_sin_correr_parecidos(inscritos, participacions, cruzado, "clave1")
    assert r["sen_correr"] == 3
    assert r["con_nome_parecido"] == 2
