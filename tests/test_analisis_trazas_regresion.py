"""Regresión de los hallazgos congelados de la revisión nativa de T2b."""

import json
import re

import pytest

from scripts import analisis_trazas


def traza(pregunta: str = "consulta", **extra: object) -> dict:
    base: dict = {"modo": "planificado", "pregunta": pregunta, "pasos": []}
    return {**base, **{c: v for c, v in extra.items() if v is not None}}


def analizar(trazas: list, escenarios: dict | None = None) -> dict:
    defecto = {"escenarios_base": []}
    return analisis_trazas.analizar(trazas, escenarios or defecto)


CREDENCIALES = [
    ("status=ok password=example-pass", "example-pass"),
    ("status=ok token=example-secret", "example-secret"),
    ('{"password":"a\\"example"}', "example"),
    ("Authorization: Basic dTpwYQ==", "dTpwYQ=="),
]


@pytest.mark.parametrize(("pregunta", "secreto"), CREDENCIALES)
def test_redaccion(pregunta, secreto):
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any(secreto in salida for salida in salidas)
    # La marca se comprueba en la redacción de ingreso: la pregunta ya no se
    # copia a ninguna salida, así que el informe no tiene dónde mostrarla.
    assert analisis_trazas.MARCA_CREDENCIAL in analisis_trazas.redactar_texto(
        pregunta, None
    )


# Los tres hallazgos de la ronda 2 comparten un solo conducto: la pregunta de
# una traza sin `trace_id` ni `timestamp` se copiaba como cita. Cada caso se
# comprueba en las dos capas: la salida publicada y la redacción de ingreso.
GH = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
FUGAS = [
    pytest.param("header: Authorization: Basic dTpwYQ==", "dTpwYQ==", id="R1-001"),
    pytest.param(GH, GH, id="R1-002"),
    pytest.param(
        "Authorization: Basic dXNlcjpwd2Q= status=ok", "dXNlcjpwd2Q=", id="R3-001"
    ),
]


@pytest.mark.parametrize(("pregunta", "secreto"), FUGAS)
def test_redaccion_en_la_salida(pregunta, secreto):
    """Ninguna de las dos salidas publicadas lleva el credential."""
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any(secreto in salida for salida in salidas)


@pytest.mark.parametrize(("pregunta", "secreto"), FUGAS)
def test_redaccion_en_el_texto(pregunta, secreto):
    """La redacción de ingreso tapa el payload, no solo la cita de la traza."""
    redactado = analisis_trazas.redactar_texto(pregunta, None)
    assert secreto not in redactado
    assert analisis_trazas.MARCA_CREDENCIAL in redactado


# La marca `[credencial]` no es prueba de redacción previa: un valor con palabras
# propias delante de ella volvía intacto y publicaba el secreto. Solo la marca
# sola —o el esquema con la marca, que produce la pasada de autorización— es
# idempotencia.
MARCA_CON_COLA = [
    pytest.param("password=secreto [credencial]", "secreto", id="REG-001"),
    pytest.param("Authorization: secreto123 status=ok", "secreto123", id="REG-002"),
]


@pytest.mark.parametrize(("pregunta", "secreto"), MARCA_CON_COLA)
def test_marca_con_palabras_delante(pregunta, secreto):
    """Una palabra propia antes de la marca es un secreto, no un esquema."""
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any(secreto in salida for salida in salidas)
    redactado = analisis_trazas.redactar_texto(pregunta, None)
    assert secreto not in redactado
    assert redactado.startswith(pregunta.split("=")[0].split(":")[0])
    assert analisis_trazas.MARCA_CREDENCIAL in redactado


def test_marca_sola_sigue_siendo_idempotente():
    """La marca sola no se vuelve a redactar: es el caso que la justifica."""
    redactar = analisis_trazas.redactar_texto
    assert redactar("password=[credencial]", None) == "password=[credencial]"
    assert redactar("Authorization: Basic [credencial]", None).endswith(
        "Basic [credencial]"
    )
    # El campo ajeno que venía después se conserva: no es parte del secreto.
    assert redactar("Authorization: secreto123 status=ok", None).endswith("status=ok")
    # El corte de la asignación anidada tampoco agrega un corchete de más.
    assert redactar("log= password=[credencial]", None) == "log= password=[credencial]"


def citas(valor: object) -> list[str]:
    """Todas las citas `sin-trace-id@…` del informe, a cualquier profundidad."""
    if isinstance(valor, (dict, list)):
        hijos = valor.values() if isinstance(valor, dict) else valor
        return [cita for hijo in hijos for cita in citas(hijo)]
    return [valor] if isinstance(valor, str) and "sin-trace-id@" in valor[:14] else []


def test_cita_sin_texto_de_la_pregunta():
    """Sin `trace_id` ni `timestamp` la cita es una huella, nunca la pregunta."""
    pregunta = "urgente: necesito el estado del caso de ana@ejemplo.cl"
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    assert citas(r) and not any("urgente" in c or "ana@" in c for c in citas(r))
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    assert not any("urgente" in salida or "ana@" in salida for salida in salidas)
    una = analisis_trazas._cita({"pregunta": "una consulta"})
    assert una == analisis_trazas._cita({"pregunta": "una consulta"})
    assert una != analisis_trazas._cita({"pregunta": "otra consulta"})


SURROGATES = [
    pytest.param("\ud800 urgente", id="inicio"),
    pytest.param("a" * 45 + " \ud800 urgente", id="mas-alla-del-corte-viejo"),
]


@pytest.mark.parametrize("pregunta", SURROGATES)
def test_cita_con_unicode_malformado(pregunta):
    """Un surrogate suelto no puede romper la huella de la cita (REG-003)."""
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(pregunta=pregunta, latencia_seg=5.0, pasos=pasos)])
    assert citas(r)
    assert analisis_trazas.markdown(r).strip()
    assert json.dumps(r, ensure_ascii=False)


def escenarios(id_variante: str = " V01-control ") -> dict:
    variante: dict = {"id": id_variante, "variacion": "control", "pregunta": "x"}
    variante["esperado"] = {"responde": True, "documentos": []}
    base: dict = {"id": "V01", "consulta_original": "x"}
    base["variantes"] = [variante]
    return {"limite_turnos": 60, "escenarios_base": [base]}


def test_ids_de_escenarios():
    errores = analisis_trazas.validar_escenarios(escenarios())
    assert any("espacios alrededor" in error for error in errores)
    assert analisis_trazas.validar_escenarios(escenarios("V01-control")) == []
    real = analisis_trazas.cargar_escenarios()
    assert analisis_trazas.validar_escenarios(real) == []
    ids = [str(p["id"]) for p in analisis_trazas.escenarios_planos(real)]
    trazas = [
        traza(escenario_id=i, trace_id=f"t-{n}", latencia_seg=1.0)
        for n, i in enumerate(ids)
    ]
    resumen = analizar(trazas, real)["resumen"]
    assert resumen["escenarios_con_traza"] == len(ids)
    assert resumen["escenarios_sin_traza"] == []


def corpus_dominancia(con_herramientas):
    lento = traza(trace_id="t-global", latencia_seg=100.0, modo="planificado")
    if con_herramientas:
        lento["pasos"] = [{"nombre": "consultar_caso", "duracion_seg": 60.0}]
    otro = traza(trace_id="t-reactivo", latencia_seg=90.0, modo="reactivo")
    otro["pasos"] = [{"nombre": "crear_caso", "duracion_seg": 81.0}]
    return [lento, otro]


DOMINANCIA = [
    ("t-global", "la cola la produce una herramienta", True),
    ("t-reactivo", "esa cola no es tiempo de modelo", True),
    ("t-global", "no está dominado por herramientas", False),
]


@pytest.mark.parametrize(("trace_id", "frase", "herramientas"), DOMINANCIA)
def test_dominancia(trace_id, frase, herramientas):
    informe = analisis_trazas.markdown(analizar(corpus_dominancia(herramientas)))
    mias = [linea for linea in informe.splitlines() if trace_id in linea]
    assert any(frase in linea for linea in mias)
    if herramientas:
        assert not any("no está dominado por herramientas" in linea for linea in mias)


# La ronda 3 encontró cinco fugas del mismo conducto: el `trace_id` lo escribe el
# llamador y se publicaba como texto libre en cada cita, con la redacción de
# patrones como única defensa. La corrección es estructural —un id solo se
# publica si tiene forma de identificador; si no, su digest— y además cierra el
# patrón que faltaba en cada caso. Se comprueba en las dos salidas publicadas.
TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
DIGEST = 'Digest username="u", response="d4f8abc"'

CITAS_FUERA_DE_FORMA = [
    pytest.param("log=error password=Secreto1", "Secreto1", id="R1-001"),
    pytest.param(DIGEST, "d4f8abc", id="R1-002"),
    pytest.param(f'traza "{TOKEN}" del turno', TOKEN, id="R1-003"),
    pytest.param("log= password=Secreto1", "Secreto1", id="R3-001"),
    pytest.param(f'"{TOKEN}"', TOKEN, id="R3-002"),
    pytest.param("a\ud800 password=Secreto1", "Secreto1", id="R3-004-surrogate"),
    pytest.param(TOKEN, TOKEN, id="R1-003-sin-comillas"),
]


@pytest.mark.parametrize(("trace_id", "secreto"), CITAS_FUERA_DE_FORMA)
def test_trace_id_sin_forma_de_identificador_se_publica_como_digest(trace_id, secreto):
    """Un id que no es un identificador se cita por su huella, no por su texto."""
    pasos = [{"nombre": "consultar_caso", "duracion_seg": 2.0}]
    r = analizar([traza(trace_id=trace_id, latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    cita = analisis_trazas._cita({"trace_id": trace_id})
    assert re.fullmatch(r"id@[0-9a-f]{8}", cita)
    assert cita == analisis_trazas._cita({"trace_id": trace_id})
    assert all(cita in salida for salida in salidas)
    assert not any(secreto in salida for salida in salidas)


def test_la_cita_no_depende_de_la_corrida_y_el_uuid_se_conserva():
    """La cita es un digest estable; un uuid se lee igual que en la traza."""
    raro, uuid = "log= password=Secreto1", "3f1c0b52-8c1e-4f4a-9a6b-0d1f2e3a4b5c"
    uno, otro = (analizar([traza(trace_id=i, latencia_seg=1.0)]) for i in (raro, raro))
    con_uuid = analizar([traza(trace_id=uuid, latencia_seg=1.0)])
    assert json.dumps(uno) == json.dumps(otro)
    assert analisis_trazas.markdown(uno) == analisis_trazas.markdown(otro)
    assert re.fullmatch(r"id@[0-9a-f]{8}", analisis_trazas._cita({"trace_id": raro}))
    assert uuid in json.dumps(con_uuid, ensure_ascii=False)
    assert uuid in analisis_trazas.markdown(con_uuid)


PATRONES_DE_LA_RONDA_3 = [
    pytest.param("log= password=Secreto1", "Secreto1", id="R3-001"),
    pytest.param("Authorization: " + DIGEST, "d4f8abc", id="R1-002-autorizacion"),
    pytest.param(DIGEST, "d4f8abc", id="R1-002-sin-etiqueta"),
    pytest.param(f'"{TOKEN}"', TOKEN, id="R3-002"),
]


@pytest.mark.parametrize(("texto", "secreto"), PATRONES_DE_LA_RONDA_3)
def test_redaccion_de_los_patrones_de_la_ronda_3(texto, secreto):
    """La redacción de ingreso tapa estos casos aunque la cita sea un digest."""
    redactado = analisis_trazas.redactar_texto(texto, None)
    assert secreto not in redactado
    assert analisis_trazas.MARCA_CREDENCIAL in redactado


def test_el_corte_de_la_asignacion_no_desarma_la_clave_sensible():
    """Cortar la asignación anidada no puede perder el valor de la clave externa."""
    redactar = analisis_trazas.redactar_texto
    assert redactar("password=http://x", None) == "password=[credencial]"
    assert redactar("token: https://api.example/x?k=1", None) == "token: [credencial]"


# La revisión final encontró la cara opuesta: el endurecimiento de `Digest` se
# aplicó a cualquier esquema y a cualquier clave. El nombre de herramienta es un
# campo que sí se publica, así que el caso se comprueba en las dos salidas.
MARCA = analisis_trazas.MARCA_CREDENCIAL
SOBRE_REDACCION = [
    pytest.param(
        "Authorization: Bearer abc, status=denied", "abc", "status=denied", id="R1-001"
    ),
    pytest.param(
        "Authorization: Bearer abc123, status=ok", "abc123", "status=ok", id="R3-001"
    ),
    pytest.param("response_status=403", MARCA, "403", id="R1-002"),
    pytest.param(
        "security=enabled response_time=42", MARCA, "response_time=42", id="R3-002"
    ),
]


@pytest.mark.parametrize(("nombre", "ausente", "presente"), SOBRE_REDACCION)
def test_la_redaccion_no_sale_del_encabezado_digest(nombre, ausente, presente):
    """Redactar el payload no puede borrar los campos vecinos de la traza."""
    pasos = [{"nombre": nombre, "duracion_seg": 2.0}]
    r = analizar([traza(trace_id="t-sin-digest", latencia_seg=5.0, pasos=pasos)])
    salidas = [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]
    redactado = analisis_trazas.redactar_texto(nombre, None)
    assert presente in redactado and ausente not in redactado
    assert all(presente in salida and ausente not in salida for salida in salidas)


# El endurecimiento de `Digest` de la ronda anterior dejó tres defectos: un
# nombre de parámetro fuera de la lista blanca publicaba el hash, el escaneo
# arrancaba dentro de un valor comillado ajeno y el tramo se comía el registro
# siguiente. Los tres se comprueban en las dos salidas y en la redacción de
# ingreso: el nombre de herramienta es un campo que sí se publica.
HASH_DIGEST = "0123456789abcdef0123456789abcdef"


def salidas_del_nombre(nombre: str) -> list[str]:
    """Markdown y JSON del informe con ese nombre de herramienta."""
    pasos = [{"nombre": nombre, "duracion_seg": 2.0}]
    r = analizar([traza(trace_id="t-sin-digest", latencia_seg=5.0, pasos=pasos)])
    return [analisis_trazas.markdown(r), json.dumps(r, ensure_ascii=False)]


def test_un_parametro_de_digest_con_nombre_nuevo_no_deja_el_hash_a_la_vista():
    """`x+ext` es un nombre válido y el hash que viene detrás se redacta igual."""
    nombre = f'Digest x+ext="ok", response="{HASH_DIGEST}"'
    redactado = analisis_trazas.redactar_texto(nombre, None)
    salidas = salidas_del_nombre(nombre)
    assert HASH_DIGEST not in redactado
    assert MARCA in redactado
    assert all(HASH_DIGEST not in salida for salida in salidas)


def test_el_escaneo_de_digest_no_arranca_dentro_de_un_valor_comillado():
    """El detalle comillado conserva su valor y su comilla de cierre."""
    nombre = 'detail="computed digest response_status=403"'
    salidas = salidas_del_nombre(nombre)
    assert analisis_trazas.redactar_texto(nombre, None) == nombre
    assert all("response_status=403" in salida for salida in salidas)
    # Un fragmento con credencial adentro del detalle se redacta, pero la
    # comilla que cierra el valor sigue ahí: la pasada de pares necesita verla.
    con_credencial = 'detail="computed digest response=abc123"'
    assert analisis_trazas.redactar_texto(con_credencial, None) == (
        'detail="computed digest response=[credencial]"'
    )


def test_el_tramo_del_encabezado_digest_no_se_come_el_registro_siguiente():
    """El hash se redacta y el campo del registro que viene después se publica."""
    nombre = f'Digest response="{HASH_DIGEST}" response_status=403'
    redactado = analisis_trazas.redactar_texto(nombre, None)
    salidas = salidas_del_nombre(nombre)
    assert HASH_DIGEST not in redactado and "response_status=403" in redactado
    assert all(HASH_DIGEST not in salida for salida in salidas)
    assert all("response_status=403" in salida for salida in salidas)


def test_escribir_salida_con_unicode_malformado(tmp_path):
    """Un surrogate suelto en un campo publicado no rompe la escritura (R3-004)."""
    pasos = [{"nombre": "consulta\ud800r", "duracion_seg": 2.0}]
    r = analizar([traza(trace_id="id\ud800", latencia_seg=2.0, pasos=pasos)])
    ruta_json, ruta_markdown = analisis_trazas.escribir_salida(r, tmp_path)
    assert ruta_json.read_text(encoding="utf-8")
    assert ruta_markdown.read_text(encoding="utf-8")
