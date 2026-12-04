"""Trazas del agente (RA3 / IL3.1): trace_id por turno y métricas por tool.

Sin red: el modelo es `ModeloFalso` y el motor es `MotorFalso` (conftest). El
turno se arma con `traza_de_turno`, se escribe en `tmp_path` y se vuelve a leer
con `leer_trazas`; después se agrega con `src.metricas`, que es exactamente el
camino de la consola y del dashboard.
"""

import uuid

from src import observabilidad
from src.metricas import cargar_trazas, resumen

from conftest import (
    MotorFalso,
    construir,
    llamada,
    mensaje_final,
    mensaje_tool,
)

FRAGMENTO = {
    "document_id": "PROC-004",
    "titulo": "Política de presupuestos y diagnósticos",
    "score": 0.88,
    "texto": "El diagnóstico demora hasta 48 horas hábiles.",
}


def _turno_trazado(
    agente, pregunta, ruta, modo="reactivo", modelo="ministral-8b-latest"
):
    """Consulta el agente y persiste el turno como lo hace la consola."""
    respuesta = agente.consultar(pregunta)
    traza = observabilidad.traza_de_turno(
        respuesta,
        modo=modo,
        modelo=modelo,
    )
    assert observabilidad.escribir_traza(traza, ruta=ruta) is not None
    return respuesta


def test_cada_turno_lleva_un_trace_id_uuid4_distinto_y_en_cada_paso(
    repo,
    tmp_path,
    modo_reactivo_para_los_guiones,
):
    """Dos turnos iguales no comparten traza: el trace_id identifica el turno.

    Además viaja a cada paso, que es lo que permite atribuir una latencia o un
    fallo de herramienta a la consulta que lo produjo.
    """
    motor = MotorFalso([FRAGMENTO])
    agente, _ = construir(
        repo,
        motor=motor,
        guion=[
            mensaje_tool(
                llamada(
                    "buscar_documentacion",
                    {"pregunta": "¿cuánto demora el diagnóstico?"},
                )
            ),
            mensaje_final("Hasta 48 horas hábiles."),
            mensaje_tool(
                llamada(
                    "buscar_documentacion",
                    {"pregunta": "¿cuánto demora el diagnóstico?"},
                    id_llamada="call_2",
                )
            ),
            mensaje_final("Hasta 48 horas hábiles."),
        ],
    )

    _turno_trazado(agente, "¿cuánto demora el diagnóstico?", tmp_path)
    _turno_trazado(agente, "¿cuánto demora el diagnóstico?", tmp_path)

    trazas = observabilidad.leer_trazas(limite=10, ruta=tmp_path)

    assert len(trazas) == 2
    identificadores = [traza["trace_id"] for traza in trazas]
    assert all(isinstance(valor, str) and valor for valor in identificadores)
    assert len(set(identificadores)) == 2
    for identificador, traza in zip(identificadores, trazas):
        assert uuid.UUID(identificador).version == 4
        assert traza["timestamp"]
        assert traza["modelo"] == "ministral-8b-latest"
        assert traza["modo"] == "reactivo"
        assert traza["pasos"], "el guion ejecutó una herramienta"
        assert all(paso["trace_id"] == identificador for paso in traza["pasos"])


def test_latencia_y_error_por_herramienta_alimentan_la_traza_y_las_metricas(
    repo,
    tmp_path,
    modo_reactivo_para_los_guiones,
):
    """La medición del paso llega a la traza, y de ahí a las métricas.

    `_ejecutar` ya mide cada herramienta con `duracion_seg`; la traza la
    conserva y `src.metricas` la agrupa por nombre. Un paso sin medición (la
    herramienta no existe, no se ejecutó) se queda en `None` y no entra como
    si fuera un 0.0 s.
    """
    motor = MotorFalso([])
    agente, _ = construir(
        repo,
        motor=motor,
        guion=[
            mensaje_tool(
                llamada("buscar_documentacion", {"pregunta": "¿reparan tablets?"})
            ),
            mensaje_tool(llamada("herramienta_inexistente", {}, id_llamada="call_2")),
            mensaje_final("Sí, reparamos tablets."),
        ],
    )

    respuesta = _turno_trazado(agente, "¿reparan tablets?", tmp_path)
    assert respuesta.abstencion is True, "el guard impone la abstención sin evidencia"

    escrito = observabilidad.leer_trazas(ruta=tmp_path)[-1]
    buscar, desconocida = escrito["pasos"]

    assert buscar["trace_id"] == escrito["trace_id"]
    assert buscar["ok"] is True
    assert buscar["duracion_seg"] is not None and buscar["duracion_seg"] > 0.0
    assert desconocida["trace_id"] == escrito["trace_id"]
    assert desconocida["ok"] is False
    assert "Herramienta desconocida" in desconocida["error"]
    # No se ejecutó: no hay medición y la traza no la inventa.
    assert desconocida["duracion_seg"] is None

    agregados = resumen(cargar_trazas(tmp_path))

    por_herramienta = agregados["latencia"]["por_herramienta"]
    assert por_herramienta["buscar_documentacion"]["n"] == 1
    assert por_herramienta["buscar_documentacion"]["p50"] > 0.0
    assert por_herramienta["herramienta_inexistente"]["n"] == 0
    assert por_herramienta["herramienta_inexistente"]["p50"] is None

    fallos = agregados["errores"]["por_herramienta"]
    assert fallos["buscar_documentacion"] == {
        "usos": 1,
        "fallos": 0,
        "tasa_fallo": 0.0,
    }
    assert fallos["herramienta_inexistente"] == {
        "usos": 1,
        "fallos": 1,
        "tasa_fallo": 1.0,
    }
    # Un error de paso cuenta como error del turno (mismo criterio que
    # `resumen_stats`), pero el desenlace del turno es abstención, no error.
    assert agregados["errores"]["tasa_error"] == 1.0
    assert agregados["errores"]["tasa_abstencion"] == 1.0
    assert agregados["consistencia"]["tasa_acuerdo"] is None
