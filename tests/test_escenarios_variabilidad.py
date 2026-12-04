"""Contrato de los escenarios de variabilidad y del runner (RA3 / IL3.1-IL3.2).

Ningún test toca la red: el archivo de escenarios se valida offline, la
asociación con las trazas se hace sobre trazas sintéticas y la corrida se
ejercita con un agente, un escritor de trazas y un lector de trazas falsos.
"""

import json
from pathlib import Path

import pytest

from scripts.analisis_trazas import (
    EJES_VARIACION,
    VARIACIONES_EQUIVALENTES,
    cargar_escenarios,
    escenarios_planos,
    validar_escenarios,
)
from scripts.ejecutar_escenarios import (
    RUTA_ESCENARIOS,
    ErrorEscenarios,
    _avisar_por_consola,
    cargar_trazas,
    escenarios_completados,
    ejecutar,
    main,
    pendientes,
    seleccionar,
    traza_de_escenario,
)
from src.agente import PasoAgente, RespuestaAgente

RAIZ = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def escenario(id_, variacion, pregunta, responde=True, documentos=(), herramienta=None):
    return {
        "id": id_,
        "variacion": variacion,
        "pregunta": pregunta,
        "esperado": {
            "responde": responde,
            "documentos": list(documentos),
            "herramienta": herramienta,
        },
    }


def base(id_, variantes, origen="dataset_evaluacion", consulta=None):
    primera = variantes[0]
    return {
        "id": id_,
        "origen": origen,
        "consulta_original": consulta or primera["pregunta"],
        "esperado_original": dict(primera["esperado"]),
        "variantes": variantes,
    }


def escenarios_minimos():
    """Dos casos base: uno respondible y uno no respondible."""
    return {
        "version": 1,
        "limite_turnos": 60,
        "escenarios_base": [
            base(
                "B1",
                [
                    escenario(
                        "B1-control",
                        "control",
                        "¿Cuánto cuesta el diagnóstico?",
                        documentos=["PROC-004"],
                        herramienta="buscar_documentacion",
                    ),
                    escenario(
                        "B1-typo",
                        "typo",
                        "¿Cuanto cuesta el diagostico?",
                        documentos=["PROC-004"],
                        herramienta="buscar_documentacion",
                    ),
                ],
            ),
            base(
                "B2",
                [
                    escenario(
                        "B2-control", "control", "¿Atienden celulares?", responde=False
                    ),
                    escenario("B2-typo", "typo", "¿Atienden celuares?", responde=False),
                ],
            ),
        ],
    }


def paso(herramienta, duracion=0.1, error=None, salida=None):
    return PasoAgente(
        numero=1,
        herramienta=herramienta,
        argumentos={"pregunta": "x"},
        salida=salida,
        ok=not error,
        error=error,
        duracion_seg=duracion,
    )


def salida_con(documentos):
    return json.dumps(
        {
            "ok": True,
            "datos": {
                "fragmentos": [
                    {"document_id": documento, "titulo": documento, "score": 0.9}
                    for documento in documentos
                ],
                "evidencia_suficiente": True,
            },
            "error": None,
        },
        ensure_ascii=False,
    )


def respuesta(pasos=(), abstencion=False, error=None, pregunta="¿x?"):
    return RespuestaAgente(
        pregunta=pregunta,
        respuesta="ok",
        abstencion=abstencion,
        pasos=list(pasos),
        iteraciones=1,
        tokens_total=10,
        latencia_seg=0.5,
        error=error,
    )


def traza(id_escenario, **extra):
    return {
        "escenario_id": id_escenario,
        "pregunta": extra.pop("pregunta", "¿x?"),
        "modo": "reactivo",
        **extra,
    }


# --------------------------------------------------------------------------
# Archivo de escenarios versionado
# --------------------------------------------------------------------------
def test_el_archivo_de_escenarios_es_valido():
    assert validar_escenarios(cargar_escenarios()) == []


def test_la_ruta_por_defecto_es_el_archivo_versionado():
    assert RUTA_ESCENARIOS.name == "escenarios_variabilidad.json"
    assert RUTA_ESCENARIOS.parent.name == "evaluation"
    assert RUTA_ESCENARIOS.is_file()


def test_el_archivo_documenta_su_esquema_y_sus_reglas():
    datos = cargar_escenarios()
    assert isinstance(datos["schema"], dict) and datos["schema"]
    assert (
        isinstance(datos["reglas_de_etiquetado"], list)
        and datos["reglas_de_etiquetado"]
    )
    assert datos["descripcion"].strip()


def test_la_corrida_completa_cabe_en_el_tope_de_turnos():
    datos = cargar_escenarios()
    assert len(escenarios_planos(datos)) <= datos["limite_turnos"] == 60


def test_cada_caso_base_tiene_todos_los_ejes_y_un_control():
    for caso in cargar_escenarios()["escenarios_base"]:
        variaciones = [variante["variacion"] for variante in caso["variantes"]]
        assert sorted(variaciones) == sorted(EJES_VARIACION), caso["id"]
        assert "control" in variaciones


def test_las_variantes_equivalentes_conservan_la_etiqueta_de_la_base():
    for caso in cargar_escenarios()["escenarios_base"]:
        for variante in caso["variantes"]:
            if variante["variacion"] not in VARIACIONES_EQUIVALENTES:
                continue
            assert (
                variante["esperado"]["responde"]
                == caso["esperado_original"]["responde"]
            )
            assert (
                variante["esperado"]["documentos"]
                == caso["esperado_original"]["documentos"]
            )


def test_cada_caso_base_se_rastrea_al_dataset_etiquetado():
    evaluacion = json.loads(
        (RAIZ / "evaluation" / "dataset_evaluacion.json").read_text(encoding="utf-8")
    )
    agente = json.loads(
        (RAIZ / "evaluation" / "dataset_agente.json").read_text(encoding="utf-8")
    )
    consultas = {c["query"]: c for c in evaluacion["consultas"]}
    tareas = {t["id"]: t for t in agente["tareas"]}
    for caso in cargar_escenarios()["escenarios_base"]:
        if caso["origen"] == "dataset_evaluacion":
            etiqueta = consultas[caso["consulta_original"]]
            assert caso["esperado_original"]["responde"] == etiqueta["responde"]
            assert caso["esperado_original"]["documentos"] == etiqueta["documentos"]
        elif caso["origen"] == "dataset_agente":
            tarea = next(
                t
                for t in tareas.values()
                if t.get("pregunta") == caso["consulta_original"]
            )
            assert caso["esperado_original"]["responde"] == (
                not tarea["esperado"]["abstencion"]
            )
            assert (
                caso["esperado_original"]["herramienta"]
                == (tarea["esperado"]["herramienta"])
            )
        else:
            pytest.fail(f"origen desconocido: {caso['origen']}")


def test_los_escenarios_planos_van_en_el_orden_del_archivo():
    planos = escenarios_planos(cargar_escenarios())
    assert [plano["id"] for plano in planos[:3]] == [
        "V01-control",
        "V01-typo",
        "V01-ruido",
    ]
    assert {plano["id_base"] for plano in planos} == {f"V0{n}" for n in range(1, 7)}


# --------------------------------------------------------------------------
# Validación: casos de borde
# --------------------------------------------------------------------------
def test_validar_acepta_una_estructura_minima_completa():
    assert validar_escenarios(escenarios_minimos()) == []


def test_validar_sin_escenarios_no_es_un_error_de_esquema():
    assert (
        validar_escenarios({"version": 1, "limite_turnos": 60, "escenarios_base": []})
        == []
    )


def test_validar_detecta_etiqueta_faltante():
    datos = escenarios_minimos()
    del datos["escenarios_base"][0]["variantes"][0]["esperado"]["responde"]
    errores = validar_escenarios(datos)
    assert any("responde" in error and "B1-control" in error for error in errores)


def test_validar_detecta_documentos_que_no_son_lista():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][0]["esperado"]["documentos"] = "PROC-004"
    errores = validar_escenarios(datos)
    assert any("documentos" in error for error in errores)


def test_validar_detecta_ids_duplicados():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][1]["id"] = "B1-control"
    errores = validar_escenarios(datos)
    assert any("duplicado" in error for error in errores)


def test_validar_detecta_variacion_desconocida():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][1]["variacion"] = "inventada"
    errores = validar_escenarios(datos)
    assert any("inventada" in error for error in errores)


def test_validar_detecta_caso_base_sin_control():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][0]["variacion"] = "typo"
    errores = validar_escenarios(datos)
    assert any("control" in error for error in errores)


def test_validar_detecta_preguntas_repetidas_entre_variantes():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][1]["pregunta"] = datos["escenarios_base"][
        0
    ]["variantes"][0]["pregunta"].lower()
    errores = validar_escenarios(datos)
    assert any("repetida" in error for error in errores)


def test_validar_detecta_pregunta_vacia():
    datos = escenarios_minimos()
    datos["escenarios_base"][0]["variantes"][0]["pregunta"] = "   "
    errores = validar_escenarios(datos)
    assert any("pregunta" in error for error in errores)


def test_validar_detecta_tope_de_turnos_excedido():
    datos = escenarios_minimos()
    datos["limite_turnos"] = 1
    errores = validar_escenarios(datos)
    assert any("limite_turnos" in error for error in errores)


def test_cargar_escenarios_de_un_archivo_inexistente_falla_claro(tmp_path):
    with pytest.raises(FileNotFoundError):
        cargar_escenarios(tmp_path / "no_existe.json")


# --------------------------------------------------------------------------
# Selección, límite y reanudación
# --------------------------------------------------------------------------
def test_seleccionar_respeta_el_limite_y_el_orden():
    planos = escenarios_planos(escenarios_minimos())
    assert [p["id"] for p in seleccionar(planos, limite=2)] == ["B1-control", "B1-typo"]


def test_seleccionar_filtra_por_identificador_de_escenario():
    planos = escenarios_planos(escenarios_minimos())
    assert [p["id"] for p in seleccionar(planos, ids=["B2-typo"])] == ["B2-typo"]


def test_seleccionar_filtra_por_caso_base():
    planos = escenarios_planos(escenarios_minimos())
    assert [p["id"] for p in seleccionar(planos, ids=["B2"])] == [
        "B2-control",
        "B2-typo",
    ]


def test_seleccionar_falla_ante_un_identificador_desconocido():
    with pytest.raises(ErrorEscenarios):
        seleccionar(escenarios_planos(escenarios_minimos()), ids=["NO-EXISTE"])


def test_seleccionar_ignora_un_limite_no_positivo():
    planos = escenarios_planos(escenarios_minimos())
    assert len(seleccionar(planos, limite=0)) == len(planos)


def test_escenarios_completados_solo_cuenta_lo_que_escribio_el_runner():
    trazas = [
        traza("B1-control"),
        {"pregunta": "¿Cuánto cuesta el diagnóstico?", "trace_id": "vieja"},
    ]
    assert escenarios_completados(trazas) == {"B1-control"}


def test_un_turno_con_error_no_cuenta_como_completado():
    """Un 429 no mide al agente: el escenario sigue pendiente para reintentarse."""
    trazas = [
        traza("B1-control"),
        traza("B1-typo", error="RateLimitError: Error code: 429"),
    ]
    assert escenarios_completados(trazas) == {"B1-control"}


def test_pendientes_omite_los_escenarios_ya_registrados():
    planos = escenarios_planos(escenarios_minimos())
    assert [p["id"] for p in pendientes(planos, {"B1-control"})] == [
        "B1-typo",
        "B2-control",
        "B2-typo",
    ]


def test_cargar_trazas_devuelve_lista_vacia_sin_directorio(tmp_path):
    assert cargar_trazas(tmp_path / "no_existe") == []


# --------------------------------------------------------------------------
# Traza de un escenario
# --------------------------------------------------------------------------
def test_traza_de_escenario_anota_origen_y_documentos_recuperados():
    escenario_actual = {
        "id": "B1-control",
        "id_base": "B1",
        "variacion": "control",
        "pregunta": "¿Cuánto cuesta el diagnóstico?",
        "origen": "dataset_evaluacion",
        "consulta_original": "¿Cuánto cuesta el diagnóstico?",
        "esperado": {
            "responde": True,
            "documentos": ["PROC-004"],
            "herramienta": "buscar_documentacion",
        },
    }
    turno = traza_de_escenario(
        respuesta(
            pasos=[
                paso("buscar_documentacion", salida=salida_con(["PROC-004", "FAQ-010"]))
            ]
        ),
        escenario_actual,
        modo="reactivo",
    )
    assert turno["escenario_id"] == "B1-control"
    assert turno["id_base"] == "B1"
    assert turno["variacion"] == "control"
    assert turno["origen"] == "dataset_evaluacion"
    assert turno["documentos_recuperados"] == ["PROC-004", "FAQ-010"]
    assert turno["pregunta"] == "¿Cuánto cuesta el diagnóstico?"


def test_traza_de_escenario_sin_busqueda_deja_documentos_vacios():
    turno = traza_de_escenario(
        respuesta(pasos=[]),
        {
            "id": "B2-control",
            "id_base": "B2",
            "variacion": "control",
            "pregunta": "¿Atienden celulares?",
            "origen": "dataset_evaluacion",
            "consulta_original": "¿Atienden celulares?",
            "esperado": {"responde": False, "documentos": [], "herramienta": None},
        },
    )
    assert turno["documentos_recuperados"] == []


# --------------------------------------------------------------------------
# Corrida con dependencias falsas (sin red)
# --------------------------------------------------------------------------
class AgenteFalso:
    def __init__(self, error=None):
        self.preguntas = []
        self.error = error

    def consultar(self, pregunta):
        self.preguntas.append(pregunta)
        return respuesta(pregunta=pregunta, error=self.error)


def test_ejecutar_omite_los_completados_y_escribe_solo_los_pendientes(tmp_path):
    planos = escenarios_planos(escenarios_minimos())
    agente = AgenteFalso()
    escritas = []

    def escribir(turno):
        escritas.append(turno)

    resumen = ejecutar(
        planos,
        agente.consultar,
        escribir,
        ya_completados={"B1-control"},
    )

    assert agente.preguntas == [
        escenario_actual["pregunta"] for escenario_actual in planos[1:]
    ]
    assert [turno["escenario_id"] for turno in escritas] == [
        "B1-typo",
        "B2-control",
        "B2-typo",
    ]
    assert resumen["ejecutados"] == 3
    assert resumen["omitidos"] == 1
    assert resumen["errores"] == 0


def test_ejecutar_se_detiene_ante_un_error_de_tasa():
    planos = escenarios_planos(escenarios_minimos())
    agente = AgenteFalso(error="RateLimitError: Error code: 429 - quota")
    escritas = []

    resumen = ejecutar(planos, agente.consultar, escritas.append)

    assert resumen["abortado"] is not None
    assert "429" in resumen["abortado"]
    assert len(agente.preguntas) == 1
    assert len(escritas) == 1


def test_ejecutar_cuenta_los_errores_sin_abortar():
    planos = escenarios_planos(escenarios_minimos())

    def consultar(pregunta):
        if "celulares" in pregunta and "typo" not in pregunta:
            return respuesta(pregunta=pregunta, error="ErrorConexion: sin red")
        return respuesta(pregunta=pregunta)

    resumen = ejecutar(planos, consultar, lambda turno: None)

    assert resumen["errores"] == 1
    assert resumen["abortado"] is None
    assert resumen["ejecutados"] == 4


def test_ejecutar_no_falla_si_el_escritor_de_trazas_falla():
    planos = escenarios_planos(escenarios_minimos())

    def escribir(turno):
        raise OSError("disco lleno")

    resumen = ejecutar(planos, AgenteFalso().consultar, escribir)

    assert resumen["ejecutados"] == 4
    assert resumen["trazas_no_escritas"] == 4


# --------------------------------------------------------------------------
# CLI offline
# --------------------------------------------------------------------------
def test_main_verificar_escenarios_es_offline_y_no_filtra_credenciales(
    capsys, monkeypatch
):
    from src import config

    monkeypatch.setattr(config, "LLM_API_KEY", "credencial-de-prueba-123")
    codigo = main(["--verificar-escenarios"])
    salida = capsys.readouterr().out
    assert codigo == 0
    assert "42" in salida
    assert "credencial-de-prueba-123" not in salida


def test_main_falla_ante_un_escenario_desconocido(tmp_path, capsys):
    ruta = tmp_path / "escenarios.json"
    ruta.write_text(
        json.dumps(escenarios_minimos(), ensure_ascii=False), encoding="utf-8"
    )
    codigo = main(
        [
            "--verificar-escenarios",
            "--escenarios",
            str(ruta),
            "--escenario",
            "NO-EXISTE",
        ]
    )
    assert codigo == 2
    assert "NO-EXISTE" in capsys.readouterr().err


# --------------------------------------------------------------------------
# Integración offline: lo que escribe el runner es lo que lee el análisis
# --------------------------------------------------------------------------
def test_la_traza_del_runner_sobrevive_a_observabilidad_y_se_analiza(tmp_path):
    from scripts.analisis_trazas import analizar
    from src.observabilidad import escribir_traza

    datos = escenarios_minimos()
    escenario_actual = escenarios_planos(datos)[0]
    respuesta_con_documentos = respuesta(
        pasos=[paso("buscar_documentacion", salida=salida_con(["PROC-004"]))],
    )
    turno = traza_de_escenario(
        respuesta_con_documentos, escenario_actual, modo="reactivo"
    )

    assert escribir_traza(turno, ruta=tmp_path) is not None
    releidas = cargar_trazas(tmp_path)
    resultado = analizar(releidas, datos)

    assert len(releidas) == 1
    assert resultado["resumen"]["trazas_etiquetadas"] == 1
    assert resultado["precision"]["documentos"]["tasa"] == 1.0
    assert resultado["precision"]["herramienta"]["tasa"] == 1.0
    assert resultado["latencia"]["general"]["n"] == 1
    # Un turno correcto y completo no genera hallazgos: el silencio también es
    # un resultado medido, no una ausencia de análisis.
    assert resultado["hallazgos"] == []


def test_la_corrida_completa_deja_los_escenarios_completados(tmp_path):
    from src.observabilidad import escribir_traza

    planos = escenarios_planos(escenarios_minimos())

    def escribir(turno):
        escribir_traza(turno, ruta=tmp_path)

    ejecutar(planos, AgenteFalso().consultar, escribir)

    assert escenarios_completados(cargar_trazas(tmp_path)) == {
        plano["id"] for plano in planos
    }
    assert pendientes(planos, escenarios_completados(cargar_trazas(tmp_path))) == []


# --------------------------------------------------------------------------
# Redacción en la salida del runner
# --------------------------------------------------------------------------
CORREO_EN_ERROR = "ana.soto@ejemplo.cl"
CUERPO_LARGO = "X" * 200
ERROR_CON_CUERPO = (
    "RateLimitError: Error code: 429 - {'object': 'error', 'message': "
    f"'rate limit for {CORREO_EN_ERROR}'}} {CUERPO_LARGO}"
)


def test_el_runner_imprime_clase_y_estado_sin_el_cuerpo_del_error(capsys):
    planos = escenarios_planos(escenarios_minimos())[:1]
    agente = AgenteFalso(error=ERROR_CON_CUERPO)

    resumen = ejecutar(
        planos, agente.consultar, lambda turno: None, aviso=_avisar_por_consola
    )
    salida = capsys.readouterr().out

    assert "RateLimitError" in salida
    assert "(429)" in salida
    assert CORREO_EN_ERROR not in salida
    assert CUERPO_LARGO not in salida
    assert CORREO_EN_ERROR not in str(resumen)
    assert CUERPO_LARGO not in str(resumen)
    assert resumen["abortado"] == "RateLimitError (429)"


def test_el_runner_no_filtra_el_cuerpo_del_error_en_el_resumen():
    planos = escenarios_planos(escenarios_minimos())[:1]
    agente = AgenteFalso(error=ERROR_CON_CUERPO)

    resumen = ejecutar(planos, agente.consultar, lambda turno: None)

    assert resumen["errores"] == 1
    assert CUERPO_LARGO not in str(resumen)
    assert CORREO_EN_ERROR not in str(resumen)
