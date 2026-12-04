# -*- coding: utf-8 -*-
"""Capa de datos del dashboard de observabilidad del agente (IE4 / S3).

Este módulo es puro respecto de la interfaz: no importa `streamlit`, no pinta,
no imprime y no lee el reloj. Devuelve dicts con la forma que consumen la app
(`dashboard/app.py`) y el generador de figuras del informe
(`scripts/generar_figuras.py`), de modo que las dos salidas muestran los mismos
números y la paleta no se duplica.

Cinco decisiones sostienen el contrato:

  1. **Una sola fuente por métrica.** La latencia, los errores, los recursos y
     la consistencia se leen de `scripts.analisis_trazas.analizar()`, que a su
     vez delega en `src.metricas` —la misma función de `/stats`—. Este módulo no
     recalcula un percentil ni una tasa con otro criterio: si el dashboard y el
     informe discreparan, uno de los dos estaría publicado con números que nadie
     puede reproducir. Lo único que se agrega encima son series de presentación
     (la distribución de latencias, el conteo por día) y etiquetas legibles.
  2. **Lo no medido no es cero.** Un `None` del análisis se muestra como «sin
     datos», nunca como `0` ni como una barra vacía. Un corpus vacío no produce
     un 0 % de error: produce ocho tarjetas «sin datos» y una vista que declara
     el vacío.
  3. **Los filtros se aplican antes de analizar.** El panel analiza el
     subconjunto filtrado, no descarta filas después de agregar: una tasa de
     error de un modo calculada sobre el corpus completo y mostrada bajo el
     filtro de ese modo sería un número falso. Cada traza excluida se cuenta en
     `excluidas` con su motivo, así que la aritmética cuadra
     (`analizadas + excluidas = corpus`) y el usuario ve por qué cambió el
     denominador.
  4. **Determinismo.** No hay marcas de tiempo en la salida, los valores de la
     distribución se devuelven ordenados, las series se ordenan por su clave y
     los empates se resuelven por nombre. Dos ejecuciones sobre el mismo corpus
     devuelven el mismo dict sin importar en qué orden llegaron las trazas.
  5. **El cohorte se declara.** Precisión y consistencia solo miran trazas con
     un `escenario_id` que existe en `evaluation/escenarios_variabilidad.json`,
     igual que el análisis de T2. Un filtro por eje o por caso base deja fuera,
     y cuenta, toda traza sin escenario: asociarla por el texto de la pregunta
     la metería en el cohorte sin haber ejecutado el escenario.

Formas principales:

  - `opciones_de_filtro(trazas, escenarios)` -> `{modos, ejes, bases, desde,
    hasta}`, las opciones de la barra lateral calculadas sobre el corpus
    completo (no sobre el filtro activo, que se cerraría a sí mismo).
  - `filtrar_trazas(trazas, filtros, escenarios)` -> `(filtradas, excluidas)`.
  - `construir_panel(trazas, escenarios, filtros, analisis)` -> la vista
    completa: `resumen`, `filtros`, `disponibles`, `excluidas`, `kpis`,
    `latencia`, `errores`, `recursos`, `matriz`, `variabilidad`,
    `consistencia`, `hallazgos`, `definiciones`, `notas`.
  - `histograma(valores, cubetas)` -> cubetas de igual ancho sobre `[0, máx]`.

`cargar_trazas` y `cargar_escenarios` son las dos únicas funciones que leen
disco, y solo delegan en `src.metricas` y en `scripts.analisis_trazas`.
"""

import math
import sys
from datetime import date
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from scripts import analisis_trazas  # noqa: E402 - requiere el sys.path de arriba
from src import config, metricas  # noqa: E402 - módulos puros

# Rutas por defecto que la app muestra y que `cargar_*` usa cuando no se le pasa
# otra: el directorio de trazas de `config` y el archivo versionado de escenarios
# que lee el análisis de T2.
RUTA_TRAZAS = config.RUTA_TRAZAS
RUTA_ESCENARIOS = analisis_trazas.RUTA_ESCENARIOS

# Texto único para «no hay medición». Se usa en las tarjetas, en las tablas y en
# las figuras: un `0` en su lugar se leería como una medición.
SIN_DATOS = "sin datos"

# Cubetas de la distribución de latencia. Doce es el compromiso entre resolución
# y legibilidad en un ancho de 1280 px; el número vive aquí para que la app y la
# figura del informe no dibujen histogramas distintos del mismo corpus.
CUBETAS_LATENCIA = 12

# Claves de las tarjetas de KPI, en el orden en que se muestran. Es el orden del
# enunciado (precisión, latencia, errores, recursos, consistencia) y forma parte
# del contrato: la fila de tarjetas no se reordena sola entre ejecuciones.
CLAVES_KPI = (
    "exactitud",
    "precision_abstencion",
    "latencia_p50",
    "latencia_p95",
    "tasa_error",
    "tokens_promedio",
    "pasos_promedio",
    "consistencia",
)

ETIQUETAS_KPI = {
    "exactitud": "Exactitud",
    "precision_abstencion": "Precisión de abstención",
    "latencia_p50": "Latencia p50 del turno",
    "latencia_p95": "Latencia p95 del turno",
    "tasa_error": "Tasa de errores",
    "tokens_promedio": "Tokens por turno",
    "pasos_promedio": "Pasos por turno",
    "consistencia": "Acuerdo entre variantes",
}

# Definiciones de §1.3 de `informe/hallazgos_trazabilidad.md`, abreviadas para
# una tarjeta. No son una segunda definición: son la misma, con las palabras
# justas para que la tarjeta se lea sin abrir el informe.
FUENTE_KPI = "§1.3 · informe/hallazgos_trazabilidad.md"

DEFINICIONES_KPI = {
    "exactitud": (
        "Decisiones correctas (VP + VN) sobre las consultas evaluables del "
        "cohorte. Una traza con error de turno no es una decisión y queda fuera."
    ),
    "precision_abstencion": (
        "VP / (VP + FP): de las veces que se abstuvo, cuántas debía abstenerse. "
        "FP es una falsa abstención."
    ),
    "latencia_p50": (
        "Percentil 50 por rango más cercano (sin interpolación) sobre "
        "`latencia_seg` del turno."
    ),
    "latencia_p95": (
        "Percentil 95 por rango más cercano: la cola del turno, lo que un "
        "usuario esperaría en el peor 5 % de los casos."
    ),
    "tasa_error": (
        "Trazas con error de turno o de algún paso sobre el total, con el mismo "
        "predicado que `/stats`."
    ),
    "tokens_promedio": (
        "Tokens del proveedor por turno (`tokens_total` o `tokens`); es el "
        "consumo registrado, no una estimación."
    ),
    "pasos_promedio": (
        "Pasos de herramienta por turno. Una traza sin pasos cuenta 0 pasos: ahí "
        "el cero es una medición, no un dato faltante."
    ),
    "consistencia": (
        "Proporción de variantes equivalentes cuyo desenlace coincide con el "
        "mayoritario de su caso base; solo entra el cohorte con `escenario_id`."
    ),
}

# Paleta única para la app y para las figuras. Contraste sobre fondo blanco:
# el texto y las líneas se leen tanto en pantalla como impresos en el informe.
PALETA = {
    "primario": "#1f4e79",
    "secundario": "#2e75b6",
    "alerta": "#c00000",
    "advertencia": "#c55a11",
    "exito": "#2e7d32",
    "neutro": "#5a6570",
    "grilla": "#d9dee3",
    "fondo": "#ffffff",
}

# Bandas de severidad para la tabla de hallazgos. Es un corte de presentación
# sobre `severidad = 10 * casos + prioridad` (nunca una probabilidad): por
# encima de 60 hay al menos seis casos afectados, y por debajo de 30 el hallazgo
# afecta a uno o dos.
BANDAS_SEVERIDAD = (("alta", 60), ("media", 30), ("baja", 0))

COLOR_BANDA = {
    "alta": PALETA["alerta"],
    "media": PALETA["advertencia"],
    "baja": PALETA["neutro"],
}

ETIQUETAS_CATEGORIA = {
    analisis_trazas.CATEGORIA_FALLA: "Punto de falla",
    analisis_trazas.CATEGORIA_CUELLO: "Cuello de botella",
    analisis_trazas.CATEGORIA_MEJORA: "Mejora",
}

# Etiquetas legibles de los ejes de variabilidad. Se conservan las palabras del
# archivo de escenarios para que la tabla se pueda cruzar con él.
ETIQUETAS_EJE = {
    "control": "Control · consulta original",
    "typo": "Typo · erratas y tildes omitidas",
    "ruido": "Ruido · relleno conversacional",
    "parafrasis": "Paráfrasis · misma intención, otras palabras",
    "ambiguedad": "Ambigüedad · referencia vaga",
    "fuera_de_dominio": "Fuera de dominio · mención no cubierta",
    "incompleto": "Incompleto · falta un dato o un calificador",
}

# Etiquetas de la leyenda de celdas (VP, FP, FN, VN). No es el orden de la
# grilla: la grilla se arma con `ORDEN_MATRIZ`, porque FP y FN no ocupan el
# mismo lugar en la leyenda que en la matriz.
ETIQUETAS_MATRIZ = (
    ("vp", "VP · se abstuvo y debía"),
    ("fp", "FP · falsa abstención"),
    ("fn", "FN · respuesta injustificada"),
    ("vn", "VN · respondió y debía"),
)

# Convención de la matriz de abstención, la misma de `scripts.analisis_trazas`:
# la clase positiva es la abstención (VP = se abstuvo y debía; FP = falsa
# abstención; FN = respuesta injustificada; VN = respondió y debía). Las filas
# son la etiqueta esperada —qué pedía el corpus— y las columnas, la decisión
# observada en la traza:
#
#                            se abstuvo   respondió
#     etiqueta: no responde        VP         FN
#     etiqueta: responde           FP         VN
#
# FP es una abstención de más (columna de abstención, fila de respuesta
# esperada) y FN una respuesta de más: intercambiarlos convierte «falsa
# abstención» en «respuesta injustificada» y publica el hallazgo contrario.
# Esta es la única definición: la app y la figura del informe consumen
# `valores`/`claves` de aquí en vez de armar su propia grilla.
ETIQUETAS_FILAS_MATRIZ = ("Etiqueta: no responde", "Etiqueta: responde")
ETIQUETAS_COLUMNAS_MATRIZ = ("Se abstuvo", "Respondió")
ORDEN_MATRIZ = (("vp", "fn"), ("fp", "vn"))

CONVENCION_MATRIZ = (
    "Filas: la etiqueta esperada del escenario (qué debía hacer el agente). "
    "Columnas: la decisión observada en la traza. La clase positiva es la "
    "abstención: VP = se abstuvo y debía; FN = respondió cuando debía "
    "abstenerse; FP = se abstuvo sin que la etiqueta lo pidiera; VN = respondió "
    "y debía."
)

NOTAS = {
    "latencia": (
        "La latencia de la corrida de escenarios no es la latencia del agente: "
        "el limitador de cuota (`--solicitudes-por-minuto 2`) impuso unos 60 s "
        "de espera por turno, así que el modo planificado mide el limitador. La "
        "referencia honesta es el modo reactivo (consola, sin limitador). Es la "
        "limitación §4 del informe de trazabilidad."
    ),
    "definiciones": (
        "Las definiciones de cada métrica son las de §1.3 de "
        "`informe/hallazgos_trazabilidad.md`, y los números los calcula "
        "`scripts/analisis_trazas.py` delegando en `src/metricas.py` (la misma "
        "función de `/stats`)."
    ),
    "cohorte": (
        "Precisión y consistencia solo miran trazas que declaran un "
        "`escenario_id` existente y tienen turno válido; las consultas de "
        "consola quedan fuera de esos cohortes y suman únicamente a latencia, "
        "errores y recursos."
    ),
    "filtros": (
        "Un filtro de eje o de caso base excluye las trazas sin `escenario_id`: "
        "no se asocian por el texto de la pregunta, porque una consulta escrita "
        "a mano no es una muestra del escenario."
    ),
}


# --------------------------------------------------------------------------
# Lectura (las únicas funciones que tocan disco)
# --------------------------------------------------------------------------
def cargar_trazas(ruta: Path | None = None) -> list[dict]:
    """Todas las trazas del directorio, en orden cronológico de archivo.

    Delega en `src.metricas.cargar_trazas` (y esta en `observabilidad`): el
    directorio completo y no las últimas N, porque un agregado sobre un
    subconjunto cambiaría el denominador en silencio. Un directorio inexistente
    devuelve `[]`.
    """
    return metricas.cargar_trazas(ruta)


def cargar_escenarios(ruta: Path | None = None) -> dict:
    """Archivo de escenarios de variabilidad; sin `ruta`, el versionado.

    Delega en `scripts.analisis_trazas.cargar_escenarios`, que es la misma
    lectura que usa el análisis de T2. Un archivo ausente o inválido levanta la
    excepción de esa función: el dashboard no puede inventar el cohorte.
    """
    return analisis_trazas.cargar_escenarios(ruta)


# --------------------------------------------------------------------------
# Formato de números
# --------------------------------------------------------------------------
def _numero(valor: Any) -> float | None:
    """Medición numérica finita, o `None` cuando no hay medición que mostrar.

    Es el mismo criterio que `src.metricas`: un `True` accidental no es un 1,
    un texto no es cero y un `NaN` o un infinito no es una duración.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    numero = float(valor)
    return numero if math.isfinite(numero) else None


def formatear_tasa(valor: Any, decimales: int = 2) -> str:
    """Proporción como porcentaje con punto decimal, o «sin datos».

    El separador decimal es el punto para no discrepar del informe, que publica
    `76.19 %`; el separador de miles de `formatear_numero` es la coma.
    """
    numero = _numero(valor)
    if numero is None:
        return SIN_DATOS
    return f"{numero * 100:.{decimales}f} %"


def formatear_segundos(valor: Any, decimales: int = 3) -> str:
    """Segundos con milisegundos, o «sin datos»."""
    numero = _numero(valor)
    if numero is None:
        return SIN_DATOS
    return f"{numero:.{decimales}f} s"


def formatear_numero(valor: Any, decimales: int = 2) -> str:
    """Número con separador de miles, o «sin datos»."""
    numero = _numero(valor)
    if numero is None:
        return SIN_DATOS
    return f"{numero:,.{decimales}f}"


def formatear_entero(valor: Any) -> str:
    """Entero con separador de miles, o «sin datos»."""
    numero = _numero(valor)
    if numero is None:
        return SIN_DATOS
    return f"{int(numero):,}"


# --------------------------------------------------------------------------
# Lectura de campos de la traza
# --------------------------------------------------------------------------
def _modo_de(traza: dict) -> str:
    """Modo declarado del turno; `desconocido` si no lo trae.

    Es el mismo criterio de `src.metricas._modo_de` y de `resumen_stats`: una
    traza sin modo cae en `desconocido` en vez de desaparecer del total.
    """
    return str(traza.get("modo") or "").strip().lower() or "desconocido"


def _fecha_de(traza: dict) -> str | None:
    """Fecha ISO (`YYYY-MM-DD`) del `timestamp`, o `None` si no es ubicable.

    Se compara como texto porque el ISO ordena lexicográficamente igual que
    cronológicamente. Una traza sin `timestamp`, con un valor no textual o con
    un prefijo que no es una fecha no se puede ubicar: se declara en
    `excluidas.sin_fecha` en vez de adivinar el día.
    """
    valor = traza.get("timestamp")
    if not isinstance(valor, str) or len(valor) < 10:
        return None
    try:
        return date.fromisoformat(valor[:10]).isoformat()
    except ValueError:
        return None


def latencias_de(trazas: list[dict] | None) -> list[float]:
    """Latencias medidas del turno, ordenadas de menor a mayor.

    Solo valores numéricos finitos: una traza sin `latencia_seg` o con `NaN` no
    aporta una muestra, igual que en `src.metricas`. Devolverlas ordenadas hace
    que la distribución de dos ejecuciones sobre el mismo corpus coincida.
    """
    valores = sorted(
        numero
        for numero in (_numero(traza.get("latencia_seg")) for traza in trazas or [])
        if numero is not None
    )
    return valores


# --------------------------------------------------------------------------
# Series de presentación
# --------------------------------------------------------------------------
def histograma(valores: list[float], cubetas: int = CUBETAS_LATENCIA) -> list[dict]:
    """Cubetas de igual ancho sobre `[0, máximo]`, con el conteo de cada una.

    Devuelve `[{"desde", "hasta", "n"}]` con `cubetas` entradas (la última
    incluye el máximo). El eje arranca en 0 a propósito: una latencia no es
    negativa y recortar el origen exageraría la forma de la distribución cuando
    el corpus mezcla turnos de 2 s con turnos de 60 s.

    Sin valores devuelve `[]`. Si el máximo no es positivo, todo el corpus cae
    en una sola cubeta `[mín, máx]` en vez de dividir por cero.
    """
    datos_numeros = sorted(float(valor) for valor in valores)
    if not datos_numeros:
        return []
    maximo, minimo = datos_numeros[-1], datos_numeros[0]
    tope = max(1, int(cubetas))
    if maximo <= 0:
        return [
            {
                "desde": round(minimo, 6),
                "hasta": round(maximo, 6),
                "n": len(datos_numeros),
            }
        ]
    ancho = maximo / tope
    conteos = [0] * tope
    for valor in datos_numeros:
        posicion = min(tope - 1, max(0, int(valor / ancho)))
        conteos[posicion] += 1
    return [
        {
            "desde": round(indice * ancho, 6),
            "hasta": round((indice + 1) * ancho, 6),
            "n": conteos[indice],
        }
        for indice in range(tope)
    ]


def _filas_por_herramienta(analisis: dict) -> list[dict]:
    """Latencia y fallos por herramienta, de mayor p95 a menor.

    El empate se resuelve por nombre y las herramientas sin medición van al
    final: una herramienta usada pero nunca medida es una brecha de
    instrumentación, no la más rápida del gráfico.
    """
    latencias = (analisis.get("latencia") or {}).get("por_herramienta") or {}
    errores = (analisis.get("errores") or {}).get("por_herramienta") or {}
    filas = []
    for nombre in sorted(set(latencias) | set(errores)):
        resumen = latencias.get(nombre) or {}
        conteo = errores.get(nombre) or {}
        filas.append(
            {
                "herramienta": nombre,
                "n": resumen.get("n", 0),
                "p50": _numero(resumen.get("p50")),
                "p95": _numero(resumen.get("p95")),
                "p99": _numero(resumen.get("p99")),
                "p50_texto": formatear_segundos(resumen.get("p50")),
                "p95_texto": formatear_segundos(resumen.get("p95")),
                "p99_texto": formatear_segundos(resumen.get("p99")),
                "usos": conteo.get("usos", 0),
                "fallos": conteo.get("fallos", 0),
                "tasa_fallo": _numero(conteo.get("tasa_fallo")),
                "tasa_fallo_texto": formatear_tasa(conteo.get("tasa_fallo")),
            }
        )
    filas.sort(
        key=lambda fila: (
            fila["p95"] is None,
            -(fila["p95"] or 0.0),
            fila["herramienta"],
        )
    )
    return filas


def _filas_fallos(analisis: dict) -> list[dict]:
    """Tasa de fallo por herramienta, de mayor a menor; empate por nombre."""
    errores = (analisis.get("errores") or {}).get("por_herramienta") or {}
    filas = [
        {
            "herramienta": nombre,
            "usos": (conteo or {}).get("usos", 0),
            "fallos": (conteo or {}).get("fallos", 0),
            "tasa_fallo": _numero((conteo or {}).get("tasa_fallo")),
            "tasa_fallo_texto": formatear_tasa((conteo or {}).get("tasa_fallo")),
        }
        for nombre, conteo in errores.items()
    ]
    filas.sort(key=lambda fila: (-(fila["tasa_fallo"] or 0.0), fila["herramienta"]))
    return filas


def _filas_por_modo(analisis: dict, trazas: list[dict]) -> list[dict]:
    """Latencia p50/p95 y tasa de error por modo, con el modo desconocido incluido.

    La latencia viene del análisis (que ya agrupa por modo) y la tasa de error
    se calcula con `metricas.errores` sobre las trazas de ese modo: el análisis
    de T2 no desagrega errores por modo, y publicar la tasa global en cada fila
    sería atribuir a un modo el error de otro.
    """
    latencias = (analisis.get("latencia") or {}).get("por_modo") or {}
    grupos: dict[str, list[dict]] = {}
    for traza in trazas:
        grupos.setdefault(_modo_de(traza), []).append(traza)
    filas = []
    for modo, resumen in latencias.items():
        if not isinstance(resumen, dict):
            continue
        conteo = metricas.errores(grupos.get(modo) or [])
        filas.append(
            {
                "modo": modo,
                "n": resumen.get("n", 0),
                "p50": _numero(resumen.get("p50")),
                "p95": _numero(resumen.get("p95")),
                "p50_texto": formatear_segundos(resumen.get("p50")),
                "p95_texto": formatear_segundos(resumen.get("p95")),
                "max": _numero(resumen.get("max")),
                "max_texto": formatear_segundos(resumen.get("max")),
                "consultas": conteo.get("consultas", 0),
                "con_error": conteo.get("con_error", 0),
                "tasa_error": _numero(conteo.get("tasa_error")),
                "tasa_error_texto": formatear_tasa(conteo.get("tasa_error")),
            }
        )
    filas.sort(key=lambda fila: (-(fila["p95"] or 0.0), fila["modo"]))
    return filas


def _serie_por_dia(trazas: list[dict]) -> list[dict]:
    """Consultas, errores, abstenciones, tokens y p50 por día, ordenado.

    Las trazas sin `timestamp` ubicable no entran a la serie: no hay día donde
    ponerlas. Se declaran en `resumen.trazas_sin_fecha`.
    """
    grupos: dict[str, list[dict]] = {}
    for traza in trazas:
        fecha = _fecha_de(traza)
        if fecha is None:
            continue
        grupos.setdefault(fecha, []).append(traza)
    filas = []
    for fecha in sorted(grupos):
        grupo = grupos[fecha]
        conteo = metricas.errores(grupo)
        recursos = metricas.recursos(grupo)
        estadisticas = metricas.estadisticas_de_latencia(latencias_de(grupo))
        filas.append(
            {
                "fecha": fecha,
                "consultas": len(grupo),
                "con_error": conteo["con_error"],
                "abstenciones": conteo["abstenciones"],
                "tokens": recursos["tokens_total"],
                "p50": _numero(estadisticas["p50"]),
                "p50_texto": formatear_segundos(estadisticas["p50"]),
            }
        )
    return filas


def _filas_por_tipo_de_error(analisis: dict) -> list[dict]:
    """Tipos de error de turno, de más a menos frecuentes; empate por nombre."""
    tipos = ((analisis.get("patrones") or {}).get("errores_por_tipo")) or {}
    filas = [
        {"tipo": tipo, "n": int((conteo or {}).get("n", 0))}
        for tipo, conteo in tipos.items()
    ]
    filas.sort(key=lambda fila: (-fila["n"], fila["tipo"]))
    return filas


# --------------------------------------------------------------------------
# Escenarios y filtros
# --------------------------------------------------------------------------
def _indice_de_escenarios(escenarios: dict | None) -> dict[str, dict]:
    """Escenarios indexados por `id`; `{}` si el archivo falta o está vacío."""
    if not escenarios:
        return {}
    return analisis_trazas.indice_de_escenarios(escenarios)


def _lista(valor: Any) -> list[str]:
    """Lista de textos no vacíos y ordenada, a partir de `None`, texto o lista."""
    if valor is None:
        return []
    if isinstance(valor, str):
        candidatos = [valor]
    else:
        try:
            candidatos = list(valor)
        except TypeError:
            return []
    return sorted({str(item).strip() for item in candidatos if str(item).strip()})


def _fecha_larga(valor: Any) -> str | None:
    """Fecha ISO de un `date`, un `datetime` o un texto; `None` si no hay filtro."""
    if valor is None:
        return None
    if isinstance(valor, date):
        return valor.isoformat()
    texto = str(valor).strip()
    return texto[:10] if texto else None


def normalizar_filtros(filtros: dict | None = None) -> dict:
    """Filtros con una forma única: fechas ISO o `None` y listas ordenadas.

    No valida contra las opciones disponibles: un filtro que no coincide con
    nada se reporta como un panel vacío con su cuenta de exclusiones, que es más
    honesto que borrarlo en silencio. No muta el dict recibido.
    """
    recibidos = dict(filtros or {})
    normalizados = {
        "desde": _fecha_larga(recibidos.get("desde")),
        "hasta": _fecha_larga(recibidos.get("hasta")),
        "modos": _lista(recibidos.get("modos")),
        "ejes": _lista(recibidos.get("ejes")),
        "bases": _lista(recibidos.get("bases")),
    }
    normalizados["activos"] = any(
        normalizados[clave] for clave in ("desde", "hasta", "modos", "ejes", "bases")
    )
    return normalizados


def opciones_de_filtro(
    trazas: list[dict] | None, escenarios: dict | None = None
) -> dict:
    """Opciones de la barra lateral, calculadas sobre el corpus completo.

    Se calculan sobre todo el corpus y no sobre el filtro activo: si las
    opciones se derivaran del resultado, elegir un modo dejaría ese modo como
    única opción y el usuario no podría ampliar el filtro. Los ejes y los casos
    base salen del archivo de escenarios (existen aunque todavía no tengan
    trazas) y los modos y las fechas, de las trazas.

    Devuelve `{modos, ejes, bases, desde, hasta}`: `modos` es una lista de
    textos, `ejes` y `bases` son listas de `{clave, etiqueta}` / `{id, etiqueta}`
    y `desde`/`hasta` son las fechas ISO extremas o `None`.
    """
    lista = [traza for traza in (trazas or []) if isinstance(traza, dict)]
    modos = sorted({_modo_de(traza) for traza in lista})
    fechas = sorted(
        fecha for fecha in (_fecha_de(traza) for traza in lista) if fecha is not None
    )
    return {
        "modos": modos,
        "ejes": _ejes_disponibles(escenarios),
        "bases": _bases_disponibles(escenarios),
        "desde": fechas[0] if fechas else None,
        "hasta": fechas[-1] if fechas else None,
    }


def _ejes_disponibles(escenarios: dict | None) -> list[dict]:
    """Ejes declarados por el archivo, en el orden canónico de `analisis_trazas`."""
    vistos = {
        str(plano.get("variacion"))
        for plano in analisis_trazas.escenarios_planos(escenarios or {})
        if plano.get("variacion")
    }
    orden = [eje for eje in analisis_trazas.EJES_VARIACION if eje in vistos]
    orden.extend(sorted(vistos - set(orden)))
    return [{"clave": eje, "etiqueta": ETIQUETAS_EJE.get(eje, eje)} for eje in orden]


def _bases_disponibles(escenarios: dict | None) -> list[dict]:
    """Casos base del archivo, en el orden en que están declarados."""
    bases = []
    for caso in (escenarios or {}).get("escenarios_base") or []:
        if not isinstance(caso, dict):
            continue
        id_base = str(caso.get("id") or "").strip()
        if not id_base:
            continue
        consulta = str(caso.get("consulta_original") or "").strip()
        bases.append(
            {
                "id": id_base,
                "etiqueta": f"{id_base} · {consulta}" if consulta else id_base,
            }
        )
    return bases


def filtrar_trazas(
    trazadas: list[dict] | None,
    filtros: dict | None = None,
    escenarios: dict | None = None,
) -> tuple[list[dict], dict]:
    """Trazas que pasan los filtros y conteo de las que quedan fuera, por motivo.

    El orden de evaluación es fijo (modo, fecha, escenario) para que una misma
    traza caiga siempre en el mismo motivo y el conteo sea reproducible. Las
    cuentas cuadran: `len(filtradas) + excluidas["total"]` es el total recibido.
    """
    lista = [traza for traza in (trazadas or []) if isinstance(traza, dict)]
    normalizados = normalizar_filtros(filtros)
    indice = _indice_de_escenarios(escenarios)
    excluidas = {
        "por_modo": 0,
        "por_fecha": 0,
        "sin_fecha": 0,
        "por_escenario": 0,
        "sin_escenario": 0,
        "total": 0,
    }
    vigentes: list[dict] = []
    for traza in lista:
        if normalizados["modos"] and _modo_de(traza) not in normalizados["modos"]:
            excluidas["por_modo"] += 1
            continue
        if normalizados["desde"] or normalizados["hasta"]:
            fecha = _fecha_de(traza)
            if fecha is None:
                excluidas["sin_fecha"] += 1
                continue
            if normalizados["desde"] and fecha < normalizados["desde"]:
                excluidas["por_fecha"] += 1
                continue
            if normalizados["hasta"] and fecha > normalizados["hasta"]:
                excluidas["por_fecha"] += 1
                continue
        if normalizados["ejes"] or normalizados["bases"]:
            identificador = traza.get("escenario_id")
            plano = (
                indice.get(str(identificador).strip())
                if isinstance(identificador, str)
                else None
            )
            if plano is None:
                excluidas["sin_escenario"] += 1
                continue
            if (
                normalizados["bases"]
                and str(plano.get("id_base")) not in normalizados["bases"]
            ):
                excluidas["por_escenario"] += 1
                continue
            if (
                normalizados["ejes"]
                and str(plano.get("variacion")) not in normalizados["ejes"]
            ):
                excluidas["por_escenario"] += 1
                continue
        vigentes.append(traza)
    excluidas["total"] = len(lista) - len(vigentes)
    return vigentes, excluidas


# --------------------------------------------------------------------------
# Tarjetas, matriz y tablas
# --------------------------------------------------------------------------
def _kpis(analisis: dict) -> list[dict]:
    """Ocho tarjetas con su valor, su texto y la definición citada del informe."""
    precision = analisis.get("precision") or {}
    latencia = (analisis.get("latencia") or {}).get("general") or {}
    errores = analisis.get("errores") or {}
    recursos = analisis.get("recursos") or {}
    consistencia = (analisis.get("consistencia") or {}).get("global") or {}
    fuentes = (
        ("exactitud", precision.get("exactitud"), formatear_tasa),
        ("precision_abstencion", precision.get("precision_abstencion"), formatear_tasa),
        ("latencia_p50", latencia.get("p50"), formatear_segundos),
        ("latencia_p95", latencia.get("p95"), formatear_segundos),
        ("tasa_error", errores.get("tasa_error"), formatear_tasa),
        ("tokens_promedio", recursos.get("tokens_promedio"), formatear_numero),
        ("pasos_promedio", recursos.get("pasos_promedio"), formatear_numero),
        ("consistencia", consistencia.get("tasa_acuerdo"), formatear_tasa),
    )
    tarjetas = []
    for clave, valor, formateador in fuentes:
        numero = _numero(valor)
        tarjetas.append(
            {
                "clave": clave,
                "etiqueta": ETIQUETAS_KPI[clave],
                "valor": numero,
                "texto": formateador(numero),
                "estado": "medido" if numero is not None else "sin_datos",
                "definicion": DEFINICIONES_KPI[clave],
                "fuente": FUENTE_KPI,
            }
        )
    return tarjetas


def _matriz(analisis: dict) -> dict:
    """Matriz de abstención con su grilla, sus celdas y sus tasas.

    `valores` es la grilla 2×2 en el orden de `ORDEN_MATRIZ`: filas = etiqueta
    esperada, columnas = decisión observada, de modo que
    `valores[0] == [VP, FN]` y `valores[1] == [FP, VN]`. `claves` trae la misma
    disposición con los nombres de cada celda, para que un renderer no tenga que
    decidir dónde va un FP: la app y la figura del informe iteran esta
    estructura. `celdas` conserva la lista plana para una leyenda; su orden no
    es el de la grilla.
    """
    precision = analisis.get("precision") or {}
    celdas = precision.get("matriz") or {}
    matriz = {
        clave: int(celdas.get(clave, 0) or 0) for clave in ("vp", "fp", "fn", "vn")
    }
    return {
        "matriz": matriz,
        "valores": [[matriz[clave] for clave in fila] for fila in ORDEN_MATRIZ],
        "claves": [[clave for clave in fila] for fila in ORDEN_MATRIZ],
        "etiquetas_filas": list(ETIQUETAS_FILAS_MATRIZ),
        "etiquetas_columnas": list(ETIQUETAS_COLUMNAS_MATRIZ),
        "convencion": CONVENCION_MATRIZ,
        "celdas": [
            {"clave": clave, "etiqueta": etiqueta, "n": matriz[clave]}
            for clave, etiqueta in ETIQUETAS_MATRIZ
        ],
        "consultas_evaluadas": precision.get("consultas_evaluadas", 0),
        "no_evaluables": dict(precision.get("no_evaluables") or {}),
        "exactitud": _numero(precision.get("exactitud")),
        "exactitud_texto": formatear_tasa(precision.get("exactitud")),
        "precision_abstencion": _numero(precision.get("precision_abstencion")),
        "precision_abstencion_texto": formatear_tasa(
            precision.get("precision_abstencion")
        ),
        "recall_abstencion": _numero(precision.get("recall_abstencion")),
        "recall_abstencion_texto": formatear_tasa(precision.get("recall_abstencion")),
        "abstenciones_injustificadas": int(
            (precision.get("abstenciones_injustificadas") or {}).get("n", 0)
        ),
        "respuestas_injustificadas": int(
            (precision.get("respuestas_injustificadas") or {}).get("n", 0)
        ),
    }


def _tabla_variabilidad(
    analisis: dict, trazas: list[dict], escenarios: dict | None
) -> list[dict]:
    """Tabla por eje de variación: acierto contra la etiqueta y latencia medida.

    El eje existe aunque no tenga trazas (se declara en el archivo): su tasa
    queda en «sin datos» en vez de desaparecer de la tabla y dar la impresión de
    que la variabilidad se midió toda.
    """
    por_variacion = (analisis.get("precision") or {}).get("por_variacion") or {}
    indice = _indice_de_escenarios(escenarios)
    grupos: dict[str, list[dict]] = {}
    for traza in trazas:
        identificador = traza.get("escenario_id")
        plano = (
            indice.get(str(identificador).strip())
            if isinstance(identificador, str)
            else None
        )
        if plano is None:
            continue
        grupos.setdefault(str(plano.get("variacion")), []).append(traza)
    filas = []
    for eje in _ejes_disponibles(escenarios):
        clave = eje["clave"]
        calculado = por_variacion.get(clave) or {}
        grupo = grupos.get(clave) or []
        conteo = metricas.errores(grupo) if grupo else {}
        latencias = latencias_de(grupo)
        estadisticas = metricas.estadisticas_de_latencia(latencias)
        filas.append(
            {
                "eje": clave,
                "etiqueta": eje["etiqueta"],
                "consultas": calculado.get("n", len(grupo)),
                "aciertos": calculado.get("aciertos"),
                "tasa": _numero(calculado.get("tasa")),
                "tasa_texto": formatear_tasa(calculado.get("tasa")),
                "tasa_error": _numero(conteo.get("tasa_error")),
                "tasa_error_texto": formatear_tasa(conteo.get("tasa_error")),
                "latencia_p50": _numero(estadisticas["p50"]),
                "latencia_p50_texto": formatear_segundos(estadisticas["p50"]),
                "n_latencia": estadisticas["n"],
            }
        )
    return filas


def _tabla_consistencia(analisis: dict) -> dict:
    """Acuerdo por caso base y variantes que cambian el desenlace de su control."""
    consistencia = analisis.get("consistencia") or {}
    por_base = consistencia.get("por_base") or {}
    globales = consistencia.get("global") or {}
    filas = []
    for base in sorted(por_base):
        datos_base = por_base[base] or {}
        filas.append(
            {
                "base": base,
                "consultas": datos_base.get("consultas", 0),
                "variantes": datos_base.get("variantes"),
                "variantes_equivalentes": datos_base.get("variantes_equivalentes"),
                "desenlace_mayoritario": datos_base.get("desenlace_mayoritario"),
                "tasa_acuerdo": _numero(datos_base.get("tasa_acuerdo")),
                "tasa_acuerdo_texto": formatear_tasa(datos_base.get("tasa_acuerdo")),
                "tasa_acuerdo_sin_error_de_turno": _numero(
                    datos_base.get("tasa_acuerdo_sin_error_de_turno")
                ),
                "tasa_acuerdo_sin_error_texto": formatear_tasa(
                    datos_base.get("tasa_acuerdo_sin_error_de_turno")
                ),
                "latencia_media_seg": _numero(datos_base.get("latencia_media_seg")),
                "latencia_media_texto": formatear_segundos(
                    datos_base.get("latencia_media_seg")
                ),
            }
        )
    divergentes = [
        {
            "escenario_id": str(item.get("escenario_id")),
            "variacion": str(item.get("variacion")),
            "trace_id": str(item.get("trace_id")),
            "desenlace": str(item.get("desenlace")),
            "desenlace_control": str(item.get("desenlace_control")),
        }
        for item in consistencia.get("variantes_divergentes") or []
        if isinstance(item, dict)
    ]
    return {
        "global": {
            "consultas": globales.get("consultas", 0),
            "consultas_repetidas": globales.get("consultas_repetidas", 0),
            "grupos_repetidos": globales.get("grupos_repetidos", 0),
            "tasa_acuerdo": _numero(globales.get("tasa_acuerdo")),
            "tasa_acuerdo_texto": formatear_tasa(globales.get("tasa_acuerdo")),
            "tasa_acuerdo_sin_error_de_turno": _numero(
                globales.get("tasa_acuerdo_sin_error_de_turno")
            ),
            "tasa_acuerdo_sin_error_texto": formatear_tasa(
                globales.get("tasa_acuerdo_sin_error_de_turno")
            ),
            "coeficiente_variacion": _numero(globales.get("coeficiente_variacion")),
        },
        "por_base": filas,
        "divergentes": divergentes,
        "bases_sin_control": list(consistencia.get("bases_sin_control") or []),
    }


def _banda(severidad: float) -> str:
    """Banda de presentación de una severidad ya calculada por el análisis."""
    for banda, umbral in BANDAS_SEVERIDAD:
        if severidad >= umbral:
            return banda
    return "baja"


def _tabla_hallazgos(analisis: dict) -> list[dict]:
    """Hallazgos listos para una tabla, con banda, color y evidencia contada."""
    filas = []
    for hallazgo in analisis.get("hallazgos") or []:
        if not isinstance(hallazgo, dict):
            continue
        severidad = _numero(hallazgo.get("severidad")) or 0.0
        evidencia = [
            str(item) for item in hallazgo.get("evidencia") or [] if str(item).strip()
        ]
        categoria = str(hallazgo.get("categoria") or "")
        banda = _banda(severidad)
        filas.append(
            {
                "clave": str(hallazgo.get("clave") or ""),
                "categoria": categoria,
                "categoria_etiqueta": ETIQUETAS_CATEGORIA.get(categoria, categoria),
                "severidad": int(severidad),
                "banda": banda,
                "color": COLOR_BANDA[banda],
                "titulo": str(hallazgo.get("titulo") or ""),
                "detalle": str(hallazgo.get("detalle") or ""),
                "evidencia": len(evidencia),
                "evidencia_muestra": evidencia[:3],
            }
        )
    filas.sort(key=lambda fila: (-fila["severidad"], fila["clave"]))
    return filas


# --------------------------------------------------------------------------
# Panel completo
# --------------------------------------------------------------------------
def construir_panel(
    trazadas: list[dict] | None,
    escenarios: dict | None = None,
    filtros: dict | None = None,
    analisis: dict | None = None,
) -> dict:
    """Vista completa del dashboard para un corpus y unos filtros.

    `analisis` permite inyectar el resultado de `analizar()` cuando el llamador
    ya lo calculó sobre las mismas trazas filtradas; sin él se calcula aquí. La
    inyección existe para no analizar dos veces el mismo corpus, no para mostrar
    números de un corpus distinto: el panel sigue leyendo los agregados de ese
    dict y las series de las trazas recibidas.

    Devuelve el dict documentado en el encabezado del módulo. Un corpus vacío no
    lanza: `vacio` es `True`, las tarjetas dicen «sin datos» y las series son
    listas vacías.
    """
    lista = [traza for traza in (trazadas or []) if isinstance(traza, dict)]
    opciones = opciones_de_filtro(lista, escenarios)
    normalizados = normalizar_filtros(filtros)
    filtradas, excluidas = filtrar_trazas(lista, normalizados, escenarios)
    resultado = (
        analisis
        if analisis is not None
        else analisis_trazas.analizar(filtradas, escenarios or {})
    )
    resumen_analisis = dict(resultado.get("resumen") or {})
    valores = latencias_de(filtradas)
    hallazgos = _tabla_hallazgos(resultado)
    errores_globales = resultado.get("errores") or {}
    recursos = resultado.get("recursos") or {}

    return {
        "vacio": not filtradas,
        "resumen": {
            "trazas": resumen_analisis.get("trazas", len(filtradas)),
            "trazas_corpus": len(lista),
            "trazas_filtradas": len(filtradas),
            "trazas_sin_fecha": sum(
                1 for traza in filtradas if _fecha_de(traza) is None
            ),
            "trazas_etiquetadas": resumen_analisis.get("trazas_etiquetadas"),
            "trazas_sin_escenario": resumen_analisis.get("trazas_sin_escenario"),
            "trazas_sin_etiqueta": resumen_analisis.get("trazas_sin_etiqueta"),
            "trazas_sin_trace_id": resumen_analisis.get("trazas_sin_trace_id"),
            "trazas_con_error": resumen_analisis.get("trazas_con_error"),
            "escenarios_totales": resumen_analisis.get("escenarios_totales"),
            "escenarios_con_traza": resumen_analisis.get("escenarios_con_traza"),
            "escenarios_sin_traza": list(
                resumen_analisis.get("escenarios_sin_traza") or []
            ),
            "modos": dict(resumen_analisis.get("modos") or {}),
            "fuente": dict(resumen_analisis.get("fuente") or {}),
            "hallazgos": len(hallazgos),
        },
        "filtros": normalizados,
        "disponibles": opciones,
        "excluidas": excluidas,
        "kpis": _kpis(resultado),
        "latencia": {
            "general": dict(resultado.get("latencia", {}).get("general") or {}),
            "general_p50_texto": formatear_segundos(
                (resultado.get("latencia", {}).get("general") or {}).get("p50")
            ),
            "general_p95_texto": formatear_segundos(
                (resultado.get("latencia", {}).get("general") or {}).get("p95")
            ),
            "valores": valores,
            "histograma": histograma(valores),
            "por_modo": _filas_por_modo(resultado, filtradas),
            "por_herramienta": _filas_por_herramienta(resultado),
        },
        "errores": {
            "global": {
                "consultas": errores_globales.get("consultas", 0),
                "con_error": errores_globales.get("con_error", 0),
                "tasa_error": _numero(errores_globales.get("tasa_error")),
                "tasa_error_texto": formatear_tasa(errores_globales.get("tasa_error")),
                "abstenciones": errores_globales.get("abstenciones", 0),
                "tasa_abstencion_texto": formatear_tasa(
                    errores_globales.get("tasa_abstencion")
                ),
            },
            "por_herramienta": _filas_fallos(resultado),
            "por_tipo": _filas_por_tipo_de_error(resultado),
            "por_dia": _serie_por_dia(filtradas),
        },
        "recursos": {
            "tokens_total": recursos.get("tokens_total", 0),
            "tokens_total_texto": formatear_entero(recursos.get("tokens_total")),
            "tokens_promedio": _numero(recursos.get("tokens_promedio")),
            "tokens_promedio_texto": formatear_numero(recursos.get("tokens_promedio")),
            "tokens_maximo": _numero(recursos.get("tokens_maximo")),
            "tokens_maximo_texto": formatear_entero(recursos.get("tokens_maximo")),
            "pasos_total": recursos.get("pasos_total", 0),
            "pasos_promedio": _numero(recursos.get("pasos_promedio")),
            "pasos_promedio_texto": formatear_numero(recursos.get("pasos_promedio")),
        },
        "matriz": _matriz(resultado),
        "variabilidad": _tabla_variabilidad(resultado, filtradas, escenarios),
        "consistencia": _tabla_consistencia(resultado),
        "hallazgos": hallazgos,
        "definiciones": dict(resultado.get("definiciones") or {}),
        "notas": dict(NOTAS),
    }
