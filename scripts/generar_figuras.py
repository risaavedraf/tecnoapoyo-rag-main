# -*- coding: utf-8 -*-
"""Figuras del informe técnico a partir de la capa de datos del dashboard.

Exporta los gráficos que el informe de T4 incrusta —distribución de latencia,
latencia por herramienta, tasa de fallo por herramienta, matriz de abstención,
consistencia por caso base y el top de hallazgos— como PNG deterministas en
`informe/figuras/`.

Cinco decisiones sostienen el contrato:

  1. **Los números salen de `dashboard.datos`.** Este script no agrega métricas
     propias: construye el mismo panel que la app con el corpus completo, sin
     filtros, y dibuja lo que el panel ya calculó. Una figura del informe y una
     tarjeta del dashboard no pueden discrepar porque no hay dos cálculos.
  2. **Nombres estables, sin marcas de tiempo.** Cada corrida sobrescribe los
     mismos seis archivos (`latencia_distribucion.png`, ...), que son los que el
     informe cita. Una fecha en el nombre obligaría a actualizar el documento
     cada vez y dejaría huérfanas las figuras anteriores.
  3. **Sin datos no es un error.** Un corpus vacío produce las seis figuras con
     un cartel «sin datos»: la corrida del informe no se cae por no haber
     ejecutado el agente todavía, y una figura vacía se ve como vacía en vez de
     aparecer con un eje de 0 a 1 inventado.
  4. **Backend `Agg` y salida explícita.** `matplotlib.use("Agg")` antes de
     `pyplot` para que el script corra sin pantalla (CI, servidor, SSH) y
     `--salida` para escribir donde el llamador decida; sin él, `informe/figuras`.
  5. **Metadatos limpios.** `savefig(metadata={"Software": None})` evita que el
     PNG declare la versión de matplotlib: el contenido sigue siendo el mismo
     entre máquinas y el archivo no gana un byte distinto por entorno.

Uso:
    python scripts/generar_figuras.py
    python scripts/generar_figuras.py --salida informe/figuras
    python scripts/generar_figuras.py --trazas data/output/trazas --hallazgos 10
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # backend sin pantalla: debe ir antes de importar pyplot

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dashboard import datos  # noqa: E402 - requiere el sys.path de arriba
from src import config  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DIR_FIGURAS = RAIZ / "informe" / "figuras"
RUTA_ESCENARIOS = RAIZ / "evaluation" / "escenarios_variabilidad.json"

# Figuras publicadas, en el orden en que se listan al terminar. El nombre es el
# que cita el informe: no incluye fecha, corpus ni versión.
FIGURAS = (
    "latencia_distribucion",
    "latencia_por_herramienta",
    "tasa_fallos_por_herramienta",
    "matriz_abstencion",
    "consistencia_por_base",
    "hallazgos_top10",
)

# Tamaño y resolución pensados para una página de informe: 9.5 x 5 pulgadas a
# 150 dpi entra a ancho completo sin reescalar texto.
TAMANO = (9.5, 5.0)
DPI = 150

# Márgenes comunes. La izquierda es holgada porque las etiquetas de herramienta
# son largas (`buscar_documentacion`) y una etiqueta cortada es peor que una
# figura angosta.
IZQUIERDA = 0.11
# Cuántos caracteres caben en una línea de nota al pie antes de cortar.
ANCHO_NOTA = 128
# Cuántos caracteres del título de un hallazgo caben en la etiqueta de la barra.
LARGO_TITULO = 64

PALETA = datos.PALETA
COLOR_TEXTO = "#1a1a1a"
NOTA_LATENCIA = (
    "La corrida de escenarios estuvo limitada a ~2 solicitudes por minuto: "
    "el modo planificado mide el limitador, no al modelo (ver §4 del informe)."
)


def _configurar_estilo() -> None:
    """Estilo único de todas las figuras: grilla suave y sin marco superior."""
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": COLOR_TEXTO,
            "axes.edgecolor": PALETA["neutro"],
            "axes.labelcolor": PALETA["neutro"],
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.titlecolor": PALETA["primario"],
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": PALETA["grilla"],
            "grid.linestyle": ":",
            "grid.linewidth": 0.8,
            "xtick.color": PALETA["neutro"],
            "ytick.color": PALETA["neutro"],
            "figure.facecolor": PALETA["fondo"],
            "savefig.facecolor": PALETA["fondo"],
            "legend.frameon": False,
        }
    )


def _lienzo(
    titulo: str,
    izquierda: float = IZQUIERDA,
    abajo: float = 0.18,
    alto: float = 0.86,
    tamano: tuple[float, float] = TAMANO,
):
    """Figura, eje y título alineado al borde izquierdo de la figura.

    El título se dibuja sobre la figura y no sobre el eje: así queda en el mismo
    lugar aunque el eje se encoja para dejar sitio a etiquetas largas, y las
    seis figuras comparten el mismo punto de arranque.
    """
    figura, eje = plt.subplots(figsize=tamano, dpi=DPI)
    figura.subplots_adjust(left=izquierda, right=0.97, top=alto, bottom=abajo)
    figura.text(
        0.045,
        0.965,
        titulo,
        fontsize=13,
        fontweight="bold",
        color=PALETA["primario"],
        ha="left",
        va="top",
    )
    eje.set_axisbelow(True)
    return figura, eje


def _nota(figura, texto: str) -> None:
    """Nota al pie, envuelta a mano para que no se salga del ancho de la figura."""
    figura.text(
        0.045,
        0.02,
        textwrap.fill(" ".join(texto.split()), ANCHO_NOTA),
        fontsize=8,
        color=PALETA["neutro"],
        ha="left",
        va="bottom",
        linespacing=1.5,
    )


def _sin_datos(figura, eje, mensaje: str) -> None:
    """Cartel de vacío: sin ejes ni barras inventadas."""
    eje.clear()
    eje.axis("off")
    eje.text(
        0.5,
        0.5,
        mensaje,
        ha="center",
        va="center",
        fontsize=12,
        color=PALETA["neutro"],
        transform=eje.transAxes,
    )
    _nota(figura, "Sin datos para graficar: el corpus del filtro está vacío.")


def _guardar(figura, salida: Path, nombre: str) -> Path:
    """Guarda el PNG y cierra la figura para no acumular estado entre figuras."""
    ruta = Path(salida) / f"{nombre}.png"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(ruta, dpi=DPI, metadata={"Software": None})
    plt.close(figura)
    return ruta


# --------------------------------------------------------------------------
# Figuras
# --------------------------------------------------------------------------
def _dibujar_latencia_distribucion(panel: dict, salida: Path, _hallazgos: int) -> Path:
    """Histograma del turno con las marcas de p50 y p95 y el conteo por cubeta."""
    figura, eje = _lienzo("Distribución de la latencia del turno")
    histograma = panel["latencia"]["histograma"]
    if not histograma or sum(cubo["n"] for cubo in histograma) == 0:
        _sin_datos(figura, eje, "Sin latencias medidas")
        return _guardar(figura, salida, "latencia_distribucion")

    anchos = [max(cubo["hasta"] - cubo["desde"], 1e-9) for cubo in histograma]
    bordes = [cubo["desde"] for cubo in histograma]
    conteos = [cubo["n"] for cubo in histograma]
    eje.bar(
        bordes,
        conteos,
        width=anchos,
        align="edge",
        color=PALETA["secundario"],
        edgecolor=PALETA["fondo"],
        linewidth=0.6,
    )
    for borde, ancho, conteo in zip(bordes, anchos, conteos):
        if conteo:
            eje.text(
                borde + ancho / 2,
                conteo,
                str(conteo),
                ha="center",
                va="bottom",
                fontsize=8,
                color=PALETA["neutro"],
            )

    general = panel["latencia"]["general"]
    p50, p95 = datos._numero(general.get("p50")), datos._numero(general.get("p95"))
    if p50 is not None:
        eje.axvline(
            p50,
            color=PALETA["primario"],
            linewidth=1.6,
            linestyle="--",
            label=f"p50 {panel['latencia']['general_p50_texto']}",
        )
    if p95 is not None:
        eje.axvline(
            p95,
            color=PALETA["alerta"],
            linewidth=1.6,
            linestyle="--",
            label=f"p95 {panel['latencia']['general_p95_texto']}",
        )
    if p50 is not None or p95 is not None:
        eje.legend(loc="upper right", fontsize=9)

    eje.set_xlabel("Latencia del turno (s)")
    eje.set_ylabel("Turnos")
    eje.set_xlim(0, max(cubo["hasta"] for cubo in histograma) * 1.02)
    _nota(
        figura,
        f"n = {len(panel['latencia']['valores'])} turnos medidos · percentiles por "
        f"rango más cercano, sin interpolación. {NOTA_LATENCIA}",
    )
    return _guardar(figura, salida, "latencia_distribucion")


def _etiqueta_de_segundos(valor: float) -> str:
    """Valor de una barra con la precisión que necesita: sin ceros de relleno."""
    if valor >= 10:
        return f"{valor:.1f}"
    if valor >= 0.1:
        return f"{valor:.3f}"
    return f"{valor:.3f}"


def _barras_horizontales(
    eje,
    etiquetas: list[str],
    series: list[tuple[str, list, str]],
    ancho: float,
    sufijo: str = "",
) -> None:
    """Barras horizontales agrupadas con el valor anotado al final de cada una.

    Una serie con valor `None` no dibuja barra: una herramienta sin medición no
    es una herramienta de 0 s. El desplazamiento se centra en cero para que dos
    series no se monten entre sí.
    """
    total = len(series)
    desplazamiento = (total - 1) / 2 * ancho
    for indice, (nombre, valores, color) in enumerate(series):
        posiciones = []
        alturas = []
        for posicion, valor in enumerate(valores):
            if valor is None:
                continue
            posiciones.append(posicion - desplazamiento + indice * ancho)
            alturas.append(valor)
        eje.barh(
            posiciones,
            alturas,
            height=ancho * 0.9,
            color=color,
            label=nombre,
        )
        for posicion, valor in zip(posiciones, alturas):
            eje.text(
                valor,
                posicion,
                f" {_etiqueta_de_segundos(valor)}{sufijo}",
                va="center",
                ha="left",
                fontsize=7.5,
                color=PALETA["neutro"],
            )
    eje.set_yticks(range(len(etiquetas)))
    eje.set_yticklabels(etiquetas)
    eje.invert_yaxis()


def _dibujar_latencia_por_herramienta(
    panel: dict, salida: Path, _hallazgos: int
) -> Path:
    """Barras p50/p95 por herramienta, de mayor p95 a menor."""
    filas = panel["latencia"]["por_herramienta"]
    alto = max(TAMANO[1], 1.7 + 0.46 * len(filas))
    figura, eje = _lienzo(
        "Latencia por herramienta (p50 y p95)",
        izquierda=0.26,
        abajo=0.16,
        tamano=(TAMANO[0], alto),
    )
    if not filas:
        _sin_datos(figura, eje, "Sin herramientas registradas")
        return _guardar(figura, salida, "latencia_por_herramienta")

    etiquetas = [
        fila["herramienta"] if fila["n"] else f"{fila['herramienta']} (sin medición)"
        for fila in filas
    ]
    _barras_horizontales(
        eje,
        etiquetas,
        [
            ("p50", [fila["p50"] for fila in filas], PALETA["secundario"]),
            ("p95", [fila["p95"] for fila in filas], PALETA["primario"]),
        ],
        ancho=0.38,
        sufijo=" s",
    )
    eje.set_xlabel("Segundos dentro de la herramienta")
    maximo = max((fila["p95"] or 0.0) for fila in filas) or 1.0
    eje.set_xlim(0, maximo * 1.12)
    eje.legend(loc="lower right", fontsize=9)
    _nota(
        figura,
        "`duracion_seg` de cada paso, en segundos. Una herramienta usada sin "
        "duración medida no aporta una barra de 0 s.",
    )
    return _guardar(figura, salida, "latencia_por_herramienta")


def _dibujar_tasa_fallos(panel: dict, salida: Path, _hallazgos: int) -> Path:
    """Barras de tasa de fallo por herramienta, con usos y fallos en la barra."""
    filas = [fila for fila in panel["errores"]["por_herramienta"] if fila["usos"]]
    filas = sorted(
        filas,
        key=lambda fila: (-(fila["tasa_fallo"] or 0.0), fila["herramienta"]),
    )
    alto = max(TAMANO[1], 1.7 + 0.46 * len(filas))
    figura, eje = _lienzo(
        "Tasa de fallo por herramienta",
        izquierda=0.26,
        abajo=0.18,
        tamano=(TAMANO[0], alto),
    )
    if not filas:
        _sin_datos(figura, eje, "Sin usos de herramientas registrados")
        return _guardar(figura, salida, "tasa_fallos_por_herramienta")

    etiquetas = [fila["herramienta"] for fila in filas]
    valores = [(fila["tasa_fallo"] or 0.0) * 100 for fila in filas]
    posiciones = list(range(len(filas)))
    eje.barh(posiciones, valores, height=0.6, color=PALETA["advertencia"])
    for posicion, fila, valor in zip(posiciones, filas, valores):
        # En una barra llena la etiqueta va adentro: afuera se sale del eje.
        adentro = valor >= 70
        eje.text(
            valor - 1.5 if adentro else valor + 1.5,
            posicion,
            f"{valor:.2f} % · {fila['fallos']}/{fila['usos']}",
            va="center",
            ha="right" if adentro else "left",
            fontsize=8,
            color=PALETA["fondo"] if adentro else PALETA["neutro"],
        )
    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas)
    eje.invert_yaxis()
    eje.set_xlim(0, 118)
    eje.set_xlabel("Tasa de fallo (%)")
    _nota(
        figura,
        "Un fallo es un paso con `error` no vacío; el mismo predicado que "
        "`/stats`. `fallos/usos` va junto a la tasa: un 100 % de una sola "
        "llamada no es un patrón.",
    )
    return _guardar(figura, salida, "tasa_fallos_por_herramienta")


def _figura_matriz(panel: dict):
    """Figura y eje de la matriz de abstención, sin guardar.

    La grilla y los nombres de cada celda vienen de `dashboard.datos`
    (`valores`/`claves`): filas = etiqueta esperada, columnas = decisión
    observada, con la abstención como clase positiva. Se arma aquí una sola vez
    para que la app y esta figura no puedan discrepar en dónde va cada celda.

    Se separa del guardado para que las pruebas puedan inspeccionar la grilla y
    las anotaciones: es la figura donde un FP y un FN intercambiados se leen
    como el hallazgo contrario.
    """
    figura, eje = _lienzo(
        "Matriz de abstención frente a la etiqueta",
        izquierda=0.24,
        abajo=0.24,
        alto=0.9,
        tamano=(TAMANO[0], 5.2),
    )
    matriz = panel["matriz"]
    valores = matriz["valores"]
    claves = matriz["claves"]
    if matriz["consultas_evaluadas"] == 0:
        _sin_datos(figura, eje, "Sin consultas evaluables contra la etiqueta")
        return figura, eje

    maximo = max(max(fila) for fila in valores) or 1
    mapa = matplotlib.colors.LinearSegmentedColormap.from_list(
        "tecnoapoyo", ["#f4f7fa", PALETA["primario"]]
    )
    eje.imshow(valores, cmap=mapa, vmin=0, vmax=maximo)
    eje.grid(False)
    for indice_fila, fila in enumerate(claves):
        for indice_columna, clave in enumerate(fila):
            valor = valores[indice_fila][indice_columna]
            color = PALETA["fondo"] if valor / maximo > 0.55 else COLOR_TEXTO
            eje.text(
                indice_columna,
                indice_fila,
                f"{clave.upper()}\n{valor}",
                ha="center",
                va="center",
                fontsize=14,
                fontweight="bold",
                color=color,
                linespacing=1.4,
            )
    eje.set_xticks(range(len(matriz["etiquetas_columnas"])))
    eje.set_xticklabels(matriz["etiquetas_columnas"])
    eje.set_yticks(range(len(matriz["etiquetas_filas"])))
    eje.set_yticklabels(matriz["etiquetas_filas"])
    eje.set_xlabel("Decisión observada en la traza")
    eje.set_ylabel("Etiqueta del escenario")
    _nota(
        figura,
        f"n = {matriz['consultas_evaluadas']} consultas evaluables · "
        f"exactitud {matriz['exactitud_texto']} · precisión "
        f"{matriz['precision_abstencion_texto']} · recall "
        f"{matriz['recall_abstencion_texto']}. VP = se abstuvo y debía · "
        f"FP = falsa abstención ({matriz['abstenciones_injustificadas']}) · "
        f"FN = respuesta injustificada ({matriz['respuestas_injustificadas']}) · "
        "VN = respondió y debía. Los errores de turno quedan fuera.",
    )
    return figura, eje


def _dibujar_matriz(panel: dict, salida: Path, _hallazgos: int) -> Path:
    """Matriz de abstención (VP/FP/FN/VN) con sus tasas al pie."""
    figura, _eje = _figura_matriz(panel)
    return _guardar(figura, salida, "matriz_abstencion")


def _dibujar_consistencia(panel: dict, salida: Path, _hallazgos: int) -> Path:
    """Acuerdo por caso base, con y sin los errores de turno del proveedor."""
    filas = panel["consistencia"]["por_base"]
    figura, eje = _lienzo(
        "Consistencia por caso base",
        izquierda=0.1,
        abajo=0.19,
        alto=0.8,
        tamano=(TAMANO[0], 5.2),
    )
    if not filas:
        _sin_datos(figura, eje, "Sin variantes equivalentes ejecutadas")
        return _guardar(figura, salida, "consistencia_por_base")

    etiquetas = [fila["base"] for fila in filas]
    acuerdo = [
        None if fila["tasa_acuerdo"] is None else fila["tasa_acuerdo"] * 100
        for fila in filas
    ]
    sin_error = [
        None
        if fila["tasa_acuerdo_sin_error_de_turno"] is None
        else fila["tasa_acuerdo_sin_error_de_turno"] * 100
        for fila in filas
    ]
    posiciones = list(range(len(filas)))
    ancho = 0.38
    for indice, (nombre, valores, color) in enumerate(
        (
            ("Acuerdo", acuerdo, PALETA["primario"]),
            ("Acuerdo sin error de turno", sin_error, PALETA["secundario"]),
        )
    ):
        posiciones_serie = [
            posicion + (indice - 0.5) * ancho for posicion in posiciones
        ]
        alturas = [valor if valor is not None else 0.0 for valor in valores]
        eje.bar(
            posiciones_serie,
            alturas,
            width=ancho * 0.92,
            color=color,
            label=nombre,
        )
        for posicion, valor in zip(posiciones_serie, valores):
            texto = "n/a" if valor is None else f"{valor:.0f} %"
            eje.text(
                posicion,
                (valor or 0.0) + 2,
                texto,
                ha="center",
                va="bottom",
                fontsize=8,
                color=PALETA["neutro"],
            )
    eje.set_xticks(posiciones)
    eje.set_xticklabels(etiquetas)
    eje.set_ylim(0, 118)
    eje.set_ylabel("Consultas con el desenlace mayoritario (%)")
    eje.legend(
        loc="lower left",
        bbox_to_anchor=(0, 1.0, 1, 0.14),
        ncol=2,
        fontsize=9,
    )
    _nota(
        figura,
        "Una base con una sola variante ejecutada no tiene con qué coincidir y "
        "queda en n/a. La diferencia entre las dos barras es la huella de los "
        "rechazos del proveedor (`429`), que no son decisiones del agente.",
    )
    return _guardar(figura, salida, "consistencia_por_base")


def _dibujar_hallazgos(panel: dict, salida: Path, maximo: int) -> Path:
    """Top de hallazgos por severidad, coloreado por banda."""
    filas = panel["hallazgos"][: max(1, int(maximo))]
    alto = max(TAMANO[1], 1.7 + 0.44 * len(filas))
    figura, eje = _lienzo(
        f"Hallazgos priorizados (top {max(1, int(maximo))})",
        izquierda=0.42,
        abajo=0.17,
        tamano=(TAMANO[0], alto),
    )
    if not filas:
        _sin_datos(figura, eje, "Sin hallazgos: el análisis no encontró desvíos")
        return _guardar(figura, salida, "hallazgos_top10")

    etiquetas = [
        (fila["titulo"][: LARGO_TITULO - 1] + "…")
        if len(fila["titulo"]) > LARGO_TITULO
        else fila["titulo"]
        for fila in filas
    ]
    severidades = [fila["severidad"] for fila in filas]
    colores = [fila["color"] for fila in filas]
    posiciones = list(range(len(filas)))
    eje.barh(posiciones, severidades, height=0.65, color=colores)
    for posicion, valor in zip(posiciones, severidades):
        eje.text(
            valor,
            posicion,
            f" {valor}",
            va="center",
            fontsize=8,
            color=PALETA["neutro"],
        )
    eje.set_yticks(posiciones)
    eje.set_yticklabels(etiquetas, fontsize=9)
    eje.invert_yaxis()
    eje.set_xlabel("Severidad = 10 × casos afectados + prioridad del tipo")
    eje.set_xlim(0, max(severidades) * 1.12)
    leyenda = [
        Patch(color=datos.COLOR_BANDA[banda], label=banda)
        for banda, _ in datos.BANDAS_SEVERIDAD
    ]
    eje.legend(handles=leyenda, loc="lower right", fontsize=9)
    _nota(
        figura,
        "La severidad ordena la lista; no es una probabilidad ni una estimación "
        "de daño. Lista completa en `informe/hallazgos_trazabilidad.md` §3.",
    )
    return _guardar(figura, salida, "hallazgos_top10")


# Orden de publicación: es también el orden en que el informe las cita.
DIBUJANTES = (
    ("latencia_distribucion", _dibujar_latencia_distribucion),
    ("latencia_por_herramienta", _dibujar_latencia_por_herramienta),
    ("tasa_fallos_por_herramienta", _dibujar_tasa_fallos),
    ("matriz_abstencion", _dibujar_matriz),
    ("consistencia_por_base", _dibujar_consistencia),
    ("hallazgos_top10", _dibujar_hallazgos),
)


# --------------------------------------------------------------------------
# Entrada
# --------------------------------------------------------------------------
def generar(
    trazadas: list[dict] | None,
    escenarios: dict | None,
    salida: Path | str = DIR_FIGURAS,
    maximo_hallazgos: int = 10,
) -> list[Path]:
    """Dibuja todas las figuras y devuelve las rutas escritas, en orden.

    Construye el panel una sola vez con el corpus completo (sin filtros) y lo
    pasa a cada dibujante: las seis figuras comparten denominador y definición.
    """
    panel = datos.construir_panel(trazadas or [], escenarios or {})
    _configurar_estilo()
    return [
        dibujante(panel, Path(salida), max(1, int(maximo_hallazgos)))
        for _, dibujante in DIBUJANTES
    ]


def _parser() -> argparse.ArgumentParser:
    """Argumentos del CLI: rutas de entrada, directorio de salida y top N."""
    parser = argparse.ArgumentParser(
        description=(
            "Genera las figuras PNG del informe técnico a partir de las trazas "
            "del agente y del archivo de escenarios."
        )
    )
    parser.add_argument(
        "--trazas",
        type=Path,
        default=config.RUTA_TRAZAS,
        help="Directorio de trazas JSONL (por defecto data/output/trazas).",
    )
    parser.add_argument(
        "--escenarios",
        type=Path,
        default=RUTA_ESCENARIOS,
        help="Archivo de escenarios de variabilidad.",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=DIR_FIGURAS,
        help="Directorio de las figuras (por defecto informe/figuras).",
    )
    parser.add_argument(
        "--hallazgos",
        type=int,
        default=10,
        help="Cuántos hallazgos dibuja la figura del top (por defecto 10).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI: lee trazas y escenarios, escribe las figuras e informa las rutas."""
    opciones = _parser().parse_args(argv)
    trazadas = datos.cargar_trazas(opciones.trazas)
    if not trazadas:
        print(
            f"Aviso: no hay trazas en {opciones.trazas}. "
            "Las figuras se generan con el cartel «sin datos»."
        )
    try:
        escenarios = datos.cargar_escenarios(opciones.escenarios)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")
        return 1

    rutas = generar(
        trazadas,
        escenarios,
        salida=opciones.salida,
        maximo_hallazgos=opciones.hallazgos,
    )
    print(f"Figuras escritas en {Path(opciones.salida).resolve()}:")
    for ruta in rutas:
        print(f"  - {ruta.name} ({ruta.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
