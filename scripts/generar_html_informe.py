# -*- coding: utf-8 -*-
"""Generador del HTML de impresión del informe final EFT (S2, S9).

El Markdown es la fuente editable del informe; el PDF se obtiene de este HTML
con Chrome o Edge en modo headless. El script hace una sola cosa: convertir el
Markdown en un documento A4 que se imprima bien. No lee las figuras —solo
conserva sus rutas, que son relativas a `informe/`, donde vive el HTML— y no
toca el informe.

Cuatro decisiones sostienen el contrato:

  1. **El slug es el de GitHub.** El índice del informe enlaza con el slug que
     GitHub le da a cada título, que conserva las letras acentuadas
     (`#1-análisis-del-caso-organizacional-ie4-ie8`). El slug de
     Python-Markdown las elimina —«Análisis» queda `analisis`— y deja los 19
     enlaces del índice sin destino, así que la extensión `toc` recibe una
     función propia que pasa a minúsculas, descarta la puntuación y cambia los
     espacios por guiones, sin tocar las letras ni los dígitos.
  2. **Documento fluido, no hojas fijas.** El informe EP3 se armó como
     diapositivas de alto fijo; este tiene casi 700 líneas y necesita páginas
     continuas, así que el estilo conserva el lenguaje visual de
     `informe/ep3_impresion.html` —A4, `Segoe UI` de 9,6 pt, títulos en
     `#1f3a5f`, `thead` que se repite, color exacto al imprimir— y agrega
     reglas de corte (`break-inside: avoid` en tablas, figuras y cajas) en vez
     de secciones con altura mínima.
  3. **Cada cita se clasifica.** Una cita cuyo título lleva «(redactar sin
     IA)» es el espacio que la pauta reserva al equipo: se convierte en la caja
     `reflexion` con renglones. Las demás citas son notas al margen y se
     marcan como tales. La distinción evita que la nota de alcance —que
     menciona el marcador en prosa— se confunda con una reflexión por escribir.
  4. **Determinismo.** Cada llamada construye un conversor nuevo y el HTML no
     lleva fecha, ruta absoluta ni orden dictado por el azar: dos corridas
     seguidas producen el mismo archivo byte a byte.

Uso: `python scripts/generar_html_informe.py [ruta_md] [salida_html]`

Las rutas son relativas al directorio actual, así que el uso normal es desde la
raíz del repositorio, donde los valores por defecto apuntan al informe del
proyecto. Sale con 0 si escribió el HTML, 1 si no pudo leer el Markdown o
escribir la salida, y 2 si los argumentos no corresponden (argparse). Los
mensajes de consola van sin acentos para no depender de la codificación de la
terminal de Windows.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

import markdown
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor

RUTA_MD_POR_DEFECTO = "informe/informe_tecnico_eft.md"
RUTA_HTML_POR_DEFECTO = "informe/eft_impresion.html"
TITULO_POR_DEFECTO = "Informe tecnico EFT"
MARCADOR = "(redactar sin IA)"

# GitHub descarta todo lo que no sea letra, digito, guion o espacio; el guion
# bajo sobrevive porque \w lo incluye, igual que en github-slugger.
_PUNTUACION = re.compile(r"[^\w\- ]", re.UNICODE)
_PRIMER_NIVEL = re.compile(r"^#\s+(.+)$")
_SECCION = re.compile(r"^#{2,6}\s")


# --------------------------------------------------------------------------
# Slug
# --------------------------------------------------------------------------
def slug_github(texto: str, separador: str = "-") -> str:
    """Slug compatible con GitHub: minúsculas, sin puntuación, con acentos.

    `separador` es el guion que la extensión `toc` pasa como segundo argumento;
    se declara para respetar esa firma y para no fijar el separador por dentro.
    """
    limpio = _PUNTUACION.sub("", texto.strip().lower())
    return limpio.replace(" ", separador)


# --------------------------------------------------------------------------
# Transformaciones sobre el árbol ya convertido
# --------------------------------------------------------------------------
def _texto(elemento) -> str:
    """Texto completo de un elemento, sin etiquetas y sin espacios sobrantes."""
    return "".join(elemento.itertext()).strip()


def _abre_con_negrita(parrafo) -> bool:
    """Un párrafo que empieza en negrita: las líneas de portada del informe."""
    return (
        not (parrafo.text or "").strip()
        and len(parrafo) > 0
        and parrafo[0].tag == "strong"
    )


def _envolver_portada(doc) -> None:
    """Baja el título y sus líneas en negrita a un `header.portada` centrado."""
    hijos = list(doc)
    if not hijos or hijos[0].tag != "h1":
        return
    cabecera = [hijos[0]]
    for hijo in hijos[1:]:
        if hijo.tag != "p" or not _abre_con_negrita(hijo):
            break
        cabecera.append(hijo)
    if len(cabecera) < 2:
        return

    portada = doc.makeelement("header", {"class": "portada"})
    doc.insert(0, portada)
    for elemento in cabecera:
        doc.remove(elemento)
        portada.append(elemento)


def _envolver_figuras(doc) -> None:
    """Un párrafo con una sola imagen pasa a `figure` con la imagen como pie."""
    for parrafo in list(doc.iter("p")):
        if (parrafo.text or "").strip() or len(parrafo) != 1 or parrafo[0].tag != "img":
            continue
        imagen = parrafo[0]
        alt = (imagen.get("alt") or "").strip()
        parrafo.tag = "figure"
        parrafo.remove(imagen)
        parrafo.append(imagen)
        if alt:
            pie = parrafo.makeelement("figcaption", {})
            pie.text = alt
            parrafo.append(pie)


def _es_titulo_de_redaccion(elemento) -> bool:
    """El párrafo abre con un título en negrita y ese título lleva el marcador."""
    return (
        elemento.tag == "p"
        and not (elemento.text or "").strip()
        and len(elemento) > 0
        and elemento[0].tag == "strong"
        and MARCADOR in _texto(elemento[0])
    )


def _grupos_de_redaccion(cita) -> list[list]:
    """Parte la cita en un grupo por título marcado; vacía si no abre con uno.

    Markdown une en una sola cita los bloques consecutivos separados por una
    línea en blanco, así que las tres conclusiones del informe llegan aquí como
    un único `blockquote`: sin esta partición, las dos reflexiones individuales
    quedarían como prosa dentro de la caja de las conclusiones.
    """
    hijos = list(cita)
    if not hijos or not _es_titulo_de_redaccion(hijos[0]):
        return []
    grupos = [[hijos[0]]]
    for hijo in hijos[1:]:
        if _es_titulo_de_redaccion(hijo):
            grupos.append([hijo])
        else:
            grupos[-1].append(hijo)
    return grupos


def _caja_de_escritura(padre, grupo):
    """Arma la caja `reflexion`: título, renglones y el contenido del grupo."""
    caja = padre.makeelement("div", {"class": "reflexion"})
    encabezado = caja.makeelement("div", {"class": "titulo"})
    encabezado.text = _texto(grupo[0][0])
    renglones = caja.makeelement("div", {"class": "lineas"})
    caja.append(encabezado)
    caja.append(renglones)
    for elemento in grupo[1:]:
        caja.append(elemento)
    return caja


def _clasificar_citas(root) -> None:
    """Separa los espacios por redactar de las notas al margen."""
    padres = {hijo: padre for padre in root.iter() for hijo in padre}
    for cita in list(root.iter("blockquote")):
        grupos = _grupos_de_redaccion(cita)
        padre = padres[cita]
        posicion = list(padre).index(cita)
        padre.remove(cita)
        if not grupos:
            nota = padre.makeelement("div", {"class": "nota"})
            for elemento in list(cita):
                cita.remove(elemento)
                nota.append(elemento)
            padre.insert(posicion, nota)
            continue
        for desplazamiento, grupo in enumerate(grupos):
            padre.insert(posicion + desplazamiento, _caja_de_escritura(padre, grupo))


class FormatoDeImpresion(Treeprocessor):
    """Traduce el Markdown convertido a los bloques de la hoja de estilo.

    Corre después de `toc` (prioridad 5) para no perder los ids que ese
    treeprocessor asigna, y antes de `prettify` (prioridad 0), que es quien
    sangra el resultado.
    """

    def run(self, root):
        _envolver_portada(root)
        _envolver_figuras(root)
        _clasificar_citas(root)


class ExtensionImpresion(Extension):
    """Registra el formateo de impresión en el conversor de Markdown."""

    def extendMarkdown(self, md):  # noqa: N802 - nombre heredado de la API
        md.treeprocessors.register(FormatoDeImpresion(md), "formato_impresion", 1)


# --------------------------------------------------------------------------
# Documento
# --------------------------------------------------------------------------
def _titulo_del_documento(texto: str) -> str:
    """Título del documento: el primer H1 del Markdown, o uno por defecto."""
    for linea in texto.splitlines():
        coincidencia = _PRIMER_NIVEL.match(linea.strip())
        if coincidencia:
            return coincidencia.group(1).strip()
    return TITULO_POR_DEFECTO


ESTILO = """\
  @page { size: A4; margin: 15mm 16mm 16mm 16mm; }
  * { box-sizing: border-box; }
  html, body { margin: 0; padding: 0; }
  body {
    font-family: "Segoe UI", Calibri, Arial, sans-serif;
    font-size: 9.6pt; line-height: 1.24; color: #111;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
    orphans: 3; widows: 3;
  }
  header.portada {
    text-align: center; margin: 0 0 6mm 0; padding-bottom: 3.4mm;
    border-bottom: 1.6pt solid #1f3a5f;
  }
  header.portada h1 {
    font-size: 17pt; line-height: 1.12; margin: 0 0 3.2mm 0;
    color: #1f3a5f; letter-spacing: -0.2pt;
  }
  header.portada p { margin: 0 0 0.7mm 0; font-size: 8.8pt; text-align: center; }
  header.portada strong { color: #1f3a5f; }
  h2 {
    font-size: 11.4pt; color: #1f3a5f; margin: 4.2mm 0 1.4mm 0;
    padding-bottom: 0.6mm; border-bottom: 0.5pt solid #b9c6d6;
    break-after: avoid; page-break-after: avoid;
  }
  h3 {
    font-size: 10pt; color: #16283f; margin: 3mm 0 1.1mm 0;
    break-after: avoid; page-break-after: avoid;
  }
  h4 { font-size: 9.6pt; margin: 2.2mm 0 0.9mm 0; break-after: avoid; page-break-after: avoid; }
  p { margin: 0 0 1.4mm 0; text-align: justify; hyphens: auto; }
  ul, ol { margin: 0.6mm 0 1.5mm 0; padding-left: 6mm; }
  li { margin: 0 0 0.8mm 0; text-align: justify; }
  code { font-family: Consolas, "Courier New", monospace; font-size: 8.6pt; }
  pre {
    font-family: Consolas, "Courier New", monospace; font-size: 7.8pt; line-height: 1.18;
    background: #f4f6f9; border: 0.4pt solid #d5dde6; padding: 1.6mm 2mm;
    margin: 1.4mm 0 1.8mm 0; white-space: pre-wrap;
    break-inside: avoid; page-break-inside: avoid;
  }
  pre code { font-size: 7.8pt; }
  table {
    width: 100%; border-collapse: collapse; margin: 0.9mm 0 2mm 0;
    font-size: 8pt; line-height: 1.17;
    break-inside: avoid; page-break-inside: avoid;
  }
  th, td {
    border: 0.4pt solid #9aa8b8; padding: 0.7mm 1.1mm; vertical-align: top; text-align: left;
  }
  th { background: #e7edf4; font-weight: 600; }
  /* Un token de código largo fija un ancho mínimo mayor que la caja de texto y
     empuja la tabla fuera del papel; permitir el corte dentro del token es lo
     que la hace entrar, sin partir las palabras de las columnas angostas. */
  td code, th code { overflow-wrap: anywhere; }
  thead { display: table-header-group; }
  tr, td, th { break-inside: avoid; page-break-inside: avoid; }
  figure { margin: 1.8mm 0 2.2mm 0; break-inside: avoid; page-break-inside: avoid; }
  figure img { display: block; width: 100%; height: auto; border: 0.4pt solid #d5dde6; }
  figcaption { font-size: 7.6pt; line-height: 1.16; color: #333; margin-top: 0.8mm; text-align: left; }
  a { color: #1f3a5f; text-decoration: none; }
  blockquote { margin: 1.4mm 0; }
  .nota {
    font-size: 8.2pt; line-height: 1.2; margin: 1.6mm 0 1.8mm 0; padding: 1.4mm 2mm;
    border-left: 2.2pt solid #a35a00; background: #fdf5e6;
    break-inside: avoid; page-break-inside: avoid;
  }
  .nota p { margin: 0 0 1mm 0; text-align: left; }
  .nota strong { color: #7a4300; }
  .reflexion {
    border: 0.6pt dashed #7d8ea3; background: #f7f9fb; padding: 2mm 2.4mm;
    margin: 1.8mm 0 2.4mm 0; break-inside: avoid; page-break-inside: avoid;
  }
  .reflexion .titulo { font-weight: 600; font-size: 9.2pt; color: #1f3a5f; margin-bottom: 1mm; }
  .reflexion .lineas {
    height: 24mm; border-bottom: 0.3pt solid #9aa8b8; margin-bottom: 1.2mm;
    background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 6.6mm, #c9d3de 6.6mm, #c9d3de 6.8mm);
  }
  .reflexion p { font-size: 8.2pt; color: #333; margin: 0 0 1mm 0; text-align: left; }
  .reflexion ul { font-size: 8.2pt; color: #333; margin: 0.6mm 0 0 0; }
  .reflexion li { margin-bottom: 0.4mm; }
"""

_PLANTILLA = """\
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<style>
{estilo}</style>
</head>
<body>
{cuerpo}</body>
</html>
"""


def generar_html(texto: str) -> str:
    """Convierte el Markdown del informe en el documento HTML de impresión."""
    conversor = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", ExtensionImpresion()],
        extension_configs={"toc": {"slugify": slug_github}},
    )
    cuerpo = conversor.convert(texto)
    return _PLANTILLA.format(
        titulo=html.escape(_titulo_del_documento(texto)),
        estilo=ESTILO,
        cuerpo=cuerpo,
    )


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _parser() -> argparse.ArgumentParser:
    """CLI: dos rutas posicionales opcionales, entrada y salida."""
    parser = argparse.ArgumentParser(
        description="Convierte el informe EFT de Markdown a HTML de impresión.",
    )
    parser.add_argument(
        "ruta_md",
        nargs="?",
        default=RUTA_MD_POR_DEFECTO,
        help=f"Markdown de entrada, relativo al directorio actual (por defecto {RUTA_MD_POR_DEFECTO})",
    )
    parser.add_argument(
        "salida_html",
        nargs="?",
        default=RUTA_HTML_POR_DEFECTO,
        help=f"HTML de salida, relativo al directorio actual (por defecto {RUTA_HTML_POR_DEFECTO})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Escribe el HTML y devuelve el código de salida.

    0 si el archivo quedó escrito, 1 si la entrada no se pudo leer o la salida
    no se pudo escribir —incluido un Markdown que no decodifica como UTF-8— y 2
    si los argumentos no corresponden, que es lo que hace argparse.
    """
    args = _parser().parse_args(argv)
    origen = Path(args.ruta_md)
    destino = Path(args.salida_html)

    try:
        texto = origen.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"FALLA: no se pudo leer {origen.as_posix()} ({exc})", file=sys.stderr)
        return 1

    documento = generar_html(texto)

    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(documento, encoding="utf-8", newline="\n")
    except OSError as exc:
        print(
            f"FALLA: no se pudo escribir {destino.as_posix()} ({exc})", file=sys.stderr
        )
        return 1

    print(f"OK: {destino.as_posix()} ({len(documento.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":  # pragma: no cover - entrada por consola
    raise SystemExit(main())
