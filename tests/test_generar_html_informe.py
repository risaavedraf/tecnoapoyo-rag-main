"""Generador del HTML de impresión del informe EFT (S2, S9).

Los casos ejercen el contrato del conversor de dos maneras: por funciones
(`slug_github`, `generar_html`) cuando lo que se mira es la transformación, y
por la CLI en un proceso hijo cuando lo que se mira es el contrato de archivos y
el código de salida. El conversor se importa la primera vez que un caso lo
necesita, no al recolectar el módulo, para que la ausencia del script se lea
como un caso rojo por vez y no como un error de colección.

Dos decisiones de diseño se fijan aquí:

  1. **El slug es el de GitHub, no el de Python-Markdown.** El conversor por
     defecto traduce «Análisis» a `analisis` y deja las 19 anclas del
     `## Índice` del informe sin destino; el caso (c) mide ese contrato contra
     el documento real, no contra un fixture.
  2. **Las rutas de la CLI son relativas al directorio actual.** Por eso los
     casos de la CLI corren con `cwd=tmp_path` sobre un árbol propio: ningún
     caso escribe en `informe/` ni depende de su estado.
"""

import importlib
import re
import subprocess
import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ_PROYECTO / "scripts" / "generar_html_informe.py"
INFORME_REAL = RAIZ_PROYECTO / "informe" / "informe_tecnico_eft.md"
MARCADOR = "(redactar sin IA)"
NOTA = (
    "## 1. Caso organizacional\n\n"
    "Texto de relleno con una cifra citada (`informe/informe_tecnico.md:41`).\n"
)
SLUGS = [
    ("Índice", "índice"),
    ("Análisis del caso organizacional", "análisis-del-caso-organizacional"),
    (
        "1. Análisis del caso organizacional (IE4, IE8)",
        "1-análisis-del-caso-organizacional-ie4-ie8",
    ),
    (
        "2.d Justificación de decisiones de diseño y elección de modelos/herramientas (IE4)",
        "2d-justificación-de-decisiones-de-diseño-y-elección-de-modelosherramientas-ie4",
    ),
    (
        "4.b Análisis de registros de ejecución y propuesta de mejoras (IE10, IE12)",
        "4b-análisis-de-registros-de-ejecución-y-propuesta-de-mejoras-ie10-ie12",
    ),
]


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def generador():
    """Importa el script como módulo la primera vez que un caso lo pide."""
    carpeta = str(SCRIPT.parent)
    if carpeta not in sys.path:
        sys.path.insert(0, carpeta)
    return importlib.import_module("generar_html_informe")


def ejecutar(*argumentos, cwd):
    """Corre el conversor en un proceso hijo y devuelve el resultado."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, argumentos)],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
    )


def escribir_informe(carpeta, texto, nombre="informe/informe_tecnico_eft.md"):
    """Escribe el Markdown de entrada y devuelve su ruta."""
    ruta = carpeta / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    return ruta


# --------------------------------------------------------------------------
# Casos: slug e índices
# --------------------------------------------------------------------------
def test_slug_github_conserva_letras_acentuadas():
    """(a) Minúsculas, letras acentuadas conservadas, puntuación fuera."""
    obtenidos = {titulo: generador().slug_github(titulo) for titulo, _ in SLUGS}

    for titulo, esperado in SLUGS:
        assert obtenidos[titulo] == esperado, f"{titulo!r} dio {obtenidos[titulo]!r}"


def test_los_titulos_reciben_el_id_de_github():
    """(b) El id del título es el slug de GitHub, no el que pierde los acentos."""
    html = generador().generar_html(
        "## Índice\n\n### Análisis del caso organizacional\n\nTexto.\n"
    )

    assert '<h2 id="índice">Índice</h2>' in html
    assert '<h3 id="análisis-del-caso-organizacional">' in html


def test_las_anclas_del_indice_real_resuelven():
    """(c) Las 19 anclas del `## Índice` real apuntan a ids que existen.

    Es la prueba de aceptación: el índice enlaza con su slug ya escrito a mano
    en el Markdown, así que cualquier discrepancia con el slug del conversor
    deja un enlace muerto que un corrector descubre al hacer clic.
    """
    texto = INFORME_REAL.read_text(encoding="utf-8")
    indice = texto.split("## Índice", 1)[1].split("\n## ", 1)[0]
    anclas = re.findall(r"\]\(#([^)]+)\)", indice)
    ids = set(re.findall(r'id="([^"]+)"', generador().generar_html(texto)))

    faltantes = [ancla for ancla in anclas if ancla not in ids]

    assert faltantes == []
    assert len(anclas) == 19


def test_un_borrador_clasifica_cajas_y_notas():
    """(c bis) Cuatro espacios por redactar y dos notas, cada uno en su caja.

    Markdown une en una sola cita los bloques consecutivos separados por una
    línea en blanco: las tres conclusiones de la §7 llegan al conversor como un
    único `blockquote`. Si la caja no se parte por título, las dos reflexiones
    individuales pierden su espacio y quedan como prosa dentro de la caja de
    las conclusiones.
    """
    borrador = (
        f"> **Nota de alcance.** Las partes «{MARCADOR}» quedan marcadas.\n\n"
        "## Justificación\n\n"
        f"> **Justificación del equipo {MARCADOR}.**\n"
        ">\n"
        "> Espacio para la justificación.\n\n"
        "## Conclusiones\n\n"
        f"> **Conclusiones del equipo {MARCADOR}.**\n"
        ">\n"
        "> - Espacio para la conclusión.\n\n"
        f"> **Reflexión personal — Ricardo Saavedra {MARCADOR}.**\n"
        ">\n"
        "> Espacio para la primera reflexión.\n\n"
        f"> **Reflexión personal — Agustín Fernández {MARCADOR}.**\n"
        ">\n"
        "> Espacio para la segunda reflexión.\n\n"
        "## Referencias\n\n"
        "> **Nota sobre esta lista.** Nota final de ejemplo.\n"
    )
    html = generador().generar_html(borrador)

    titulos = re.findall(r'<div class="titulo">([^<]+)</div>', html)

    assert html.count('class="reflexion"') == 4
    assert html.count('class="nota"') == 2
    assert len(titulos) == 4
    assert sum(MARCADOR in titulo for titulo in titulos) == 4
    assert [titulo for titulo in titulos if "Reflexión personal" in titulo] == [
        "Reflexión personal — Ricardo Saavedra (redactar sin IA).",
        "Reflexión personal — Agustín Fernández (redactar sin IA).",
    ]


def test_el_informe_final_imprime_ambas_reflexiones_sin_recuadros_de_borrador():
    html = generador().generar_html(INFORME_REAL.read_text(encoding="utf-8"))

    assert '<h2 id="conclusiones">Conclusiones</h2>' in html
    assert "Reflexión personal - Ricardo Saavedra" in html
    assert "Reflexión personal - Agustín Fernández" in html
    assert 'class="reflexion"' not in html
    assert "[Espacio reservado" not in html
    assert MARCADOR not in html


# --------------------------------------------------------------------------
# Casos: cuerpo del documento
# --------------------------------------------------------------------------
def test_el_bloque_de_redaccion_es_una_caja_reflexion():
    """(d) El bloque cita una cita y se convierte en la caja con renglones."""
    html = generador().generar_html(
        "## Conclusiones\n\n"
        f"> **Conclusiones del equipo {MARCADOR}.**\n"
        ">\n"
        "> [Espacio reservado. Redactar sin apoyo de IA.]\n"
    )

    assert '<div class="reflexion">' in html
    assert "<blockquote>" not in html
    assert (
        '<div class="titulo">Conclusiones del equipo (redactar sin IA).</div>' in html
    )
    assert '<div class="lineas"></div>' in html
    assert "[Espacio reservado. Redactar sin apoyo de IA.]" in html


def test_la_nota_de_alcance_conserva_su_caja_de_nota():
    """(e) El marcador citado en prosa no convierte una nota en caja de escritura."""
    html = generador().generar_html(
        f"{NOTA}\n> **Nota de alcance.** Las partes «{MARCADOR}» quedan marcadas.\n"
    )

    assert '<div class="nota">' in html
    assert '<div class="reflexion">' not in html


def test_las_tablas_se_convierten_en_tablas_html():
    """(f) Una tabla con encabezado conserva cabecera y una fila por línea."""
    html = generador().generar_html(
        "**Tabla 1. Requisitos funcionales.**\n\n"
        "| ID | Requisito |\n"
        "|---|---|\n"
        "| RF1 | Responder con documentación |\n"
        "| RF2 | Abstenerse sin evidencia |\n"
    )

    assert "<table>" in html
    assert "<thead>" in html
    assert "<th>ID</th>" in html
    assert html.count("<tr>") == 3
    assert "<td>RF2</td>" in html


def test_la_figura_conserva_la_ruta_relativa():
    """(g) La imagen queda como figure con pie y `src` relativo a `informe/`."""
    html = generador().generar_html(
        "## 2.c Arquitectura\n\n"
        "![Arquitectura de la solución TecnoApoyo](figuras/arquitectura_eft.svg)\n"
    )

    assert (
        '<img alt="Arquitectura de la solución TecnoApoyo" src="figuras/arquitectura_eft.svg" />'
        in html
    )
    assert "<figure>" in html
    assert "<figcaption>Arquitectura de la solución TecnoApoyo</figcaption>" in html
    assert str(RAIZ_PROYECTO) not in html


def test_la_portada_es_un_bloque_centrado():
    """(h) El título y las líneas en negrita previas al índice forman la portada."""
    html = generador().generar_html(
        "# Informe técnico de prueba\n\n"
        "**Curso:** ISY0101\n\n"
        "**Integrantes:** Ricardo Saavedra y Agustín Fernández\n\n"
        f"> **Nota de alcance.** Texto con «{MARCADOR}».\n\n"
        "## Índice\n\n"
        "- [1. Caso organizacional](#1-caso-organizacional)\n"
    )

    portada = html.split('<header class="portada">', 1)[1].split("</header>", 1)[0]

    assert "<h1" in portada
    assert "<strong>Curso:</strong> ISY0101" in portada
    assert (
        "<strong>Integrantes:</strong> Ricardo Saavedra y Agustín Fernández" in portada
    )
    assert MARCADOR not in portada
    assert html.index('<div class="nota">') > html.index("</header>")


# --------------------------------------------------------------------------
# Casos: determinismo y estilo
# --------------------------------------------------------------------------
def test_dos_generaciones_del_mismo_markdown_son_identicas():
    """(i) Convertir dos veces el mismo texto no acumula ids ni cambia bytes."""
    texto = INFORME_REAL.read_text(encoding="utf-8")

    primera = generador().generar_html(texto)
    segunda = generador().generar_html(texto)

    assert primera == segunda


def test_dos_corridas_de_la_cli_son_identicas(tmp_path):
    """(j) Dos corridas seguidas dejan el HTML byte a byte igual."""
    escribir_informe(
        tmp_path,
        "# Informe\n\n## Índice\n\n- [1. Caso](#1-caso)\n\n## 1. Caso\n\nTexto.\n",
    )
    destino = tmp_path / "informe/eft_impresion.html"

    primera = ejecutar(cwd=tmp_path)
    bytes_primera = destino.read_bytes()
    segunda = ejecutar(cwd=tmp_path)

    assert primera.returncode == 0, primera.stderr
    assert segunda.returncode == 0, segunda.stderr
    assert destino.read_bytes() == bytes_primera


def test_el_estilo_de_impresion_es_a4_y_fluido():
    """(k) A4 con color exacto y reglas de corte, sin hojas de alto fijo.

    El último aserto cubre un defecto que se ve en el PDF y no en el Markdown:
    la tabla más ancha del informe lleva rutas de código largas en una celda, y
    sin una regla que permita cortar dentro de la palabra, esa celda impone un
    ancho mínimo mayor que la caja de texto y la tabla se sale del papel por la
    derecha, donde Chrome la recorta.
    """
    html = generador().generar_html(NOTA)

    assert "size: A4" in html
    assert "print-color-adjust: exact" in html
    assert "break-inside: avoid" in html
    assert "thead { display: table-header-group" in html
    assert "Segoe UI" in html
    assert "#1f3a5f" in html
    assert ".hoja" not in html
    assert "min-height: 296mm" not in html
    assert "overflow-wrap: anywhere" in html


def test_el_html_es_un_documento_completo():
    """(l) Doctype, idioma, codificación y título tomado del H1."""
    html = generador().generar_html(
        "# Informe técnico de prueba\n\n## 1. Caso\n\nTexto.\n"
    )

    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="es">' in html
    assert '<meta charset="utf-8">' in html
    assert "<title>Informe técnico de prueba</title>" in html


# --------------------------------------------------------------------------
# Casos: CLI
# --------------------------------------------------------------------------
def test_cli_usa_las_rutas_por_defecto(tmp_path):
    """(m) Sin argumentos escribe `informe/eft_impresion.html` junto al informe."""
    escribir_informe(tmp_path, NOTA)

    proceso = ejecutar(cwd=tmp_path)

    destino = tmp_path / "informe" / "eft_impresion.html"
    assert proceso.returncode == 0, proceso.stderr
    assert destino.is_file()
    assert "informe/eft_impresion.html" in proceso.stdout
    assert "<!DOCTYPE html>" in destino.read_text(encoding="utf-8")


def test_cli_acepta_rutas_explicitas(tmp_path):
    """(n) Con las dos rutas escribe donde se le pide y sale con 0."""
    origen = escribir_informe(tmp_path, NOTA, nombre="borrador.md")
    destino = tmp_path / "salida/impresion.html"

    proceso = ejecutar(origen, destino, cwd=tmp_path)

    assert proceso.returncode == 0, proceso.stderr
    assert destino.is_file()


def test_cli_falla_si_no_existe_el_markdown(tmp_path):
    """(o) Un Markdown ausente sale con 1, se nombra en stderr y no escribe."""
    destino = tmp_path / "salida.html"

    proceso = ejecutar(tmp_path / "inexistente.md", destino, cwd=tmp_path)

    assert proceso.returncode == 1
    assert "inexistente.md" in proceso.stderr
    assert not destino.exists()


def test_cli_rechaza_argumentos_de_mas(tmp_path):
    """(p) Un tercer argumento posicional es un error de uso: código 2."""
    escribir_informe(tmp_path, NOTA)

    proceso = ejecutar("uno.md", "dos.html", "tres.html", cwd=tmp_path)

    assert proceso.returncode == 2
    # El mensaje que distingue un error de argparse de un script ausente.
    assert "usage:" in proceso.stderr.lower()
