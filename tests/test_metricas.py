"""Métricas de observabilidad sobre trazas (RA3 / IL3.1).

Todo es puro y sin red: las métricas se calculan sobre listas de dicts armadas
en el test, con la misma forma que escribe `src.observabilidad`. El único test
que toca disco usa `tmp_path` y pasa por `cargar_trazas`, que es el camino de
`/stats`.
"""

import json

from src import observabilidad
from src.metricas import (
    cargar_trazas,
    consistencia,
    errores,
    latencia,
    percentil,
    recursos,
    resumen,
)


def traza(
    latencia_seg=0.5,
    modo="reactivo",
    tokens=100,
    abstencion=False,
    error=None,
    pasos=(),
    pregunta="¿Cuánto demora el diagnóstico?",
    respuesta="Hasta 48 horas hábiles.",
):
    """Traza mínima con la forma que persiste `observabilidad.traza_de_turno`."""
    return {
        "timestamp": "2026-07-01T10:00:00",
        "trace_id": "trace-de-prueba",
        "modo": modo,
        "pregunta": pregunta,
        "respuesta": respuesta,
        "abstencion": abstencion,
        "tokens": tokens,
        "latencia_seg": latencia_seg,
        "error": error,
        "pasos": list(pasos),
    }


def paso(herramienta, ok=True, error=None, duracion_seg: float | None = 0.1):
    return {
        "herramienta": herramienta,
        "ok": ok,
        "error": error,
        "duracion_seg": duracion_seg,
    }


# --- percentiles ---------------------------------------------------------
def test_percentil_usa_el_rango_mas_cercano():
    """Con 100 valores, p50/p95/p99 caen en la posición ceil(p/100 * n)."""
    valores = [numero / 100 for numero in range(1, 101)]

    assert percentil(valores, 50) == 0.5
    assert percentil(valores, 95) == 0.95
    assert percentil(valores, 99) == 0.99
    # Sin muestras no hay percentil: None, nunca 0.0.
    assert percentil([], 50) is None
    # Con una sola muestra el percentil es esa muestra.
    assert percentil([0.3], 95) == 0.3


def test_latencia_general_por_modo_y_por_herramienta():
    trazas = [
        traza(
            latencia_seg=0.2,
            modo="reactivo",
            pasos=[paso("buscar_documentacion", duracion_seg=0.1)],
        ),
        traza(
            latencia_seg=0.4,
            modo="reactivo",
            pasos=[paso("buscar_documentacion", duracion_seg=0.3)],
        ),
        traza(
            latencia_seg=0.9,
            modo="planificado",
            pasos=[paso("crear_caso", duracion_seg=0.5)],
        ),
    ]

    datos = latencia(trazas)

    assert datos["general"] == {
        "n": 3,
        "media": 0.5,
        "min": 0.2,
        "max": 0.9,
        "p50": 0.4,
        "p95": 0.9,
        "p99": 0.9,
    }
    assert datos["por_modo"]["reactivo"]["n"] == 2
    assert datos["por_modo"]["reactivo"]["p50"] == 0.2
    assert datos["por_modo"]["reactivo"]["p95"] == 0.4
    assert datos["por_modo"]["planificado"]["p50"] == 0.9
    assert datos["por_herramienta"]["buscar_documentacion"]["n"] == 2
    assert datos["por_herramienta"]["buscar_documentacion"]["p50"] == 0.1
    assert datos["por_herramienta"]["buscar_documentacion"]["p95"] == 0.3
    assert datos["por_herramienta"]["crear_caso"]["p50"] == 0.5


def test_la_latencia_por_herramienta_ignora_los_pasos_sin_medicion():
    """Un paso sin `duracion_seg` no aporta una muestra, no aporta 0.0 s."""
    trazas = [
        traza(
            pasos=[
                paso(
                    "herramienta_inexistente",
                    ok=False,
                    error="no existe",
                    duracion_seg=None,
                ),
                paso("buscar_documentacion", duracion_seg=0.2),
            ]
        )
    ]

    por_herramienta = latencia(trazas)["por_herramienta"]

    assert por_herramienta["herramienta_inexistente"] == {
        "n": 0,
        "media": None,
        "min": None,
        "max": None,
        "p50": None,
        "p95": None,
        "p99": None,
    }
    assert por_herramienta["buscar_documentacion"]["n"] == 1
    assert por_herramienta["buscar_documentacion"]["p50"] == 0.2


# --- errores y abstenciones ---------------------------------------------
def test_tasas_de_error_abstencion_y_fallo_por_herramienta():
    trazas = [
        # Error del turno, sin error de paso.
        traza(error="tope_pasos", pasos=[paso("buscar_documentacion")]),
        # Error solo en el paso (la tool falló y el turno siguió).
        traza(pasos=[paso("buscar_documentacion", ok=False, error="boom")]),
        traza(abstencion=True, pasos=[paso("buscar_documentacion")]),
        traza(pasos=[paso("crear_caso")]),
    ]

    datos = errores(trazas)

    assert datos["consultas"] == 4
    assert datos["con_error"] == 2
    assert datos["tasa_error"] == 0.5
    assert datos["abstenciones"] == 1
    assert datos["tasa_abstencion"] == 0.25
    assert datos["por_herramienta"]["buscar_documentacion"] == {
        "usos": 3,
        "fallos": 1,
        "tasa_fallo": 0.3333,
    }
    assert datos["por_herramienta"]["crear_caso"] == {
        "usos": 1,
        "fallos": 0,
        "tasa_fallo": 0.0,
    }


def test_sin_trazas_no_hay_division_por_cero():
    """El borde del denominador: sin trazas las tasas no aplican (None)."""
    datos = resumen([])

    assert datos["consultas"] == 0
    assert datos["errores"]["con_error"] == 0
    assert datos["errores"]["tasa_error"] is None
    assert datos["errores"]["tasa_abstencion"] is None
    assert datos["errores"]["por_herramienta"] == {}
    assert datos["latencia"]["general"]["p50"] is None
    assert datos["latencia"]["por_modo"] == {}
    assert datos["latencia"]["por_herramienta"] == {}
    assert datos["recursos"]["tokens_total"] == 0
    assert datos["recursos"]["tokens_promedio"] is None
    assert datos["recursos"]["pasos_promedio"] is None
    assert datos["consistencia"]["tasa_acuerdo"] is None
    assert datos["consistencia"]["por_pregunta"] == {}
    # La salida es serializable: no hay sets ni objetos exóticos.
    assert json.loads(json.dumps(datos)) == datos
    # `None` se trata como «sin trazas», no revienta al iterar.
    assert resumen(None)["consultas"] == 0


# --- uso de recursos -----------------------------------------------------
def test_recursos_suma_tokens_promedia_y_cuenta_pasos():
    trazas = [
        traza(tokens=100, pasos=[paso("buscar_documentacion"), paso("crear_caso")]),
        traza(tokens=300, pasos=[paso("buscar_documentacion")]),
    ]

    assert recursos(trazas) == {
        "consultas": 2,
        "tokens_total": 400,
        "tokens_promedio": 200.0,
        "tokens_maximo": 300,
        "pasos_total": 3,
        "pasos_promedio": 1.5,
    }


# --- consistencia --------------------------------------------------------
def test_consistencia_agrupa_consultas_repetidas_y_normaliza_la_pregunta():
    """Mayúsculas, tildes y signos no separan dos veces la misma consulta."""
    trazas = [
        traza(pregunta="¿Cuánto demora el diagnóstico?", abstencion=False),
        traza(pregunta="cuanto demora el diagnostico", abstencion=True),
        traza(pregunta="CUÁNTO DEMORA EL DIAGNÓSTICO", abstencion=False),
        traza(pregunta="¿Cubren pantallas quebradas?", error="boom"),
        traza(pregunta="¿Cubren pantallas quebradas?", abstencion=True),
        # Una sola vez: no es una consulta repetida y no entra al acuerdo.
        traza(pregunta="Otra cosa distinta"),
    ]

    datos = consistencia(trazas)

    assert datos["consultas"] == 6
    assert datos["grupos_repetidos"] == 2
    assert datos["consultas_repetidas"] == 5
    assert list(datos["por_pregunta"]) == [
        "cuanto demora el diagnostico",
        "cubren pantallas quebradas",
    ]
    grupo = datos["por_pregunta"]["cuanto demora el diagnostico"]
    assert grupo["consultas"] == 3
    assert grupo["desenlaces"] == {"abstencion": 1, "error": 0, "respuesta": 2}
    assert grupo["desenlace_mayoritario"] == "respuesta"
    assert grupo["tasa_acuerdo"] == 0.6667
    # Acuerdo ponderado por tamaño de grupo: (2 aciertos + 1 acierto) / 5.
    assert datos["tasa_acuerdo"] == 0.6


def test_consistencia_totalmente_inconsistente():
    """Tres desenlaces distintos sobre la misma consulta: acuerdo 1/3."""
    trazas = [
        traza(pregunta="misma consulta"),
        traza(pregunta="misma consulta", error="boom"),
        traza(pregunta="misma consulta", abstencion=True),
    ]

    datos = consistencia(trazas)
    grupo = datos["por_pregunta"]["misma consulta"]

    assert grupo["desenlaces"] == {"abstencion": 1, "error": 1, "respuesta": 1}
    assert grupo["tasa_acuerdo"] == 0.3333
    # Empate: desempate alfabético, independiente del orden de llegada.
    assert grupo["desenlace_mayoritario"] == "abstencion"
    assert datos["tasa_acuerdo"] == 0.3333


def test_consistencia_mide_la_dispersion_de_la_latencia():
    trazas = [
        traza(pregunta="misma consulta", latencia_seg=0.2),
        traza(pregunta="misma consulta", latencia_seg=0.4),
    ]

    datos = consistencia(trazas)

    assert datos["desviacion_latencia_seg"] == 0.1
    # Coeficiente de variación: desviación poblacional / media.
    assert datos["coeficiente_variacion"] == 0.3333
    assert datos["por_pregunta"]["misma consulta"]["latencia_media_seg"] == 0.3


def test_consistencia_sin_consultas_repetidas_no_aplica():
    datos = consistencia([traza(pregunta="uno"), traza(pregunta="dos")])

    assert datos["grupos_repetidos"] == 0
    assert datos["consultas_repetidas"] == 0
    assert datos["tasa_acuerdo"] is None
    assert datos["por_pregunta"] == {}


# --- determinismo y lectura ---------------------------------------------
def test_la_salida_es_determinista_ante_otro_orden_de_entrada():
    trazas = [
        traza(pregunta="b", modo="planificado", pasos=[paso("crear_caso")]),
        traza(pregunta="a", modo="reactivo", pasos=[paso("buscar_documentacion")]),
        traza(pregunta="a", modo="reactivo", pasos=[paso("listar_casos")]),
    ]

    primera = json.dumps(resumen(trazas))
    segunda = json.dumps(resumen(list(reversed(trazas))))

    assert primera == segunda
    assert list(latencia(trazas)["por_modo"]) == ["planificado", "reactivo"]
    assert list(errores(trazas)["por_herramienta"]) == [
        "buscar_documentacion",
        "crear_caso",
        "listar_casos",
    ]


def test_las_metricas_no_imprimen(capsys):
    resumen([traza()])

    assert capsys.readouterr().out == ""


def test_cargar_trazas_lee_el_directorio_completo(tmp_path):
    observabilidad.escribir_traza(traza(pregunta="uno"), ruta=tmp_path)
    observabilidad.escribir_traza(traza(pregunta="dos"), ruta=tmp_path)

    trazas = cargar_trazas(tmp_path)

    assert [traza_["pregunta"] for traza_ in trazas] == ["uno", "dos"]
    assert cargar_trazas(tmp_path / "no_existe") == []


def test_consistencia_ignora_las_trazas_sin_pregunta():
    """Sin pregunta no hay consulta que agrupar: no inventa un grupo vacío."""
    datos = consistencia(
        [
            traza(pregunta=""),
            traza(pregunta="   "),
            traza(pregunta="solo una"),
        ]
    )

    assert datos["consultas"] == 1
    assert datos["grupos_repetidos"] == 0
    assert datos["por_pregunta"] == {}


def test_el_conteo_de_errores_usa_el_mismo_predicado_que_resumen_stats(tmp_path):
    """Un `ok=False` sin `error` no es error: el conteo legado tampoco lo cuenta."""
    trazas = [
        # Paso en `ok=False` pero sin mensaje: no es error para `resumen_stats`.
        traza(pasos=[{"herramienta": "buscar_documentacion", "ok": False}]),
        # Error explícito del turno.
        traza(error="tope_pasos", pasos=[paso("buscar_documentacion")]),
        # Error explícito del paso.
        traza(pasos=[paso("crear_caso", ok=False, error="boom")]),
    ]
    for una_traza in trazas:
        observabilidad.escribir_traza(una_traza, ruta=tmp_path)

    datos = errores(trazas)
    legado = observabilidad.resumen_stats(ruta=tmp_path)

    # Un solo predicado para las dos vistas: el de `observabilidad._tiene_error`.
    assert datos["con_error"] == legado["error"] == 2
    assert datos["tasa_error"] == 0.6667
    assert datos["por_herramienta"]["buscar_documentacion"]["fallos"] == 0
    assert datos["por_herramienta"]["crear_caso"]["fallos"] == 1


def test_la_consistencia_excluye_latencias_no_finitas_sin_reventar():
    """NaN e infinito no son mediciones: se filtran y `/stats` no se cae."""
    trazas = [
        traza(pregunta="misma consulta", latencia_seg=float("nan")),
        traza(pregunta="misma consulta", latencia_seg=float("inf")),
        traza(pregunta="misma consulta", latencia_seg=0.2),
    ]

    datos = consistencia(trazas)

    grupo = datos["por_pregunta"]["misma consulta"]
    assert grupo["latencia_media_seg"] == 0.2
    assert grupo["desviacion_latencia_seg"] == 0.0
    assert grupo["coeficiente_variacion"] == 0.0
    assert datos["desviacion_latencia_seg"] == 0.0
    assert datos["coeficiente_variacion"] == 0.0

    # Si ninguna latencia es finita, la dispersión no aplica: None, no excepción.
    solo_no_finitas = consistencia(
        [
            traza(pregunta="otra consulta", latencia_seg=float("nan")),
            traza(pregunta="otra consulta", latencia_seg=float("-inf")),
        ]
    )
    assert solo_no_finitas["desviacion_latencia_seg"] is None
    assert solo_no_finitas["coeficiente_variacion"] is None
