"""Comprobador estructural del informe final EFT (S3, S10, S11).

Los casos ejercen el contrato observable del script por su CLI: cada uno arma un
informe mínimo en `tmp_path` y mira qué reporta y con qué código sale. El script
es de solo lectura, así que nada de esto toca el informe real ni sus figuras.

El caso (g) es el borde que justifica comparar la etiqueta completa: un título
que dice `IE10` no cubre `IE1`, y una búsqueda por subcadena lo daría por bueno.
"""

import re
import subprocess
import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ_PROYECTO / "scripts" / "verificar_informe_eft.py"

ETIQUETAS = [f"IE{n}" for n in range(1, 13)]
FIGURA = "figuras/portada.png"


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def ejecutar(*argumentos, cwd=RAIZ_PROYECTO):
    """Corre el comprobador en un proceso hijo y devuelve el resultado."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, argumentos)],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )


def informe(etiquetas=ETIQUETAS, marcadores=3, figura=FIGURA, cola=""):
    """Markdown mínimo: un título por etiqueta, una figura, marcadores y cola."""
    lineas = ["# Informe técnico EFT", ""]
    lineas += [f"## Apartado {etiqueta}" for etiqueta in etiquetas]
    lineas += ["", f"![Figura 1. Portada.]({figura})", ""]
    lineas += [f"> **Reflexión {n} (redactar sin IA).**" for n in range(1, marcadores + 1)]
    lineas += ["", cola]
    return "\n".join(lineas) + "\n"


def escribir(tmp_path, texto, figuras=(FIGURA,)):
    """Escribe el informe en `tmp_path` y crea las figuras indicadas."""
    for figura in figuras:
        destino = tmp_path / figura
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(b"\x89PNG")
    ruta = tmp_path / "informe.md"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def etiquetas_reportadas(salida):
    """Etiquetas IE nombradas en la línea de falla de los títulos."""
    linea = next(linea for linea in salida.splitlines() if "etiquetas IE" in linea)
    return [token for token in linea.replace(",", " ").split() if re.fullmatch(r"IE\d+", token)]


# --------------------------------------------------------------------------
# Casos
# --------------------------------------------------------------------------
def test_informe_completo_pasa(tmp_path):
    """(a) Las cuatro comprobaciones en verde dan código 0 y el resumen OK."""
    ruta = escribir(tmp_path, informe())

    proceso = ejecutar(ruta)

    assert proceso.returncode == 0, proceso.stdout + proceso.stderr
    assert "OK" in proceso.stdout
    assert "FALLA" not in proceso.stdout


def test_etiquetas_ausentes_se_nombran(tmp_path):
    """(b) Sin IE7 ni IE12 el informe no cubre la rúbrica y ambas se nombran."""
    faltan = [etiqueta for etiqueta in ETIQUETAS if etiqueta not in ("IE7", "IE12")]
    ruta = escribir(tmp_path, informe(etiquetas=faltan))

    proceso = ejecutar(ruta)

    assert proceso.returncode == 1
    assert etiquetas_reportadas(proceso.stdout) == ["IE7", "IE12"]


def test_figura_ausente_se_nombra(tmp_path):
    """(c) Una figura que no existe se reporta con la ruta tal como se escribió."""
    ruta = escribir(tmp_path, informe(figura="figuras/ausente.png"), figuras=())

    proceso = ejecutar(ruta)

    assert proceso.returncode == 1
    assert "figuras/ausente.png" in proceso.stdout


def test_marcadores_insuficientes_falla(tmp_path):
    """(d) Dos marcadores no alcanzan: falta una de las tres partes sin IA."""
    ruta = escribir(tmp_path, informe(marcadores=2))

    proceso = ejecutar(ruta)

    assert proceso.returncode == 1
    assert "redactar sin IA" in proceso.stdout


def test_ruta_cruda_de_trazas_falla(tmp_path):
    """(e) Citar `data/output/` publica trazas crudas: la comprobación falla."""
    ruta = escribir(tmp_path, informe(cola="Fuente: data/output/trazas.jsonl"))

    proceso = ejecutar(ruta)

    assert proceso.returncode == 1
    assert "data/output/" in proceso.stdout


def test_ruta_explicita_desde_otro_directorio(tmp_path):
    """(f) Una ruta absoluta explícita funciona con otro cwd."""
    ruta = escribir(tmp_path, informe())

    proceso = ejecutar(ruta, cwd=tmp_path)

    assert proceso.returncode == 0, proceso.stdout + proceso.stderr


def test_ie10_no_cubre_ie1(tmp_path):
    """(g) `IE10` no satisface `IE1`: la etiqueta se compara completa."""
    ruta = escribir(tmp_path, informe(etiquetas=["IE10", "IE11", "IE12"]))

    proceso = ejecutar(ruta)

    assert proceso.returncode == 1
    reportadas = etiquetas_reportadas(proceso.stdout)
    assert reportadas == [f"IE{n}" for n in range(1, 10)]
