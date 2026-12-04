"""Regresión de los cinco hallazgos congelados de la revisión nativa de T2b."""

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
    assert analisis_trazas.MARCA_CREDENCIAL in salidas[0]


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
