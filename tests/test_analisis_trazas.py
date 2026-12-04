"""Análisis offline de trazas y hallazgos (RA3 / IL3.2).

Todo se ejerce sobre trazas sintéticas: sin red, sin LLM y sin leer el
directorio real de trazas. Lo que se pinnea aquí es el contrato de las
funciones puras: formas de salida, definiciones de las métricas, orden y
deduplicación de los hallazgos, determinismo y bordes (cero trazas, etiquetas
faltantes, desacuerdo total).
"""

import json
import re

import pytest

from scripts import analisis_trazas
from scripts.analisis_trazas import (
    ANALISIS,
    analizar,
    main,
    cargar_escenarios,
    consistencia_por_base,
    escenarios_planos,
    markdown,
    ordenar_hallazgos,
    precision,
)
from src import metricas


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def variante(id_, ejes, pregunta, responde=True, documentos=(), herramienta=None):
    return {
        "id": id_,
        "variacion": ejes,
        "pregunta": pregunta,
        "esperado": {
            "responde": responde,
            "documentos": list(documentos),
            "herramienta": herramienta,
        },
    }


def escenarios():
    return {
        "version": 1,
        "limite_turnos": 60,
        "escenarios_base": [
            {
                "id": "B1",
                "origen": "dataset_evaluacion",
                "consulta_original": "¿Cuánto cuesta el diagnóstico?",
                "esperado_original": {
                    "responde": True,
                    "documentos": ["PROC-004"],
                    "herramienta": "buscar_documentacion",
                },
                "variantes": [
                    variante(
                        "B1-control",
                        "control",
                        "¿Cuánto cuesta el diagnóstico?",
                        documentos=["PROC-004"],
                        herramienta="buscar_documentacion",
                    ),
                    variante(
                        "B1-typo",
                        "typo",
                        "¿Cuanto cuesta el diagostico?",
                        documentos=["PROC-004"],
                        herramienta="buscar_documentacion",
                    ),
                    variante(
                        "B1-fuera",
                        "fuera_de_dominio",
                        "¿Cuánto cuesta el diagnóstico? ¿atienden celulares?",
                        documentos=["PROC-004"],
                        herramienta="buscar_documentacion",
                    ),
                ],
            },
            {
                "id": "B2",
                "origen": "dataset_evaluacion",
                "consulta_original": "¿Atienden celulares?",
                "esperado_original": {
                    "responde": False,
                    "documentos": [],
                    "herramienta": None,
                },
                "variantes": [
                    variante(
                        "B2-control", "control", "¿Atienden celulares?", responde=False
                    ),
                    variante("B2-typo", "typo", "¿Atienden celuares?", responde=False),
                ],
            },
        ],
    }


def paso(herramienta="buscar_documentacion", duracion=0.1, error=None):
    return {
        "herramienta": herramienta,
        "duracion_seg": duracion,
        "ok": not error,
        "error": error,
    }


def traza(
    id_,
    pregunta,
    *,
    escenario: str | None = "auto",
    modo="reactivo",
    latencia=1.0,
    abstencion=False,
    error=None,
    pasos=(),
    tokens=100,
    replanes=0,
    documentos=None,
):
    turno = {
        "trace_id": id_,
        "pregunta": pregunta,
        "modo": modo,
        "latencia_seg": latencia,
        "abstencion": abstencion,
        "error": error,
        "pasos": list(pasos),
        "tokens": tokens,
        "replanes": replanes,
    }
    if documentos is not None:
        turno["documentos_recuperados"] = list(documentos)
    # El cohorte se atribuye por `escenario_id`, que es lo que estampa
    # `traza_de_escenario`. `escenario="auto"` resuelve el id por la pregunta
    # para no repetirlo en cada test; `None` simula una traza heredada.
    if escenario == "auto":
        identificador = PREGUNTAS.get(pregunta)
        if identificador:
            turno["escenario_id"] = identificador
    elif escenario:
        turno["escenario_id"] = escenario
    return turno


PREGUNTA_B1 = "¿Cuánto cuesta el diagnóstico?"
PREGUNTA_B1_TYPO = "¿Cuanto cuesta el diagostico?"
PREGUNTA_B1_FUERA = "¿Cuánto cuesta el diagnóstico? ¿atienden celulares?"
PREGUNTA_B2 = "¿Atienden celulares?"
PREGUNTA_B2_TYPO = "¿Atienden celuares?"

# Pregunta → `escenario_id` para el ayudante. Las preguntas que no están aquí
# (por ejemplo "pregunta repetida") producen trazas sin escenario, como las de
# la consola.
PREGUNTAS = {
    PREGUNTA_B1: "B1-control",
    PREGUNTA_B1_TYPO: "B1-typo",
    PREGUNTA_B1_FUERA: "B1-fuera",
    PREGUNTA_B2: "B2-control",
    PREGUNTA_B2_TYPO: "B2-typo",
    "p1": "B9-control",
    "p2": "B9-typo",
    "p3": "B9-parafrasis",
}


# --------------------------------------------------------------------------
# Cero trazas y etiquetas faltantes
# --------------------------------------------------------------------------
def test_sin_trazas_no_se_inventan_metricas():
    resultado = analizar([], escenarios())

    assert resultado["resumen"]["trazas"] == 0
    assert resultado["precision"]["exactitud"] is None
    assert resultado["precision"]["matriz"] == {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    assert resultado["consistencia"]["global"]["tasa_acuerdo"] is None
    assert resultado["latencia"]["general"]["n"] == 0
    assert resultado["errores"]["tasa_error"] is None
    assert resultado["hallazgos"] == []


def test_el_markdown_sin_trazas_lo_declara():
    texto = markdown(analizar([], escenarios()))
    assert "sin trazas" in texto.lower()
    assert "n/a" in texto


def test_una_variante_sin_etiqueta_no_rompe_el_analisis():
    datos = escenarios()
    del datos["escenarios_base"][1]["variantes"][1]["esperado"]
    trazas = [traza("t1", PREGUNTA_B2_TYPO)]

    resultado = analizar(trazas, datos)

    assert resultado["precision"]["no_evaluables"]["sin_etiqueta"] == 1
    assert resultado["precision"]["consultas_evaluadas"] == 0


def test_una_traza_sin_escenario_cuenta_como_no_etiquetada():
    trazas = [traza("t1", "hola, ¿qué puedes hacer?")]
    resultado = analizar(trazas, escenarios())

    assert resultado["resumen"]["trazas_sin_escenario"] == 1
    assert resultado["resumen"]["trazas_etiquetadas"] == 0
    assert resultado["latencia"]["general"]["n"] == 1


# --------------------------------------------------------------------------
# Precisión frente a la etiqueta
# --------------------------------------------------------------------------
def test_precision_cuenta_falsas_abstenciones_y_respuestas_injustificadas():
    trazas = [
        traza("t1", PREGUNTA_B1),  # respondió y debía: VN
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True),  # se abstuvo sin deber: FP
        traza("t3", PREGUNTA_B2, abstencion=True),  # se abstuvo y debía: VP
        traza("t4", PREGUNTA_B2_TYPO),  # respondió sin deber: FN
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["matriz"] == {"vp": 1, "fp": 1, "fn": 1, "vn": 1}
    assert resultado["exactitud"] == 0.5
    assert resultado["precision_abstencion"] == 0.5
    assert resultado["recall_abstencion"] == 0.5
    assert resultado["abstenciones_injustificadas"]["trace_ids"] == ["t2"]
    assert resultado["respuestas_injustificadas"]["trace_ids"] == ["t4"]


def test_una_traza_con_error_del_turno_no_entra_en_la_matriz():
    trazas = [
        traza("t1", PREGUNTA_B1),
        traza("t2", PREGUNTA_B1_TYPO, error="RateLimitError: 429"),
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["consultas_evaluadas"] == 1
    assert resultado["no_evaluables"]["error"] == 1
    assert resultado["matriz"]["vn"] == 1


def test_precision_por_variacion_agrupa_los_ejes():
    trazas = [
        traza("t1", PREGUNTA_B1),
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True),
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["por_variacion"]["control"] == {"n": 1, "aciertos": 1, "tasa": 1.0}
    assert resultado["por_variacion"]["typo"] == {"n": 1, "aciertos": 0, "tasa": 0.0}
    assert list(resultado["por_variacion"]) == ["control", "typo"]


def test_acierto_de_documentos_pide_al_menos_un_documento_esperado():
    trazas = [
        traza("t1", PREGUNTA_B1, documentos=["PROC-004", "FAQ-010"]),
        traza("t2", PREGUNTA_B1_TYPO, documentos=["FAQ-010"]),
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["documentos"]["evaluadas"] == 2
    assert resultado["documentos"]["aciertos"] == 1
    assert resultado["documentos"]["tasa"] == 0.5
    assert resultado["documentos"]["cobertura"] == 0.5
    assert resultado["documentos"]["trazas_con_documentos"] == 2
    assert resultado["documentos"]["fallos"][0]["trace_id"] == "t2"


def test_sin_documentos_registrados_el_acierto_no_es_cero():
    trazas = [traza("t1", PREGUNTA_B1)]
    resultado = precision(trazas, escenarios())

    assert resultado["documentos"]["evaluadas"] == 1
    assert resultado["documentos"]["trazas_con_documentos"] == 0
    assert resultado["documentos"]["tasa"] is None


def test_precision_desglosa_por_caso_base_herramienta_y_documentos():
    """El desglose por base es lo que muestra el patrón «respondió sin buscar»."""
    trazas = [
        traza("t1", PREGUNTA_B1, pasos=[paso()], documentos=["PROC-004"]),
        traza("t2", PREGUNTA_B1_TYPO, pasos=[], documentos=[]),
        traza("t3", PREGUNTA_B2),
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["herramienta"]["por_base"]["B1"] == {
        "evaluadas": 2,
        "aciertos": 1,
        "tasa": 0.5,
    }
    assert resultado["documentos"]["por_base"]["B1"] == {
        "evaluadas": 2,
        "con_documentos": 2,
        "aciertos": 1,
        "tasa": 0.5,
        "cobertura": 0.5,
    }
    assert "B2" not in resultado["herramienta"]["por_base"]


def test_herramienta_esperada_no_usada_se_reporta_y_se_puntua():
    trazas = [
        traza("t1", PREGUNTA_B1, pasos=[paso()]),
        traza("t2", PREGUNTA_B1_TYPO, pasos=[paso("calcular_plazo")]),
    ]
    resultado = precision(trazas, escenarios())

    assert resultado["herramienta"]["evaluadas"] == 2
    assert resultado["herramienta"]["aciertos"] == 1
    assert resultado["herramienta"]["tasa"] == 0.5
    assert resultado["herramienta"]["fallos"][0]["trace_id"] == "t2"
    assert resultado["herramienta"]["fallos"][0]["esperada"] == "buscar_documentacion"


def test_una_consulta_no_respondible_no_exige_herramienta():
    trazas = [traza("t1", PREGUNTA_B2)]
    resultado = precision(trazas, escenarios())

    assert resultado["herramienta"]["evaluadas"] == 0
    assert resultado["herramienta"]["tasa"] is None


# --------------------------------------------------------------------------
# Consistencia entre variantes
# --------------------------------------------------------------------------
def test_consistencia_total_cuando_todas_las_variantes_coinciden():
    trazas = [traza("t1", PREGUNTA_B1), traza("t2", PREGUNTA_B1_TYPO)]
    resultado = consistencia_por_base(trazas, escenarios())

    base = resultado["por_base"]["B1"]
    assert base["consultas"] == 2
    assert base["desenlace_mayoritario"] == "respuesta"
    assert base["tasa_acuerdo"] == 1.0
    assert base["trace_ids"] == ["t1", "t2"]


def test_la_variante_fuera_de_dominio_no_entra_en_el_acuerdo():
    trazas = [
        traza("t1", PREGUNTA_B1),
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True),
        traza(
            "t3", "¿Cuánto cuesta el diagnóstico? ¿atienden celulares?", abstencion=True
        ),
    ]
    resultado = consistencia_por_base(trazas, escenarios())

    base = resultado["por_base"]["B1"]
    assert base["variantes_equivalentes"] == 2
    assert base["consultas"] == 2
    assert base["desenlaces"] == {"abstencion": 1, "error": 0, "respuesta": 1}
    assert base["desenlace_mayoritario"] == "abstencion"
    assert base["tasa_acuerdo"] == 0.5


def test_peor_caso_de_consistencia_cuando_ningun_desenlace_coincide():
    datos = {
        "version": 1,
        "limite_turnos": 60,
        "escenarios_base": [
            {
                "id": "B9",
                "origen": "dataset_evaluacion",
                "consulta_original": "p1",
                "esperado_original": {
                    "responde": True,
                    "documentos": [],
                    "herramienta": None,
                },
                "variantes": [
                    variante("B9-control", "control", "p1"),
                    variante("B9-typo", "typo", "p2"),
                    variante("B9-parafrasis", "parafrasis", "p3"),
                ],
            }
        ],
    }
    trazas = [
        traza("t1", "p1", latencia=1.0),
        traza("t2", "p2", latencia=2.0, abstencion=True),
        traza("t3", "p3", latencia=3.0, error="ErrorConexion: sin red"),
    ]
    resultado = consistencia_por_base(trazas, datos)

    base = resultado["por_base"]["B9"]
    assert base["desenlaces"] == {"abstencion": 1, "error": 1, "respuesta": 1}
    assert base["desenlace_mayoritario"] == "abstencion"
    assert base["tasa_acuerdo"] == 0.3333
    assert base["tasa_acuerdo_sin_error_de_turno"] == 0.5
    assert base["latencia_media_seg"] == 2.0
    assert base["desviacion_latencia_seg"] == 0.816497
    assert base["coeficiente_variacion"] == 0.4082


def test_consistencia_declara_su_definicion():
    resultado = consistencia_por_base([], escenarios())
    assert "definicion" in resultado
    assert "fuera_de_dominio" in resultado["definicion"]


def test_una_traza_con_error_no_es_una_divergencia_del_agente():
    """Un 429 del proveedor no es el agente cambiando de respuesta."""
    trazas = [
        traza("t1", PREGUNTA_B1),
        traza("t2", PREGUNTA_B1_TYPO, error="RateLimitError: 429"),
    ]
    resultado = consistencia_por_base(trazas, escenarios())

    assert resultado["variantes_divergentes"] == []
    assert resultado["por_base"]["B1"]["desenlaces"]["error"] == 1


def test_el_control_con_error_no_fija_la_referencia():
    """Si el control solo dejó un 429, no hay decisión con la que comparar."""
    trazas = [
        traza("t1", PREGUNTA_B1, error="RateLimitError: 429"),
        traza("t2", PREGUNTA_B1_TYPO),
    ]
    resultado = consistencia_por_base(trazas, escenarios())

    assert resultado["variantes_divergentes"] == []
    assert resultado["bases_sin_control"] == ["B1"]


def test_divergencia_respecto_del_control_se_marca():
    trazas = [
        traza("t1", PREGUNTA_B1),
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True),
    ]
    resultado = consistencia_por_base(trazas, escenarios())

    divergente = resultado["variantes_divergentes"][0]
    assert divergente["trace_id"] == "t2"
    assert divergente["desenlace"] == "abstencion"
    assert divergente["desenlace_control"] == "respuesta"


# --------------------------------------------------------------------------
# Latencia, errores y patrones
# --------------------------------------------------------------------------
def test_latencia_y_errores_delegan_en_metricas():
    trazas = [
        traza("t1", PREGUNTA_B1, latencia=1.0, pasos=[paso(duracion=0.2)]),
        traza(
            "t2",
            PREGUNTA_B1_TYPO,
            latencia=5.0,
            pasos=[paso(duracion=0.4, error="timeout")],
        ),
    ]
    resultado = analizar(trazas, escenarios())

    assert resultado["latencia"] == metricas.latencia(trazas)
    assert resultado["errores"] == metricas.errores(trazas)
    assert resultado["recursos"] == metricas.recursos(trazas)
    assert resultado["latencia"]["por_modo"]["reactivo"]["p95"] == 5.0


def test_patrones_detectan_pasos_atipicos_y_replanes():
    trazas = [
        traza(f"t{n}", "pregunta", pasos=[paso() for _ in range(1)])
        for n in range(1, 6)
    ]
    trazas.append(
        traza(
            "t6", "pregunta", pasos=[paso() for _ in range(12)], replanes=2, tokens=9000
        )
    )

    patrones = analizar(trazas, escenarios())["patrones"]

    assert patrones["pasos"]["atipicos"] == [{"trace_id": "t6", "pasos": 12}]
    assert patrones["replanes"] == {
        "trazas_con_replanes": 1,
        "total": 2,
        "trace_ids": ["t6"],
    }
    assert patrones["tokens"]["trace_id_maximo"] == "t6"


def test_patrones_agrupan_los_errores_por_tipo():
    trazas = [
        traza("t1", "a", error="RateLimitError: 429"),
        traza("t2", "b", error="RateLimitError: 429"),
        traza("t3", "c", error="plan_invalido: sin plan"),
    ]
    tipos = analizar(trazas, escenarios())["patrones"]["errores_por_tipo"]

    assert tipos["RateLimitError"]["n"] == 2
    assert tipos["RateLimitError"]["trace_ids"] == ["t1", "t2"]
    assert tipos["plan_invalido"]["n"] == 1


def test_patrones_marcan_las_herramientas_sin_medicion():
    trazas = [
        traza("t1", "a", pasos=[{"herramienta": "pedir_datos", "duracion_seg": None}])
    ]
    patrones = analizar(trazas, escenarios())["patrones"]

    assert patrones["herramientas_sin_medicion"] == ["pedir_datos"]


# --------------------------------------------------------------------------
# Hallazgos: orden, deduplicación y evidencia
# --------------------------------------------------------------------------
def hallazgo(clave, severidad, evidencia, detalle="detalle"):
    return {
        "clave": clave,
        "categoria": "punto_de_falla",
        "severidad": severidad,
        "titulo": clave,
        "detalle": detalle,
        "evidencia": list(evidencia),
        "numeros": {},
    }


def test_ordenar_hallazgos_deduplica_une_evidencia_y_ordena():
    ordenados = ordenar_hallazgos(
        [
            hallazgo("a", 5, ["t2", "t1"]),
            hallazgo("b", 9, ["t3"]),
            hallazgo("a", 5, ["t1", "t4"]),
        ]
    )

    assert [item["clave"] for item in ordenados] == ["b", "a"]
    assert ordenados[1]["evidencia"] == ["t1", "t2", "t4"]


def test_ordenar_hallazgos_es_independiente_del_orden_de_entrada():
    piezas = [
        hallazgo("a", 5, ["t1"], "x"),
        hallazgo("a", 5, ["t2"], "y"),
        hallazgo("b", 7, ["t3"]),
    ]
    assert ordenar_hallazgos(piezas) == ordenar_hallazgos(list(reversed(piezas)))


def test_los_hallazgos_citan_trace_ids_que_existen():
    trazas = [
        traza("t1", PREGUNTA_B1, pasos=[paso(error="timeout")]),
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True),
        traza("t3", PREGUNTA_B2, abstencion=True),
        traza("t4", PREGUNTA_B2_TYPO),
    ]
    resultado = analizar(trazas, escenarios())
    existentes = {turno["trace_id"] for turno in trazas}

    assert resultado["hallazgos"]
    for item in resultado["hallazgos"]:
        assert item["evidencia"], item["clave"]
        assert set(item["evidencia"]) <= existentes, item["clave"]
        assert item["categoria"] in ("punto_de_falla", "cuello_de_botella", "mejora")
        assert isinstance(item["numeros"], dict)
        assert item["titulo"] and item["detalle"]


def test_los_hallazgos_incluyen_los_fallos_de_herramienta_y_las_divergencias():
    trazas = [
        traza("t1", PREGUNTA_B1, pasos=[paso()]),
        traza("t2", PREGUNTA_B1_TYPO, abstencion=True, pasos=[paso(error="timeout")]),
        traza("t3", PREGUNTA_B2, abstencion=True, pasos=[paso(error="timeout")]),
        traza("t4", PREGUNTA_B2_TYPO),
    ]
    claves = {item["clave"] for item in analizar(trazas, escenarios())["hallazgos"]}

    assert "fallos-herramienta:buscar_documentacion" in claves
    assert "abstencion-injustificada:typo" in claves
    assert "respuesta-injustificada:typo" in claves
    assert "divergencia-vs-base" in claves


def test_la_evidencia_de_la_cola_cita_solo_las_trazas_lentas():
    """La cola se evidencia con las trazas del extremo, no con toda la tool."""

    def paso(duracion):
        return {
            "herramienta": "buscar_documentacion",
            "duracion_seg": duracion,
            "ok": True,
            "error": None,
        }

    trazas = [
        traza("t1", "a", pasos=[paso(0.1)]),
        traza("t2", "b", pasos=[paso(0.2)]),
        traza("t3", "c", pasos=[paso(5.0), paso(5.0)]),
        traza("t4", "d", pasos=[paso(0.3)]),
    ]
    claves = {
        item["clave"]: item for item in analizar(trazas, escenarios())["hallazgos"]
    }

    assert claves["latencia-cola:buscar_documentacion"]["evidencia"] == ["t3"]
    # Cinco mediciones ordenadas [0.1, 0.2, 0.3, 5.0, 5.0]: p50 = 0.3 y p95 = 5.0.
    assert (
        claves["latencia-cola:buscar_documentacion"]["numeros"]["ratio_p95_p50"]
        == 16.6667
    )


# --------------------------------------------------------------------------
# Contrato del análisis completo
# --------------------------------------------------------------------------
def trazas_de_ejemplo():
    return [
        traza(
            "t1",
            PREGUNTA_B1,
            latencia=1.0,
            pasos=[paso(duracion=0.2)],
            documentos=["PROC-004"],
        ),
        traza(
            "t2",
            PREGUNTA_B1_TYPO,
            latencia=2.0,
            abstencion=True,
            pasos=[paso(duracion=0.5)],
            documentos=["FAQ-010"],
        ),
        traza("t3", PREGUNTA_B2, latencia=3.0, abstencion=True),
        traza("t4", PREGUNTA_B2_TYPO, latencia=4.0, error="ErrorConexion: sin red"),
    ]


def test_el_analisis_es_determinista_e_independiente_del_orden():
    trazas = trazas_de_ejemplo()

    primero = json.dumps(analizar(trazas, escenarios()), ensure_ascii=False)
    segundo = json.dumps(analizar(trazas, escenarios()), ensure_ascii=False)
    desordenado = json.dumps(
        analizar(list(reversed(trazas)), escenarios()), ensure_ascii=False
    )

    assert primero == segundo == desordenado


def test_el_analisis_ordena_las_trazas_para_que_la_suma_no_dependa_del_orden():
    """La suma de flotantes no es asociativa: el orden lo fija el análisis."""
    # Con estas seis latencias, `sum()` en orden directo e inverso difiere en la
    # sexta decimal (12.204961 contra 12.20496) y un promedio sin ordenar
    # dependería de cómo se leyó el directorio.
    latencias = [14.691057, 30.670823, 4.826547, 0.120972, 13.698717, 9.221647]
    trazas = [
        traza(f"t{n}", "pregunta", latencia=valor)
        for n, valor in enumerate(latencias, 1)
    ]

    directo = analizar(trazas, escenarios())["latencia"]["general"]
    inverso = analizar(list(reversed(trazas)), escenarios())["latencia"]["general"]

    assert directo == inverso


def test_el_analisis_es_serializable():
    assert json.dumps(analizar(trazas_de_ejemplo(), escenarios()), ensure_ascii=False)


def test_el_analisis_no_imprime_en_las_funciones_de_biblioteca(capsys):
    analizar(trazas_de_ejemplo(), escenarios())
    markdown(analizar(trazas_de_ejemplo(), escenarios()))
    assert capsys.readouterr().out == ""


def test_el_markdown_tiene_las_cuatro_secciones():
    texto = markdown(analizar(trazas_de_ejemplo(), escenarios()))

    for seccion in (
        "## Método",
        "## Resultados",
        "## Hallazgos priorizados",
        "## Limitaciones",
    ):
        assert seccion in texto


def test_el_analisis_cubre_todos_los_escenarios_y_los_reporta_ausentes():
    resultado = analizar([traza("t1", PREGUNTA_B1)], escenarios())

    assert resultado["resumen"]["escenarios_totales"] == 5
    assert resultado["resumen"]["escenarios_con_traza"] == 1
    assert "B2-control" in resultado["resumen"]["escenarios_sin_traza"]


def test_el_analisis_declara_la_definicion_de_cada_metrica():
    resultado = analizar(trazas_de_ejemplo(), escenarios())

    assert resultado["definiciones"]["precision"]
    assert resultado["definiciones"]["documentos"]
    assert resultado["definiciones"]["consistencia"]
    assert resultado["definiciones"]["latencia"]


def test_el_markdown_cita_el_numero_de_trazas_de_la_corrida():
    texto = markdown(analizar(trazas_de_ejemplo(), escenarios()))
    assert "4" in texto
    assert "t4" in texto


def test_el_modulo_expone_la_estructura_documentada():
    assert ANALISIS == (
        "resumen",
        "definiciones",
        "precision",
        "consistencia",
        "latencia",
        "errores",
        "recursos",
        "patrones",
        "hallazgos",
    )
    assert list(analizar([], escenarios())) == list(ANALISIS)


def test_escenarios_planos_expone_los_campos_que_usa_el_runner():
    plano = escenarios_planos(escenarios())[0]
    assert set(plano) == {
        "id",
        "id_base",
        "variacion",
        "pregunta",
        "esperado",
        "origen",
        "consulta_original",
    }


def test_cargar_escenarios_lee_el_archivo_versionado():
    datos = cargar_escenarios()
    assert datos["version"] == 1
    assert len(escenarios_planos(datos)) == 42


def test_el_modulo_no_importa_el_agente_ni_toca_la_red():
    assert not hasattr(analisis_trazas, "AgenteTecnoApoyo")
    assert not hasattr(analisis_trazas, "RAGEngine")


# --------------------------------------------------------------------------
# Triangulación: la definición local de desenlace coincide con `metricas`
# --------------------------------------------------------------------------
def test_el_desenlace_local_coincide_con_metricas_consistencia():
    trazas = [
        traza("t1", "pregunta repetida"),
        traza("t2", "pregunta repetida", abstencion=True),
        traza("t3", "pregunta repetida", error="ErrorConexion: sin red"),
        traza(
            "t4",
            "pregunta repetida",
            pasos=[
                {
                    "herramienta": "buscar_documentacion",
                    "duracion_seg": 0.1,
                    "ok": False,
                    "error": "timeout",
                }
            ],
        ),
    ]
    referencia = metricas.consistencia(trazas)["por_pregunta"]["pregunta repetida"]
    conteo = {"abstencion": 0, "error": 0, "respuesta": 0}
    for turno in trazas:
        conteo[analisis_trazas.desenlace(turno)] += 1

    assert conteo == referencia["desenlaces"]
    # Un fallo de herramienta intermedio no convierte el turno en error.
    assert analisis_trazas.desenlace(trazas[3]) == metricas.DESENLACE_RESPUESTA


# --------------------------------------------------------------------------
# CLI: sin trazas, con salida en disco y con escenarios inválidos
# --------------------------------------------------------------------------
def _escribir_escenarios(tmp_path):
    import json as _json

    ruta_escenarios = tmp_path / "escenarios.json"
    ruta_escenarios.write_text(
        _json.dumps(escenarios(), ensure_ascii=False), encoding="utf-8"
    )
    return ruta_escenarios


def test_el_cli_analiza_un_directorio_vacio_y_escribe_el_par_de_archivos(
    tmp_path, capsys
):
    import json as _json

    ruta_escenarios = _escribir_escenarios(tmp_path)
    salida = tmp_path / "salida"

    codigo = main(
        [
            "--trazas",
            str(tmp_path / "sin_trazas"),
            "--escenarios",
            str(ruta_escenarios),
            "--salida",
            str(salida),
            "--formato",
            "json",
        ]
    )

    assert codigo == 0
    assert _json.loads(capsys.readouterr().out)["resumen"]["trazas"] == 0
    assert (salida / "analisis_trazas.json").is_file()
    assert (salida / "analisis_trazas.md").is_file()


def test_el_cli_no_publica_numeros_sobre_etiquetas_invalidas(tmp_path, capsys):
    import json as _json

    datos = escenarios()
    del datos["escenarios_base"][0]["variantes"][0]["esperado"]["responde"]
    ruta_escenarios = tmp_path / "escenarios.json"
    ruta_escenarios.write_text(_json.dumps(datos, ensure_ascii=False), encoding="utf-8")

    codigo = main(["--trazas", str(tmp_path), "--escenarios", str(ruta_escenarios)])

    assert codigo == 2
    assert capsys.readouterr().out == ""


# --------------------------------------------------------------------------
# Cohorte: la asociación es por `escenario_id`, nunca por el texto
# --------------------------------------------------------------------------
def test_una_traza_heredada_no_entra_en_el_cohorte_aunque_repita_la_pregunta():
    """Una traza de consola con la misma pregunta no es una muestra del escenario."""
    heredada = traza("t2", PREGUNTA_B1, escenario=None)
    assert "escenario_id" not in heredada

    resultado = precision([traza("t1", PREGUNTA_B1), heredada], escenarios())
    consistencia = consistencia_por_base(
        [traza("t1", PREGUNTA_B1), heredada], escenarios()
    )

    assert resultado["consultas_evaluadas"] == 1
    assert resultado["no_evaluables"]["sin_escenario"] == 1
    assert resultado["matriz"] == {"vp": 0, "fp": 0, "fn": 0, "vn": 1}
    assert consistencia["por_base"]["B1"]["consultas"] == 1


def test_el_cohorte_usa_el_escenario_id_y_no_el_texto_de_la_pregunta():
    """La pregunta de B1 con el id de B2 se puntúa como B2, no como B1."""
    # B2-control espera abstención: responder es una respuesta injustificada.
    desviada = traza("t1", PREGUNTA_B1, escenario="B2-control")

    resultado = precision([desviada], escenarios())

    assert resultado["matriz"] == {"vp": 0, "fp": 0, "fn": 1, "vn": 0}
    assert resultado["respuestas_injustificadas"]["trace_ids"] == ["t1"]


def test_un_escenario_con_solo_trazas_con_error_no_cuenta_como_cubierto():
    """Un 429 no cubre el escenario: no hay turno válido que analizar."""
    trazas = [
        traza("t1", PREGUNTA_B1, error="RateLimitError: 429"),
        traza("t2", PREGUNTA_B1_TYPO),  # traza válida de otra variante
    ]
    resumen = analizar(trazas, escenarios())["resumen"]

    assert resumen["escenarios_con_traza"] == 1
    assert resumen["escenarios_sin_traza"] == [
        "B1-control",
        "B1-fuera",
        "B2-control",
        "B2-typo",
    ]
    assert resumen["trazas_sin_escenario"] == 0


def test_el_markdown_declara_la_asociacion_por_escenario_id():
    texto = markdown(analizar([traza("t1", PREGUNTA_B1)], escenarios()))
    assert "escenario_id" in texto
    assert "sin `escenario_id`" in texto


# --------------------------------------------------------------------------
# Redacción de texto libre en la salida
# --------------------------------------------------------------------------
CORREO = "juan.perez@ejemplo.cl"


def test_la_redaccion_no_convierte_los_ceros_en_texto_vacio():
    """`0` y `False` son valores, no «nada»: una tabla con celdas vacías miente."""
    assert analisis_trazas.redactar_texto(0) == "0"
    assert analisis_trazas.redactar_texto(False) == "False"
    assert analisis_trazas.redactar_texto(None) == ""


def test_la_etiqueta_de_error_es_clase_y_estado_sin_cuerpo():
    etiqueta = analisis_trazas.etiqueta_de_error(
        f"RateLimitError: Error code: 429 - {{'message': 'quota for {CORREO}'}}"
    )

    assert etiqueta == "RateLimitError (429)"
    assert CORREO not in etiqueta


def test_el_analisis_redacta_correos_y_cuerpos_de_error():
    cuerpo = "B" * 200
    heredada = {
        # Sin trace_id ni timestamp: la cita es la huella de la pregunta, no su
        # texto redactado.
        "pregunta": f"escríbeme a {CORREO} por favor",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"TimeoutError: cola para {CORREO} cuerpo {cuerpo}",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    resultado = analizar([heredada], escenarios())
    salida = json.dumps(resultado, ensure_ascii=False) + markdown(resultado)

    assert CORREO not in salida
    assert cuerpo not in salida
    assert "[correo]" not in salida
    assert "TimeoutError" in salida
    # La cita es un digest estable y la pregunta no se copia en ninguna salida.
    cita = analisis_trazas._cita(analisis_trazas.sanear_traza(heredada))
    assert re.fullmatch(r"sin-trace-id@[0-9a-f]{8}", cita)
    assert cita in salida
    # La marca se comprueba en la redacción de ingreso, que es donde el correo
    # se vuelve `[correo]` antes de que exista una cita.
    assert "[correo]" in analisis_trazas.redactar_texto(heredada["pregunta"], None)
    assert "[correo]" in analisis_trazas.redactar_texto(heredada["error"], None)


# --------------------------------------------------------------------------
# Atribución automática del turno más lento
# --------------------------------------------------------------------------
def test_el_patron_del_turno_mas_lento_separa_herramienta_y_resto():
    trazas = [
        traza("t1", "a", latencia=10.0, pasos=[paso(duracion=8.0)]),
        traza("t2", "b", latencia=2.0, pasos=[paso(duracion=0.5)]),
    ]
    resultado = analizar(trazas, escenarios())

    lento = resultado["patrones"]["turno_mas_lento"]
    assert lento["trace_id"] == "t1"
    assert lento["tiempo_en_herramientas_seg"] == 8.0
    assert lento["fraccion_herramientas"] == 0.8
    assert lento["resto_seg"] == 2.0
    claves = {item["clave"] for item in resultado["hallazgos"]}
    assert "turno-mas-lento:herramientas" in claves


def test_el_extremo_por_modo_no_confunde_un_turno_limitado_con_el_modelo():
    """El turno más lento del corpus puede ser espera de cuota: el extremo por
    modo muestra el turno lento real de cada modo."""
    limitado = traza("t1", "a", modo="planificado", latencia=90.0, pasos=[])
    con_herramienta = traza(
        "t2", "b", modo="reactivo", latencia=82.65, pasos=[paso(duracion=78.734)]
    )

    resultado = analizar([limitado, con_herramienta], escenarios())

    assert resultado["patrones"]["turno_mas_lento"]["trace_id"] == "t1"
    por_modo = resultado["patrones"]["turnos_mas_lentos_por_modo"]
    assert por_modo["reactivo"]["trace_id"] == "t2"
    assert por_modo["reactivo"]["fraccion_herramientas"] == 0.9526
    assert por_modo["planificado"]["trace_id"] == "t1"
    herramienta = [
        item
        for item in resultado["hallazgos"]
        if item["clave"] == "turno-mas-lento:herramientas"
    ]
    assert herramienta and herramienta[0]["evidencia"] == ["t2"]


def test_un_turno_lento_por_el_modelo_se_reporta_sin_ser_un_hallazgo():
    """El desglose siempre se publica; el hallazgo solo aparece si la culpa es
    de una herramienta, que es el caso accionable."""
    trazas = [traza("t1", "a", latencia=10.0, pasos=[paso(duracion=1.0)])]

    resultado = analizar(trazas, escenarios())

    lento = resultado["patrones"]["turno_mas_lento"]
    assert lento["fraccion_herramientas"] == 0.1
    assert lento["resto_seg"] == 9.0
    assert not [
        item
        for item in resultado["hallazgos"]
        if item["clave"].startswith("turno-mas-lento")
    ]
    texto = markdown(resultado)
    assert "no la explica una herramienta" in texto
    assert "10.000 s" in texto


# --------------------------------------------------------------------------
# Redacción completa: toda cadena de la traza sale redactada
# --------------------------------------------------------------------------
CORREO_EN_PREFIJO = "ana.soto@ejemplo.cl"


def _salidas(resultado):
    return json.dumps(resultado, ensure_ascii=False) + markdown(resultado)


def test_un_prefijo_de_error_que_no_es_una_clase_no_se_publica_como_texto():
    """Una clase de excepción es un identificador; una frase no se publica."""
    frase = "el proveedor rechazó la solicitud porque la cuenta está suspendida"

    assert analisis_trazas.clase_de_error(frase) == "error"

    traza_con_frase = {
        "trace_id": "t1",
        "pregunta": "x",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"{frase}: detalle interno",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }
    salida = _salidas(analizar([traza_con_frase], escenarios()))

    assert "rechazó la solicitud" not in salida
    assert "cuenta está suspendida" not in salida
    assert "error" in salida


def test_el_analisis_redacta_correos_en_el_prefijo_del_error_y_en_la_cita():
    """El `trace_id` lo escribe el llamador: puede traer texto libre."""
    heredada = {
        "trace_id": f"req-{CORREO_EN_PREFIJO}-0001",
        "pregunta": "hola",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"{CORREO_EN_PREFIJO}: quota exceeded",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    salida = _salidas(analizar([heredada], escenarios()))

    assert CORREO_EN_PREFIJO not in salida
    assert "[correo]" not in salida
    # El `trace_id` fuera de forma se cita por su huella y el prefijo del error
    # no tiene forma de clase, así que se publica como `error`.
    cita = analisis_trazas._cita(heredada)
    assert re.fullmatch(r"id@[0-9a-f]{8}", cita)
    assert cita in salida
    assert analisis_trazas.clase_de_error(heredada["error"]) == "error"
    # La marca se comprueba en la redacción de ingreso: en la salida ya no hay
    # texto que la muestre.
    assert "[correo]" in analisis_trazas.redactar_texto(heredada["trace_id"], None)
    assert "[correo]" in analisis_trazas.redactar_texto(heredada["error"], None)


def test_el_analisis_redacta_correos_en_la_cita_por_timestamp():
    """Sin `trace_id`, la cita usa el `timestamp`: tampoco es texto seguro."""
    heredada = {
        "timestamp": f"2026-11-06T19:20:02 {CORREO_EN_PREFIJO}",
        "pregunta": "hola",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    salida = _salidas(analizar([heredada], escenarios()))

    assert CORREO_EN_PREFIJO not in salida
    assert "[correo]" not in salida
    # Un `timestamp` con texto libre tampoco se publica: la cita es su huella, y
    # solo un `timestamp` con forma ISO llega intacto.
    cita = analisis_trazas._cita(analisis_trazas.sanear_traza(heredada))
    assert re.fullmatch(r"sin-trace-id@[0-9a-f]{8}", cita)
    assert cita in salida
    assert "sin-trace-id@2026-11-06T19:20:02" not in salida
    assert (
        analisis_trazas._cita({"timestamp": "2026-11-06T19:20:02"})
        == "sin-trace-id@2026-11-06T19:20:02"
    )
    assert "[correo]" in analisis_trazas.redactar_texto(heredada["timestamp"], None)


def test_el_analisis_redacta_correos_en_herramientas_y_documentos():
    """Los nombres de herramienta y los ids de documento también son texto."""
    traza_con_nombres = {
        "trace_id": "t1",
        "pregunta": "x",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [
            {
                "herramienta": f"tool-{CORREO_EN_PREFIJO}",
                "duracion_seg": 0.2,
                "ok": True,
                "error": None,
            }
        ],
        "tokens": 10,
        "replanes": 0,
        "documentos_recuperados": [f"DOC-{CORREO_EN_PREFIJO}"],
    }

    salida = _salidas(analizar([traza_con_nombres], escenarios()))

    assert CORREO_EN_PREFIJO not in salida
    assert "[correo]" in salida


def test_el_cuerpo_largo_del_error_se_reduce_a_clase_y_estado_en_todas_las_salidas():
    cuerpo = "B" * 300
    traza_con_cuerpo = {
        "trace_id": "t1",
        "pregunta": "x",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"RateLimitError: Error code: 429 - {cuerpo}",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    resultado = analizar([traza_con_cuerpo], escenarios())
    salida_json = json.dumps(resultado, ensure_ascii=False)
    salida_md = markdown(resultado)

    for salida in (salida_json, salida_md):
        assert cuerpo not in salida
        assert "RateLimitError" in salida
    assert "RateLimitError" in resultado["patrones"]["errores_por_tipo"]


def test_los_identificadores_bien_formados_conservan_su_forma():
    """La regla: identificador estructurado se conserva; texto libre se redacta."""
    traza_normal = {
        "trace_id": "0c30b73a-8526-40ca-9c37-ea21bcff3d56",
        "timestamp": "2026-11-06T19:20:02",
        "pregunta": "pregunta",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
        "documentos_recuperados": ["PROC-004"],
    }
    sin_trace_id = {
        **traza_normal,
        "trace_id": "",
        "timestamp": "2026-11-06T19:20:02",
    }

    con_id = analizar([traza_normal], escenarios())
    con_marca = analizar([sin_trace_id], escenarios())

    assert con_id["patrones"]["tokens"]["trace_id_maximo"] == (
        "0c30b73a-8526-40ca-9c37-ea21bcff3d56"
    )
    assert con_marca["patrones"]["tokens"]["trace_id_maximo"] == (
        "sin-trace-id@2026-11-06T19:20:02"
    )


def test_el_markdown_distingue_el_maximo_global_del_turno_con_herramienta():
    """El máximo global puede ser espera de cuota: el Markdown lo dice aparte."""
    limitado = traza("t1", "a", modo="planificado", latencia=90.0, pasos=[])
    con_herramienta = traza(
        "t2", "b", modo="reactivo", latencia=80.0, pasos=[paso(duracion=76.0)]
    )

    texto = markdown(analizar([limitado, con_herramienta], escenarios()))

    assert "Turno más lento (global)" in texto
    assert "Turno más lento con herramienta dominante" in texto
    assert "`t2`" in texto
    assert "`t1`" in texto


# --------------------------------------------------------------------------
# Redacción de credenciales: no alcanza con los correos
# --------------------------------------------------------------------------
BEARER = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
CLAVE_SK = "sk-abc123def456ghi789"
BLOB = "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8S9t0u1v2"


def test_el_analisis_redacta_credenciales_en_texto_libre_y_en_la_cita():
    con_credenciales = {
        "trace_id": f"req-{CLAVE_SK}",
        "pregunta": "hola",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"AuthenticationError: Bearer {BEARER} rechazado ({CLAVE_SK})",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    salida = _salidas(analizar([con_credenciales], escenarios()))

    assert BEARER not in salida
    assert CLAVE_SK not in salida
    assert "sk-" not in salida
    assert "[credencial]" not in salida
    # Ni el `trace_id` ni el cuerpo del error se publican: la cita es un digest
    # y el error sale como clase. La marca se comprueba en la redacción de
    # ingreso, donde la credencial se vuelve `[credencial]`.
    cita = analisis_trazas._cita(con_credenciales)
    assert re.fullmatch(r"id@[0-9a-f]{8}", cita)
    assert cita in salida
    assert analisis_trazas.clase_de_error(con_credenciales["error"]) == (
        "AuthenticationError"
    )
    for texto in (con_credenciales["trace_id"], con_credenciales["error"]):
        redactado = analisis_trazas.redactar_texto(texto, None)
        assert "[credencial]" in redactado
        for secreto in (BEARER, CLAVE_SK):
            assert secreto not in redactado


def test_el_saneado_redacta_por_nombre_de_clave_como_al_escribir():
    """Una traza vieja pudo escribirse sin el saneado por clave."""
    traza_con_claves = {
        "trace_id": "t1",
        "pregunta": "x",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [
            {
                "herramienta": "t",
                "argumentos": {"password": "hunter2", "api_key": "ABC123"},
            }
        ],
        "tokens": 10,
        "tokens_total": 10,
        "replanes": 0,
        "authorization": "Basic dXNlcjpwYXNz",
        "api_key": "XYZ789",
    }

    saneada = analisis_trazas.sanear_traza(traza_con_claves)
    serializada = json.dumps(saneada, ensure_ascii=False)

    assert saneada["authorization"] == "[credencial]"
    assert saneada["api_key"] == "[credencial]"
    assert saneada["pasos"][0]["argumentos"]["password"] == "[credencial]"
    assert saneada["pasos"][0]["argumentos"]["api_key"] == "[credencial]"
    # Los contadores de tokens son métricas, no credenciales.
    assert saneada["tokens"] == 10
    assert saneada["tokens_total"] == 10
    for secreto in ("hunter2", "ABC123", "XYZ789", "dXNlcjpwYXNz"):
        assert secreto not in serializada


def test_los_identificadores_exportados_sobreviven_y_la_clase_con_secreto_no():
    sin_herramienta = {
        "trace_id": "t1",
        "escenario_id": "B1-control",
        "pregunta": PREGUNTA_B1,
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
        "documentos_recuperados": ["FAQ-010"],
    }
    con_secreto = {
        "trace_id": "t2",
        "pregunta": "x",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": f"{CLAVE_SK}: quota exceeded",
        "pasos": [],
        "tokens": 10,
        "replanes": 0,
    }

    resultado = analizar([sin_herramienta, con_secreto], escenarios())
    salida = json.dumps(resultado, ensure_ascii=False) + markdown(resultado)

    # El `escenario_id` y los ids de documento salen intactos (regla del módulo).
    assert "B1-control" in salida
    assert "PROC-004" in salida
    assert "FAQ-010" in salida
    assert CLAVE_SK not in salida
    # Un prefijo con forma de identificador pero con secreto no se publica.
    assert analisis_trazas.clase_de_error(f"{CLAVE_SK}: quota") == "error"


def test_la_regla_de_blob_largo_no_toca_identificadores_estructurados():
    intactos = [
        "0c30b73a-8526-40ca-9c37-ea21bcff3d56",
        "2026-11-06T19:20:02",
        "2026-11-06",
        "PROC-005",
        "FAQ-016",
        "CASO-0004",
        "V01-fuera_de_dominio",
        "V01-fuera_de_dominio_con_sufijo_largo_que_pasa_de_40",
    ]
    for valor in intactos:
        assert analisis_trazas.redactar_texto(valor, None) == valor, valor

    assert analisis_trazas.redactar_texto(BLOB, None) == "[credencial]"
    assert (
        analisis_trazas.redactar_texto(f"clave {BLOB}.", None) == "clave [credencial]."
    )


# --------------------------------------------------------------------------
# Redacción de encabezados y claves JSON dentro de texto embebido
# --------------------------------------------------------------------------
PAYLOAD_BASIC = "dXNlcjpwYXNz"
AUTORIZACION = f"Authorization: Basic {PAYLOAD_BASIC}"
JSON_EMBEBIDO = '{"password": "hunter2", "api_key": "sk-live-9f8e7d6c5b"}'


def _traza_cuya_cita_es(cita):
    """Traza cuyo `trace_id` es la cita y que genera un hallazgo que la publica."""
    return {
        "trace_id": cita,
        "pregunta": "hola",
        "modo": "reactivo",
        "latencia_seg": 1.0,
        "abstencion": False,
        "error": None,
        "pasos": [],
        "tokens": 10,
        "replanes": 1,  # el hallazgo de re-planes cita la traza en JSON y Markdown
    }


PROBE_VERIFICADOR = '{"authorization":"Basic dXNlcjpwYXNz"}'
ESQUEMAS = ("Basic", "Bearer", "Digest")
CLAVES_DEL_COHETE = ("authorization", "password", "api_key", "token", "secret")

# Producto cartesiano que cubre los huecos anteriores: clave comillada y sin
# comillas, separador `:` y `=`, tres esquemas y las cinco claves sensibles.
CASOS_PAR_CLAVE = [
    (clave, esquema, comilla, separador)
    for clave in CLAVES_DEL_COHETE
    for esquema in ESQUEMAS
    for comilla in ('"', "")
    for separador in (":", "=")
]


def _salidas_de_la_cita(cita: str) -> tuple[str, str]:
    resultado = analizar([_traza_cuya_cita_es(cita)], escenarios())
    return json.dumps(resultado, ensure_ascii=False), markdown(resultado)


def test_el_probe_del_verificador_de_authorization_en_json_no_filtra():
    """`{"authorization":"Basic <payload>"}` mezcla los dos formatos a propósito."""
    trace_id = f"req-{PROBE_VERIFICADOR}"
    salida_json, salida_md = _salidas_de_la_cita(trace_id)

    for salida in (salida_json, salida_md):
        assert PAYLOAD_BASIC not in salida
        assert f"Basic {PAYLOAD_BASIC}" not in salida
        assert "[credencial]" not in salida
    # Un `trace_id` fuera de forma se cita por su huella, no como texto
    # redactado; la marca se comprueba en la redacción de ingreso.
    cita = analisis_trazas._cita({"trace_id": trace_id})
    assert re.fullmatch(r"id@[0-9a-f]{8}", cita)
    for salida in (salida_json, salida_md):
        assert cita in salida
    redactado = analisis_trazas.redactar_texto(trace_id, None)
    assert PAYLOAD_BASIC not in redactado
    assert "[credencial]" in redactado


@pytest.mark.parametrize("clave,esquema,comilla,separador", CASOS_PAR_CLAVE)
def test_la_matriz_de_pares_clave_valor_no_filtra_el_valor(
    clave, esquema, comilla, separador
):
    nombre = f"{comilla}{clave}{comilla}"
    valor = f"{comilla}{esquema} {PAYLOAD_BASIC}{comilla}"
    trace_id = f"req-{nombre}{separador}{valor}"
    salida_json, salida_md = _salidas_de_la_cita(trace_id)

    for salida in (salida_json, salida_md):
        assert PAYLOAD_BASIC not in salida, (clave, esquema, comilla, separador)
        assert "[credencial]" not in salida, (clave, esquema, comilla, separador)
        assert f"{esquema} {PAYLOAD_BASIC}" not in salida, (
            clave,
            esquema,
            comilla,
            separador,
        )
    # Un `trace_id` con un par clave-valor no tiene forma de identificador: se
    # cita por su huella y la marca aparece en la redacción de ingreso.
    cita = analisis_trazas._cita({"trace_id": trace_id})
    assert re.fullmatch(r"id@[0-9a-f]{8}", cita), (clave, esquema, comilla, separador)
    for salida in (salida_json, salida_md):
        assert cita in salida, (clave, esquema, comilla, separador)
    redactado = analisis_trazas.redactar_texto(trace_id, None)
    assert PAYLOAD_BASIC not in redactado, (clave, esquema, comilla, separador)
    assert "[credencial]" in redactado, (clave, esquema, comilla, separador)


def test_un_trace_id_con_forma_de_identificador_se_publica_tal_cual():
    """La excepción es de forma: el uuid de T1 sale intacto, el resto es digest."""
    uuid = "3f1c0b52-8c1e-4f4a-9a6b-0d1f2e3a4b5c"
    salida_json, salida_md = _salidas_de_la_cita(uuid)

    assert analisis_trazas._cita({"trace_id": uuid}) == uuid
    for salida in (salida_json, salida_md):
        assert uuid in salida


def test_redactar_texto_cubre_authorization_y_json_embebido():
    texto = analisis_trazas.redactar_texto(
        f"{AUTORIZACION} luego {JSON_EMBEBIDO} y authorization=Digest {PAYLOAD_BASIC}",
        None,
    )

    assert PAYLOAD_BASIC not in texto
    assert "hunter2" not in texto
    assert "9f8e7d6c5b" not in texto
    # Los contadores de tokens son métricas, también dentro de texto.
    assert analisis_trazas.redactar_texto("tokens: 4295", None) == "tokens: 4295"
    assert analisis_trazas.redactar_texto("tokens_total=10", None) == "tokens_total=10"
