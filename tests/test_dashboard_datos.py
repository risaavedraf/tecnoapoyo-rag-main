# -*- coding: utf-8 -*-
"""Capa de datos del dashboard de observabilidad (IE4 / S3).

Todo se ejerce sobre trazas sintéticas y sobre un dict con la forma que publica
`scripts.analisis_trazas.analizar()`: sin red, sin LLM y sin depender del corpus
real de trazas. El único archivo real que se lee es
`evaluation/escenarios_variabilidad.json`, porque su forma es justamente la que
consume la capa de datos y una copia en el test no probaría esa lectura.

Lo que se pinnea aquí es el contrato de la capa pura: forma de las vistas,
«sin datos» en vez de cero cuando no hay medición, filtros que no mienten sobre
lo que dejan fuera, determinismo y bordes (cero trazas, hallazgos vacíos, un
filtro que no coincide con nada).
"""

import json
from pathlib import Path

from dashboard import datos
from scripts import analisis_trazas
from src import observabilidad

RAIZ = Path(__file__).resolve().parents[1]
RUTA_ESCENARIOS = RAIZ / "evaluation" / "escenarios_variabilidad.json"


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def paso(herramienta, ok=True, error=None, duracion_seg=0.1):
    """Paso con la forma que escribe `observabilidad.traza_de_turno`."""
    return {
        "herramienta": herramienta,
        "ok": ok,
        "error": error,
        "duracion_seg": duracion_seg,
    }


def traza(
    latencia_seg: float | None = 1.0,
    modo="reactivo",
    tokens=100,
    abstencion=False,
    error=None,
    pasos=(),
    pregunta="¿Cuánto demora el diagnóstico?",
    respuesta="Hasta 48 horas hábiles.",
    timestamp: str | None = "2026-11-06T19:20:02",
    trace_id=None,
    escenario_id=None,
    documentos_recuperados=None,
):
    """Traza mínima con la forma que persiste `src.observabilidad`."""
    registro = {
        "timestamp": timestamp,
        "trace_id": trace_id or "trace-de-prueba",
        "modo": modo,
        "pregunta": pregunta,
        "respuesta": respuesta,
        "abstencion": abstencion,
        "tokens": tokens,
        "latencia_seg": latencia_seg,
        "error": error,
        "pasos": list(pasos),
    }
    if escenario_id is not None:
        registro["escenario_id"] = escenario_id
    if documentos_recuperados is not None:
        registro["documentos_recuperados"] = list(documentos_recuperados)
    return registro


def analisis_sintetico(
    matriz=(8, 4, 6, 24),
    exactitud: float | None = 0.7619,
    precision_abstencion: float | None = 0.6667,
    recall_abstencion: float | None = 0.5714,
    tasa_error: float | None = 0.2198,
    tasa_acuerdo: float | None = 0.8571,
    hallazgos=None,
    por_base=None,
    por_variacion=None,
):
    """Dict con la forma exacta de `analizar()`, con números controlados.

    Se usa para afirmar que la capa de datos lee el análisis de T2 en vez de
    recalcular sus métricas: los valores de este dict no coinciden con lo que
    producirían las trazas del test, así que un panel que muestre esos números
    demuestra que consumió el análisis inyectado.
    """
    vp, fp, fn, vn = matriz
    evaluables = vp + fp + fn + vn
    return {
        "resumen": {
            "trazas": 91,
            "trazas_etiquetadas": 45,
            "trazas_sin_escenario": 46,
            "trazas_sin_etiqueta": 0,
            "trazas_sin_trace_id": 46,
            "trazas_con_error": 20,
            "escenarios_totales": 42,
            "escenarios_con_traza": 42,
            "escenarios_sin_traza": [],
            "modos": {"planificado": 67, "reactivo": 24},
            "fuente": {"trazas": "data/output/trazas"},
        },
        "definiciones": {
            "precision": "definición de precisión del informe",
            "documentos": "definición de documentos del informe",
            "consistencia": "definición de consistencia del informe",
            "latencia": "definición de latencia del informe",
        },
        "precision": {
            "consultas_evaluadas": evaluables,
            "no_evaluables": {"error": 3, "sin_escenario": 46, "sin_etiqueta": 0},
            "matriz": {"vp": vp, "fp": fp, "fn": fn, "vn": vn},
            "exactitud": exactitud,
            "precision_abstencion": precision_abstencion,
            "recall_abstencion": recall_abstencion,
            "abstenciones_injustificadas": {
                "n": fp,
                "trace_ids": ["fp-1", "fp-2"],
                "por_variacion": {"fuera_de_dominio": ["fp-1", "fp-2"]},
            },
            "respuestas_injustificadas": {
                "n": fn,
                "trace_ids": ["fn-1"],
                "por_variacion": {"incompleto": ["fn-1"]},
            },
            "por_variacion": por_variacion
            or {
                "control": {"n": 6, "aciertos": 6, "tasa": 1.0},
                "fuera_de_dominio": {"n": 6, "aciertos": 1, "tasa": 0.1667},
                "incompleto": {"n": 6, "aciertos": 3, "tasa": 0.5},
            },
            "herramienta": {
                "evaluadas": 28,
                "aciertos": 16,
                "tasa": 0.5714,
                "por_base": {},
                "fallos": [],
            },
            "documentos": {
                "evaluadas": 21,
                "trazas_con_documentos": 21,
                "aciertos": 11,
                "tasa": 0.5238,
                "cobertura": 0.4286,
                "por_base": {},
                "fallos": [],
            },
        },
        "consistencia": {
            "definicion": "definición de consistencia del informe",
            "global": {
                "consultas": 42,
                "consultas_repetidas": 42,
                "grupos_repetidos": 6,
                "tasa_acuerdo": tasa_acuerdo,
                "tasa_acuerdo_sin_error_de_turno": 0.9,
                "desviacion_latencia_seg": 21.5,
                "coeficiente_variacion": 0.51,
            },
            "por_base": por_base
            or {
                "V04": {
                    "consultas": 6,
                    "variantes": 6,
                    "variantes_equivalentes": 6,
                    "desenlaces": {
                        "abstencion": 3,
                        "error": 0,
                        "respuesta": 3,
                    },
                    "desenlace_mayoritario": "abstencion",
                    "tasa_acuerdo": 0.5,
                    "tasa_acuerdo_sin_error_de_turno": 0.5,
                    "latencia_media_seg": 60.188,
                    "desviacion_latencia_seg": 0.278,
                    "coeficiente_variacion": 0.0046,
                    "trace_ids": ["a", "b", "c"],
                }
            },
            "variantes_divergentes": [
                {
                    "escenario_id": "V04-parafrasis",
                    "variacion": "parafrasis",
                    "trace_id": "b",
                    "desenlace": "respuesta",
                    "desenlace_control": "abstencion",
                }
            ],
            "bases_sin_control": [],
        },
        "latencia": {
            "general": {
                "n": 91,
                "media": 43.37,
                "min": 0.5,
                "max": 89.622,
                "p50": 20.58,
                "p95": 61.041,
                "p99": 89.622,
            },
            "por_modo": {
                "planificado": {
                    "n": 67,
                    "media": 59.888,
                    "min": 55.0,
                    "max": 89.622,
                    "p50": 59.888,
                    "p95": 61.041,
                    "p99": 89.622,
                },
                "reactivo": {
                    "n": 24,
                    "media": 2.4,
                    "min": 0.5,
                    "max": 40.1,
                    "p50": 2.4,
                    "p95": 40.1,
                    "p99": 82.65,
                },
            },
            "por_herramienta": {
                "buscar_documentacion": {
                    "n": 40,
                    "media": 0.5,
                    "min": 0.1,
                    "max": 2.933,
                    "p50": 0.452,
                    "p95": 1.555,
                    "p99": 2.933,
                },
                "crear_caso": {
                    "n": 6,
                    "media": 20.0,
                    "min": 1.0,
                    "max": 78.734,
                    "p50": 13.109,
                    "p95": 78.734,
                    "p99": 78.734,
                },
            },
        },
        "errores": {
            "consultas": 91,
            "con_error": 20,
            "tasa_error": tasa_error,
            "abstenciones": 14,
            "tasa_abstencion": 0.1538,
            "por_herramienta": {
                "buscar_documentacion": {"usos": 40, "fallos": 0, "tasa_fallo": 0.0},
                "crear_caso": {"usos": 6, "fallos": 3, "tasa_fallo": 0.5},
            },
        },
        "recursos": {
            "consultas": 91,
            "tokens_total": 369054,
            "tokens_promedio": 4055.54,
            "tokens_maximo": 7594,
            "pasos_total": 75,
            "pasos_promedio": 0.82,
        },
        "patrones": {
            "errores_por_tipo": {
                "RateLimitError": {"n": 8, "trace_ids": ["r1", "r2"]},
                "plan_invalido": {"n": 4, "trace_ids": ["p1"]},
            },
            "herramientas_sin_medicion": [],
            "trazas_sin_latencia": {"n": 0, "trace_ids": []},
            "turno_mas_lento": None,
        },
        "hallazgos": hallazgos
        if hallazgos is not None
        else [
            {
                "clave": "documentos-no-recuperados",
                "categoria": "cuello_de_botella",
                "severidad": 101,
                "titulo": "Documentos esperados no recuperados",
                "detalle": "10 de 21 trazas no recuperaron ninguno.",
                "evidencia": ["t1", "t2", "t3", "t4"],
                "numeros": {"n": 10},
            },
            {
                "clave": "abstencion-injustificada:fuera_de_dominio",
                "categoria": "punto_de_falla",
                "severidad": 38,
                "titulo": "3 abstenciones injustificadas",
                "detalle": "Tres variantes fuera de dominio se abstuvieron.",
                "evidencia": ["t5"],
                "numeros": {"falsas_abstenciones": 3},
            },
            {
                "clave": "cola-buscar",
                "categoria": "mejora",
                "severidad": 12,
                "titulo": "Cola de buscar_documentacion",
                "detalle": "p95 1.555 s contra p50 0.452 s.",
                "evidencia": [],
                "numeros": {},
            },
        ],
    }


def escenarios_sinteticos():
    """Archivo mínimo con la forma del versionado (dos casos base)."""
    return {
        "version": 1,
        "limite_turnos": 60,
        "escenarios_base": [
            {
                "id": "B1",
                "origen": "dataset_evaluacion",
                "consulta_original": "¿Cuánto cuesta el diagnóstico?",
                "variantes": [
                    {
                        "id": "B1-control",
                        "variacion": "control",
                        "pregunta": "¿Cuánto cuesta el diagnóstico?",
                        "esperado": {
                            "responde": True,
                            "documentos": ["PROC-004"],
                            "herramienta": "buscar_documentacion",
                        },
                    },
                    {
                        "id": "B1-typo",
                        "variacion": "typo",
                        "pregunta": "¿Cuanto cuesta el diagostico?",
                        "esperado": {
                            "responde": True,
                            "documentos": ["PROC-004"],
                            "herramienta": "buscar_documentacion",
                        },
                    },
                ],
            },
            {
                "id": "B2",
                "origen": "dataset_evaluacion",
                "consulta_original": "¿Atienden celulares?",
                "variantes": [
                    {
                        "id": "B2-control",
                        "variacion": "control",
                        "pregunta": "¿Atienden celulares?",
                        "esperado": {
                            "responde": False,
                            "documentos": [],
                            "herramienta": None,
                        },
                    },
                    {
                        "id": "B2-ambiguo",
                        "variacion": "ambiguedad",
                        "pregunta": "¿Eso lo hacen?",
                        "esperado": {
                            "responde": False,
                            "documentos": [],
                            "herramienta": None,
                        },
                    },
                ],
            },
        ],
    }


def corpus():
    """Cuatro trazas repartidas en dos modos, dos fechas y dos escenarios."""
    return [
        traza(
            latencia_seg=2.0,
            modo="reactivo",
            tokens=100,
            timestamp="2026-11-06T10:00:00",
            pasos=[paso("buscar_documentacion", duracion_seg=0.4)],
            escenario_id="B1-control",
            pregunta="¿Cuánto cuesta el diagnóstico?",
        ),
        traza(
            latencia_seg=60.0,
            modo="planificado",
            tokens=300,
            timestamp="2026-12-04T10:00:00",
            pasos=[
                paso(
                    "crear_caso", ok=False, error="ErrorCaso: falta", duracion_seg=13.0
                )
            ],
            escenario_id="B1-typo",
            pregunta="¿Cuanto cuesta el diagostico?",
        ),
        traza(
            latencia_seg=5.5,
            modo="planificado",
            tokens=200,
            abstencion=True,
            timestamp="2026-12-04T11:00:00",
            escenario_id="B2-control",
            pregunta="¿Atienden celulares?",
        ),
        traza(
            latencia_seg=1.0,
            modo="reactivo",
            tokens=50,
            error="RateLimitError (429)",
            timestamp="2026-12-05T09:00:00",
            pregunta="consulta de consola",
        ),
    ]


def bases_por_id(escenarios):
    return {caso["id"]: caso for caso in escenarios["escenarios_base"]}


# --------------------------------------------------------------------------
# Panel vacío y KPIs
# --------------------------------------------------------------------------
def test_panel_vacio_no_divide_por_cero_y_reporta_sin_datos():
    """Cero trazas: `vacio`, series vacías y ninguna KPI inventada."""
    panel = datos.construir_panel([], escenarios_sinteticos())

    assert panel["vacio"] is True
    assert panel["resumen"]["trazas"] == 0
    assert panel["latencia"]["valores"] == []
    assert panel["latencia"]["histograma"] == []
    assert panel["latencia"]["por_herramienta"] == []
    assert panel["errores"]["por_dia"] == []
    assert panel["hallazgos"] == []
    assert panel["matriz"]["matriz"] == {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    assert panel["matriz"]["exactitud"] is None
    for kpi in panel["kpis"]:
        assert kpi["texto"] == "sin datos", kpi["clave"]
        assert kpi["valor"] is None, kpi["clave"]
        assert kpi["estado"] == "sin_datos", kpi["clave"]


def test_kpis_leen_el_analisis_inyectado_y_no_recalculan():
    """Los números de las KPI son los de `analizar()`, no un recálculo local."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico()
    )
    valores = {kpi["clave"]: kpi for kpi in panel["kpis"]}

    assert valores["exactitud"]["texto"] == "76.19 %"
    assert valores["exactitud"]["valor"] == 0.7619
    assert valores["precision_abstencion"]["texto"] == "66.67 %"
    assert valores["latencia_p50"]["texto"] == "20.580 s"
    assert valores["latencia_p95"]["texto"] == "61.041 s"
    assert valores["tasa_error"]["texto"] == "21.98 %"
    assert valores["tokens_promedio"]["texto"] == "4,055.54"
    assert valores["pasos_promedio"]["texto"] == "0.82"
    assert valores["consistencia"]["texto"] == "85.71 %"
    for kpi in panel["kpis"]:
        assert kpi["estado"] == "medido", kpi["clave"]
        assert kpi["definicion"], kpi["clave"]
        assert kpi["fuente"], kpi["clave"]


def test_las_kpis_tienen_orden_fijo_y_ocho_claves():
    """El orden es parte del contrato: la fila de tarjetas no se reordena sola."""
    panel = datos.construir_panel(corpus(), escenarios_sinteticos())
    assert [kpi["clave"] for kpi in panel["kpis"]] == list(datos.CLAVES_KPI)


def test_kpi_sin_denominador_reporta_sin_datos_aunque_haya_trazas():
    """Una traza de consola no puntúa contra la etiqueta: la KPI no es 0 %."""
    analisis_vacio = analisis_sintetico(exactitud=None, tasa_acuerdo=None)
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_vacio
    )
    valores = {kpi["clave"]: kpi for kpi in panel["kpis"]}
    assert valores["exactitud"]["texto"] == "sin datos"
    assert valores["exactitud"]["valor"] is None
    assert valores["consistencia"]["texto"] == "sin datos"


# --------------------------------------------------------------------------
# Matriz de abstención
# --------------------------------------------------------------------------
def test_matriz_lleva_las_cuatro_celdas_etiquetadas_y_sus_tasas():
    """La matriz se presenta etiquetada, no como cuatro números sin nombre."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico()
    )
    matriz = panel["matriz"]

    assert matriz["matriz"] == {"vp": 8, "fp": 4, "fn": 6, "vn": 24}
    assert matriz["consultas_evaluadas"] == 42
    assert matriz["precision_abstencion"] == 0.6667
    assert matriz["recall_abstencion"] == 0.5714
    assert matriz["exactitud"] == 0.7619
    assert matriz["celdas"] == [
        {"clave": "vp", "etiqueta": "VP · se abstuvo y debía", "n": 8},
        {"clave": "fp", "etiqueta": "FP · falsa abstención", "n": 4},
        {"clave": "fn", "etiqueta": "FN · respuesta injustificada", "n": 6},
        {"clave": "vn", "etiqueta": "VN · respondió y debía", "n": 24},
    ]
    assert matriz["no_evaluables"]["error"] == 3


def test_la_grilla_de_la_matriz_ubica_fp_y_fn_segun_los_ejes():
    """Con VP=8, FP=4, FN=6, VN=24 la grilla es [[8, 6], [4, 24]].

    Convención: filas = etiqueta esperada, columnas = decisión observada, y la
    clase positiva es la abstención. Entonces FP (se abstuvo sin que la etiqueta
    lo pidiera) cae en la fila «responde» y columna «se abstuvo», y FN (respondió
    cuando debía abstenerse) en la fila «no responde» y columna «respondió».
    Intercambiarlos no es cosmético: convierte «falsa abstención» en «respuesta
    injustificada» y cambia la lectura del hallazgo.
    """
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico()
    )
    matriz = panel["matriz"]

    assert matriz["valores"] == [[8, 6], [4, 24]]
    assert matriz["claves"] == [["vp", "fn"], ["fp", "vn"]]
    assert matriz["etiquetas_filas"] == [
        "Etiqueta: no responde",
        "Etiqueta: responde",
    ]
    assert matriz["etiquetas_columnas"] == ["Se abstuvo", "Respondió"]
    assert "abstención" in matriz["convencion"]


# --------------------------------------------------------------------------
# Series de gráficos
# --------------------------------------------------------------------------
def test_latencias_coinciden_con_el_n_de_metricas():
    """La distribución no inventa muestras: su largo es el `n` de `metricas`."""
    trazas = corpus() + [traza(latencia_seg=float("nan")), traza(latencia_seg=None)]
    analisis = analisis_trazas.analizar(trazas, escenarios_sinteticos())
    panel = datos.construir_panel(trazas, escenarios_sinteticos(), analisis=analisis)

    assert len(panel["latencia"]["valores"]) == analisis["latencia"]["general"]["n"]
    assert panel["latencia"]["valores"] == sorted(panel["latencia"]["valores"])
    assert len(panel["latencia"]["histograma"]) == datos.CUBETAS_LATENCIA
    assert sum(cubo["n"] for cubo in panel["latencia"]["histograma"]) == len(
        panel["latencia"]["valores"]
    )


def test_tasa_de_error_por_modo_es_la_del_modo_y_no_la_global():
    """Cada fila de modo reporta su propia tasa de error, no la del corpus.

    Regresión del hallazgo en revisión: la tabla por modo mostraba la tasa
    global (2 de 5 = 40.00 %) en las dos filas en lugar de 1 de 3 (33.33 %) y
    1 de 2 (50.00 %).
    """
    trazas = [
        traza(modo="reactivo", error="RateLimitError (429)"),
        traza(modo="reactivo"),
        traza(modo="reactivo"),
        traza(
            modo="planificado",
            pasos=[paso("crear_caso", ok=False, error="ErrorCaso")],
        ),
        traza(modo="planificado"),
    ]
    panel = datos.construir_panel(trazas, escenarios_sinteticos())
    filas = {fila["modo"]: fila for fila in panel["latencia"]["por_modo"]}

    assert filas["reactivo"]["consultas"] == 3
    assert filas["reactivo"]["con_error"] == 1
    assert filas["reactivo"]["tasa_error_texto"] == "33.33 %"
    assert filas["planificado"]["consultas"] == 2
    assert filas["planificado"]["con_error"] == 1
    assert filas["planificado"]["tasa_error_texto"] == "50.00 %"
    assert panel["errores"]["global"]["tasa_error_texto"] == "40.00 %"


def test_histograma_bordes_y_determinismo():
    """Bordes: sin datos, todo en cero y el máximo en la última cubeta."""
    assert datos.histograma([]) == []
    assert datos.histograma([0.0]) == [{"desde": 0.0, "hasta": 0.0, "n": 1}]
    cubos = datos.histograma([60.0, 60.0], cubetas=4)
    assert sum(cubo["n"] for cubo in cubos) == 2
    assert cubos[-1]["hasta"] == 60.0
    assert cubos[-1]["n"] == 2
    cubos = datos.histograma([0.5, 1.5, 2.5, 4.0], cubetas=4)
    assert [cubo["n"] for cubo in cubos] == [1, 1, 1, 1]
    assert cubos[0]["desde"] == 0.0
    assert cubos[-1]["hasta"] == 4.0
    assert datos.histograma([1.0, 2.0, 3.0]) == datos.histograma([3.0, 1.0, 2.0])


def test_por_herramienta_ordena_por_p95_y_desempata_por_nombre():
    """La barra más larga primero; el empate se resuelve sin depender del orden."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico()
    )
    filas = panel["latencia"]["por_herramienta"]

    assert [fila["herramienta"] for fila in filas] == [
        "crear_caso",
        "buscar_documentacion",
    ]
    assert filas[0]["p95"] == 78.734
    assert filas[0]["p95_texto"] == "78.734 s"
    assert filas[1]["p50_texto"] == "0.452 s"
    assert filas[0]["n"] == 6
    assert filas[0]["usos"] == 6
    assert filas[0]["fallos"] == 3
    assert filas[0]["tasa_fallo_texto"] == "50.00 %"


def test_serie_por_dia_agrupa_y_ordena_por_fecha():
    """La línea de tiempo por día suma consultas, errores y latencia p50."""
    trazas = corpus() + [
        traza(
            latencia_seg=4.0,
            modo="reactivo",
            timestamp="2026-12-05T15:00:00",
            tokens=10,
        ),
        traza(timestamp=None),
    ]
    panel = datos.construir_panel(trazas, escenarios_sinteticos())
    serie = panel["errores"]["por_dia"]

    assert [fila["fecha"] for fila in serie] == [
        "2026-11-06",
        "2026-12-04",
        "2026-12-05",
    ]
    assert serie[0]["consultas"] == 1
    assert serie[1]["consultas"] == 2
    assert serie[1]["con_error"] == 1
    assert serie[1]["abstenciones"] == 1
    assert serie[2]["consultas"] == 2
    assert serie[2]["tokens"] == 60
    assert panel["resumen"]["trazas_sin_fecha"] == 1


def test_errores_por_tipo_y_por_herramienta_se_listan_ordenados():
    """Los tipos de error se ordenan por cantidad y el empate por nombre."""
    analisis = analisis_sintetico()
    panel = datos.construir_panel(corpus(), escenarios_sinteticos(), analisis=analisis)

    assert [fila["tipo"] for fila in panel["errores"]["por_tipo"]] == [
        "RateLimitError",
        "plan_invalido",
    ]
    filas = panel["errores"]["por_herramienta"]
    assert [fila["herramienta"] for fila in filas] == [
        "crear_caso",
        "buscar_documentacion",
    ]
    assert filas[0]["tasa_fallo_texto"] == "50.00 %"
    assert filas[1]["tasa_fallo_texto"] == "0.00 %"


def test_variabilidad_por_eje_respeta_el_orden_canonico():
    """Los ejes se muestran en el orden en que el archivo los declara."""
    ejes = [
        fila["eje"]
        for fila in datos.construir_panel(corpus(), escenarios_sinteticos())[
            "variabilidad"
        ]
    ]

    assert ejes == ["control", "typo", "ambiguedad"]


# --------------------------------------------------------------------------
# Hallazgos
# --------------------------------------------------------------------------
def test_hallazgos_vacios_no_rompen_la_vista():
    """Una lista vacía se reporta como lista vacía, no como error."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico(hallazgos=[])
    )

    assert panel["hallazgos"] == []
    assert panel["resumen"]["hallazgos"] == 0


def test_hallazgos_llevan_banda_etiqueta_y_evidencia_contada():
    """Cada fila trae lo que la tabla necesita: banda, categoría y evidencia."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), analisis=analisis_sintetico()
    )
    filas = panel["hallazgos"]

    assert [fila["severidad"] for fila in filas] == [101, 38, 12]
    assert [fila["banda"] for fila in filas] == ["alta", "media", "baja"]
    assert filas[0]["categoria_etiqueta"] == "Cuello de botella"
    assert filas[1]["categoria_etiqueta"] == "Punto de falla"
    assert filas[2]["categoria_etiqueta"] == "Mejora"
    assert filas[0]["evidencia"] == 4
    assert filas[2]["evidencia"] == 0
    assert filas[0]["evidencia_muestra"] == ["t1", "t2", "t3"]
    assert filas[0]["color"] == datos.COLOR_BANDA["alta"]


# --------------------------------------------------------------------------
# Filtros
# --------------------------------------------------------------------------
def test_filtro_por_modo_que_no_coincide_devuelve_panel_vacio():
    """Un filtro sin coincidencias dice cuántas trazas dejó fuera."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), filtros={"modos": ["inexistente"]}
    )

    assert panel["vacio"] is True
    assert panel["excluidas"]["por_modo"] == 4
    assert panel["excluidas"]["total"] == 4
    assert panel["filtros"]["modos"] == ["inexistente"]
    assert panel["filtros"]["activos"] is True
    assert "inexistente" not in panel["disponibles"]["modos"]


def test_filtro_por_modo_conserva_solo_ese_modo():
    """El panel analiza las trazas filtradas, no las descarta después."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), filtros={"modos": ["planificado"]}
    )

    assert panel["resumen"]["trazas"] == 2
    assert panel["matriz"]["consultas_evaluadas"] == 2
    assert panel["excluidas"]["por_modo"] == 2
    assert len(panel["latencia"]["valores"]) == 2


def test_filtro_por_base_usa_el_escenario_declarado_y_no_la_pregunta():
    """Una traza sin `escenario_id` no entra a un cohorte de escenario."""
    trazas = corpus()
    panel = datos.construir_panel(
        trazas, escenarios_sinteticos(), filtros={"bases": ["B1"]}
    )

    assert panel["resumen"]["trazas"] == 2
    assert panel["excluidas"]["sin_escenario"] == 1
    assert panel["excluidas"]["por_escenario"] == 1
    assert panel["filtros"]["bases"] == ["B1"]


def test_filtro_por_eje_deja_fuera_las_trazas_sin_escenario():
    """El eje se resuelve contra el archivo de escenarios, no contra el texto."""
    panel = datos.construir_panel(
        corpus(), escenarios_sinteticos(), filtros={"ejes": ["control"]}
    )

    assert panel["resumen"]["trazas"] == 2
    assert panel["excluidas"]["sin_escenario"] == 1
    assert panel["excluidas"]["por_escenario"] == 1


def test_filtro_por_fecha_descarta_las_trazas_sin_timestamp():
    """Sin fecha no se puede ubicar una traza: se declara, no se adivina."""
    panel = datos.construir_panel(
        corpus(),
        escenarios_sinteticos(),
        filtros={"desde": "2026-12-04", "hasta": "2026-12-04"},
    )

    assert panel["resumen"]["trazas"] == 2
    assert panel["excluidas"]["por_fecha"] == 2
    assert panel["excluidas"]["sin_fecha"] == 0

    panel = datos.construir_panel(
        [traza(timestamp=None), traza(timestamp="2026-12-04T10:00:00")],
        escenarios_sinteticos(),
        filtros={"desde": "2026-12-04", "hasta": "2026-12-05"},
    )
    assert panel["resumen"]["trazas"] == 1
    assert panel["excluidas"]["sin_fecha"] == 1


def test_excluidas_cuadran_con_el_total_de_trazas():
    """Toda traza está dentro del panel o en un motivo de exclusión."""
    trazas = corpus()
    panel = datos.construir_panel(
        trazas,
        escenarios_sinteticos(),
        filtros={"modos": ["reactivo"], "desde": "2026-12-01"},
    )

    assert panel["resumen"]["trazas"] + panel["excluidas"]["total"] == len(trazas)


def test_opciones_de_filtro_no_dependen_del_filtro_activo():
    """Las opciones se calculan sobre el corpus completo: el filtro no se cierra."""
    trazas = corpus()
    completo = datos.construir_panel(trazas, escenarios_sinteticos())
    filtrado = datos.construir_panel(
        trazas, escenarios_sinteticos(), filtros={"modos": ["reactivo"]}
    )

    assert filtrado["disponibles"] == completo["disponibles"]
    assert filtrado["disponibles"]["modos"] == ["planificado", "reactivo"]
    assert [base["id"] for base in filtrado["disponibles"]["bases"]] == ["B1", "B2"]
    assert filtrado["disponibles"]["desde"] == "2026-11-06"
    assert filtrado["disponibles"]["hasta"] == "2026-12-05"


def test_filtros_se_normalizan_y_no_se_mutan():
    """Un filtro con listas o tuplas produce el mismo panel."""
    original = {"modos": ["reactivo"], "ejes": (), "bases": None}
    copia = {"modos": ["reactivo"], "ejes": (), "bases": None}
    panel = datos.construir_panel(corpus(), escenarios_sinteticos(), filtros=original)

    assert original == copia
    assert panel["filtros"] == {
        "desde": None,
        "hasta": None,
        "modos": ["reactivo"],
        "ejes": [],
        "bases": [],
        "activos": True,
    }


# --------------------------------------------------------------------------
# Determinismo y lectura
# --------------------------------------------------------------------------
def test_determinismo_con_trazas_en_otro_orden():
    """El mismo corpus en orden inverso produce la misma vista."""
    trazas = corpus()
    primero = datos.construir_panel(trazas, escenarios_sinteticos())
    segundo = datos.construir_panel(list(reversed(trazas)), escenarios_sinteticos())

    assert primero == segundo


def test_cargar_trazas_de_un_directorio(tmp_path):
    """`cargar_trazas` lee lo que escribió `observabilidad.escribir_traza`."""
    observabilidad.escribir_traza(traza(trace_id="uno"), tmp_path)
    observabilidad.escribir_traza(traza(trace_id="dos"), tmp_path)

    trazas = datos.cargar_trazas(tmp_path)

    assert [registro["trace_id"] for registro in trazas] == ["uno", "dos"]
    assert datos.cargar_trazas(tmp_path / "no-existe") == []


def test_cargar_escenarios_lee_el_archivo_versionado():
    """El archivo real se lee sin transformación y con sus 42 escenarios."""
    escenarios = datos.cargar_escenarios()

    assert escenarios["limite_turnos"] == 60
    planos = analisis_trazas.escenarios_planos(escenarios)
    assert len(planos) == 42
    assert len(escenarios["escenarios_base"]) == 6


# --------------------------------------------------------------------------
# Archivo real de escenarios
# --------------------------------------------------------------------------
def test_panel_sobre_el_archivo_real_de_escenarios():
    """Con la forma real del archivo, el panel calcula matriz y consistencia."""
    escenarios = json.loads(RUTA_ESCENARIOS.read_text(encoding="utf-8"))
    caso = escenarios["escenarios_base"][0]
    control = next(
        variante for variante in caso["variantes"] if variante["variacion"] == "control"
    )
    base = caso["id"]

    trazas = [
        traza(
            escenario_id=control["id"],
            pregunta=control["pregunta"],
            latencia_seg=1.5,
            timestamp="2026-12-04T10:00:00",
        ),
        traza(
            escenario_id=control["id"] + "-100",
            pregunta=control["pregunta"] + " (reintento)",
            latencia_seg=2.5,
            timestamp="2026-12-04T10:01:00",
            trace_id="reintento",
        ),
    ]
    panel = datos.construir_panel(trazas, escenarios)

    assert panel["vacio"] is False
    assert panel["resumen"]["trazas"] == 2
    assert panel["resumen"]["trazas_sin_escenario"] == 1
    assert panel["resumen"]["escenarios_totales"] == 42
    assert panel["matriz"]["consultas_evaluadas"] == 1
    assert [fila["base"] for fila in panel["consistencia"]["por_base"]] == [base]
    etiquetas = {
        base_fila["id"]: base_fila["etiqueta"]
        for base_fila in panel["disponibles"]["bases"]
    }
    assert etiquetas[base].startswith(base)
    assert caso["consulta_original"] in etiquetas[base]


# --------------------------------------------------------------------------
# Formato de números
# --------------------------------------------------------------------------
def test_formateadores_no_convierten_none_en_cero():
    """Un `None` es «sin datos» en todas las unidades."""
    assert datos.formatear_tasa(None) == "sin datos"
    assert datos.formatear_segundos(None) == "sin datos"
    assert datos.formatear_numero(None) == "sin datos"
    assert datos.formatear_entero(None) == "sin datos"

    assert datos.formatear_tasa(0.7619) == "76.19 %"
    assert datos.formatear_tasa(0.0) == "0.00 %"
    assert datos.formatear_segundos(20.58) == "20.580 s"
    assert datos.formatear_segundos(0.5, decimales=1) == "0.5 s"
    assert datos.formatear_numero(4055.54) == "4,055.54"
    assert datos.formatear_entero(369054) == "369,054"


def test_notas_documentan_la_limitacion_de_latencia():
    """La vista lleva la nota de cuota y las definiciones citadas del informe."""
    panel = datos.construir_panel(corpus(), escenarios_sinteticos())
    notas = panel["notas"]

    assert "cuota" in notas["latencia"].lower()
    assert "limitador" in notas["latencia"].lower()
    assert "hallazgos_trazabilidad.md" in notas["definiciones"]
    assert notas["cohorte"]


def test_paleta_es_unica_y_estable():
    """La paleta vive en la capa de datos para que figuras y app no divergen."""
    assert set(datos.PALETA) >= {
        "primario",
        "secundario",
        "alerta",
        "advertencia",
        "exito",
        "neutro",
        "grilla",
    }
    for color in datos.PALETA.values():
        assert color.startswith("#") and len(color) == 7
    assert set(datos.COLOR_BANDA) == {"alta", "media", "baja"}
