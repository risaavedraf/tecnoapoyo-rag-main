# -*- coding: utf-8 -*-
"""Métricas de observabilidad sobre las trazas del agente (RA3 / IL3.1).

El módulo es puro: recibe las trazas ya leídas —listas de dicts con la forma
que escribe `src.observabilidad`— y devuelve dicts con agregados. No imprime,
no escribe archivos, no lee el reloj y no toca la red. `cargar_trazas` es la
única función que lee el disco, y solo delega en `observabilidad`.

Cuatro decisiones sostienen el contrato:

  1. **Sin denominador no hay métrica.** Una tasa, un percentil o una
     dispersión sobre cero muestras es `None` («no aplica»), no 0.0: un 0 % de
     error sobre un directorio vacío se lee como «el agente no falla» cuando en
     realidad no hay nada medido.
  2. **Lo no medido no es cero.** Un paso sin `duracion_seg` (atajo
     determinista, herramienta desconocida, llamada repetida rechazada) no
     aporta una muestra a la latencia por herramienta. Rellenarlo con 0.0 haría
     pasar por instantáneo lo que nunca se midió. Una latencia no finita
     (`NaN` o infinito, que un `json.dumps` tolerante deja escribir) se trata
     igual que un valor ausente: no es una medición y además `pstdev` revienta
     con ella.
  3. **Salida determinista.** Los mapas por modo, por herramienta y por
     pregunta se emiten con las claves ordenadas, así que dos ejecuciones sobre
     el mismo conjunto devuelven el mismo JSON sin importar el orden en que
     llegaron las trazas.
  4. **Percentil por rango más cercano.** Con `n` valores ordenados, el
     percentil `p` es el valor de la posición `ceil(p/100 * n)` (1-based). No
     interpola: es el método que se puede recalcular a mano y con pocas muestras
     nunca devuelve un valor que no esté en los datos.

Formas devueltas (todas dict, detalladas en cada función):

  - `latencia(trazas)` -> `{general, por_modo, por_herramienta}`, cada uno un
    resumen `{n, media, min, max, p50, p95, p99}`.
  - `errores(trazas)` -> `{consultas, con_error, tasa_error, abstenciones,
    tasa_abstencion, por_herramienta}` con `{usos, fallos, tasa_fallo}` por
    herramienta.
  - `recursos(trazas)` -> `{consultas, tokens_total, tokens_promedio,
    tokens_maximo, pasos_total, pasos_promedio}`.
  - `consistencia(trazas)` -> `{consultas, consultas_repetidas,
    grupos_repetidos, tasa_acuerdo, desviacion_latencia_seg,
    coeficiente_variacion, por_pregunta}`.
  - `resumen(trazas)` -> `{consultas, latencia, errores, recursos,
    consistencia}`.

Los campos de las trazas se leen con los mismos alias que `observabilidad`
(`pasos`/`herramientas`, `herramienta`/`nombre`/`tool`, `tokens_total`/
`tokens`), de modo que una traza vieja y una nueva agregan igual.
"""

import math
import statistics
from pathlib import Path
from typing import Any

from src import observabilidad
from src.capacidades import normalizar

# Desenlaces posibles de un turno, en orden alfabético: el desempate del
# desenlace mayoritario usa este orden y así el resultado no depende de en qué
# orden llegaron las trazas.
DESENLACE_ABSTENCION = "abstencion"
DESENLACE_ERROR = "error"
DESENLACE_RESPUESTA = "respuesta"
DESENLACES = (DESENLACE_ABSTENCION, DESENLACE_ERROR, DESENLACE_RESPUESTA)

# Alias aceptados para los pasos y sus nombres de herramienta, idénticos a los
# de `observabilidad`: una traza escrita por otra versión se agrega igual.
CLAVES_PASOS = ("pasos", "herramientas")
CLAVES_NOMBRE_HERRAMIENTA = ("herramienta", "nombre", "tool")
CLAVES_TOKENS = ("tokens_total", "tokens")


# --- lectura de campos ---------------------------------------------------
def _numero(valor: Any) -> float | None:
    """Medición numérica finita, o `None` cuando no hay medición que leer.

    `bool` se descarta aunque sea subclase de `int`: un `True` accidental no es
    una latencia de 1 s. Un valor no numérico tampoco es cero, y un `NaN` o un
    infinito (que un JSONL tolerante deja escribir) no es una duración:
    `statistics.pstdev` revienta con ellos y `/stats` no puede caerse por una
    traza corrupta. Se excluyen igual que un valor ausente.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    numero = float(valor)
    return numero if math.isfinite(numero) else None


def _pasos_de(traza: dict) -> list:
    """Lista de pasos de una traza, venga como `pasos` o como `herramientas`."""
    for clave in CLAVES_PASOS:
        valor = traza.get(clave)
        if isinstance(valor, list):
            return valor
    return []


def _nombre_de(paso: Any) -> str:
    """Nombre de herramienta de un paso; "" si el paso no lo declara."""
    if isinstance(paso, str):
        return paso.strip()
    if isinstance(paso, dict):
        for clave in CLAVES_NOMBRE_HERRAMIENTA:
            valor = paso.get(clave)
            if isinstance(valor, str) and valor.strip():
                return valor.strip()
    return ""


def _duracion_de(paso: Any) -> float | None:
    """Duración medida del paso, o `None` si el paso no midió una ejecución."""
    if not isinstance(paso, dict):
        return None
    return _numero(paso.get("duracion_seg"))


def _tokens_de(traza: dict) -> int:
    """Tokens del turno; 0 si no los declara o si el valor no es numérico."""
    for clave in CLAVES_TOKENS:
        valor = traza.get(clave)
        if isinstance(valor, bool):
            return 0
        if isinstance(valor, (int, float)):
            return int(valor)
        if isinstance(valor, str) and valor.strip().isdigit():
            return int(valor.strip())
    return 0


def _paso_fallido(paso: Any) -> bool:
    """True si el paso trae un `error` explícito, igual que `resumen_stats`.

    Es el predicado exacto de `observabilidad._tiene_error`, que la consola ya
    usa: un `ok=False` sin mensaje de error no cuenta como error. Dos
    definiciones distintas de «error» harían que `/stats` mostrara dos números
    para la misma cosa.
    """
    return isinstance(paso, dict) and bool(str(paso.get("error") or "").strip())


def _turno_fallido(traza: dict) -> bool:
    """True si el turno o alguno de sus pasos registró un error.

    Es el mismo criterio que `observabilidad.resumen_stats`, para que la
    consola no muestre dos conteos distintos de la misma cosa.
    """
    if str(traza.get("error") or "").strip():
        return True
    return any(_paso_fallido(paso) for paso in _pasos_de(traza))


def _desenlace_de(traza: dict) -> str:
    """Desenlace del turno: error, abstención o respuesta.

    El error del turno manda sobre la abstención —una abstención es una
    decisión del agente, un error del proveedor no—, pero un fallo de
    herramienta intermedio no cambia el desenlace si el turno respondió.
    """
    if str(traza.get("error") or "").strip():
        return DESENLACE_ERROR
    if bool(traza.get("abstencion")):
        return DESENLACE_ABSTENCION
    return DESENLACE_RESPUESTA


def _modo_de(traza: dict) -> str:
    """Modo declarado del turno; `desconocido` si la traza no lo trae."""
    return str(traza.get("modo") or "").strip().lower() or (
        observabilidad.MODO_DESCONOCIDO
    )


def _tasa(numerador: int, denominador: int) -> float | None:
    """Proporción redondeada a cuatro decimales, o `None` sin denominador."""
    if denominador <= 0:
        return None
    return round(numerador / denominador, 4)


def _dispersion(valores: list[float]) -> dict:
    """Media, desviación estándar poblacional y coeficiente de variación.

    Los valores llegan ya medidos por `_numero`, que descartó los no numéricos
    y los no finitos; por eso `pstdev` recibe solo números reales. Sin muestras
    las tres claves son `None`. El coeficiente también lo es cuando la media no
    es positiva: dividir por cero no es una dispersión infinita, es una métrica
    que no aplica.
    """
    if not valores:
        return {"media": None, "desviacion": None, "coeficiente_variacion": None}
    media = sum(valores) / len(valores)
    desviacion = statistics.pstdev(valores)
    return {
        "media": round(media, 6),
        "desviacion": round(desviacion, 6),
        "coeficiente_variacion": (round(desviacion / media, 4) if media > 0 else None),
    }


# --- latencia ------------------------------------------------------------
def percentil(valores: list[float], p: float) -> float | None:
    """Percentil `p` (0 < p <= 100) por rango más cercano, o `None` sin datos."""
    if not 0 < p <= 100:
        raise ValueError(f"percentil fuera del rango (0, 100]: {p}")
    ordenados = sorted(float(valor) for valor in valores)
    if not ordenados:
        return None
    posicion = max(1, math.ceil(p / 100 * len(ordenados)))
    return round(ordenados[posicion - 1], 6)


def estadisticas_de_latencia(valores: list[float]) -> dict:
    """Resumen de un conjunto de latencias en segundos.

    Claves: `n` (mediciones), `media`, `min`, `max`, `p50`, `p95` y `p99`.
    Sin mediciones, `n` es 0 y el resto es `None`.
    """
    datos = [float(valor) for valor in valores]
    if not datos:
        return {
            "n": 0,
            "media": None,
            "min": None,
            "max": None,
            "p50": None,
            "p95": None,
            "p99": None,
        }
    return {
        "n": len(datos),
        "media": round(sum(datos) / len(datos), 6),
        "min": round(min(datos), 6),
        "max": round(max(datos), 6),
        "p50": percentil(datos, 50),
        "p95": percentil(datos, 95),
        "p99": percentil(datos, 99),
    }


def latencia(trazas: list[dict] | None) -> dict:
    """Percentiles de la latencia del turno y de la duración de cada paso.

    Devuelve:

      - `general`: resumen de `latencia_seg` sobre todas las trazas.
      - `por_modo`: el mismo resumen agrupado por `modo`. Todo modo visto
        aparece, aunque ninguna de sus trazas haya medido latencia (`n = 0`).
      - `por_herramienta`: el mismo resumen sobre `duracion_seg` de cada paso,
        agrupado por nombre de herramienta. Toda herramienta vista aparece,
        aunque no tenga mediciones: `n` cuenta las muestras y un `n = 0` marca
        una brecha de instrumentación en vez de un cero silencioso.
    """
    generales: list[float] = []
    por_modo: dict[str, list[float]] = {}
    por_herramienta: dict[str, list[float]] = {}
    for traza in trazas or []:
        valores_del_modo = por_modo.setdefault(_modo_de(traza), [])
        valor = _numero(traza.get("latencia_seg"))
        if valor is not None:
            generales.append(valor)
            valores_del_modo.append(valor)
        for paso in _pasos_de(traza):
            nombre = _nombre_de(paso)
            if not nombre:
                continue
            duracion = _duracion_de(paso)
            valores_de_la_herramienta = por_herramienta.setdefault(nombre, [])
            if duracion is not None:
                valores_de_la_herramienta.append(duracion)
    return {
        "general": estadisticas_de_latencia(generales),
        "por_modo": {
            modo: estadisticas_de_latencia(por_modo[modo]) for modo in sorted(por_modo)
        },
        "por_herramienta": {
            nombre: estadisticas_de_latencia(por_herramienta[nombre])
            for nombre in sorted(por_herramienta)
        },
    }


# --- errores y abstenciones ---------------------------------------------
def errores(trazas: list[dict] | None) -> dict:
    """Tasas de error, de abstención y de fallo por herramienta.

    Devuelve:

      - `consultas`: trazas consideradas; es el denominador de las dos tasas.
      - `con_error`: trazas con error de turno o de algún paso.
      - `tasa_error`: `con_error / consultas`, o `None` sin consultas.
      - `abstenciones` y `tasa_abstencion`: idem con `abstencion` verdadero.
      - `por_herramienta`: `{nombre: {usos, fallos, tasa_fallo}}`, ordenado por
        nombre. Un paso sin nombre no se atribuye a ninguna herramienta. El
        fallo usa el mismo predicado que `resumen_stats`
        (`observabilidad._tiene_error`): un `error` no vacío; un `ok=False` sin
        mensaje no cuenta, porque el conteo legado tampoco lo cuenta.
    """
    lista = list(trazas or [])
    con_error = 0
    abstenciones = 0
    por_herramienta: dict[str, dict[str, int]] = {}
    for traza in lista:
        if _turno_fallido(traza):
            con_error += 1
        if bool(traza.get("abstencion")):
            abstenciones += 1
        for paso in _pasos_de(traza):
            nombre = _nombre_de(paso)
            if not nombre:
                continue
            conteo = por_herramienta.setdefault(nombre, {"usos": 0, "fallos": 0})
            conteo["usos"] += 1
            if _paso_fallido(paso):
                conteo["fallos"] += 1
    return {
        "consultas": len(lista),
        "con_error": con_error,
        "tasa_error": _tasa(con_error, len(lista)),
        "abstenciones": abstenciones,
        "tasa_abstencion": _tasa(abstenciones, len(lista)),
        "por_herramienta": {
            nombre: {
                "usos": por_herramienta[nombre]["usos"],
                "fallos": por_herramienta[nombre]["fallos"],
                "tasa_fallo": _tasa(
                    por_herramienta[nombre]["fallos"], por_herramienta[nombre]["usos"]
                ),
            }
            for nombre in sorted(por_herramienta)
        },
    }


# --- uso de recursos -----------------------------------------------------
def recursos(trazas: list[dict] | None) -> dict:
    """Uso de recursos medible desde la traza y con stdlib: tokens y pasos.

    Devuelve `consultas`, `tokens_total`, `tokens_promedio`, `tokens_maximo`,
    `pasos_total` y `pasos_promedio`. Con cero consultas los totales son 0 y
    los promedios y el máximo son `None`, porque no hay nada que promediar.

    No se mide CPU ni memoria del proceso: la traza no las registra y
    estimarlas desde aquí sería inventar una medición. Tampoco se agregan
    dependencias (nada de `psutil`) por una métrica que ya está en el JSONL.
    """
    lista = list(trazas or [])
    total_tokens = sum(_tokens_de(traza) for traza in lista)
    pasos = [len(_pasos_de(traza)) for traza in lista]
    consultas = len(lista)
    return {
        "consultas": consultas,
        "tokens_total": total_tokens,
        "tokens_promedio": (round(total_tokens / consultas, 2) if consultas else None),
        "tokens_maximo": max((_tokens_de(traza) for traza in lista), default=None),
        "pasos_total": sum(pasos),
        "pasos_promedio": (round(sum(pasos) / consultas, 2) if consultas else None),
    }


# --- consistencia --------------------------------------------------------
def consistencia(trazas: list[dict] | None) -> dict:
    """Acuerdo de desenlace y dispersión de latencia en consultas repetidas.

    Agrupa por pregunta normalizada (minúsculas, sin tildes, sin signos y con
    espacios colapsados: `capacidades.normalizar`), así que dos formas de
    escribir la misma consulta caen en el mismo grupo. Solo los grupos con dos
    o más consultas cuentan como repetidos: una consulta única no tiene con qué
    coincidir. Devuelve:

      - `consultas`: trazas que dejan una pregunta normalizada no vacía.
      - `consultas_repetidas`: trazas que caen en algún grupo repetido.
      - `grupos_repetidos`: cantidad de preguntas repetidas.
      - `tasa_acuerdo`: proporción de las consultas repetidas cuyo desenlace
        coincide con el mayoritario de su grupo; `None` sin repeticiones.
      - `desviacion_latencia_seg`: desviación estándar poblacional de las
        latencias de esas consultas; `None` sin mediciones.
      - `coeficiente_variacion`: desviación / media; `None` si la media no es
        positiva o no hay mediciones.
      - `por_pregunta`: `{pregunta normalizada: {consultas, desenlaces,
        desenlace_mayoritario, tasa_acuerdo, latencia_media_seg,
        desviacion_latencia_seg, coeficiente_variacion}}`, ordenado por clave.

    El desenlace mayoritario desempata alfabéticamente (`abstencion` < `error`
    < `respuesta`) para que el resultado no dependa del orden de llegada.
    """
    grupos: dict[str, list[dict]] = {}
    for traza in trazas or []:
        clave = normalizar(str(traza.get("pregunta") or ""))
        if clave:
            grupos.setdefault(clave, []).append(traza)

    por_pregunta: dict[str, dict] = {}
    latencias: list[float] = []
    aciertos = 0
    consultas_repetidas = 0
    for clave in sorted(grupos):
        grupo = grupos[clave]
        if len(grupo) < 2:
            continue
        desenlaces = {nombre: 0 for nombre in DESENLACES}
        for traza in grupo:
            desenlaces[_desenlace_de(traza)] += 1
        mayoritario = sorted(desenlaces.items(), key=lambda par: (-par[1], par[0]))[0][
            0
        ]
        medidos = [
            valor
            for valor in (_numero(traza.get("latencia_seg")) for traza in grupo)
            if valor is not None
        ]
        dispersion = _dispersion(medidos)
        latencias.extend(medidos)
        aciertos += desenlaces[mayoritario]
        consultas_repetidas += len(grupo)
        por_pregunta[clave] = {
            "consultas": len(grupo),
            "desenlaces": desenlaces,
            "desenlace_mayoritario": mayoritario,
            "tasa_acuerdo": _tasa(desenlaces[mayoritario], len(grupo)),
            "latencia_media_seg": dispersion["media"],
            "desviacion_latencia_seg": dispersion["desviacion"],
            "coeficiente_variacion": dispersion["coeficiente_variacion"],
        }

    dispersion_global = _dispersion(latencias)
    return {
        "consultas": sum(len(grupo) for grupo in grupos.values()),
        "consultas_repetidas": consultas_repetidas,
        "grupos_repetidos": len(por_pregunta),
        "tasa_acuerdo": _tasa(aciertos, consultas_repetidas),
        "desviacion_latencia_seg": dispersion_global["desviacion"],
        "coeficiente_variacion": dispersion_global["coeficiente_variacion"],
        "por_pregunta": por_pregunta,
    }


# --- agregado y lectura --------------------------------------------------
def resumen(trazas: list[dict] | None) -> dict:
    """Las cuatro familias de métricas en un solo dict, con orden fijo.

    Devuelve `{"consultas", "latencia", "errores", "recursos",
    "consistencia"}`. Cada familia conserva la forma de su propia función, así
    que un consumidor puede pedir solo la que necesita o serializar el
    conjunto —es JSON puro— para un dashboard.
    """
    lista = list(trazas or [])
    return {
        "consultas": len(lista),
        "latencia": latencia(lista),
        "errores": errores(lista),
        "recursos": recursos(lista),
        "consistencia": consistencia(lista),
    }


def cargar_trazas(ruta: Path | None = None) -> list[dict]:
    """Trazas del directorio completo, listas para `resumen`.

    Delega en `observabilidad.leer_todas_las_trazas`: el directorio entero y no
    las últimas N, porque un agregado sobre un subconjunto cambiaría el
    denominador en silencio. Un directorio inexistente devuelve `[]`.
    """
    return observabilidad.leer_todas_las_trazas(ruta)
