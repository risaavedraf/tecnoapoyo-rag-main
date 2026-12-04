"""Regresión de los hallazgos congelados de la revisión nativa de T2b."""

import json

import pytest

from scripts import analisis_trazas


def traza(pregunta: str = "consulta", **extra: object) -> dict:
    base: dict = {"modo": "planificado", "pregunta": pregunta, "pasos": []}
    return {**base, **{c: v for c, v in extra.items() if v is not None}}


def analizar(trazas: list, escenarios: dict | None = None) -> dict:
    defecto = {"escenarios_base": []}
    return analisis_trazas.analizar(trazas, escenarios or defecto)


CREDENCIALES = [
    ("status=ok password=example-pass", "example-pass"),
    ("status=ok token=example-secret", "example-secret"),
    ('{"password":"a\\"example"}', "example"),
    ("Authorization: Basic dTpwYQ==", "dTpwYQ=="),
]


@pytest.mark.parametrize(("pregunta", "secreto"), CREDENCIALES)
def test_redaccion(pregunta, secreto):
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any(secreto in salida for salida in salidas)
    # La marca se comprueba en la redacción de ingreso: la pregunta ya no se
    # copia a ninguna salida, así que el informe no tiene dónde mostrarla.
    assert analisis_trazas.MARCA_CREDENCIAL in analisis_trazas.redactar_texto(
        pregunta, None
    )


# Los tres hallazgos de la ronda 2 comparten un solo conducto: la pregunta de
# una traza sin `trace_id` ni `timestamp` se copiaba como cita. Cada caso se
# comprueba en las dos capas: la salida publicada y la redacción de ingreso.
GH = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
FUGAS = [
    pytest.param("header: Authorization: Basic dTpwYQ==", "dTpwYQ==", id="R1-001"),
    pytest.param(GH, GH, id="R1-002"),
    pytest.param(
        "Authorization: Basic dXNlcjpwd2Q= status=ok", "dXNlcjpwd2Q=", id="R3-001"
    ),
]


@pytest.mark.parametrize(("pregunta", "secreto"), FUGAS)
def test_redaccion_en_la_salida(pregunta, secreto):
    """Ninguna de las dos salidas publicadas lleva el credential."""
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any(secreto in salida for salida in salidas)


@pytest.mark.parametrize(("pregunta", "secreto"), FUGAS)
def test_redaccion_en_el_texto(pregunta, secreto):
    """La redacción de ingreso tapa el payload, no solo la cita de la traza."""
    redactado = analisis_trazas.redactar_texto(pregunta, None)
    assert secreto not in redactado
    assert analisis_trazas.MARCA_CREDENCIAL in redactado


def citas(valor: object) -> list[str]:
    """Todas las citas `sin-trace-id@…` del informe, a cualquier profundidad."""
    if isinstance(valor, (dict, list)):
        hijos = valor.values() if isinstance(valor, dict) else valor
        return [cita for hijo in hijos for cita in citas(hijo)]
    return [valor] if isinstance(valor, str) and "sin-trace-id@" in valor[:14] else []


def test_cita_sin_texto_de_la_pregunta():
    """Sin `trace_id` ni `timestamp` la cita es una huella, nunca la pregunta."""
    pregunta = "urgente: necesito el estado del caso de ana@ejemplo.cl"
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    assert citas(r) and not any("urgente" in c or "ana@" in c for c in citas(r))
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any("urgente" in salida or "ana@" in salida for salida in salidas)
    una = analisis_trazas._cita({"pregunta": "una consulta"})
    assert una == analisis_trazas._cita({"pregunta": "una consulta"})
    assert una != analisis_trazas._cita({"pregunta": "otra consulta"})


def escenarios(id_variante: str = " V01-control ") -> dict:
    variante: dict = {"id": id_variante, "variacion": "control", "pregunta": "x"}
    variante["esperado"] = {"responde": True, "documentos": []}
    base: dict = {"id": "V01", "consulta_original": "x"}
    base["variantes"] = [variante]
    return {"limite_turnos": 60, "escenarios_base": [base]}


def test_ids_de_escenarios():
    errores = analisis_trazas.validar_escenarios(escenarios())
    assert any("espacios alrededor" in error for error in errores)
    assert analisis_trazas.validar_escenarios(escenarios("V01-control")) == []
    real = analisis_trazas.cargar_escenarios()
    assert analisis_trazas.validar_escenarios(real) == []
    ids = [str(p["id"]) for p in analisis_trazas.escenarios_planos(real)]
    trazas = [
        traza(escenario_id=i, trace_id=f"t-{n}", latencia_seg=1.0)
        for n, i in enumerate(ids)
    ]
    resumen = analizar(trazas, real)["resumen"]
    assert resumen["escenarios_con_traza"] == len(ids)
    assert resumen["escenarios_sin_traza"] == []


def corpus_dominancia(con_herramientas):
    lento = traza(trace_id="t-global", latencia_seg=100.0, modo="planificado")
    if con_herramientas:
        lento["pasos"] = [{"nombre": "consultar_caso", "duracion_seg": 60.0}]
    otro = traza(trace_id="t-reactivo", latencia_seg=90.0, modo="reactivo")
    otro["pasos"] = [{"nombre": "crear_caso", "duracion_seg": 81.0}]
    return [lento, otro]


DOMINANCIA = [
    ("t-global", "la cola la produce una herramienta", True),
    ("t-reactivo", "esa cola no es tiempo de modelo", True),
    ("t-global", "no está dominado por herramientas", False),
]


@pytest.mark.parametrize(("trace_id", "frase", "herramientas"), DOMINANCIA)
def test_dominancia(trace_id, frase, herramientas):
    informe = analisis_trazas.markdown(analizar(corpus_dominancia(herramientas)))
    mias = [linea for linea in informe.splitlines() if trace_id in linea]
    assert any(frase in linea for linea in mias)
    if herramientas:
        assert not any("no está dominado por herramientas" in linea for linea in mias)
