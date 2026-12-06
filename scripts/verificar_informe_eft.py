# -*- coding: utf-8 -*-
"""Comprobador estructural del informe final EFT (S3, S10, S11).

Lee el Markdown del informe y comprueba las cuatro invariantes de la rúbrica que
un corrector no debería contar a mano: cada etiqueta IE1–IE12 en al menos un
título ATX, cada figura `![...](ruta)` con su archivo, al menos tres marcadores
«(redactar sin IA)» (dos reflexiones y las conclusiones del equipo) y ninguna
línea que cite `data/output/`: las trazas crudas no se publican.

Tres decisiones sostienen el contrato:

  1. **Solo lectura.** No escribe, no arranca el agente y no abre `data/output/`:
     mira el Markdown y su carpeta de figuras, nada más.
  2. **La etiqueta se compara completa.** `IE1` no queda cubierta por un título
     que dice `IE10`: una sección ausente no se disfraza con otra de dos dígitos.
  3. **Las figuras se resuelven contra el directorio del informe**, que es como
     el Markdown las cita (`figuras/…`), no contra el cwd; una ruta relativa del
     informe se resuelve contra la raíz del repositorio.

Uso: `python scripts/verificar_informe_eft.py [informe/informe_tecnico_eft.md]`
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src import arranque  # noqa: E402 - la raíz tiene que entrar antes al sys.path

RUTA_POR_DEFECTO = "informe/informe_tecnico_eft.md"
ETIQUETAS = tuple(f"IE{n}" for n in range(1, 13))
MARCADOR = "(redactar sin IA)"
MINIMO_MARCADORES = 3
RUTA_CRUDA = "data/output/"
COMPROBACIONES = 4

_IMAGEN = re.compile(r"!\[[^\]]*\]\(\s*([^)\s]+)")


def etiquetas_faltantes(lineas: list[str]) -> list[str]:
    """Etiquetas IE que no aparecen en ningún título ATX, comparadas completas."""
    titulos = " ".join(linea for linea in lineas if linea.lstrip().startswith("#"))
    return [
        etiqueta for etiqueta in ETIQUETAS if not re.search(rf"\b{etiqueta}\b", titulos)
    ]


def figuras_ausentes(texto: str, directorio: Path) -> list[str]:
    """Figuras citadas cuyo archivo no existe; ignora las URLs de la web."""
    rutas = [
        coincidencia.group(1).strip("<>")
        for coincidencia in _IMAGEN.finditer(texto)
        if not coincidencia.group(1).lower().startswith(("http://", "https://"))
    ]
    return [ruta for ruta in dict.fromkeys(rutas) if not (directorio / ruta).is_file()]


def comprobar(texto: str, directorio: Path) -> list[str]:
    """Devuelve un mensaje por comprobación fallida; sin fallas, lista vacía."""
    lineas = texto.splitlines()
    fallas = []

    faltantes = etiquetas_faltantes(lineas)
    if faltantes:
        fallas.append(f"faltan etiquetas IE en títulos: {', '.join(faltantes)}")

    ausentes = figuras_ausentes(texto, directorio)
    if ausentes:
        fallas.append(f"figuras sin archivo en {directorio}: {', '.join(ausentes)}")

    encontrados = sum(1 for linea in lineas if MARCADOR in linea)
    if encontrados < MINIMO_MARCADORES:
        fallas.append(f"marcadores «{MARCADOR}»: {encontrados} de {MINIMO_MARCADORES}")

    crudas = [numero for numero, linea in enumerate(lineas, 1) if RUTA_CRUDA in linea]
    if crudas:
        numeros = ", ".join(str(numero) for numero in crudas)
        fallas.append(
            f"el informe cita la ruta cruda {RUTA_CRUDA} en las líneas {numeros}"
        )

    return fallas


def _parser() -> argparse.ArgumentParser:
    """CLI: una ruta opcional al Markdown del informe."""
    parser = argparse.ArgumentParser(
        description="Comprueba la estructura del informe EFT."
    )
    parser.add_argument(
        "ruta",
        nargs="?",
        default=RUTA_POR_DEFECTO,
        help=f"Markdown del informe, relativo a la raíz (por defecto {RUTA_POR_DEFECTO})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Imprime una línea por comprobación fallida y devuelve el código de salida.

    0 si las cuatro comprobaciones pasan, 1 en cualquier otro caso —incluido un
    informe ilegible: un informe que no se puede leer no cumple nada.
    """
    args = _parser().parse_args(argv)
    camino = Path(args.ruta)
    ruta = camino if camino.is_absolute() else RAIZ / camino
    try:
        texto = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"FALLA: no se pudo leer {ruta} ({exc})")
        return 1

    fallas = comprobar(texto, ruta.parent)
    for falla in fallas:
        print(f"FALLA: {falla}")
    if fallas:
        print(f"FALLA: {len(fallas)} comprobaciones con errores")
        return 1
    print(f"OK: {COMPROBACIONES}/{COMPROBACIONES} comprobaciones")
    return 0


if __name__ == "__main__":  # pragma: no cover - entrada por consola
    arranque.reconectar_flujos()
    raise SystemExit(main())
