# -*- coding: utf-8 -*-
"""Corre el agente real sobre los escenarios de variabilidad de datos (IL3.1).

Este script es el que gasta tokens: ejecuta un turno del agente por cada
escenario pendiente de `evaluation/escenarios_variabilidad.json`, deja que
`src.observabilidad` escriba la traza JSONL y no puntúa nada —la puntuación la
hace `scripts/analisis_trazas.py`, que es offline y reproducible—.

Cuatro decisiones sostienen el contrato:

  1. **Estado aislado.** La base de casos y la memoria viven en un directorio
     temporal sembrado desde `data/casos_semilla.json`, igual que
     `scripts/evaluar_agente.py`. Una corrida de escenarios no toca
     `data/output/casos.db` ni `data/output/memoria.db`, y dos corridas no se
     influyen entre sí.
  2. **Reanudable.** Solo se ejecutan los escenarios que todavía no tienen una
     traza con su `escenario_id`. La identidad la escribe este runner, así que
     una pregunta de la consola que coincida textualmente no cuenta como
     escenario cumplido: sin ese campo no se puede afirmar que la corrida la
     produjo.
  3. **Bounded.** `--limite` y `--escenario` acotan la corrida, el archivo
     declara `limite_turnos` y el runner se niega a ejecutar más que ese tope.
     Ante un error de cuota (`429`) se detiene y deja escritas las trazas que
     alcanzó: seguir gastando cuota produciría turnos fallidos que ensucian las
     métricas en vez de medirlas.
  4. **Sin credenciales ni cuerpos de error.** El script no lee ni imprime
     `os.environ`: la configuración del proveedor la resuelve `src.config`, como
     en el resto del proyecto. Lo único que imprime por escenario es su id, el
     desenlace y la clase y el estado del error (`RateLimitError (429)`). El
     cuerpo que devuelve el proveedor puede traer correos, identificadores de
     cuenta o parámetros internos, y no se copia ni a la consola ni al resumen:
     la traza que escribe `src.observabilidad` conserva lo que el agente midió,
     y publicarlo es decisión de otro módulo.

Uso:
    python scripts/ejecutar_escenarios.py --verificar-escenarios
    python scripts/ejecutar_escenarios.py --limite 7
    python scripts/ejecutar_escenarios.py --escenario V01 --escenario V04
    python scripts/ejecutar_escenarios.py --modo reactivo

Advertencia: una corrida real consume tokens del proveedor del LLM. Una tarea
con `secuencia` no aplica aquí: cada escenario es un turno.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analisis_trazas import (  # noqa: E402 - requiere el sys.path
    RUTA_ESCENARIOS,
    cargar_escenarios,
    escenarios_planos,
    etiqueta_de_error,
    validar_escenarios,
)
from src import config  # noqa: E402 - después del ajuste de sys.path
from src.observabilidad import (  # noqa: E402 - módulo de solo archivos
    escribir_traza,
    fuentes_de,
    leer_todas_las_trazas,
    traza_de_turno,
)

# Marca que llevan las trazas escritas por este runner. Es la que hace
# verificable la reanudación: sin ella no se puede afirmar que una traza salió
# de un escenario y no de una consulta escrita a mano en la consola.
CLAVE_ESCENARIO = "escenario_id"

# Pausa entre turnos cuando se pide una cuota por minuto. El limitador del
# agente ya existe; aquí no se duplica, solo se informa en el resumen.
AVISO_TOKENS = (
    "[escenarios] Aviso: esta corrida consume tokens del proveedor del LLM "
    "(un turno por escenario pendiente)."
)


class ErrorEscenarios(ValueError):
    """Error de uso del runner: un escenario pedido no existe."""


# --------------------------------------------------------------------------
# Lectura de trazas y reanudación
# --------------------------------------------------------------------------
def cargar_trazas(ruta: Path | None = None) -> list[dict]:
    """Trazas del directorio; `None` usa el de `config`. Sin directorio: []."""
    return leer_todas_las_trazas(ruta)


def escenarios_completados(trazas: list[dict] | None) -> set[str]:
    """Identificadores de escenario con una traza válida escrita por el runner.

    Solo cuenta `escenario_id`, que estampa `traza_de_escenario`: las trazas de
    la consola pueden coincidir en la pregunta, pero no declaran que las produjo
    la corrida de escenarios. Un turno con `error` —una cuota `429`, por
    ejemplo— tampoco cuenta: no midió al agente, así que el escenario sigue
    pendiente y la próxima corrida lo reintenta en vez de dejar un hueco que el
    análisis leería como una consulta fallida del agente.
    """
    completados: set[str] = set()
    for traza in trazas or []:
        valor = traza.get(CLAVE_ESCENARIO)
        if not (isinstance(valor, str) and valor.strip()):
            continue
        if str(traza.get("error") or "").strip():
            continue
        completados.add(valor.strip())
    return completados


def pendientes(planos: list[dict] | None, completados: set[str] | None) -> list[dict]:
    """Escenarios que todavía no tienen traza, en el orden del archivo."""
    hechos = set(completados or ())
    return [plano for plano in planos or [] if str(plano.get("id")) not in hechos]


def seleccionar(
    planos: list[dict] | None,
    limite: int | None = None,
    ids: list[str] | None = None,
) -> list[dict]:
    """Filtra los escenarios por identificador (de escenario o de caso base).

    El filtro se aplica antes que el tope, así que `--escenario V05 --limite 2`
    ejecuta dos variantes de V05 y no dos de cualquier parte del archivo. Un
    identificador desconocido es un error de uso, no una corrida vacía: pedir
    un escenario que no existe y recibir «nada que ejecutar» dejaría creer que
    ya estaba corrido. Un `limite` no positivo se ignora, porque «cero turnos»
    no es un tope, es no ejecutar nada.
    """
    elegidos = list(planos or [])
    buscados = [str(buscado).strip() for buscado in (ids or []) if str(buscado).strip()]
    if buscados:
        conocidos = {str(plano.get("id")) for plano in elegidos}
        conocidos |= {str(plano.get("id_base")) for plano in elegidos}
        desconocidos = [buscado for buscado in buscados if buscado not in conocidos]
        if desconocidos:
            raise ErrorEscenarios(
                "escenario(s) desconocido(s): " + ", ".join(desconocidos)
            )
        elegidos = [
            plano
            for plano in elegidos
            if str(plano.get("id")) in buscados or str(plano.get("id_base")) in buscados
        ]
    if isinstance(limite, int) and not isinstance(limite, bool) and limite > 0:
        elegidos = elegidos[:limite]
    return elegidos


# --------------------------------------------------------------------------
# Traza de un escenario
# --------------------------------------------------------------------------
def _documentos_de(respuesta: Any) -> list[str]:
    """Documentos recuperados por la búsqueda documental, sin repetir.

    Se leen con `observabilidad.fuentes_de`, que es la misma extracción que usa
    la consola para citar fuentes. La lista se guarda en la traza porque el
    paso no persiste su salida: sin este campo el acierto de documentos no se
    podría medir.
    """
    documentos: list[str] = []
    for fuente in fuentes_de(getattr(respuesta, "pasos", []) or []):
        documento = str(fuente.get("document_id") or "").strip()
        if documento and documento not in documentos:
            documentos.append(documento)
    return documentos


def traza_de_escenario(
    respuesta: Any,
    escenario: dict,
    modo: str = "",
    estrategia_memoria: str = "",
) -> dict:
    """Turno listo para `escribir_traza`, con la identidad del escenario.

    Reubica lo que el agente midió con `observabilidad.traza_de_turno` y le
    agrega la identidad de la corrida (`escenario_id`, `id_base`, `variacion`,
    `origen`) y los documentos recuperados. La `pregunta` se escribe con el
    texto del escenario —el que efectivamente se envió— para que la asociación
    con su etiqueta no dependa de que el agente repita la pregunta.
    """
    turno = traza_de_turno(respuesta, modo=modo, estrategia_memoria=estrategia_memoria)
    pregunta = str(escenario.get("pregunta") or "").strip()
    if pregunta:
        turno["pregunta"] = pregunta
    turno[CLAVE_ESCENARIO] = escenario.get("id")
    turno["id_base"] = escenario.get("id_base")
    turno["variacion"] = escenario.get("variacion")
    turno["origen"] = escenario.get("origen")
    turno["documentos_recuperados"] = _documentos_de(respuesta)
    return turno


# --------------------------------------------------------------------------
# Corrida
# --------------------------------------------------------------------------
def _error_de(respuesta: Any) -> str:
    """Clase y estado del error del turno; "" si el turno no falló.

    La definición vive en `scripts.analisis_trazas.etiqueta_de_error` para que
    la consola y el informe no publiquen dos textos distintos del mismo fallo.
    """
    return etiqueta_de_error(getattr(respuesta, "error", None))


def _es_limite_de_tasa(respuesta: Any) -> bool:
    """True si el turno falló por cuota del proveedor (`429`)."""
    error = str(getattr(respuesta, "error", "") or "").lower()
    return "429" in error or "ratelimit" in error or "rate limit" in error


def ejecutar(
    planos: list[dict] | None,
    consultar: Callable[[str], Any],
    escribir: Callable[[dict], Any],
    modo: str = "",
    estrategia_memoria: str = "",
    ya_completados: set[str] | None = None,
    aviso: Callable[[dict], None] | None = None,
) -> dict:
    """Ejecuta los escenarios pendientes con las dependencias inyectadas.

    `consultar` recibe la pregunta y devuelve una respuesta del agente;
    `escribir` recibe el turno y persiste la traza. Se inyectan para que la
    lógica de reanudación, el conteo y la parada por cuota se prueben sin red.

    Devuelve `planificados`, `omitidos` (ya tenían traza), `ejecutados`
    (turnos intentados), `errores` (turnos con `error`), `trazas_no_escritas`
    (fallos del escritor, que no invalidan la corrida) y `abortado` (clase y
    estado del 429 que detuvo la corrida, o `None`). Ni el aviso ni el resumen
    copian el cuerpo del error: solo su clase y su estado.
    """
    hechos = set(ya_completados or ())
    resumen = {
        "planificados": len(planos or []),
        "omitidos": 0,
        "ejecutados": 0,
        "errores": 0,
        "trazas_no_escritas": 0,
        "abortado": None,
    }
    for escenario in planos or []:
        if str(escenario.get("id")) in hechos:
            resumen["omitidos"] += 1
            continue
        respuesta = consultar(str(escenario.get("pregunta") or ""))
        turno = traza_de_escenario(
            respuesta, escenario, modo=modo, estrategia_memoria=estrategia_memoria
        )
        try:
            escribir(turno)
        except Exception:  # noqa: BLE001 - perder una traza no invalida el turno
            resumen["trazas_no_escritas"] += 1
        resumen["ejecutados"] += 1
        error = _error_de(respuesta)
        if error:
            resumen["errores"] += 1
        if aviso is not None:
            aviso(
                {
                    "escenario_id": escenario.get("id"),
                    "variacion": escenario.get("variacion"),
                    "abstencion": bool(getattr(respuesta, "abstencion", False)),
                    "latencia_seg": getattr(respuesta, "latencia_seg", None),
                    "error": error,
                }
            )
        if _es_limite_de_tasa(respuesta):
            resumen["abortado"] = error or "429"
            break
    return resumen


def _avisar_por_consola(evento: dict) -> None:
    """Una línea por escenario: id, eje, desenlace y clase/estado del error."""
    if evento.get("error"):
        desenlace = "ERROR"
    elif evento.get("abstencion"):
        desenlace = "ABSTENCION"
    else:
        desenlace = "RESPUESTA"
    latencia = evento.get("latencia_seg")
    latencia_texto = (
        f"{float(latencia):.2f}s"
        if isinstance(latencia, (int, float)) and not isinstance(latencia, bool)
        else "n/a"
    )
    linea = (
        f"[{evento.get('escenario_id')}] {str(evento.get('variacion') or '?'):16s}"
        f" {desenlace:10s} {latencia_texto:>8s}"
    )
    if evento.get("error"):
        linea += f" | {evento['error']}"
    print(linea)


def _correr(planos: list[dict], args: argparse.Namespace) -> dict:
    """Construye el agente real y ejecuta. Requiere red e índice FAISS.

    Las importaciones son locales: `--verificar-escenarios` no debe cargar
    LangChain, FAISS ni el proveedor para validar un JSON. El confirmador
    deniega toda escritura: los escenarios de variabilidad son de consulta y
    una corrida de medición no debe crear casos.
    """
    from src.agente import AgenteTecnoApoyo
    from src.casos import RepositorioCasos
    from src.herramientas import crear_herramientas
    from src.memoria import Memoria, MemoriaLargoPlazo
    from src.rag import RAGEngine

    modo = args.modo or config.AGENTE_MODO
    motor = RAGEngine()
    with tempfile.TemporaryDirectory(prefix="escenarios_variabilidad_") as dir_temp:
        repositorio = RepositorioCasos(
            ruta=Path(dir_temp) / "casos.db", semilla=config.RUTA_CASOS_SEMILLA
        )
        memoria = Memoria(largo=MemoriaLargoPlazo(ruta=Path(dir_temp) / "memoria.db"))
        herramientas = crear_herramientas(
            repositorio, motor, lambda _accion, _resumen: False
        )
        agente = AgenteTecnoApoyo(
            herramientas=herramientas,
            memoria=memoria,
            modo=modo,
            solicitudes_por_minuto=args.solicitudes_por_minuto,
        )

        def escribir(turno: dict) -> None:
            escribir_traza(turno, ruta=args.trazas)

        resumen = ejecutar(
            planos,
            agente.consultar,
            escribir,
            modo=modo,
            aviso=_avisar_por_consola,
        )
    resumen["modo"] = modo
    resumen["trazas"] = str(args.trazas)
    return resumen


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _parser() -> argparse.ArgumentParser:
    """Argumentos del runner: filtros, tope, modo y directorio de trazas."""
    parser = argparse.ArgumentParser(
        description="Ejecuta el agente real sobre los escenarios de "
        "variabilidad y deja las trazas JSONL para el análisis.",
    )
    parser.add_argument(
        "--escenarios",
        type=Path,
        default=RUTA_ESCENARIOS,
        help="Archivo de escenarios de variabilidad.",
    )
    parser.add_argument(
        "--trazas",
        type=Path,
        default=config.RUTA_TRAZAS,
        help="Directorio donde `src.observabilidad` escribe las trazas.",
    )
    parser.add_argument(
        "--limite",
        type=int,
        default=None,
        help="Máximo de escenarios a ejecutar en esta corrida.",
    )
    parser.add_argument(
        "--escenario",
        action="append",
        dest="escenario",
        default=None,
        metavar="ID",
        help="Ejecuta solo este escenario o caso base (repetible).",
    )
    parser.add_argument(
        "--modo",
        choices=config.MODOS_AGENTE,
        default=None,
        help="Modo del agente (por defecto: AGENTE_MODO de config).",
    )
    parser.add_argument(
        "--solicitudes-por-minuto",
        type=float,
        default=None,
        help="Cuota del proveedor aplicada por el limitador del agente.",
    )
    parser.add_argument(
        "--verificar-escenarios",
        action="store_true",
        help="Valida el archivo y lista cuántos turnos se ejecutarían, sin red.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Valida, selecciona y (si no se pidió verificar) ejecuta.

    Códigos: 0 si la corrida terminó o no había nada pendiente, 2 si el archivo
    o el filtro son inválidos, 1 si la corrida se abortó por cuota del
    proveedor. Un 429 no se reintenta aquí: las trazas ya escritas se conservan
    y la siguiente corrida reanuda por donde quedó.
    """
    args = _parser().parse_args(argv)
    try:
        datos = cargar_escenarios(args.escenarios)
    except (OSError, ValueError) as exc:
        print(f"[escenarios] {exc}", file=sys.stderr)
        return 2
    errores = validar_escenarios(datos)
    if errores:
        print("[escenarios] el archivo de escenarios no es válido:", file=sys.stderr)
        for error in errores:
            print(f"  - {error}", file=sys.stderr)
        return 2

    planos = escenarios_planos(datos)
    try:
        elegidos = seleccionar(planos, limite=args.limite, ids=args.escenario)
    except ErrorEscenarios as exc:
        print(f"[escenarios] {exc}", file=sys.stderr)
        return 2

    tope = datos.get("limite_turnos")
    if isinstance(tope, int) and not isinstance(tope, bool) and len(elegidos) > tope:
        print(
            f"[escenarios] la selección pide {len(elegidos)} turnos y el tope "
            f"declarado es {tope}",
            file=sys.stderr,
        )
        return 2

    if args.verificar_escenarios:
        print(
            f"[escenarios] {len(planos)} escenarios válidos en {args.escenarios}; "
            f"se ejecutarían {len(elegidos)} turnos."
        )
        return 0

    completados = escenarios_completados(cargar_trazas(args.trazas))
    seleccionados = pendientes(elegidos, completados)
    if not seleccionados:
        print("[escenarios] no hay escenarios pendientes: nada que ejecutar.")
        return 0

    print(AVISO_TOKENS)
    print(
        f"[escenarios] {len(seleccionados)} de {len(elegidos)} escenarios "
        f"pendientes; trazas en {args.trazas}."
    )
    resumen = _correr(seleccionados, args)
    print(
        f"[escenarios] ejecutados {resumen['ejecutados']} turnos "
        f"({resumen['omitidos']} omitidos por ya estar registrados), "
        f"{resumen['errores']} con error, "
        f"{resumen['trazas_no_escritas']} trazas no escritas."
    )
    if resumen["abortado"]:
        print(
            f"[escenarios] corrida abortada por el proveedor: {resumen['abortado']}. "
            f"Las trazas ya escritas se conservan y la próxima corrida reanuda.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover - entrada por consola
    raise SystemExit(main())
