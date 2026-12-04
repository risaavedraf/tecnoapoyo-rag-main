# -*- coding: utf-8 -*-
"""Figuras exportables del informe (IE4 / S3).

Se ejercen sobre trazas sintéticas y con `matplotlib` en modo `Agg`, escribiendo
en `tmp_path`: sin red, sin ventana y sin tocar `informe/figuras`. Lo que se
pinnea es el contrato del generador —nombres deterministas, PNG no vacíos y
salida sin datos que no revienta—, no el contenido de los píxeles.
"""

import json
import re
from pathlib import Path

import pytest

# Este módulo dibuja figuras: sin matplotlib no hay nada que comprobar. Se salta
# (no falla) para que una instalación solo-agente pueda correr la suite y
# `pytest --collect-only` sin el extra del dashboard. El `importorskip` va antes
# de importar `scripts.generar_figuras`, que importa matplotlib al cargarse.
pytest.importorskip("matplotlib")

import matplotlib.pyplot as plt  # noqa: E402 - requiere el importorskip de arriba

from dashboard import datos  # noqa: E402
from scripts import generar_figuras  # noqa: E402
from src import observabilidad  # noqa: E402

FIRMA_PNG = b"\x89PNG\r\n\x1a\n"

# Nombres exactos y en orden de publicación. Sin fechas ni marcas de tiempo: dos
# corridas sobre el mismo corpus sobrescriben los mismos archivos.
FIGURAS_ESPERADAS = (
    "latencia_distribucion.png",
    "latencia_por_herramienta.png",
    "tasa_fallos_por_herramienta.png",
    "matriz_abstencion.png",
    "consistencia_por_base.png",
    "hallazgos_top10.png",
)


def traza(
    latencia_seg=1.0,
    modo="reactivo",
    tokens=100,
    abstencion=False,
    error=None,
    pasos=(),
    pregunta="¿Cuánto demora el diagnóstico?",
    timestamp="2026-11-06T19:20:02",
    trace_id="trace-de-prueba",
    escenario_id=None,
):
    return {
        "timestamp": timestamp,
        "trace_id": trace_id,
        "modo": modo,
        "pregunta": pregunta,
        "respuesta": "Hasta 48 horas hábiles.",
        "abstencion": abstencion,
        "tokens": tokens,
        "latencia_seg": latencia_seg,
        "error": error,
        "pasos": list(pasos),
        **({"escenario_id": escenario_id} if escenario_id else {}),
    }


def paso(herramienta, ok=True, error=None, duracion_seg=0.1):
    return {
        "herramienta": herramienta,
        "ok": ok,
        "error": error,
        "duracion_seg": duracion_seg,
    }


def escenarios():
    """Archivo mínimo con la forma que valida `analisis_trazas`."""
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
                    }
                ],
            },
        ],
    }


def corpus():
    return [
        traza(
            latencia_seg=2.0,
            timestamp="2026-11-06T10:00:00",
            pasos=[paso("buscar_documentacion", duracion_seg=0.45)],
            escenario_id="B1-control",
            pregunta="¿Cuánto cuesta el diagnóstico?",
        ),
        traza(
            latencia_seg=60.0,
            modo="planificado",
            timestamp="2026-11-06T11:00:00",
            trace_id="trace-2",
            pasos=[paso("crear_caso", ok=False, error="ErrorCaso", duracion_seg=13.0)],
            escenario_id="B1-typo",
            pregunta="¿Cuanto cuesta el diagostico?",
        ),
        traza(
            latencia_seg=5.5,
            modo="planificado",
            timestamp="2026-12-04T10:00:00",
            abstencion=True,
            trace_id="trace-3",
            escenario_id="B2-control",
            pregunta="¿Atienden celulares?",
        ),
        traza(
            latencia_seg=1.0,
            timestamp="2026-12-04T11:00:00",
            error="RateLimitError (429)",
            trace_id="trace-4",
            pregunta="consulta de consola",
        ),
    ]


def _es_png(ruta: Path) -> bool:
    return ruta.read_bytes().startswith(FIRMA_PNG)


# --------------------------------------------------------------------------
# Matriz de abstención: la misma grilla en las dos salidas
# --------------------------------------------------------------------------
def analisis_con_matriz(vp=8, fp=4, fn=6, vn=24):
    """Análisis mínimo con la forma de `analizar()`: solo lo que lee la matriz.

    Valores asimétricos a propósito: con VP/FP/FN/VN distintos entre sí, una
    celda traspuesta se ve en la aserción en vez de quedar tapada por la
    simetría.
    """
    total = vp + fp + fn + vn
    return {
        "precision": {
            "matriz": {"vp": vp, "fp": fp, "fn": fn, "vn": vn},
            "consultas_evaluadas": total,
            "no_evaluables": {"error": 3, "sin_escenario": 0, "sin_etiqueta": 0},
            "exactitud": round((vp + vn) / total, 4),
            "precision_abstencion": round(vp / (vp + fp), 4),
            "recall_abstencion": round(vp / (vp + fn), 4),
            "abstenciones_injustificadas": {"n": fp},
            "respuestas_injustificadas": {"n": fn},
        }
    }


def panel_con_matriz():
    """Panel de la app con la matriz asimétrica del caso documentado."""
    return datos.construir_panel(corpus(), escenarios(), analisis=analisis_con_matriz())


def test_figura_de_matriz_ubica_fp_y_fn_segun_los_ejes():
    """La figura del informe pinta [[VP, FN], [FP, VN]] y lo rotula igual.

    Filas = etiqueta esperada, columnas = decisión observada. FN es la respuesta
    de más (columna «respondió») y FP la abstención de más (columna «se
    abstuvo»); la aserción mira la grilla y las cuatro anotaciones, no los
    píxeles.
    """
    figura, eje = generar_figuras._figura_matriz(panel_con_matriz())
    try:
        grilla = [[int(valor) for valor in fila] for fila in eje.images[0].get_array()]
        assert grilla == [[8, 6], [4, 24]]

        celdas = {}
        for texto in eje.texts:
            x, y = texto.get_position()
            celdas[(int(x), int(y))] = texto.get_text()
        assert celdas[(0, 0)] == "VP\n8"
        assert celdas[(1, 0)] == "FN\n6"
        assert celdas[(0, 1)] == "FP\n4"
        assert celdas[(1, 1)] == "VN\n24"

        assert [etiqueta.get_text() for etiqueta in eje.get_yticklabels()] == [
            "Etiqueta: no responde",
            "Etiqueta: responde",
        ]
        assert [etiqueta.get_text() for etiqueta in eje.get_xticklabels()] == [
            "Se abstuvo",
            "Respondió",
        ]
    finally:
        plt.close(figura)


def test_grafico_de_matriz_de_la_app_ubica_fp_y_fn_segun_los_ejes():
    """El heatmap de la app usa la misma grilla y rotula FP/FN en su celda.

    Es la regresión del defecto detectado: la grilla se publicaba como
    [[VP, FP], [FN, VN]], que intercambia falsa abstención con respuesta
    injustificada y contradice los ejes declarados.
    """
    app = pytest.importorskip("dashboard.app")
    figura = app._grafico_matriz(panel_con_matriz())

    assert [list(fila) for fila in figura.data[0].z] == [[8, 6], [4, 24]]
    celdas = {
        (int(anotacion.x), int(anotacion.y)): anotacion.text
        for anotacion in figura.layout.annotations
    }
    assert "VP" in celdas[(0, 0)] and "8" in celdas[(0, 0)]
    assert "FN" in celdas[(1, 0)] and "6" in celdas[(1, 0)]
    assert "FP" in celdas[(0, 1)] and "4" in celdas[(0, 1)]
    assert "VN" in celdas[(1, 1)] and "24" in celdas[(1, 1)]
    assert list(figura.data[0].x) == ["Se abstuvo", "Respondió"]
    assert list(figura.data[0].y) == ["Etiqueta: no responde", "Etiqueta: responde"]


# --------------------------------------------------------------------------
# Generación
# --------------------------------------------------------------------------
def test_generar_escribe_todas_las_figuras_esperadas(tmp_path):
    """Una lista cerrada de archivos, con los nombres que cita el informe."""
    rutas = generar_figuras.generar(corpus(), escenarios(), salida=tmp_path)

    assert [ruta.name for ruta in rutas] == list(FIGURAS_ESPERADAS)
    assert sorted(archivo.name for archivo in tmp_path.iterdir()) == sorted(
        FIGURAS_ESPERADAS
    )
    for ruta in rutas:
        assert ruta.is_file()
        assert ruta.stat().st_size > 1000, ruta.name
        assert _es_png(ruta), ruta.name


def test_los_nombres_no_llevan_marcas_de_tiempo(tmp_path):
    """Dos corridas no acumulan archivos: sobrescriben los mismos nombres."""
    primera = generar_figuras.generar(corpus(), escenarios(), salida=tmp_path)
    segunda = generar_figuras.generar(corpus(), escenarios(), salida=tmp_path)

    assert [ruta.name for ruta in primera] == [ruta.name for ruta in segunda]
    assert len(list(tmp_path.iterdir())) == len(FIGURAS_ESPERADAS)
    for nombre in FIGURAS_ESPERADAS:
        assert re.fullmatch(r"[a-z0-9_]+\.png", nombre), nombre
        assert not re.search(r"\d{8}", nombre), nombre
        assert not re.search(r"20\d\d", nombre), nombre


def test_generar_sin_trazas_no_revienta_y_declara_sin_datos(tmp_path):
    """Corpus vacío: las figuras se producen y ninguna queda en blanco rota."""
    rutas = generar_figuras.generar([], escenarios(), salida=tmp_path)

    assert [ruta.name for ruta in rutas] == list(FIGURAS_ESPERADAS)
    for ruta in rutas:
        assert ruta.stat().st_size > 1000, ruta.name
        assert _es_png(ruta), ruta.name


def test_generar_con_hallazgos_vacios_produce_la_figura_de_hallazgos(tmp_path):
    """Sin hallazgos la figura se genera igual: el informe cita el archivo."""
    rutas = generar_figuras.generar([], escenarios(), salida=tmp_path)
    nombres = [ruta.name for ruta in rutas]

    assert "hallazgos_top10.png" in nombres
    assert (tmp_path / "hallazgos_top10.png").stat().st_size > 1000


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def test_main_lee_las_trazas_del_directorio_y_respeta_salida(tmp_path):
    """`--trazas` y `--salida` son el camino documentado del informe."""
    directorio_trazas = tmp_path / "trazas"
    observabilidad.escribir_traza(corpus()[0], directorio_trazas)
    observabilidad.escribir_traza(corpus()[1], directorio_trazas)
    archivo_escenarios = tmp_path / "escenarios.json"
    archivo_escenarios.write_text(
        json.dumps(escenarios(), ensure_ascii=False), encoding="utf-8"
    )
    salida = tmp_path / "figuras"

    codigo = generar_figuras.main(
        [
            "--trazas",
            str(directorio_trazas),
            "--escenarios",
            str(archivo_escenarios),
            "--salida",
            str(salida),
        ]
    )

    assert codigo == 0
    assert sorted(archivo.name for archivo in salida.iterdir()) == sorted(
        FIGURAS_ESPERADAS
    )


def test_main_por_defecto_usa_las_rutas_del_proyecto():
    """Sin argumentos apunta a `data/output/trazas` e `informe/figuras`."""
    parser = generar_figuras._parser()
    opciones = parser.parse_args([])
    salida = Path(opciones.salida)

    assert Path(opciones.trazas) == generar_figuras.config.RUTA_TRAZAS
    assert Path(opciones.escenarios) == generar_figuras.RUTA_ESCENARIOS
    assert salida == generar_figuras.DIR_FIGURAS
    assert salida.parent.name == "informe"
    assert salida.name == "figuras"
    assert opciones.hallazgos == 10
