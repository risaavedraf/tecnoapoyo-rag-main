# -*- coding: utf-8 -*-
"""Dashboard de observabilidad del agente TecnoApoyo (IE4 / S3).

App de Streamlit sobre las métricas de T1 y el análisis de trazas de T2. Todo
cálculo vive en `dashboard/datos.py`; este archivo solo compone la pantalla:
barra lateral con filtros, fila de tarjetas con su definición, gráficos y la
tabla de hallazgos.

Cuatro decisiones sostienen la interfaz:

  1. **Cada número dice de dónde sale.** Las tarjetas llevan la definición
     aplicada y su cita (§1.3 de `informe/hallazgos_trazabilidad.md`); los
     gráficos llevan una nota con el criterio (percentiles por rango más
     cercano, cohorte por `escenario_id`). Un dashboard que muestra cifras sin
     definición obliga a confiar en el autor.
  2. **El vacío se declara, no se disfraza.** Sin trazas para los filtros no se
     inventan ceros: se muestra un aviso con cuántas trazas quedaron fuera y por
     qué motivo, las tarjetas dicen «sin datos» y las secciones que no tienen
     nada que graficar lo dicen en texto.
  3. **Una sola paleta y un solo formato.** Los colores y los formateadores
     vienen de `dashboard/datos.py`, así que la app y las figuras del informe
     (`scripts/generar_figuras.py`) muestran el mismo dato con el mismo color y
     la misma cantidad de decimales.
  4. **La latencia de la corrida está intervenida.** El limitador de cuota
     impuso ~60 s por turno durante la corrida de escenarios (limitación §4 del
     informe); el aviso está en la sección de latencia, junto a las cifras que
     podrían leerse mal, y no escondido en un pie de página.

Uso:
    streamlit run dashboard/app.py
"""

import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from dashboard import datos  # noqa: E402 - requiere el sys.path de arriba

PALETA = datos.PALETA
COLOR_BANDA = datos.COLOR_BANDA
COLOR_TEXTO = "#1a1a1a"
ALTO_GRAFICO = 320

# Claves de los widgets. Se centralizan porque el botón «Limpiar filtros» las
# borra por nombre desde su callback.
CLAVE_FECHAS = "filtro_fechas"
CLAVE_MODOS = "filtro_modos"
CLAVE_EJES = "filtro_ejes"
CLAVE_BASES = "filtro_bases"
CLAVES_FILTRO = (CLAVE_FECHAS, CLAVE_MODOS, CLAVE_EJES, CLAVE_BASES)


# --------------------------------------------------------------------------
# Utilidades de presentación
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# Utilidades de presentación
# --------------------------------------------------------------------------
def _ruta_corta(ruta: Path) -> str:
    """Ruta relativa a la raíz cuando está dentro del repo; absoluta si no.

    `RUTA_TRAZAS` se puede sobrescribir por entorno (`src/config.py`), y una
    ruta externa no tiene `relative_to`: mostrarla entera es preferible a
    reventar la página por una etiqueta.
    """
    try:
        return str(Path(ruta).relative_to(RAIZ))
    except ValueError:
        return str(ruta)


def _layout(
    titulo_x: str = "",
    titulo_y: str = "",
    altura: int = ALTO_GRAFICO,
    leyenda: bool = True,
) -> dict:
    """Plantilla común de los gráficos: fondo blanco, grilla suave, sin marco."""
    return {
        "height": altura,
        "margin": {"l": 10, "r": 10, "t": 34 if leyenda else 12, "b": 10},
        "paper_bgcolor": PALETA["fondo"],
        "plot_bgcolor": PALETA["fondo"],
        "font": {"size": 12, "color": COLOR_TEXTO},
        "showlegend": leyenda,
        "legend": {
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "x": 0,
            "bgcolor": "rgba(0,0,0,0)",
        },
        "xaxis": {
            "title": titulo_x,
            "gridcolor": PALETA["grilla"],
            "zeroline": False,
        },
        "yaxis": {
            "title": titulo_y,
            "gridcolor": PALETA["grilla"],
            "zeroline": False,
        },
        "hoverlabel": {"bgcolor": PALETA["fondo"], "font": {"color": COLOR_TEXTO}},
    }


def _grafico_distribucion(panel: dict) -> go.Figure:
    """Histograma de latencia con las marcas de p50 y p95."""
    histograma = panel["latencia"]["histograma"]
    figura = go.Figure()
    figura.add_bar(
        x=[(cubo["desde"] + cubo["hasta"]) / 2 for cubo in histograma],
        y=[cubo["n"] for cubo in histograma],
        width=[max(cubo["hasta"] - cubo["desde"], 0) for cubo in histograma],
        marker={
            "color": PALETA["secundario"],
            "line": {"color": PALETA["fondo"], "width": 0.5},
        },
        name="Turnos",
        hovertemplate="≈ %{x:.2f} s · %{y} turnos<extra></extra>",
    )
    general = panel["latencia"]["general"]
    marcas = (
        (general.get("p50"), panel["latencia"]["general_p50_texto"], "p50"),
        (general.get("p95"), panel["latencia"]["general_p95_texto"], "p95"),
    )
    for valor, texto, etiqueta in marcas:
        if valor is None:
            continue
        color = PALETA["primario"] if etiqueta == "p50" else PALETA["alerta"]
        figura.add_vline(
            x=valor,
            line={"color": color, "dash": "dash", "width": 2},
            annotation_text=f"{etiqueta} {texto}",
            annotation_position="top",
            annotation_font={"color": color, "size": 11},
        )
    figura.update_layout(**_layout("Latencia del turno (s)", "Turnos", leyenda=False))
    figura.update_xaxes(range=[0, max(cubo["hasta"] for cubo in histograma) * 1.02])
    return figura


def _grafico_latencia_herramientas(panel: dict) -> go.Figure:
    """Barras p50 y p95 por herramienta, de mayor p95 a menor."""
    filas = panel["latencia"]["por_herramienta"]
    nombres = [fila["herramienta"] for fila in filas]
    figura = go.Figure()
    figura.add_bar(
        y=nombres,
        x=[fila["p50"] for fila in filas],
        orientation="h",
        name="p50",
        marker_color=PALETA["secundario"],
        hovertemplate="%{y} · p50 %{x:.3f} s<extra></extra>",
    )
    figura.add_bar(
        y=nombres,
        x=[fila["p95"] for fila in filas],
        orientation="h",
        name="p95",
        marker_color=PALETA["primario"],
        hovertemplate="%{y} · p95 %{x:.3f} s<extra></extra>",
    )
    figura.update_layout(
        barmode="group",
        **_layout(
            "Segundos dentro de la herramienta",
            "",
            altura=max(280, 42 * len(filas) + 90),
        ),
    )
    figura.update_yaxes(autorange="reversed")
    return figura


def _grafico_fallos(panel: dict) -> go.Figure:
    """Tasa de fallo por herramienta con la relación fallos/usos en la barra."""
    filas = panel["errores"]["por_herramienta"]
    figura = go.Figure()
    figura.add_bar(
        y=[fila["herramienta"] for fila in filas],
        x=[(fila["tasa_fallo"] or 0.0) * 100 for fila in filas],
        orientation="h",
        marker_color=PALETA["advertencia"],
        text=[f"{fila['fallos']}/{fila['usos']}" for fila in filas],
        textposition="outside",
        cliponaxis=False,
        name="Tasa de fallo",
        hovertemplate="%{y} · %{x:.2f} % (%{text} fallos/usos)<extra></extra>",
    )
    figura.update_layout(
        **_layout(
            "Tasa de fallo (%)",
            "",
            altura=max(260, 40 * len(filas) + 80),
            leyenda=False,
        )
    )
    figura.update_xaxes(range=[0, 118])
    figura.update_yaxes(autorange="reversed")
    return figura


def _grafico_por_dia(panel: dict) -> go.Figure:
    """Línea de tiempo por día: consultas, errores y abstenciones."""
    serie = panel["errores"]["por_dia"]
    fechas = [fila["fecha"] for fila in serie]
    figura = go.Figure()
    serie_trazos = (
        ("Consultas", "consultas", PALETA["secundario"]),
        ("Con error", "con_error", PALETA["alerta"]),
        ("Abstenciones", "abstenciones", PALETA["advertencia"]),
    )
    for nombre, clave, color in serie_trazos:
        figura.add_bar(
            x=fechas,
            y=[fila[clave] for fila in serie],
            name=nombre,
            marker_color=color,
            customdata=[[fila["tokens"], fila["p50_texto"]] for fila in serie],
            hovertemplate=(
                "%{x}<br>"
                f"{nombre}: %{{y}}<br>"
                "Tokens del día: %{customdata[0]}<br>"
                "p50: %{customdata[1]}<extra></extra>"
            ),
        )
    figura.update_layout(barmode="group", **_layout("Día", "Turnos"))
    figura.update_yaxes(rangemode="tozero")
    return figura


def _grafico_matriz(panel: dict) -> go.Figure:
    """Heatmap de la matriz de abstención con la convención del análisis.

    Filas = etiqueta esperada, columnas = decisión observada; la clase positiva
    es la abstención. La grilla (`valores`) y los nombres de cada celda
    (`claves`) vienen de `dashboard.datos`, la misma estructura que usa la
    figura del informe: FP y FN no se colocan a mano en cada renderer, porque
    un intercambio entre los dos publica el hallazgo contrario.
    """
    matriz = panel["matriz"]
    valores = matriz["valores"]
    claves = matriz["claves"]
    maximo = max(max(fila) for fila in valores) or 1
    figura = go.Figure(
        go.Heatmap(
            z=valores,
            x=matriz["etiquetas_columnas"],
            y=matriz["etiquetas_filas"],
            colorscale=[[0, "#f4f7fa"], [1, PALETA["primario"]]],
            showscale=False,
            xgap=2,
            ygap=2,
            hovertemplate="%{y} · %{x}: %{z} consultas<extra></extra>",
        )
    )
    for indice_fila, fila in enumerate(claves):
        for indice_columna, clave in enumerate(fila):
            valor = valores[indice_fila][indice_columna]
            color = PALETA["fondo"] if valor / maximo > 0.55 else COLOR_TEXTO
            figura.add_annotation(
                x=indice_columna,
                y=indice_fila,
                text=f"<b>{clave.upper()}</b><br>{valor}",
                showarrow=False,
                font={"color": color, "size": 16},
            )
    figura.update_layout(
        **_layout(
            "Decisión observada en la traza",
            "Etiqueta del escenario",
            altura=320,
            leyenda=False,
        )
    )
    figura.update_yaxes(autorange="reversed", gridcolor=PALETA["fondo"])
    figura.update_xaxes(gridcolor=PALETA["fondo"])
    return figura


def _grafico_consistencia(panel: dict) -> go.Figure:
    """Acuerdo por caso base, con y sin los errores de turno del proveedor."""
    filas = panel["consistencia"]["por_base"]
    bases = [fila["base"] for fila in filas]

    def porcentaje(valor):
        return None if valor is None else round(valor * 100, 2)

    figura = go.Figure()
    figura.add_bar(
        x=bases,
        y=[porcentaje(fila["tasa_acuerdo"]) for fila in filas],
        name="Acuerdo",
        marker_color=PALETA["primario"],
        text=[fila["tasa_acuerdo_texto"] for fila in filas],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x} · acuerdo %{text}<extra></extra>",
    )
    figura.add_bar(
        x=bases,
        y=[porcentaje(fila["tasa_acuerdo_sin_error_de_turno"]) for fila in filas],
        name="Acuerdo sin error de turno",
        marker_color=PALETA["secundario"],
        text=[fila["tasa_acuerdo_sin_error_texto"] for fila in filas],
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x} · sin error de turno %{text}<extra></extra>",
    )
    figura.update_layout(
        barmode="group",
        **_layout("Caso base", "% de consultas con el desenlace mayoritario"),
    )
    figura.update_yaxes(range=[0, 118])
    return figura


# --------------------------------------------------------------------------
# Barra lateral
# --------------------------------------------------------------------------
def _limpiar_filtros() -> None:
    """Callback del botón: borra las claves antes de instanciar los widgets."""
    for clave in CLAVES_FILTRO:
        st.session_state.pop(clave, None)


def _barra_lateral(opciones: dict, panel: dict) -> dict:
    """Filtros de la barra lateral; devuelve el dict que consume `construir_panel`."""
    filtros: dict = {}
    with st.sidebar:
        st.markdown("### Filtros")
        st.caption(
            "Vacío = todo el corpus. Los filtros se aplican antes de agregar: "
            "cada cifra de la página usa el mismo subconjunto."
        )
        st.button(
            "Limpiar filtros",
            on_click=_limpiar_filtros,
            help="Quita todos los filtros activos.",
        )

        desde, hasta = opciones.get("desde"), opciones.get("hasta")
        if desde and hasta:
            rango = st.date_input(
                "Rango de fechas",
                value=(date.fromisoformat(desde), date.fromisoformat(hasta)),
                min_value=date.fromisoformat(desde),
                max_value=date.fromisoformat(hasta),
                key=CLAVE_FECHAS,
                help="Filtra por el `timestamp` de la traza. Una traza sin fecha ubicable no entra a un rango.",
            )
            elegido = rango if isinstance(rango, tuple) else (rango,)
            if len(elegido) == 2 and (elegido[0], elegido[1]) != (
                date.fromisoformat(desde),
                date.fromisoformat(hasta),
            ):
                filtros["desde"], filtros["hasta"] = elegido
            elif len(elegido) == 1:
                st.caption("Elige también la fecha final para aplicar el rango.")
        else:
            st.caption("El corpus no tiene fechas legibles: no hay rango que filtrar.")

        filtros["modos"] = st.multiselect(
            "Modo del turno",
            opciones["modos"],
            key=CLAVE_MODOS,
            help="`reactivo` es la consola sin limitador; `planificado`, el ejecutor de planes.",
        )

        eje_etiquetas = {eje["clave"]: eje["etiqueta"] for eje in opciones["ejes"]}
        filtros["ejes"] = st.multiselect(
            "Eje de variabilidad",
            list(eje_etiquetas),
            key=CLAVE_EJES,
            format_func=lambda clave: eje_etiquetas.get(clave, clave),
            help="Al elegir un eje se excluyen las trazas sin `escenario_id`: no se asocian por texto.",
        )

        base_etiquetas = {base["id"]: base["etiqueta"] for base in opciones["bases"]}
        filtros["bases"] = st.multiselect(
            "Caso base",
            list(base_etiquetas),
            key=CLAVE_BASES,
            format_func=lambda clave: base_etiquetas.get(clave, clave),
            help="Caso base del archivo de escenarios (V01…V06).",
        )

        st.divider()
        st.markdown("### Corpus")
        resumen = panel["resumen"]
        st.caption(
            f"**{resumen['trazas_corpus']}** trazas en "
            f"`{_ruta_corta(datos.RUTA_TRAZAS)}`"
        )
        st.caption(
            f"**{resumen['escenarios_totales'] or 0}** escenarios en "
            f"`{_ruta_corta(datos.RUTA_ESCENARIOS)}`"
        )
        st.caption(
            "La app relee el directorio en cada interacción: no hay caché que "
            "oculte trazas nuevas."
        )
        st.caption(panel["notas"]["cohorte"])
    return filtros


# --------------------------------------------------------------------------
# Secciones
# --------------------------------------------------------------------------
def _cabecera(panel: dict) -> None:
    """Título, alcance del corpus y estado de los filtros."""
    st.title("Observabilidad del agente TecnoApoyo")
    resumen = panel["resumen"]
    st.caption(
        f"{resumen['trazas_filtradas']} de {resumen['trazas_corpus']} trazas analizadas · "
        f"{resumen['trazas_etiquetadas'] or 0} contrastadas contra la etiqueta · "
        f"{resumen['hallazgos']} hallazgos priorizados · "
        f"definiciones de §1.3 de `informe/hallazgos_trazabilidad.md`"
    )
    excluidas = panel["excluidas"]
    if excluidas["total"]:
        motivos = [
            f"{excluidas['por_modo']} por modo",
            f"{excluidas['por_fecha']} por fecha",
            f"{excluidas['sin_fecha']} sin fecha",
            f"{excluidas['por_escenario']} por escenario",
            f"{excluidas['sin_escenario']} sin `escenario_id`",
        ]
        st.caption(
            f"Filtros activos: {excluidas['total']} trazas quedaron fuera "
            f"({', '.join(motivo for motivo in motivos if not motivo.startswith('0 '))})."
        )


def _aviso_vacio(panel: dict) -> None:
    """Estado «sin resultados»: qué filtros están activos y cómo ampliarlos."""
    excluidas = panel["excluidas"]
    if panel["resumen"]["trazas_corpus"] == 0:
        st.warning(
            f"No hay trazas en `{_ruta_corta(datos.RUTA_TRAZAS)}`. Ejecuta el "
            "agente o los escenarios (`python scripts/ejecutar_escenarios.py`) y "
            "recarga la página."
        )
        return
    st.warning(
        f"Ninguna de las {panel['resumen']['trazas_corpus']} trazas del corpus "
        f"pasa los filtros activos ({excluidas['por_modo']} por modo, "
        f"{excluidas['por_fecha']} por fecha, {excluidas['sin_fecha']} sin fecha "
        f"ubicable, {excluidas['por_escenario']} por escenario, "
        f"{excluidas['sin_escenario']} sin `escenario_id`). Ajusta los filtros o "
        "usa «Limpiar filtros» en la barra lateral."
    )


def _tarjetas(panel: dict) -> None:
    """Fila de tarjetas KPI con su definición y su cita en el informe."""
    kpis = panel["kpis"]
    for inicio in range(0, len(kpis), 4):
        columnas = st.columns(4)
        for columna, kpi in zip(columnas, kpis[inicio : inicio + 4]):
            with columna:
                st.metric(kpi["etiqueta"], kpi["texto"], border=True)
                st.caption(f"{kpi['definicion']} · *{kpi['fuente']}*")


def _seccion_latencia(panel: dict) -> None:
    """Distribución del turno, latencia por modo y por herramienta."""
    st.subheader("Latencia")
    st.warning(
        panel["notas"]["latencia"],
        title="La latencia de la corrida está intervenida",
        icon="⚠️",
    )

    if panel["latencia"]["valores"]:
        st.plotly_chart(_grafico_distribucion(panel), theme=None)
        st.caption(
            f"{len(panel['latencia']['valores'])} turnos con latencia medida. "
            "Percentiles por rango más cercano (sin interpolación); el eje arranca "
            "en 0 para no exagerar la forma de la distribución."
        )
    else:
        st.info(
            "Sin latencias medidas para los filtros activos: no hay distribución que graficar."
        )

    filas_modo = panel["latencia"]["por_modo"]
    if filas_modo:
        tabla = pd.DataFrame(
            [
                {
                    "Modo": fila["modo"],
                    "Consultas": fila["consultas"],
                    "Con error": fila["con_error"],
                    "% error": fila["tasa_error_texto"],
                    "p50": fila["p50_texto"],
                    "p95": fila["p95_texto"],
                    "máx.": fila["max_texto"],
                }
                for fila in filas_modo
            ]
        )
        st.dataframe(tabla, hide_index=True, width="stretch")
        st.caption(
            "El modo `reactivo` es la consola sin limitador y sirve de referencia; "
            "`planificado` incluye la espera de cuota. La tasa de error de cada "
            "fila es la de ese modo, no la global."
        )

    if panel["latencia"]["por_herramienta"]:
        st.markdown("**Latencia por herramienta**")
        st.plotly_chart(_grafico_latencia_herramientas(panel), theme=None)
        st.caption(
            "`duracion_seg` de cada paso. Una herramienta usada sin duración "
            "medida no se dibuja como 0 s: queda sin barra y su falta de medición "
            "se reporta en `patrones.herramientas_sin_medicion` del análisis."
        )
    else:
        st.info("Sin herramientas registradas para los filtros activos.")


def _seccion_errores(panel: dict) -> None:
    """Fallos por herramienta, tipos de error y línea de tiempo por día."""
    st.subheader("Errores y abstenciones")
    globales = panel["errores"]["global"]
    st.caption(
        f"{globales['con_error']} de {globales['consultas']} turnos con error "
        f"({globales['tasa_error_texto']}); {globales['abstenciones']} abstenciones "
        f"({globales['tasa_abstencion_texto']}). Un error de turno no es una "
        "decisión del agente y queda fuera de la precisión."
    )

    if globales["consultas"] == 0:
        st.info("Sin consultas para los filtros activos.")
        return

    if panel["errores"]["por_herramienta"]:
        st.markdown("**Tasa de fallo por herramienta**")
        st.plotly_chart(_grafico_fallos(panel), theme=None)
        st.caption(
            "La relación `fallos/usos` va junto a la tasa: un 100 % de una sola "
            "llamada no es un patrón."
        )

    if panel["errores"]["por_tipo"]:
        tabla = pd.DataFrame(
            [
                {"Tipo de error": fila["tipo"], "Turnos": fila["n"]}
                for fila in panel["errores"]["por_tipo"]
            ]
        )
        st.dataframe(tabla, hide_index=True, width="stretch")

    if panel["errores"]["por_dia"]:
        st.markdown("**Línea de tiempo por día**")
        st.plotly_chart(_grafico_por_dia(panel), theme=None)
        sin_fecha = panel["resumen"]["trazas_sin_fecha"]
        nota = (
            "Consultas, errores y abstenciones por día; el hover muestra los "
            "tokens y el p50 del día."
        )
        if sin_fecha:
            nota += (
                f" {sin_fecha} trazas sin `timestamp` ubicable quedan fuera de la "
                "línea de tiempo y se declaran arriba."
            )
        st.caption(nota)


def _seccion_precision(panel: dict) -> None:
    """Matriz de abstención frente a la etiqueta y sus tasas."""
    st.subheader("Precisión de abstención")
    st.caption(
        "Solo el cohorte con `escenario_id` existente y turno válido: una consulta "
        "de consola no puntúa contra la etiqueta."
    )
    matriz = panel["matriz"]
    if matriz["consultas_evaluadas"] == 0:
        st.info(
            "Sin consultas evaluables: no hay trazas del cohorte de escenarios con "
            "los filtros activos. La matriz necesita la etiqueta de cada variante."
        )
        return
    izquierda, derecha = st.columns([3, 2], gap="large")
    with izquierda:
        st.plotly_chart(_grafico_matriz(panel), theme=None)
    with derecha:
        st.metric("Exactitud", matriz["exactitud_texto"], border=True)
        st.metric(
            "Precisión de abstención", matriz["precision_abstencion_texto"], border=True
        )
        st.metric(
            "Recall de abstención", matriz["recall_abstencion_texto"], border=True
        )
        st.caption(
            f"{matriz['consultas_evaluadas']} consultas evaluables · "
            f"{matriz['abstenciones_injustificadas']} falsas abstenciones · "
            f"{matriz['respuestas_injustificadas']} respuestas injustificadas."
        )
    st.caption(
        f"{matriz['convencion']} Fuera del cohorte: "
        f"{matriz['no_evaluables'].get('error', 0)} por error de turno, "
        f"{matriz['no_evaluables'].get('sin_escenario', 0)} sin escenario, "
        f"{matriz['no_evaluables'].get('sin_etiqueta', 0)} sin etiqueta."
    )


def _seccion_variabilidad(panel: dict) -> None:
    """Tabla por eje de variación y consistencia por caso base."""
    st.subheader("Variabilidad de los datos de entrada")
    st.caption(
        "Cada eje estresa una forma distinta de escribir la misma consulta. El "
        "acierto compara el desenlace con la etiqueta de la variante; la latencia "
        "es la medida sobre las trazas de ese eje."
    )
    filas = panel["variabilidad"]
    if filas:
        tabla = pd.DataFrame(
            [
                {
                    "Eje": fila["etiqueta"],
                    "Consultas": fila["consultas"],
                    "Aciertos": "sin datos"
                    if fila["aciertos"] is None
                    else fila["aciertos"],
                    "Acierto": fila["tasa_texto"],
                    "Tasa de error": fila["tasa_error_texto"],
                    "Latencia p50": fila["latencia_p50_texto"],
                }
                for fila in filas
            ]
        )
        st.dataframe(tabla, hide_index=True, width="stretch")

    st.subheader("Consistencia por caso base")
    st.caption(
        "Acuerdo entre variantes equivalentes del mismo caso base (control, typo, "
        "ruido, paráfrasis, ambigüedad, incompleto). `fuera_de_dominio` cambia la "
        "intención y queda fuera del cálculo."
    )
    consistencia = panel["consistencia"]
    if consistencia["por_base"]:
        st.plotly_chart(_grafico_consistencia(panel), theme=None)
        sin_control = consistencia["bases_sin_control"]
        if sin_control:
            st.caption(
                "Bases sin un control válido del que comparar: "
                + ", ".join(sin_control)
                + "."
            )
        st.caption(
            f"Acuerdo global {consistencia['global']['tasa_acuerdo_texto']} sobre "
            f"{consistencia['global']['consultas_repetidas']} consultas repetidas en "
            f"{consistencia['global']['grupos_repetidos']} grupos."
        )
    else:
        st.info("Sin variantes equivalentes ejecutadas para los filtros activos.")

    if consistencia["divergentes"]:
        with st.expander(
            f"Variantes que cambian el desenlace de su control ({len(consistencia['divergentes'])})"
        ):
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Escenario": fila["escenario_id"],
                            "Eje": fila["variacion"],
                            "Desenlace": fila["desenlace"],
                            "Control": fila["desenlace_control"],
                            "trace_id": fila["trace_id"],
                        }
                        for fila in consistencia["divergentes"]
                    ]
                ),
                hide_index=True,
                width="stretch",
            )


def _seccion_hallazgos(panel: dict) -> None:
    """Tabla de hallazgos ordenada por severidad, con la banda coloreada."""
    st.subheader("Hallazgos priorizados")
    filas = panel["hallazgos"]
    st.caption(
        "Severidad = 10 × casos afectados + prioridad del tipo. No es una "
        "probabilidad: es un orden reproducible para priorizar. La evidencia son "
        "los `trace_id` de las trazas que sostienen el hallazgo."
    )
    if not filas:
        st.info(
            "El análisis no generó hallazgos para este subconjunto: no hay desvíos "
            "que reportar con la evidencia disponible."
        )
        return

    tabla = pd.DataFrame(
        [
            {
                "Severidad": fila["severidad"],
                "Banda": fila["banda"],
                "Categoría": fila["categoria_etiqueta"],
                "Hallazgo": fila["titulo"],
                "Detalle": fila["detalle"],
                "Evidencia": fila["evidencia"],
            }
            for fila in filas
        ]
    )
    colores = [fila["color"] for fila in filas]

    def _estilo(fila_estilizada):
        color = colores[fila_estilizada.name]
        return [
            f"color: {color}; font-weight: 600"
            if columna in ("Severidad", "Banda")
            else ""
            for columna in fila_estilizada.index
        ]

    st.dataframe(
        tabla.style.apply(_estilo, axis=1),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        f"{len(filas)} hallazgos. La lista completa con su evidencia está en "
        "`informe/hallazgos_trazabilidad.md` §3 y en "
        "`python scripts/analisis_trazas.py --formato json`."
    )


def _pie(panel: dict) -> None:
    """Método y definiciones, en un bloque plegable."""
    with st.expander("Método, definiciones y cómo reproducir estas cifras"):
        st.markdown(
            f"- **Métricas:** {panel['notas']['definiciones']}\n"
            f"- **Filtros:** {panel['notas']['filtros']}\n"
            "- **Reproducir los números:** `python scripts/analisis_trazas.py` "
            "genera el informe y el JSON del que sale esta página.\n"
            "- **Figuras del informe:** `python scripts/generar_figuras.py` "
            "escribe las mismas series en `informe/figuras/`."
        )
        for clave, texto in panel["definiciones"].items():
            st.markdown(f"**{clave}.** {texto}")


# --------------------------------------------------------------------------
# Entrada
# --------------------------------------------------------------------------
def main() -> None:
    """Compone la página: carga, filtros, panel y secciones."""
    st.set_page_config(
        page_title="TecnoApoyo · Observabilidad",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    try:
        escenarios = datos.cargar_escenarios()
    except (FileNotFoundError, ValueError) as error:
        st.error(f"No se pudo leer el archivo de escenarios: {error}")
        return

    trazas = datos.cargar_trazas()
    base = datos.construir_panel(trazas, escenarios)
    filtros = _barra_lateral(base["disponibles"], base)
    panel = datos.construir_panel(trazas, escenarios, filtros=filtros)

    _cabecera(panel)
    if panel["vacio"]:
        _aviso_vacio(panel)
    _tarjetas(panel)
    if panel["vacio"]:
        _pie(panel)
        return

    st.divider()
    _seccion_latencia(panel)
    st.divider()
    _seccion_errores(panel)
    st.divider()
    _seccion_precision(panel)
    st.divider()
    _seccion_variabilidad(panel)
    st.divider()
    _seccion_hallazgos(panel)
    _pie(panel)


if __name__ == "__main__":
    main()
