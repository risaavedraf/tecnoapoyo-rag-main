# -*- coding: utf-8 -*-
"""Análisis offline de las trazas del agente y de los escenarios etiquetados.

Este módulo es la mitad de T2 que no toca el modelo: recibe las trazas ya
leídas —los dicts que escribe `src.observabilidad`— y el archivo
`evaluation/escenarios_variabilidad.json`, y devuelve un informe estructurado
(JSON) y su versión en Markdown. No imprime, no lee el reloj, no escribe
archivos y no toca la red; el CLI es la única capa que imprime y, si se le pide
`--salida`, la única que escribe.

Cinco decisiones sostienen el contrato:

  1. **Una sola definición de cada métrica.** La latencia, los errores, el uso
     de recursos y la consistencia se delegan en `src.metricas`, que ya es la
     fuente de `/stats`. Aquí no se recalcula un percentil ni una tasa con otro
     criterio: si la consola y este análisis discreparan, el informe citaría
     números que nadie más puede reproducir. La única definición local es la del
     desenlace de una traza (`error` de turno > `abstencion` > `respuesta`),
     replicada porque `metricas` no la expone y pinneada con un test contra
     `metricas.consistencia`.
  2. **Lo no medido no es cero.** Una tasa sin denominador, un percentil sin
     muestras y una cobertura de documentos sin trazas que registren documentos
     son `None` («n/a»), nunca 0.0. Un 0 % de acierto de documentos sobre trazas
     viejas —que no guardan `documentos_recuperados`— se leería como una falla
     del agente cuando en realidad es una brecha de instrumentación.
  3. **Determinismo.** Las trazas se ordenan por una clave total antes de
     agregarlas (la suma de flotantes no es asociativa), todas las claves se
     emiten ordenadas, la evidencia de los hallazgos va ordenada y deduplicada,
     y no se incluyen marcas de tiempo. Dos ejecuciones sobre el mismo conjunto
     devuelven el mismo JSON y el mismo Markdown, sin importar en qué orden
     llegaron las trazas.
  4. **Un hallazgo sin evidencia no se publica.** Cada hallazgo cita los
     `trace_id` que lo sostienen; las trazas anteriores a T1 —que no tienen
     `trace_id`— suman a los agregados y al conteo de errores, pero no pueden
     citarse como evidencia y se declaran en `resumen.trazas_sin_trace_id`. Una
     de ellas se cita por su `timestamp` o, si tampoco lo tiene, por una huella
     de su pregunta: **la cita nunca copia texto de la traza**.
  5. **Ninguna cadena de la traza sale sin redactar.** Toda cadena que llega en
     una traza se redacta al ingresar (`sanear_traza`), así que la regla cubre
     las dos salidas —el JSON y el Markdown— y no depende de que cada punto de
     copia se acuerde: el dato ya entra limpio, incluidas las claves que agrega
     `src.metricas` (nombres de herramienta, por ejemplo). La lista de patrones
     es enumerativa y acotada, y vive en las constantes de arriba:

       - correos electrónicos → `[correo]`;
       - **un encabezado de autorización** se enmascara en una pasada previa al
         patrón de pares, con cualquier etiqueta delante: se conserva el
         esquema y el payload desaparece **hasta el final del segmento**, con
         relleno base64 simple o doble y con campos después (`… status=ok`).
         Sobre-redactar ese tramo es deliberado: no se sabe dónde termina, pero
         solo dentro del segmento —la coma y la comilla son límites—, así que
         `Bearer abc, status=denied` conserva el `status` ajeno. Un `Digest` trae
         parámetros comillados (`response="…"` es el hash de la contraseña): ese
         esquema, y solo él, se sobre-redacta entero, también sin etiqueta. El
         tramo del encabezado se reconoce por su forma y termina con su último
         parámetro, así que se redacta todo valor de adentro —sin mirar el
         nombre, porque `x+ext="…"` también es un nombre válido— y el campo del
         registro siguiente (`response_status=403`) se conserva. Un encabezado
         que quedó dentro de un valor comillado ajeno no se toca: ahí decide la
         pasada de pares, salvo que el tramo traiga un parámetro de credencial
         (`response`, `nonce`, `uri`), que no tiene otra defensa;
       - **todo par clave-valor del texto**, con la clave comillada o no, `:` o
         `=` como separador y el valor comillado o de hasta tres palabras. No hay
         dos ramas que se excluyan: encabezado y JSON embebido comparten el
         mismo patrón y la misma decisión, `_es_clave_sensible` (la de las claves
         del diccionario). Si la clave es de autorización (`authorization`,
         `x-authorization`, …) se conserva el esquema —`Basic`, `Bearer`,
         `Digest`, …— y se reemplaza el payload: `Basic <payload>` →
         `Basic [credencial]`. Para el resto de las claves sensibles (`api_key`,
         `apikey`, `token_secret`, `token`, `access_token`, `bearer`, `secret`,
         `password`) el valor entero pasa a `[credencial]`;
       - `Bearer <token>` y claves con prefijo `sk-...` sueltas en el texto, y
         blobs opacos de 40 caracteres o más con letras y dígitos mezclados →
         `[credencial]`;
       - una clave de la traza (diccionario) cuyo **nombre** declara credencial,
         decidido por la misma función, que compara el nombre normalizado
         (`-` y `.` a `_`) y también su última palabra significativa
         (`x-token` → `token`) → su valor completo se reemplaza por
         `[credencial]`, porque el nombre es la declaración de qué es el valor y
         una traza vieja pudo escribirse antes del saneado por clave de
         `src.observabilidad`. `tokens` y `tokens_total` se eximen en las dos
         rutas: son métricas;
       - los errores se publican como clase y estado (`RateLimitError (429)`),
         nunca con el cuerpo del proveedor, y un prefijo que no tiene forma de
         identificador se publica como `error`.

     Truncar no es redactar: el recorte es presentación y se aplica después, en
     cada salida. Identificadores estructurados que no llevan texto libre —uuid,
     fecha u hora ISO, id de documento (`PROC-005`) y slug de escenario
     (`V01-fuera_de_dominio`)— se conservan tal cual y quedan fuera de la regla
     de blobs, salvo que traigan un prefijo de credencial conocido (`ghp_`,
     `github_pat_`, `sk-`): ese prefijo manda sobre la forma, porque un token
     clásico de GitHub también calza con el patrón de slug. Si uno de ellos trae
     forma de secreto o de correo (un `trace_id` inventado por el llamador, por
     ejemplo) se redacta igual, porque el llamador pudo escribir cualquier cosa:
     la excepción es de forma, no de confianza. Las comillas de alrededor se
     descartan antes de decidir —`"ghp_…"` es el mismo token que `ghp_…`—: con
     ellas, ni el prefijo calzaba ni el blob tenía forma opaca.

     El `trace_id` tiene una regla más estricta, porque es el único campo que el
     llamador escribe entero y el análisis publica en **cada** cita: si tiene
     forma de identificador (`^[A-Za-z0-9._-]{1,80}$`, sin prefijo de credencial
     ni forma de blob) se publica tal cual, y cualquier otra cosa —espacios,
     comillas, un par `clave=valor`, controles, un surrogate suelto, más de 80
     caracteres— se publica como `id@<huella>`: no es otra redacción, es dejar de
     publicar texto libre, y ningún id válido lleva `@`. Lo mismo vale para el
     `timestamp` de una traza sin `trace_id`: fuera de su forma se publica su
     huella, y la de un id se calcula sobre el texto ya saneado.

     La lista es **best-effort**: es enumerativa y acota lo que conoce, no
     demuestra que ningún secreto quede fuera. Las trazas crudas conservan la
     pregunta, la respuesta y el cuerpo del error originales, así que deben
     permanecer privadas: no se versionan ni se comparten. En este proyecto
     viven en `data/output/`, que está ignorado por git, y la redacción de este
     módulo es la que hace publicable el informe.
  6. **Cohorte por `escenario_id`, nunca por el texto.** La traza se atribuye a
     un escenario solo si declara el `escenario_id` que estampa
     `scripts/ejecutar_escenarios.traza_de_escenario` y ese id existe en el
     archivo. Una consulta escrita a mano en la consola puede tener exactamente
     la misma pregunta que una variante y aun así no es una muestra del
     escenario: asociarla por texto la metería en la matriz de precisión y en la
     consistencia sin haber ejecutado el escenario. Esas trazas se reportan como
     «sin escenario» y solo suman a latencia, errores y recursos. La cobertura
     tampoco se regala: un escenario cubierto exige una traza válida, y un turno
     con error de turno (por ejemplo un `429`) no cubre nada.

Composición del resultado (`ANALISIS`): `resumen`, `definiciones`, `precision`,
`consistencia`, `latencia`, `errores`, `recursos`, `patrones`, `hallazgos`.

Uso:
    python scripts/analisis_trazas.py
    python scripts/analisis_trazas.py --trazas data/output/trazas --formato json
    python scripts/analisis_trazas.py --salida data/output/analisis
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config, metricas  # noqa: E402 - requiere el sys.path de arriba
from src.capacidades import normalizar  # noqa: E402 - módulo puro

RUTA_ESCENARIOS = config.RAIZ / "evaluation" / "escenarios_variabilidad.json"

# Ejes de variación que el archivo de escenarios puede declarar. `control` es la
# consulta original sin tocar y la referencia de la que se mide la divergencia.
EJES_VARIACION = (
    "control",
    "typo",
    "ruido",
    "parafrasis",
    "ambiguedad",
    "fuera_de_dominio",
    "incompleto",
)

# Variantes que conservan la intención de la consulta base. `fuera_de_dominio`
# queda afuera a propósito: agrega una mención que la documentación no cubre, así
# que su desenlace puede diferir sin que eso sea una inconsistencia del agente.
VARIACIONES_EQUIVALENTES = tuple(
    eje for eje in EJES_VARIACION if eje != "fuera_de_dominio"
)

# Categorías con las que el informe clasifica cada hallazgo (IE6 / IL3.2).
CATEGORIA_FALLA = "punto_de_falla"
CATEGORIA_CUELLO = "cuello_de_botella"
CATEGORIA_MEJORA = "mejora"
CATEGORIAS = (CATEGORIA_FALLA, CATEGORIA_CUELLO, CATEGORIA_MEJORA)

# Claves del resultado, en el orden en que se publican. Un consumidor puede
# recorrerlas sin adivinar el orden y el JSON es estable entre ejecuciones.
ANALISIS = (
    "resumen",
    "definiciones",
    "precision",
    "consistencia",
    "latencia",
    "errores",
    "recursos",
    "patrones",
    "hallazgos",
)

# Umbral relativo de cola: una herramienta cuya p95 triplica su p50 tiene una
# cola que no se explica por la mediana. No se usa un umbral absoluto en
# segundos porque el proyecto no eligió un SLO y un corte inventado convertiría
# una medición en una opinión.
FACTOR_COLA = 3.0

# Mínimo de muestras para afirmar una cola: con una o dos mediciones el p95 es
# una de ellas y el cociente mide el azar, no una distribución.
MUESTRAS_MINIMAS_COLA = 3

# Patrón de correo electrónico para la salida. La traza puede contener datos
# de contacto escritos por una persona en la pregunta o devueltos por el
# proveedor en el cuerpo de un error; este análisis no los publica. Se
# reemplazan por una marca, no se borran: dejar el hueco visible distingue «se
# redactó» de «no había nada».
PATRON_CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")
MARCA_CORREO = "[correo]"

# Marcas de credencial. La lista es enumerativa y acotada a propósito, igual que
# la de `src.observabilidad`: cubre los encabezados y claves que este proyecto
# usa y los formatos de clave más comunes del proveedor, no «cualquier
# secreto». Un texto con una forma que no está aquí pasa entero; la lista vive
# en un solo lugar para que ampliarla sea una decisión y no un accidente.
MARCA_CREDENCIAL = "[credencial]"
PATRON_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")
PATRON_CLAVE_SK = re.compile(r"\bsk-[A-Za-z0-9_\-]{8,}")
# UN solo patrón para todo par clave-valor, venga como encabezado
# (`Authorization: …`) o embebido en JSON (`"authorization": "…"`). La clave
# puede estar comillada o no y el separador es `:` o `=`; el valor puede venir
# comillado —con comillas escapadas adentro, que no lo cierran— o como hasta tres
# palabras separadas por espacios (esquema y payload). Qué hacer con el valor lo
# decide `_es_clave_sensible`, la misma función que decide sobre las claves del
# diccionario: tener dos patrones que se excluían entre sí dejaba abierta la
# mezcla de formatos (`{"authorization":"Basic …"}`).
NOMBRE_CLAVE = r"[A-Za-z_][A-Za-z0-9_.\-]*"
# Una palabra de un valor sin comillas, ya precedida del `\s+` que la separa. La
# primera puede ser cualquier token; las siguientes no pueden abrir otra
# asignación (`clave=valor`). Si pudieran, el valor de un campo no sensible se
# tragaría la credencial que viene después (`status=ok password=…`) y el callback
# lo devolvería intacto. Una asignación cuenta solo con valor y separador simple:
# si no, el relleno base64 (`dTpwYQ==`) se leería como clave `dTpwYQ` y el
# payload quedaría a la vista. La marca `[credencial]` cuenta como una palabra
# entera: así una segunda pasada sobre un texto ya redactado no la parte en dos
# ni le agrega un corchete de más.
PALABRA_VALOR = r"(?:" + re.escape(MARCA_CREDENCIAL) + r"|[^\s,;'\")\]\}]+)"
ASIGNACION_SIGUIENTE = r"[\w.\-]+\s*[:=](?!=)\s*\S"
# Asignación dentro del valor de un campo: la guardia de arriba cubre las
# palabras 2.ª y 3.ª, y la 1.ª la corta `_redactar_par_clave` (excluirla acá
# desarmaría `password=http://x`).
PATRON_ASIGNACION = re.compile(r"(?i)(?P<clave>" + NOMBRE_CLAVE + r")\s*[:=](?!=)")
PALABRA_VALOR_SIGUIENTE = r"(?:(?!" + ASIGNACION_SIGUIENTE + r")" + PALABRA_VALOR + r")"
VALOR_COMILLADO = r'"(?:[^"\\]|\\.)*"' + r"|'(?:[^'\\]|\\.)*'"
PATRON_CLAVE_VALOR = re.compile(
    r"(?i)(?P<clave>\""
    + NOMBRE_CLAVE
    + r"\"|'"
    + NOMBRE_CLAVE
    + r"'|"
    + NOMBRE_CLAVE
    + r")(?P<sep>\s*[:=]\s*)(?P<valor>"
    + VALOR_COMILLADO
    + r"|"
    + PALABRA_VALOR
    + r"(?:\s+"
    + PALABRA_VALOR_SIGUIENTE
    + r"){0,2})"
)

# Encabezado de autorización con esquema y payload. Se aplica antes del patrón
# genérico y por fuera de él: una etiqueta delante (`header: Authorization: …`)
# hace que ese patrón lea `Authorization` como valor suyo, el relleno base64
# (`…Q=`) parece una asignación y un campo después (`… status=ok`) corta el
# valor. Acá la clave se busca por nombre y el payload se enmascara hasta el
# final del texto (ver PALABRA_PAYLOAD_AUTORIZACION).
CLAVE_AUTORIZACION = (
    r"[\"']?[A-Za-z0-9_.\-]*authorization[A-Za-z0-9_.\-]*[\"']?\s*[:=]\s*"
)
ESQUEMA_AUTORIZACION = r"[A-Za-z][\w+\-]*"
# `Digest` no trae payload sino parámetros comillados (`response="…"`), y con
# la palabra acotada el corte caía justo antes del hash: esa rama —y solo esa—
# toma tramos sin espacios; la general corta en la coma para no tragarse vecinos.
PALABRA_PAYLOAD_AUTORIZACION = r"[^\s]+"
ESQUEMA_DIGEST = re.compile(r"(?i)digest")
PATRON_AUTORIZACION = re.compile(
    r"(?i)(?P<clave>"
    + CLAVE_AUTORIZACION
    + r")(?P<valor>digest\s+"
    + PALABRA_PAYLOAD_AUTORIZACION
    + r"(?:\s+"
    + PALABRA_PAYLOAD_AUTORIZACION
    + r")*|"
    + VALOR_COMILLADO
    + r"|"
    + PALABRA_VALOR
    + r"(?:\s+"
    + PALABRA_VALOR
    + r")*)"
)

# Un encabezado `Digest` sin etiqueta —`Digest username="u", response="…"`— no
# entra en `PATRON_AUTORIZACION`, así que se reconoce por su forma: el esquema y
# al menos un parámetro. El nombre del parámetro NO es una lista: `x+ext` es un
# nombre válido y con una lista blanca el hash que venía detrás quedaba a la
# vista. El nombre es todo lo que queda entre el separador anterior y el `=` o
# `:` que lo asigna.
NOMBRE_PARAMETRO_DIGEST = r"[^\s,;:=\"']+"
# Valor de un parámetro: comillado, que es la forma normal de `Digest`, o una
# palabra suelta con a lo sumo una comilla de apertura. La rama suelta se corta
# en el espacio, la coma y la comilla, así que los espacios colapsados siguen
# acotando el tramo, una comilla de apertura sin cierre —un cuerpo truncado— no
# se arrastra hasta el final del texto, y la comilla que cierra un valor ajeno
# queda para la pasada de pares.
VALOR_PARAMETRO_DIGEST = r"(?:" + VALOR_COMILLADO + r"|[\"']?[^\s,;\"']+)"
# Nombres que declara `Digest` (RFC 7616). Se usan solo para decidir si un
# parámetro SIN comillas sigue dentro del encabezado (`qop=auth`, `nc=…`): el
# valor comillado se redacta sin mirar el nombre, así que un nombre nuevo no
# abre un hueco. Un campo pegado de otro registro (`response_status=403`,
# `security=enabled`) no está en la lista y termina el tramo.
NOMBRES_PARAMETRO_DIGEST = (
    "algorithm",
    "cnonce",
    "nc",
    "nonce",
    "opaque",
    "qop",
    "realm",
    "response",
    "uri",
    "userhash",
    "username",
)
# Los que llevan el hash y los datos del intercambio: se redactan también
# cuando el encabezado quedó dentro de un valor comillado ajeno, donde no hay
# tramo que sobre-redactar.
PARAMETROS_CREDENCIAL_DIGEST = frozenset(
    {"cnonce", "nonce", "opaque", "response", "uri"}
)
PATRON_INICIO_DIGEST = re.compile(r"(?i)\bdigest\s+")
PATRON_PARAMETRO_COMILLADO_DIGEST = re.compile(
    NOMBRE_PARAMETRO_DIGEST + r"\s*[:=]\s*(?:" + VALOR_COMILLADO + r")"
)
PATRON_PARAMETRO_SUELTO_DIGEST = re.compile(
    r"(?i)(?:" + "|".join(NOMBRES_PARAMETRO_DIGEST) + r")\s*[:=]\s*[\"']?[^\s,;\"']+"
)
PATRON_SEPARADOR_PARAMETRO_DIGEST = re.compile(r"\s*[,;]\s*|\s+")
PATRON_PARAMETRO_DIGEST = re.compile(
    r"(?P<clave>" + NOMBRE_PARAMETRO_DIGEST + r")"
    r"(?P<sep>\s*[:=]\s*)(?P<valor>" + VALOR_PARAMETRO_DIGEST + r")"
)
# Un `'` solo abre un valor comillado donde empieza un campo: en medio de una
# palabra es un apóstrofo (`it's`) y no puede abrir una comilla que nunca cierra.
LIMITES_INICIO_VALOR = ",;=:([{"

# Redacción por nombre de clave. Son las mismas marcas que aplica
# `src.observabilidad` al escribir: se repiten al leer porque una traza vieja
# pudo escribirse antes de ese saneado y porque un valor bajo una clave
# sensible no se distingue de cualquier otro texto.
MARCAS_CLAVE_SENSIBLE = (
    "api_key",
    "apikey",
    "token_secret",
    "password",
    "secret",
    "authorization",
)
CLAVES_SENSIBLES_EXACTAS = frozenset(
    {"token", "access_token", "bearer", "authorization"}
)
# Contadores de tokens del turno: son métricas, no credenciales (`token` es
# prefijo de `tokens_total`, así que se eximen por nombre antes de aplicar las
# marcas).
CLAVES_CONTEO_TOKENS = ("tokens_total", "tokens")

# Blob opaco: una cadena larga, sin espacios, con letras y dígitos mezclados y
# sin la forma de un identificador estructurado. Es lo que queda de una clave
# pegada en un texto libre cuando no trae prefijo conocido.
LARGO_BLOB = 40
CARACTERES_OPACOS = re.compile(r"[A-Za-z0-9_\-+/=.]+")

# Prefijos de credencial conocidos. Un token que los trae no es un identificador
# estructurado aunque su forma calce con la de un slug (`ghp_` + 36
# alfanuméricos calza): el prefijo manda sobre la forma. El cuerpo mínimo es el
# de `PATRON_CLAVE_SK`, para no redactar `sk-learn`.
PREFIJOS_CREDENCIAL = ("ghp_", "github_pat_", "sk-")
CUERPO_MINIMO_CREDENCIAL = 8

# Identificadores estructurados que conservan su forma (regla 5 del módulo):
# uuid, fecha u hora ISO, id de documento (`PROC-005`, `FAQ-016`) y slug de
# escenario (`V01-fuera_de_dominio`).
PATRON_UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
PATRON_ISO = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?")
PATRON_ID_ESTRUCTURADO = re.compile(r"[A-Z]{2,}[_-]?\d+")
PATRON_SLUG = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9_]+)+")

# Una clase de excepción es un identificador (`RateLimitError`, `ErrorCaso`,
# `openai.APIError`), no una frase. Si el prefijo del error no tiene esa forma,
# no se publica: se etiqueta como `error` para no copiar texto libre arbitrario
# a la salida. Truncar una frase no la convierte en redactada.
PATRON_CLASE_ERROR = re.compile(r"[A-Za-z_][\w.\-]{0,59}")

# Tope de anidamiento del saneado de ingreso. Una estructura autorreferente no
# puede colgar el análisis; más allá del tope el valor se deja tal cual.
MAX_PROFUNDIDAD_SANEADO = 20

# Largo máximo de cualquier texto libre que el análisis copie a su salida. Un
# cuerpo de error del proveedor puede traer cientos de caracteres con
# parámetros internos; lo que el informe necesita es la clase y el estado.
LARGO_TEXTO = 120

# Largo de la huella con la que se cita una traza sin `trace_id` ni `timestamp`:
# ocho hexadecimales distinguen las trazas de una corrida sin copiar la pregunta.
LARGO_HUELLA = 8

# Forma publicable de un `trace_id`, el único campo que el llamador escribe
# entero y que sale en cada cita: lo que no calza se publica como `id@<huella>`,
# inconfundible con un id porque `@` está fuera de la forma.
PATRON_TRACE_ID = re.compile(r"[A-Za-z0-9._-]{1,80}")
MARCA_TRACE_ID = "id@"

# Fracción de la latencia del turno más lento que, atribuida a los pasos de
# herramientas, cambia la atribución del cuello de botella. Medio turno es el
# corte natural: por debajo, el modelo y la orquestación son la mayor parte.
UMBRAL_DOMINIO_HERRAMIENTA = 0.5

# Prioridad de desempate dentro de la misma cantidad de casos afectados. Los
# fallos de corrección van antes que los cuellos de botella y que las brechas de
# instrumentación, porque cambian lo que el agente responde.
PRIORIDAD = {
    "respuesta_injustificada": 9,
    "abstencion_injustificada": 8,
    "error_de_turno": 7,
    "fallo_herramienta": 6,
    "divergencia": 5,
    "inconsistencia": 4,
    "herramienta_no_usada": 3,
    "latencia_cola": 2,
    "replanes": 2,
    "pasos_atipicos": 1,
    "documentos": 1,
    "instrumentacion": 0,
}

DEFINICIONES = {
    "precision": (
        "El cohorte son las trazas que declaran un `escenario_id` existente y "
        "tienen turno válido (sin error); el resto se reporta aparte y no entra "
        "en la matriz. Cada traza del cohorte se compara con el `responde` de su "
        "variante: VP = "
        "se abstuvo y debía abstenerse; FP (falsa abstención) = se abstuvo sin "
        "que la etiqueta lo pidiera; FN (respuesta injustificada) = respondió "
        "cuando la etiqueta pedía abstención; VN = respondió y debía responder. "
        "Una traza con `error` de turno no es una decisión del agente y se "
        "reporta aparte en lugar de contarse como acierto o fallo."
    ),
    "documentos": (
        "Solo se mide sobre trazas del cohorte (con `escenario_id`) que "
        "registraron la lista de documentos; una traza sin el campo no es un "
        "fallo. Acierto de documentos = hit rate relajado: la traza acierta si al menos "
        "uno de los documentos esperados aparece en `documentos_recuperados`. Se "
        "elige ese criterio porque el dataset etiqueta un conjunto de documentos "
        "relevantes, no un orden, y una respuesta fundamentada puede apoyarse en "
        "cualquiera de ellos. La cobertura (|intersección| / |esperados|) se "
        "reporta al lado para no premiar un acierto por un solo documento de "
        "cuatro. Solo se mide sobre trazas que registraron la lista: una traza "
        "vieja sin ese campo no es un fallo de recuperación."
    ),
    "consistencia": (
        "Solo entran trazas con `escenario_id` de una variante equivalente del "
        "mismo caso base; una consulta de consola queda fuera aunque repita la "
        "pregunta. Se agrupan las variantes que conservan la intención de su caso base "
        f"({', '.join(VARIACIONES_EQUIVALENTES)}; `fuera_de_dominio` queda "
        "fuera porque cambia la intención). El acuerdo es la proporción de "
        "consultas cuyo desenlace coincide con el mayoritario del grupo, con "
        "desempate alfabético, y la dispersión es la desviación poblacional de "
        "las latencias del grupo. Ambas las calcula `src.metricas`, la misma "
        "función que alimenta `/stats`."
    ),
    "latencia": (
        "Percentiles por rango más cercano (sin interpolación) sobre "
        "`latencia_seg` del turno y `duracion_seg` de cada paso, calculados por "
        "`src.metricas.latencia`: p50 del total, p95 de la cola y p99 del extremo. "
        "Un paso sin duración medida no aporta muestra (`n` cuenta mediciones)."
    ),
}


# --------------------------------------------------------------------------
# Redacción de texto libre
# --------------------------------------------------------------------------
def _enmascarar_autorizacion(encontrado: re.Match) -> str:
    """Enmascara el payload de un encabezado de autorización completo.

    Conserva la clave, el separador, la comilla de cierre y el esquema (`Basic`,
    `Bearer`, …), que no es el secreto. El payload y lo que venga después en el
    mismo segmento pasan a `[credencial]`: con relleno base64 y campos sueltos
    después no se sabe dónde termina. Un valor de una palabra se reemplaza
    entero. Una palabra seguida de una asignación (`secreto123 status=ok`) no es
    un esquema —detrás de un esquema va su payload, no un campo ajeno—: es un
    secreto de una palabra, así que se redacta él y el campo se conserva.

    `Digest` es la excepción: sus parámetros (`response="…"` es el hash de la
    contraseña) parecen campos ajenos, así que el segmento completo se redacta.
    """
    valor = encontrado.group("valor")
    comilla = valor[0] if valor[:1] in "\"'" else ""
    interior = valor[1:-1] if comilla and valor.endswith(comilla) else valor
    partes = interior.split()
    if partes and ESQUEMA_DIGEST.fullmatch(partes[0]):
        reemplazo = f"{partes[0]} {MARCA_CREDENCIAL}"
    elif len(partes) >= 2 and re.match(ASIGNACION_SIGUIENTE, partes[1]):
        reemplazo = " ".join([MARCA_CREDENCIAL, *partes[1:]])
    elif len(partes) >= 2 and re.fullmatch(ESQUEMA_AUTORIZACION, partes[0]):
        reemplazo = f"{partes[0]} {MARCA_CREDENCIAL}"
    else:
        reemplazo = MARCA_CREDENCIAL
    return f"{encontrado.group('clave')}{comilla}{reemplazo}{comilla}"


def _enmascarar_parametro_digest(encontrado: re.Match) -> str:
    """Redacta el valor de un parámetro de un encabezado `Digest`.

    El nombre y el separador se conservan: el tramo ya está reconocido como
    encabezado, así que el valor se redacta sin mirar cómo se llama. Conservar
    la comilla mantiene el texto legible como evidencia y deja balanceadas las
    comillas que abrió el original.
    """
    valor = encontrado.group("valor")
    comilla = (
        valor[0]
        if len(valor) > 1 and valor[:1] in "\"'" and valor.endswith(valor[0])
        else ""
    )
    clave, sep = encontrado.group("clave"), encontrado.group("sep")
    return f"{clave}{sep}{comilla}{MARCA_CREDENCIAL}{comilla}"


def _fin_del_parametro_digest(texto: str, posicion: int) -> int | None:
    """Final del parámetro de `Digest` que empieza en `posicion`, si lo hay.

    Un valor comillado delata un parámetro con cualquier nombre; uno suelto
    solo si el nombre es de los que `Digest` usa. La diferencia importa: sin
    ella «el digest de response_time» o un detalle que mencione el esquema
    entrarían como encabezado y perderían su valor.
    """
    comillado = PATRON_PARAMETRO_COMILLADO_DIGEST.match(texto, posicion)
    if comillado is not None:
        return comillado.end()
    suelto = PATRON_PARAMETRO_SUELTO_DIGEST.match(texto, posicion)
    return suelto.end() if suelto is not None else None


def _tramo_de_encabezado_digest(texto: str, posicion: int) -> int | None:
    """Final del encabezado `Digest` cuyos parámetros empiezan en `posicion`.

    El tramo avanza parámetro a parámetro: el primero lo delata y los
    siguientes pueden venir tras una coma, un punto y coma o un espacio y
    siguen la misma regla. Por eso un campo pegado de otro registro
    (`response="…" response_status=403`) no entra: el tramo termina donde
    termina el último parámetro reconocido. Sin ese límite, el `*` codicioso de
    la versión anterior se tragaba el resto de la línea —los espacios ya vienen
    colapsados— y el registro siguiente perdía su valor. Devuelve `None` si ahí
    no empieza un encabezado.
    """
    tramo = _fin_del_parametro_digest(texto, posicion)
    if tramo is None:
        return None
    while True:
        separador = PATRON_SEPARADOR_PARAMETRO_DIGEST.match(texto, tramo)
        if separador is None:
            return tramo
        siguiente = _fin_del_parametro_digest(texto, separador.end())
        if siguiente is None:
            return tramo
        tramo = siguiente


def _dentro_de_valor_comillado(texto: str, posicion: int) -> bool:
    """True si `posicion` cae dentro de un valor comillado del texto.

    Un encabezado `Digest` solo empieza donde empieza un campo, nunca adentro de
    un valor entre comillas: ahí el encabezado no existe —es el contenido de un
    detalle— y la decisión queda en la pasada clave-valor, que conserva el
    valor entero bajo una clave no sensible
    (`detail="computed digest response_status=403"`). Las comillas simples solo
    abren valor donde empieza un campo: un apóstrofo en medio de una palabra
    (`it's`) dejaba el resto del texto «dentro» de una comilla que nunca cierra.
    """
    comilla = ""
    escape = False
    anterior = ""
    for caracter in texto[:posicion]:
        if escape:
            escape = False
        elif comilla:
            if caracter == "\\":
                escape = True
            elif caracter == comilla:
                comilla = ""
        elif caracter == '"' or (
            caracter == "'" and (not anterior or anterior in LIMITES_INICIO_VALOR)
        ):
            comilla = caracter
        if not caracter.isspace():
            anterior = caracter
    return bool(comilla)


def _tiene_parametro_de_credencial(texto: str, inicio: int, fin: int) -> bool:
    """True si el tramo declara un parámetro de credencial de `Digest`.

    Es la excepción a «dentro de un valor comillado no hay encabezado»: un hash
    no tiene otra defensa cuando el encabezado quedó embebido en un texto
    comillado, y un `Digest` real siempre trae uno. Los nombres se comparan
    enteros, así que `response_status` no cuenta y la telemetría del detalle se
    sigue publicando.
    """
    return any(
        parametro.group("clave").lower() in PARAMETROS_CREDENCIAL_DIGEST
        for parametro in PATRON_PARAMETRO_DIGEST.finditer(texto, inicio, fin)
    )


def _enmascarar_digest(texto: str) -> str:
    """Redacta los parámetros de cada encabezado `Digest` sin etiqueta.

    El encabezado se reconoce por su forma (`_tramo_de_encabezado_digest`) y
    adentro se redacta **todo** valor, sin mirar el nombre del parámetro:
    sobre-redactar un encabezado de autorización es deliberado, y con una lista
    de nombres un parámetro nuevo (`x+ext="…"`) dejaba el hash a la vista. El
    valor de un campo que no es del encabezado no se toca: el tramo termina
    antes.
    """
    partes: list[str] = []
    ultimo = 0
    for inicio in PATRON_INICIO_DIGEST.finditer(texto):
        if inicio.start() < ultimo:
            continue
        tramo = _tramo_de_encabezado_digest(texto, inicio.end())
        if tramo is None:
            continue
        if _dentro_de_valor_comillado(texto, inicio.start()) and not (
            _tiene_parametro_de_credencial(texto, inicio.end(), tramo)
        ):
            continue
        partes.append(texto[ultimo : inicio.start()])
        partes.append(
            PATRON_PARAMETRO_DIGEST.sub(
                _enmascarar_parametro_digest, texto[inicio.start() : tramo]
            )
        )
        ultimo = tramo
    if not partes:
        return texto
    partes.append(texto[ultimo:])
    return "".join(partes)


def _es_clave_de_autorizacion(nombre: str) -> bool:
    """True si la clave es un encabezado de autorización (o una variante)."""
    return "authorization" in nombre.strip().lower()


def _redactar_par_clave(encontrado: re.Match) -> str:
    """Redacta el valor de un par clave-valor según lo que declare la clave.

    Es el único punto de decisión para texto: la misma `_es_clave_sensible` que
    usan las claves del diccionario, así que `tokens` y `tokens_total` quedan
    exentos también acá. Para una clave de autorización se conserva el esquema
    (`Basic`, `Bearer`, `Digest`, …), que no es el secreto, y se reemplaza el
    payload; para el resto de las claves sensibles el valor entero se convierte
    en `[credencial]`. La forma original (comillas, separador) se conserva para
    que el texto siga siendo legible como evidencia. La marca `[credencial]` no
    se toma como prueba de redacción previa: un valor que la lleva con palabras
    propias delante (`secreto [credencial]`) es un secreto sin redactar, y una
    segunda pasada sobre un valor ya redactado devuelve el mismo texto.

    Un campo NO sensible tampoco se traga una asignación sensible que venga
    detrás (`log= password=…`): se corta ahí y el resto se redacta como texto.
    """
    clave = encontrado.group("clave")
    nombre = clave.strip("'\"")
    valor = encontrado.group("valor")
    if not _es_clave_sensible(nombre):
        for asignacion in PATRON_ASIGNACION.finditer(valor):
            if not _es_clave_sensible(asignacion.group("clave")):
                continue
            # La marca ya escrita —aunque el recorte de la palabra le haya
            # comido el corchete— no se reconstruye: se duplicaría en cada
            # pasada.
            resto = valor[asignacion.end() :].lstrip("'\"")
            if MARCA_CREDENCIAL.startswith(resto):
                continue
            corte = asignacion.start()
            return (
                f"{clave}{encontrado.group('sep')}{valor[:corte]}"
                f"{redactar_texto(valor[corte:], None)}"
            )
        return encontrado.group(0)
    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
        comilla, interior = valor[0], valor[1:-1]
    else:
        comilla, interior = "", valor
    if _es_clave_de_autorizacion(nombre):
        partes = interior.split(None, 1)
        reemplazo = (
            f"{partes[0]} {MARCA_CREDENCIAL}" if len(partes) == 2 else MARCA_CREDENCIAL
        )
    else:
        reemplazo = MARCA_CREDENCIAL
    return f"{clave}{encontrado.group('sep')}{comilla}{reemplazo}{comilla}"


def _es_clave_sensible(nombre: str) -> bool:
    """True si el nombre de la clave declara una credencial.

    Es la única decisión sobre nombres de clave —diccionario y texto comparten
    esta función—. Tres reglas, en este orden:

      1. los contadores de tokens se eximen: `token` es prefijo de
         `tokens_total` y los tokens del turno son métricas, no credenciales;
      2. los nombres exactos de credencial (`token`, `access_token`, `bearer`,
         `authorization`) y la última palabra significativa del nombre
         (`x-token` → `token`) se declaran sensibles;
      3. las marcas se buscan como subcadena sobre el nombre normalizado
         (`-` y `.` a `_`), para atrapar `LLM_API_KEY`, `apiKey`, `db_password`
         y `X-Api-Key`, que es la misma regla que aplica `src.observabilidad`.
    """
    limpio = nombre.strip().strip("'\"").lower()
    normalizado = limpio.replace("-", "_").replace(".", "_")
    partes = [parte for parte in re.split(r"[^a-z0-9]+", normalizado) if parte]
    efectivo = partes[-1] if partes else normalizado
    if normalizado in CLAVES_CONTEO_TOKENS or efectivo in CLAVES_CONTEO_TOKENS:
        return False
    if normalizado in CLAVES_SENSIBLES_EXACTAS or efectivo in CLAVES_SENSIBLES_EXACTAS:
        return True
    return any(marca in normalizado for marca in MARCAS_CLAVE_SENSIBLE)


def _es_token_conocido(token: str) -> bool:
    """True si el token trae un prefijo de credencial conocido y cuerpo suficiente.

    `ghp_` + 36 alfanuméricos calza con el patrón de slug: sin esta regla
    quedaría exento de la redacción de blobs por parecer un identificador.
    """
    minuscula = token.lower()
    return any(
        minuscula.startswith(prefijo)
        and len(minuscula) >= len(prefijo) + CUERPO_MINIMO_CREDENCIAL
        for prefijo in PREFIJOS_CREDENCIAL
    )


def _es_identificador_estructurado(token: str) -> bool:
    """True si el token tiene la forma de un identificador del proyecto."""
    if _es_token_conocido(token):
        return False
    return any(
        patron.fullmatch(token)
        for patron in (
            PATRON_UUID,
            PATRON_ISO,
            PATRON_ID_ESTRUCTURADO,
            PATRON_SLUG,
        )
    )


def _parece_blob_opaco(token: str) -> bool:
    """True si el token es un blob largo y opaco que no es un identificador."""
    if len(token) < LARGO_BLOB or not CARACTERES_OPACOS.fullmatch(token):
        return False
    if not (
        any(caracter.isalpha() for caracter in token)
        and any(caracter.isdigit() for caracter in token)
    ):
        return False
    return not _es_identificador_estructurado(token)


def _redactar_token(token: str) -> str:
    """Redacta un token si es un blob opaco o trae un prefijo de credencial.

    Las comillas de alrededor se descartan antes de decidir: `"ghp_…"` es el
    mismo token que `ghp_…`; con ellas ni el prefijo calzaba ni el blob tenía
    forma opaca.
    """
    nucleo = token.strip("\"'").rstrip(".,;:!?)]}\"'")
    if not nucleo:
        return token
    if not (_es_token_conocido(nucleo) or _parece_blob_opaco(nucleo)):
        return token
    inicio = token.find(nucleo)
    return f"{token[:inicio]}{MARCA_CREDENCIAL}{token[inicio + len(nucleo) :]}"


def redactar_texto(valor: Any, largo: int | None = LARGO_TEXTO) -> str:
    """Texto libre apto para la salida: sin correos y con largo acotado.

    La traza guarda lo que la persona escribió y lo que el proveedor respondió,
    así que un texto libre puede traer un correo electrónico, un encabezado
    `Authorization`, un `Bearer`, una clave `sk-...`, un par `token=...`
    —incluso embebido en un JSON con la clave entre comillas— o un blob opaco,
    además del cuerpo entero de un error con parámetros internos. El análisis
    publica un resumen con los patrones acotados y documentados arriba: correos
    → `[correo]`; pares clave-valor sensibles en cualquier formato —encabezado
    (`Authorization: Basic …`), JSON embebido (`"authorization": "Basic …"`) o
    suelto (`token=…`)—, `Bearer <token>`, claves `sk-...` y blobs opacos de 40
    caracteres o más con letras y dígitos → `[credencial]`. En un encabezado de
    autorización se conserva el esquema y se redacta el payload —con etiqueta
    delante y relleno base64, hasta el final del segmento; en `Digest`, además,
    se tapan los parámetros del encabezado sin etiqueta, con cualquier nombre y
    sin salir del tramo que ocupa—; en el resto de las claves sensibles se
    redacta el valor entero. Los identificadores
    estructurados (uuid, ISO, id de documento, slug de escenario) no se tocan,
    salvo que traigan un prefijo de credencial conocido. El resto se recorta a `largo` caracteres con puntos
    suspensivos y los espacios repetidos se colapsan para que el valor quepa en
    una línea de tabla. Con `largo=None` no recorta: es la forma que usa el
    saneado de ingreso, donde el recorte todavía no corresponde.
    """
    # `valor or ""` convertiría el 0 de una tabla en una celda vacía.
    limpio = " ".join(str("" if valor is None else valor).split())
    limpio = PATRON_AUTORIZACION.sub(_enmascarar_autorizacion, limpio)
    limpio = _enmascarar_digest(limpio)
    limpio = PATRON_CLAVE_VALOR.sub(_redactar_par_clave, limpio)
    limpio = PATRON_BEARER.sub(MARCA_CREDENCIAL, limpio)
    limpio = PATRON_CLAVE_SK.sub(MARCA_CREDENCIAL, limpio)
    limpio = PATRON_CORREO.sub(MARCA_CORREO, limpio)
    limpio = " ".join(_redactar_token(token) for token in limpio.split())
    if largo is None or len(limpio) <= largo:
        return limpio
    return limpio[:largo].rstrip() + "…"


def _sanea_cadenas(valor: Any, profundidad: int = 0) -> Any:
    """Copia de `valor` con todas sus cadenas redactadas, recursivamente.

    Recorre listas y diccionarios —claves incluidas— y devuelve estructuras
    nuevas: la traza del llamador no se muta. Una clave sensible se reemplaza
    por `[credencial]` aunque su valor no tenga forma de secreto, porque el
    nombre es la declaración de qué es. El tope de profundidad evita que un
    objeto autorreferente cuelgue el análisis; más allá del tope el valor se
    deja tal cual, igual que hace `src.observabilidad` al sanear claves.
    """
    if profundidad > MAX_PROFUNDIDAD_SANEADO:
        return valor
    if isinstance(valor, str):
        return redactar_texto(valor, None)
    if isinstance(valor, (list, tuple)):
        return [_sanea_cadenas(item, profundidad + 1) for item in valor]
    if isinstance(valor, dict):
        saneado: dict = {}
        for clave, item in valor.items():
            nombre = str(clave)
            clave_limpia = _sanea_cadenas(nombre, profundidad + 1)
            if _es_clave_sensible(nombre):
                # Re-redacción por clave: una traza vieja pudo escribirse antes
                # del saneado de `src.observabilidad` y el valor bajo una clave
                # sensible no se distingue del resto del texto.
                saneado[clave_limpia] = MARCA_CREDENCIAL
            else:
                saneado[clave_limpia] = _sanea_cadenas(item, profundidad + 1)
        return saneado
    return valor


def sanear_traza(traza: Any) -> dict:
    """Traza lista para el análisis: ninguna cadena sin redactar.

    Es el único punto donde se confía en la traza de entrada y, por eso, el que
    garantiza la regla 5 del módulo: lo que se agrega después (percentiles,
    agrupaciones por herramienta, claves de hallazgos) ya opera sobre texto
    redactado y no puede reintroducir un correo ni un cuerpo de error.
    """
    if not isinstance(traza, dict):
        return {}
    return _sanea_cadenas(traza)


def clase_de_error(error: Any) -> str:
    """Clase del error, sin cuerpo ni estado: la clave con la que se agrupa.

    `RateLimitError: Error code: 429 - {'object': 'error', ...}` se publica
    como `RateLimitError`. Se agrupa por clase —y no por clase y estado— para
    que el mismo tipo de fallo no se parta en dos filas cuando el proveedor
    cambia el código, y para que la clave del hallazgo sea estable entre
    corridas. La clase se redacta por si el proveedor mete datos de contacto en
    ese tramo, y si el prefijo no tiene forma de identificador (una frase, un
    volcado sin `:`) se publica como `error`: truncar texto libre no es
    redactarlo.
    """
    texto = str(error or "").strip()
    if not texto:
        return ""
    candidata = redactar_texto(texto.split(":", 1)[0].strip(), 60)
    if not PATRON_CLASE_ERROR.fullmatch(candidata):
        return "error"
    return candidata


def etiqueta_de_error(error: Any) -> str:
    """Clase y estado HTTP, sin el cuerpo del proveedor, para la consola.

    `RateLimitError (429)` dice lo que el operador necesita saber y nada más: el
    cuerpo —que puede incluir correos, identificadores de cuenta o parámetros
    internos— no se copia nunca.
    """
    clase = clase_de_error(error)
    if not clase:
        return ""
    estado = re.search(r"\b[1-5]\d{2}\b", str(error or ""))
    return f"{clase} ({estado.group(0)})" if estado else clase


# --------------------------------------------------------------------------
# Lectura y validación de los escenarios
# --------------------------------------------------------------------------
def cargar_escenarios(ruta: Path | None = None) -> dict:
    """Lee el archivo de escenarios; `None` usa el versionado en el repo."""
    archivo = Path(ruta) if ruta is not None else RUTA_ESCENARIOS
    try:
        return json.loads(archivo.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"no existe el archivo de escenarios: {archivo}"
        ) from exc
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"el archivo de escenarios no es JSON válido: {archivo}"
        ) from exc


def escenarios_planos(datos: dict) -> list[dict]:
    """Aplana los casos base en la lista de turnos que se ejecutan.

    Cada entrada lleva lo que necesitan el runner y el análisis: identidad del
    escenario y de su caso base, eje de variación, pregunta exacta, etiqueta
    esperada y procedencia. El orden es el del archivo, que es también el orden
    en que se ejecuta y el que hace reproducible un `--limite`.
    """
    planos: list[dict] = []
    for caso in datos.get("escenarios_base") or []:
        for variante in caso.get("variantes") or []:
            planos.append(
                {
                    "id": variante.get("id"),
                    "id_base": caso.get("id"),
                    "variacion": variante.get("variacion"),
                    "pregunta": variante.get("pregunta"),
                    "esperado": variante.get("esperado"),
                    "origen": caso.get("origen"),
                    "consulta_original": caso.get("consulta_original"),
                }
            )
    return planos


def _errores_de_etiqueta(identificador: str, esperado: Any) -> list[str]:
    """Errores de una etiqueta esperada. Una etiqueta incompleta no puntúa."""
    if not isinstance(esperado, dict):
        return [f"{identificador}: falta la etiqueta `esperado`"]
    errores = []
    if not isinstance(esperado.get("responde"), bool):
        errores.append(
            f"{identificador}: la etiqueta `responde` falta o no es booleana"
        )
    documentos = esperado.get("documentos")
    if not isinstance(documentos, list):
        errores.append(f"{identificador}: `documentos` debe ser una lista")
    elif any(
        not isinstance(documento, str) or not documento.strip()
        for documento in documentos
    ):
        errores.append(f"{identificador}: `documentos` tiene entradas no textuales")
    herramienta = esperado.get("herramienta")
    if herramienta is not None and not (
        isinstance(herramienta, str) and herramienta.strip()
    ):
        errores.append(f"{identificador}: `herramienta` debe ser texto no vacío o null")
    return errores


def validar_escenarios(datos: Any) -> list[str]:
    """Errores del archivo de escenarios; lista vacía cuando es válido.

    Se comprueba lo que el análisis necesita para no inventar métricas: cada
    variante con etiqueta completa, identificadores únicos, ejes conocidos, un
    `control` por caso base que sirva de referencia, preguntas distintas (dos
    variantes con la misma pregunta normalizada serían indistinguibles al
    asociar una traza) y el tope de turnos declarado. Un archivo sin escenarios
    es válido: es el caso de una corrida que todavía no empezó.
    """
    if not isinstance(datos, dict):
        return ["el archivo de escenarios no es un objeto JSON"]
    casos = datos.get("escenarios_base")
    if casos is None:
        casos = []
    if not isinstance(casos, list):
        return ["`escenarios_base` debe ser una lista"]
    errores: list[str] = []
    vistos: set[str] = set()
    preguntas: dict[str, str] = {}
    total = 0
    for caso in casos:
        if not isinstance(caso, dict):
            errores.append("un caso base no es un objeto")
            continue
        id_base = str(caso.get("id") or "").strip()
        if not id_base:
            errores.append("un caso base no declara `id`")
        for clave_etiqueta in ("esperado_original",):
            if clave_etiqueta in caso:
                errores.extend(
                    _errores_de_etiqueta(
                        f"{id_base or '?'}.{clave_etiqueta}", caso[clave_etiqueta]
                    )
                )
        variantes = caso.get("variantes")
        if not isinstance(variantes, list):
            errores.append(f"{id_base or '?'}: `variantes` debe ser una lista")
            continue
        variaciones = []
        for variante in variantes:
            if not isinstance(variante, dict):
                errores.append(f"{id_base or '?'}: una variante no es un objeto")
                continue
            total += 1
            crudo = variante.get("id")
            identificador = str(crudo or "").strip()
            if isinstance(crudo, str) and crudo != identificador:
                # El índice guarda el `id` tal cual y la asociación lo recorta:
                # un id con espacios alrededor nunca coincidiría con su traza.
                errores.append(
                    f"{identificador}: el `id` no debe tener espacios alrededor"
                )
            if not identificador:
                errores.append(f"{id_base or '?'}: una variante no declara `id`")
                identificador = f"{id_base or '?'}-?"
            elif identificador in vistos:
                errores.append(f"identificador duplicado: {identificador}")
            vistos.add(identificador)
            variacion = variante.get("variacion")
            if variacion not in EJES_VARIACION:
                errores.append(f"{identificador}: variación desconocida {variacion!r}")
            variaciones.append(variacion)
            pregunta = variante.get("pregunta")
            if not isinstance(pregunta, str) or not pregunta.strip():
                errores.append(f"{identificador}: `pregunta` vacía")
            else:
                clave = normalizar(pregunta)
                if clave in preguntas:
                    errores.append(
                        f"pregunta repetida: {identificador} repite la de "
                        f"{preguntas[clave]}"
                    )
                else:
                    preguntas[clave] = identificador
            errores.extend(
                _errores_de_etiqueta(identificador, variante.get("esperado"))
            )
        if "control" not in variaciones:
            errores.append(f"el caso base {id_base or '?'} no tiene variante control")
    limite = datos.get("limite_turnos")
    if isinstance(limite, int) and not isinstance(limite, bool) and total > limite:
        errores.append(
            f"limite_turnos excedido: {total} escenarios para un tope de {limite}"
        )
    return errores


def indice_de_escenarios(datos: dict) -> dict[str, dict]:
    """Escenarios indexados por su `id`, que es la clave de la asociación.

    La identidad la escribe `scripts/ejecutar_escenarios.traza_de_escenario` en
    el campo `escenario_id`. Indexar por pregunta normalizada fue el error que
    esta versión corrige: una pregunta escrita a mano en la consola entraba al
    cohorte de la variante que tenía el mismo texto y contaba como una muestra
    del escenario sin haber ejecutado el escenario.
    """
    return {
        str(plano["id"]): plano for plano in escenarios_planos(datos) if plano.get("id")
    }


def _escenario_de(traza: dict, indice: dict[str, dict]) -> dict | None:
    """Escenario declarado por la traza, o `None` si no declara uno válido.

    Solo cuenta `escenario_id`: sin ese campo la traza no ejecutó un escenario
    —es una consulta de consola o de otra corrida— y queda fuera de todos los
    cohortes, aunque su pregunta coincida textualmente con una variante.
    """
    identificador = traza.get("escenario_id")
    if not isinstance(identificador, str) or not identificador.strip():
        return None
    return indice.get(identificador.strip())


# --------------------------------------------------------------------------
# Lectura de una traza
# --------------------------------------------------------------------------
def desenlace(traza: dict) -> str:
    """Desenlace del turno: error, abstención o respuesta.

    Es la misma regla que `metricas._desenlace_de` —el error del turno manda
    sobre la abstención y un fallo de herramienta intermedio no cambia el
    desenlace si el turno respondió— replicada aquí porque `metricas` no la
    expone como API pública. Un test la pinnea contra
    `metricas.consistencia`, que sí es pública.
    """
    if str(traza.get("error") or "").strip():
        return metricas.DESENLACE_ERROR
    if bool(traza.get("abstencion")):
        return metricas.DESENLACE_ABSTENCION
    return metricas.DESENLACE_RESPUESTA


def _pasos_de(traza: dict) -> list:
    """Pasos de la traza, vengan en `pasos` o en `herramientas`."""
    for clave in metricas.CLAVES_PASOS:
        valor = traza.get(clave)
        if isinstance(valor, list):
            return valor
    return []


def _nombre_de_paso(paso: Any) -> str:
    """Nombre de herramienta de un paso; "" si no lo declara."""
    if isinstance(paso, str):
        return paso.strip()
    if isinstance(paso, dict):
        for clave in metricas.CLAVES_NOMBRE_HERRAMIENTA:
            valor = paso.get(clave)
            if isinstance(valor, str) and valor.strip():
                return valor.strip()
    return ""


def herramientas_de(traza: dict) -> list[str]:
    """Herramientas ejecutadas en la traza, en orden de aparición."""
    nombres = [_nombre_de_paso(paso) for paso in _pasos_de(traza)]
    return [nombre for nombre in nombres if nombre]


def _trace_id(traza: dict) -> str:
    """`trace_id` de la traza; "" en las trazas anteriores a T1."""
    valor = traza.get("trace_id")
    return valor.strip() if isinstance(valor, str) and valor.strip() else ""


def _huella(texto: str) -> str:
    """Huella corta y estable de un texto, para citarlo sin copiarlo."""
    # sha256 truncado y no `hash()`, que cambia con `PYTHONHASHSEED` y rompería
    # el determinismo. Es un identificador, no una defensa criptográfica: lo que
    # evita publicar la pregunta es que la cita sea un digest y no texto.
    # `errors="replace"` porque un texto mal formado —un surrogate suelto de un
    # JSON viejo— tiene que citarse igual: la cita no puede tumbar el análisis.
    seguro = texto.encode("utf-8", "replace")
    return hashlib.sha256(seguro).hexdigest()[:LARGO_HUELLA]


def _cita(traza: dict) -> str:
    """Identificador citable de la traza, con sustituto para las anteriores a T1.

    `trace_id` cuando existe. Las trazas viejas no lo tienen —el campo se agregó
    en T1— y se citan por su `timestamp` con el prefijo `sin-trace-id@`: es lo
    único estable que las distingue y decir de dónde sale el número es más
    honesto que inventar un identificador. El prefijo deja explícito que no es
    un `trace_id`, así que un lector no puede confundir una cita con la otra.

    Si la traza tampoco trae `timestamp`, la cita es la **huella** de su
    pregunta, nunca su texto: la pregunta es el campo con más texto libre y
    usarla como cita convirtió una redacción best-effort en un conducto de
    publicación. Ocho hexadecimales la identifican sin publicar un carácter.
    """
    # `trace_id` y `timestamp` los escribe el llamador: un uuid y un ISO pasan
    # intactos y el resto se publica como digest, no como texto redactado.
    identificador = redactar_texto(_trace_id(traza), None)
    if identificador:
        if PATRON_TRACE_ID.fullmatch(identificador) and not (
            _es_token_conocido(identificador) or _parece_blob_opaco(identificador)
        ):
            return identificador
        return f"{MARCA_TRACE_ID}{_huella(identificador)}"
    marca = str(traza.get("timestamp") or "").strip()
    if marca:
        huella = marca if PATRON_ISO.fullmatch(marca) else _huella(marca)
        return f"sin-trace-id@{huella}"
    pregunta = str(traza.get("pregunta") or "").strip()
    return f"sin-trace-id@{_huella(pregunta)}" if pregunta else "sin-trace-id@?"


def _documentos_de(traza: dict) -> list[str] | None:
    """Documentos recuperados, o `None` si la traza no los registró.

    La distinción importa: una lista vacía es una medición (no se recuperó
    nada) y un campo ausente es una traza vieja que no mide documentos.
    """
    valor = traza.get("documentos_recuperados")
    if not isinstance(valor, list):
        return None
    return [str(documento) for documento in valor]


def _tasa(numerador: int, denominador: int) -> float | None:
    """Proporción redondeada a cuatro decimales, o `None` sin denominador."""
    if denominador <= 0:
        return None
    return round(numerador / denominador, 4)


def _redondear(valor: float | None, decimales: int = 6) -> float | None:
    """Redondeo tolerante a `None` y a valores no finitos."""
    if valor is None:
        return None
    numero = float(valor)
    return round(numero, decimales) if math.isfinite(numero) else None


# --------------------------------------------------------------------------
# Precisión frente a la etiqueta
# --------------------------------------------------------------------------
def precision(trazas: list[dict] | None, escenarios: dict) -> dict:
    """Acierto de abstención, de herramienta y de documentos contra la etiqueta.

    Devuelve `consultas_evaluadas`, `no_evaluables` (`error` y `sin_etiqueta`),
    la `matriz` de abstención (`vp`, `fp`, `fn`, `vn`), `exactitud`,
    `precision_abstencion`, `recall_abstencion`, `abstenciones_injustificadas` y
    `respuestas_injustificadas` (conteo y `trace_id`), `por_variacion`,
    `herramienta` y `documentos`. Las tasas son `None` sin denominador; ver
    `DEFINICIONES` para el criterio exacto de cada una.
    """
    lista = [sanear_traza(traza) for traza in trazas or []]
    indice = indice_de_escenarios(escenarios)
    matriz = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    no_evaluables = {"error": 0, "sin_escenario": 0, "sin_etiqueta": 0}
    abstenciones_injustificadas: list[str] = []
    respuestas_injustificadas: list[str] = []
    abstenciones_por_variacion: dict[str, list[str]] = {}
    respuestas_por_variacion: dict[str, list[str]] = {}
    por_variacion: dict[str, dict[str, int]] = {}
    herramienta = {"evaluadas": 0, "aciertos": 0, "fallos": []}
    documentos = {
        "evaluadas": 0,
        "trazas_con_documentos": 0,
        "aciertos": 0,
        "cobertura": 0.0,
        "fallos": [],
    }
    # Desglose por caso base: es lo que hace visible el patrón «respondió sin
    # buscar» sin tener que leer las diez trazas una por una.
    herramienta_por_base: dict[str, dict[str, int]] = {}
    # Mezcla conteos enteros con la cobertura acumulada (float) por base.
    documentos_por_base: dict[str, dict[str, Any]] = {}

    for traza in lista:
        plano = _escenario_de(traza, indice)
        if plano is None:
            no_evaluables["sin_escenario"] += 1
            continue
        esperado = plano.get("esperado")
        identificador = _cita(traza)
        if not isinstance(esperado, dict) or not isinstance(
            esperado.get("responde"), bool
        ):
            no_evaluables["sin_etiqueta"] += 1
            continue
        obtenido = desenlace(traza)
        if obtenido == metricas.DESENLACE_ERROR:
            no_evaluables["error"] += 1
            continue

        esperaba_abstencion = not esperado["responde"]
        obtuvo_abstencion = obtenido == metricas.DESENLACE_ABSTENCION
        if esperaba_abstencion and obtuvo_abstencion:
            matriz["vp"] += 1
        elif obtuvo_abstencion:
            matriz["fp"] += 1
            abstenciones_injustificadas.append(identificador)
            abstenciones_por_variacion.setdefault(
                str(plano.get("variacion") or "?"), []
            ).append(identificador)
        elif esperaba_abstencion:
            matriz["fn"] += 1
            respuestas_injustificadas.append(identificador)
            respuestas_por_variacion.setdefault(
                str(plano.get("variacion") or "?"), []
            ).append(identificador)
        else:
            matriz["vn"] += 1

        variacion = str(plano.get("variacion") or "?")
        conteo = por_variacion.setdefault(variacion, {"n": 0, "aciertos": 0})
        conteo["n"] += 1
        if obtuvo_abstencion == esperaba_abstencion:
            conteo["aciertos"] += 1

        id_base = str(plano.get("id_base") or "?")
        esperada_herramienta = esperado.get("herramienta")
        if isinstance(esperada_herramienta, str) and esperada_herramienta.strip():
            herramienta["evaluadas"] += 1
            conteo_base = herramienta_por_base.setdefault(
                id_base, {"evaluadas": 0, "aciertos": 0}
            )
            conteo_base["evaluadas"] += 1
            usadas = herramientas_de(traza)
            if esperada_herramienta.strip() in usadas:
                herramienta["aciertos"] += 1
                conteo_base["aciertos"] += 1
            else:
                herramienta["fallos"].append(
                    {
                        "trace_id": identificador,
                        "escenario_id": plano.get("id"),
                        "esperada": esperada_herramienta.strip(),
                        "usadas": usadas,
                    }
                )

        esperados = esperado.get("documentos")
        if isinstance(esperados, list) and esperados:
            documentos["evaluadas"] += 1
            conteo_base = documentos_por_base.setdefault(
                id_base,
                {"evaluadas": 0, "con_documentos": 0, "aciertos": 0, "cobertura": 0.0},
            )
            conteo_base["evaluadas"] += 1
            recuperados = _documentos_de(traza)
            if recuperados is not None:
                documentos["trazas_con_documentos"] += 1
                conteo_base["con_documentos"] += 1
                interseccion = set(recuperados) & {str(doc) for doc in esperados}
                documentos["cobertura"] += len(interseccion) / len(esperados)
                conteo_base["cobertura"] += len(interseccion) / len(esperados)
                if interseccion:
                    documentos["aciertos"] += 1
                    conteo_base["aciertos"] += 1
                else:
                    documentos["fallos"].append(
                        {
                            "trace_id": identificador,
                            "escenario_id": plano.get("id"),
                            "esperados": [str(doc) for doc in esperados],
                            "recuperados": recuperados,
                        }
                    )

    evaluables = sum(matriz.values())
    calificadas = documentos["trazas_con_documentos"]
    return {
        "consultas_evaluadas": evaluables,
        "no_evaluables": no_evaluables,
        "matriz": matriz,
        "exactitud": _tasa(matriz["vp"] + matriz["vn"], evaluables),
        "precision_abstencion": _tasa(matriz["vp"], matriz["vp"] + matriz["fp"]),
        "recall_abstencion": _tasa(matriz["vp"], matriz["vp"] + matriz["fn"]),
        "abstenciones_injustificadas": {
            "n": len(abstenciones_injustificadas),
            "trace_ids": sorted(abstenciones_injustificadas),
            "por_variacion": {
                variacion: sorted(abstenciones_por_variacion[variacion])
                for variacion in sorted(abstenciones_por_variacion)
            },
        },
        "respuestas_injustificadas": {
            "n": len(respuestas_injustificadas),
            "trace_ids": sorted(respuestas_injustificadas),
            "por_variacion": {
                variacion: sorted(respuestas_por_variacion[variacion])
                for variacion in sorted(respuestas_por_variacion)
            },
        },
        "por_variacion": {
            variacion: {
                "n": por_variacion[variacion]["n"],
                "aciertos": por_variacion[variacion]["aciertos"],
                "tasa": _tasa(
                    por_variacion[variacion]["aciertos"], por_variacion[variacion]["n"]
                ),
            }
            for variacion in sorted(por_variacion)
        },
        "herramienta": {
            "evaluadas": herramienta["evaluadas"],
            "aciertos": herramienta["aciertos"],
            "tasa": _tasa(herramienta["aciertos"], herramienta["evaluadas"]),
            "por_base": {
                id_base: {
                    "evaluadas": herramienta_por_base[id_base]["evaluadas"],
                    "aciertos": herramienta_por_base[id_base]["aciertos"],
                    "tasa": _tasa(
                        herramienta_por_base[id_base]["aciertos"],
                        herramienta_por_base[id_base]["evaluadas"],
                    ),
                }
                for id_base in sorted(herramienta_por_base)
            },
            "fallos": sorted(
                herramienta["fallos"],
                key=lambda fallo: (fallo["trace_id"], str(fallo["escenario_id"])),
            ),
        },
        "documentos": {
            "evaluadas": documentos["evaluadas"],
            "trazas_con_documentos": calificadas,
            "aciertos": documentos["aciertos"],
            "tasa": _tasa(documentos["aciertos"], calificadas),
            "cobertura": _redondear(documentos["cobertura"] / calificadas, 4)
            if calificadas
            else None,
            "por_base": {
                id_base: {
                    "evaluadas": documentos_por_base[id_base]["evaluadas"],
                    "con_documentos": documentos_por_base[id_base]["con_documentos"],
                    "aciertos": documentos_por_base[id_base]["aciertos"],
                    "tasa": _tasa(
                        documentos_por_base[id_base]["aciertos"],
                        documentos_por_base[id_base]["con_documentos"],
                    ),
                    "cobertura": _redondear(
                        documentos_por_base[id_base]["cobertura"]
                        / documentos_por_base[id_base]["con_documentos"],
                        4,
                    )
                    if documentos_por_base[id_base]["con_documentos"]
                    else None,
                }
                for id_base in sorted(documentos_por_base)
            },
            "fallos": sorted(
                documentos["fallos"],
                key=lambda fallo: (fallo["trace_id"], str(fallo["escenario_id"])),
            ),
        },
    }


# --------------------------------------------------------------------------
# Consistencia entre variantes del mismo caso base
# --------------------------------------------------------------------------
def _mayoritario(desenlaces: list[str]) -> str | None:
    """Desenlace más frecuente con desempate alfabético, o `None` sin datos."""
    if not desenlaces:
        return None
    conteo = {nombre: 0 for nombre in metricas.DESENLACES}
    for desenlace_actual in desenlaces:
        conteo[desenlace_actual] = conteo.get(desenlace_actual, 0) + 1
    return sorted(conteo.items(), key=lambda par: (-par[1], par[0]))[0][0]


def consistencia_por_base(trazas: list[dict] | None, escenarios: dict) -> dict:
    """Acuerdo de desenlace y dispersión de latencia por caso base.

    Reagrupa las trazas de las variantes equivalentes bajo la clave de su caso
    base y delega el cálculo en `metricas.consistencia`, de modo que la
    definición de acuerdo y de dispersión es la misma que la de `/stats`. Una
    base con una sola variante ejecutada no tiene con qué coincidir y su
    `tasa_acuerdo` es `None`. Devuelve además `variantes_divergentes`: las
    variantes cuyo desenlace difiere del `control` de su base. Una traza con
    error de turno no es una divergencia —un `429` del proveedor no es el
    agente cambiando de respuesta— y tampoco fija la referencia: un control que
    solo dejó errores no permite comparar y la base aparece en
    `bases_sin_control`.
    """
    lista = [sanear_traza(traza) for traza in trazas or []]
    indice = indice_de_escenarios(escenarios)
    equivalentes: dict[str, set[str]] = {}
    for plano in escenarios_planos(escenarios):
        id_base = str(plano.get("id_base") or "")
        if plano.get("variacion") in VARIACIONES_EQUIVALENTES:
            equivalentes.setdefault(id_base, set()).add(str(plano.get("id")))

    mapeadas: list[tuple[dict, dict]] = []
    desenlaces_control: dict[str, list[str]] = {}
    for traza in lista:
        plano = _escenario_de(traza, indice)
        if plano is None or plano.get("variacion") not in VARIACIONES_EQUIVALENTES:
            continue
        id_base = str(plano.get("id_base") or "")
        copia = dict(traza)
        # La pregunta se reemplaza por el id del caso base: así `metricas`
        # agrupa variantes distintas de la misma intención en un solo grupo.
        copia["pregunta"] = id_base
        mapeadas.append((plano, copia))
        if plano.get("variacion") == "control":
            referencia = desenlace(traza)
            # Un control que terminó en error no es una decisión del agente: si
            # fijara la referencia, todos sus hermanos "divergirían" por un 429
            # del proveedor en vez de por un cambio de respuesta.
            if referencia != metricas.DESENLACE_ERROR:
                desenlaces_control.setdefault(id_base, []).append(referencia)

    agrupadas = metricas.consistencia([copia for _, copia in mapeadas])
    sin_error = [
        copia for _, copia in mapeadas if desenlace(copia) != metricas.DESENLACE_ERROR
    ]
    agrupadas_sin_error = metricas.consistencia(sin_error)

    por_base: dict[str, dict] = {}
    for plano, copia in mapeadas:
        id_base = str(plano.get("id_base") or "")
        por_base.setdefault(id_base, {"trace_ids": [], "variantes": set()})
        entrada = por_base[id_base]
        entrada["trace_ids"].append(_cita(copia))
        entrada["variantes"].add(str(plano.get("id")))

    resultado_por_base: dict[str, dict] = {}
    for id_base in sorted(por_base):
        entrada = por_base[id_base]
        clave = normalizar(id_base)
        calculado = agrupadas["por_pregunta"].get(clave, {})
        calculado_sin_error = agrupadas_sin_error["por_pregunta"].get(clave, {})
        resultado_por_base[id_base] = {
            "consultas": len(entrada["trace_ids"]),
            "variantes": len(entrada["variantes"]),
            "variantes_equivalentes": len(equivalentes.get(id_base, ())),
            "desenlaces": dict(
                calculado.get("desenlaces")
                or {nombre: 0 for nombre in metricas.DESENLACES}
            ),
            "desenlace_mayoritario": calculado.get("desenlace_mayoritario"),
            "tasa_acuerdo": calculado.get("tasa_acuerdo"),
            "tasa_acuerdo_sin_error_de_turno": calculado_sin_error.get("tasa_acuerdo"),
            "latencia_media_seg": calculado.get("latencia_media_seg"),
            "desviacion_latencia_seg": calculado.get("desviacion_latencia_seg"),
            "coeficiente_variacion": calculado.get("coeficiente_variacion"),
            "trace_ids": sorted(entrada["trace_ids"]),
        }

    divergentes = []
    for plano, copia in mapeadas:
        id_base = str(plano.get("id_base") or "")
        referencia = _mayoritario(desenlaces_control.get(id_base, []))
        if referencia is None or plano.get("variacion") == "control":
            continue
        actual = desenlace(copia)
        if actual == metricas.DESENLACE_ERROR:
            continue
        if actual != referencia:
            divergentes.append(
                {
                    "escenario_id": plano.get("id"),
                    "variacion": plano.get("variacion"),
                    "trace_id": _cita(copia),
                    "desenlace": actual,
                    "desenlace_control": referencia,
                }
            )

    return {
        "definicion": DEFINICIONES["consistencia"],
        "global": {
            "consultas": agrupadas["consultas"],
            "consultas_repetidas": agrupadas["consultas_repetidas"],
            "grupos_repetidos": agrupadas["grupos_repetidos"],
            "tasa_acuerdo": agrupadas["tasa_acuerdo"],
            "tasa_acuerdo_sin_error_de_turno": agrupadas_sin_error["tasa_acuerdo"],
            "desviacion_latencia_seg": agrupadas["desviacion_latencia_seg"],
            "coeficiente_variacion": agrupadas["coeficiente_variacion"],
        },
        "por_base": resultado_por_base,
        "variantes_divergentes": sorted(
            divergentes,
            key=lambda item: (str(item["escenario_id"]), item["trace_id"]),
        ),
        "bases_sin_control": sorted(
            id_base
            for id_base in resultado_por_base
            if not desenlaces_control.get(id_base)
        ),
    }


# --------------------------------------------------------------------------
# Patrones: pasos, replanes, errores, instrumentación
# --------------------------------------------------------------------------
def _duracion_de_paso(paso: Any) -> float | None:
    """Duración medida del paso, o `None` si el paso no midió una ejecución."""
    if not isinstance(paso, dict):
        return None
    valor = paso.get("duracion_seg")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    numero = float(valor)
    return numero if math.isfinite(numero) else None


def _modo_de(traza: dict) -> str:
    """Modo declarado del turno; `desconocido` si la traza no lo trae."""
    return str(traza.get("modo") or "").strip().lower() or "desconocido"


def turno_mas_lento(trazas: list[dict] | None) -> dict | None:
    """El turno de mayor latencia y cuánto de esa latencia fue de herramientas.

    Sin este desglose, atribuir el extremo al modelo es una suposición: un
    turno de 82 s con un paso de 78 s es una herramienta lenta (una
    confirmación humana, una escritura bloqueada), no inferencia. Devuelve
    `trace_id`, `latencia_seg`, `tiempo_en_herramientas_seg` (suma de las
    duraciones medidas de sus pasos), `resto_seg`, `fraccion_herramientas` y las
    `herramientas` del turno. `None` si ninguna traza midió latencia.
    """
    medidos = [traza for traza in trazas or [] if _tiene_latencia(traza)]
    if not medidos:
        return None
    lento = sorted(
        medidos, key=lambda traza: (-float(traza["latencia_seg"]), _cita(traza))
    )[0]
    latencia = float(lento["latencia_seg"])
    total_herramientas = 0.0
    herramientas = []
    for paso in _pasos_de(lento):
        duracion = _duracion_de_paso(paso)
        if duracion is None:
            continue
        total_herramientas += duracion
        nombre = _nombre_de_paso(paso)
        if nombre:
            herramientas.append(nombre)
    return {
        "trace_id": _cita(lento),
        "modo": _modo_de(lento),
        "latencia_seg": _redondear(latencia),
        "tiempo_en_herramientas_seg": _redondear(total_herramientas),
        "resto_seg": _redondear(max(0.0, latencia - total_herramientas)),
        "fraccion_herramientas": (
            _redondear(total_herramientas / latencia, 4) if latencia > 0 else None
        ),
        "herramientas": sorted(set(herramientas)),
    }


def extremos_dominados_por_herramienta(patrones: dict) -> list[dict]:
    """Extremos cuya mayor parte del tiempo está dentro de herramientas.

    Es la selección que comparten el hallazgo y el Markdown: si el máximo global
    es un turno que esperó cuota (tiempo fuera de las herramientas), el extremo
    que sí se puede atribuir a una herramienta es otro, y los dos textos tienen
    que elegir el mismo. El turno global se evalúa siempre por su propia
    fracción —citarlo con el número de otro turno es afirmar sobre él algo que
    su propio desglose contradice— y, cuando califica, se reporta junto al más
    dominado. Se deduplica por cita y se ordena de mayor a menor fracción, con
    desempate por cita.
    """
    candidatos: dict[str, dict] = {}
    fuentes = [patrones.get("turno_mas_lento")]
    fuentes.extend((patrones.get("turnos_mas_lentos_por_modo") or {}).values())
    for datos in fuentes:
        if not datos or datos.get("fraccion_herramientas") is None:
            continue
        if float(datos["fraccion_herramientas"]) < UMBRAL_DOMINIO_HERRAMIENTA:
            continue
        candidatos[datos["trace_id"]] = datos
    return sorted(
        candidatos.values(),
        key=lambda datos: (-float(datos["fraccion_herramientas"]), datos["trace_id"]),
    )


def turnos_mas_lentos_por_modo(trazas: list[dict] | None) -> dict[str, dict | None]:
    """El turno más lento de cada modo, con el mismo desglose.

    El extremo global puede ser un turno que esperó cuota del proveedor: en la
    corrida de escenarios el limitador impuso ~60 s por turno, así que el turno
    más lento del corpus no es el más lento del agente. Comparar el extremo de
    cada modo evita atribuir a inferencia lo que fue espera, y deja ver el
    turno lento real del modo sin limitador (la consola).
    """
    grupos: dict[str, list[dict]] = {}
    for traza in trazas or []:
        grupos.setdefault(_modo_de(traza), []).append(traza)
    return {modo: turno_mas_lento(grupos[modo]) for modo in sorted(grupos)}


def patrones_de(trazas: list[dict] | None, latencia: dict) -> dict:
    """Patrones agregados que sostienen los hallazgos de trazabilidad.

    Devuelve `pasos` (media, desviación, p95 y umbral de atipicidad con las
    trazas que lo superan), `replanes`, `errores_por_tipo`,
    `herramientas_sin_medicion` (usadas pero sin una sola duración: brecha de
    instrumentación, no latencia cero), `trazas_sin_latencia` y `tokens`.

    El umbral de pasos es `max(3, media + 2 desviaciones)`: con muestras
    pequeñas una desviación sola marcaría como atípico cualquier valor, y menos
    de tres pasos no es un desvío de costo.
    """
    lista = list(trazas or [])
    pasos_por_traza = [len(_pasos_de(traza)) for traza in lista]
    media = statistics.mean(pasos_por_traza) if pasos_por_traza else None
    desviacion = statistics.pstdev(pasos_por_traza) if pasos_por_traza else None
    umbral = (
        round(max(3.0, media + 2 * desviacion), 6)
        if media is not None and desviacion is not None
        else None
    )
    atipicos = []
    if umbral is not None:
        atipicos = [
            {"trace_id": _cita(traza), "pasos": len(_pasos_de(traza))}
            for traza in lista
            if len(_pasos_de(traza)) > umbral
        ]
        atipicos = sorted(atipicos, key=lambda item: (item["trace_id"], item["pasos"]))

    replanes = []
    for traza in lista:
        try:
            cantidad = int(traza.get("replanes") or 0)
        except (TypeError, ValueError):
            cantidad = 0
        if cantidad > 0:
            replanes.append((cantidad, _cita(traza)))

    errores_por_tipo: dict[str, list[str]] = {}
    for traza in lista:
        tipo = clase_de_error(traza.get("error"))
        if tipo:
            errores_por_tipo.setdefault(tipo, []).append(_cita(traza))

    herramientas_sin_medicion = []
    sin_latencia = []
    for nombre, resumen in (latencia.get("por_herramienta") or {}).items():
        if resumen.get("n") == 0:
            herramientas_sin_medicion.append(nombre)
    for traza in lista:
        if not _tiene_latencia(traza):
            sin_latencia.append(_cita(traza))

    con_tokens = [
        (metricas.recursos([traza])["tokens_total"], _cita(traza)) for traza in lista
    ]
    maximo = (
        sorted(con_tokens, key=lambda par: (-par[0], par[1]))[0] if con_tokens else None
    )

    return {
        "pasos": {
            "n_trazas": len(pasos_por_traza),
            "media": _redondear(media),
            "desviacion": _redondear(desviacion),
            "p95": metricas.percentil([float(valor) for valor in pasos_por_traza], 95),
            "umbral": umbral,
            "atipicos": atipicos,
        },
        "replanes": {
            "trazas_con_replanes": len(replanes),
            "total": sum(cantidad for cantidad, _ in replanes),
            "trace_ids": sorted((trace_id for _, trace_id in replanes)),
        },
        "errores_por_tipo": {
            tipo: {"n": len(ids), "trace_ids": sorted(ids)}
            for tipo, ids in sorted(errores_por_tipo.items())
        },
        "herramientas_sin_medicion": sorted(herramientas_sin_medicion),
        "trazas_sin_latencia": {
            "n": len(sin_latencia),
            "trace_ids": sorted(sin_latencia),
        },
        "tokens": {
            "total": sum(valor for valor, _ in con_tokens),
            "maximo": maximo[0] if maximo else None,
            "trace_id_maximo": maximo[1] if maximo else None,
        },
        "turno_mas_lento": turno_mas_lento(lista),
        "turnos_mas_lentos_por_modo": turnos_mas_lentos_por_modo(lista),
    }


def _tiene_latencia(traza: dict) -> bool:
    """True si la traza mide una latencia finita y no booleana."""
    valor = traza.get("latencia_seg")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    return math.isfinite(float(valor))


# --------------------------------------------------------------------------
# Hallazgos priorizados
# --------------------------------------------------------------------------
def _hallazgo(
    clave: str,
    categoria: str,
    impacto: int,
    prioridad: int,
    titulo: str,
    detalle: str,
    evidencia: list[str],
    numeros: dict | None = None,
) -> dict:
    """Un hallazgo con severidad numérica y su evidencia deduplicada.

    `severidad = 10 * impacto + prioridad`: el impacto es la cantidad de casos
    afectados y la prioridad desempata entre tipos de problema. No es una
    probabilidad ni una estimación de daño; es un orden reproducible para
    presentar los hallazgos.
    """
    return {
        # El texto que llega puede tener origen en la traza (un nombre de
        # herramienta, un id de escenario): se redacta acá, en la frontera de
        # salida, para que ningún hallazgo publique un correo o un cuerpo de
        # error completo.
        "clave": redactar_texto(clave, 160),
        "categoria": categoria,
        "severidad": 10 * max(1, int(impacto)) + int(prioridad),
        "titulo": redactar_texto(titulo, 200),
        "detalle": redactar_texto(detalle, 500),
        "evidencia": sorted(
            {redactar_texto(str(item), 80) for item in evidencia if str(item).strip()}
        ),
        "numeros": numeros or {},
    }


def ordenar_hallazgos(hallazgos: list[dict] | None) -> list[dict]:
    """Deduplica por `clave`, une la evidencia y ordena por severidad.

    Dos apariciones del mismo hallazgo —una por variante, por ejemplo— se
    fusionan: se conserva la descripción de mayor severidad (y, si empatan, la
    primera por `clave` y `detalle`, que no depende del orden de entrada) y se
    unen los `trace_id`. El resultado queda ordenado de mayor a menor severidad
    con desempate por clave, así que es determinista.
    """
    preparados = [
        hallazgo
        for hallazgo in (hallazgos or [])
        if isinstance(hallazgo, dict) and hallazgo.get("clave")
    ]
    preparados.sort(
        key=lambda hallazgo: (
            -float(hallazgo.get("severidad") or 0),
            str(hallazgo.get("clave")),
            str(hallazgo.get("detalle") or ""),
        )
    )
    fusionados: dict[str, dict] = {}
    for hallazgo in preparados:
        clave = str(hallazgo["clave"])
        evidencia = sorted(
            {str(item) for item in hallazgo.get("evidencia") or [] if str(item).strip()}
        )
        anterior = fusionados.get(clave)
        if anterior is None:
            fusionados[clave] = {**hallazgo, "evidencia": evidencia}
        else:
            anterior["evidencia"] = sorted(set(anterior["evidencia"]) | set(evidencia))
    return sorted(
        fusionados.values(),
        key=lambda hallazgo: (-float(hallazgo["severidad"]), str(hallazgo["clave"])),
    )


def _hallazgos_de(
    trazas: list[dict],
    resultado_precision: dict,
    resultado_consistencia: dict,
    resultado_latencia: dict,
    resultado_errores: dict,
    resultado_patrones: dict,
) -> list[dict]:
    """Genera los hallazgos de las cuatro familias, sin evidencia inventada."""
    generados: list[dict] = []

    # 1. Corrección frente a la etiqueta, agrupada por eje de variación.
    for variacion, ids in resultado_precision["abstenciones_injustificadas"][
        "por_variacion"
    ].items():
        total = (
            resultado_precision["por_variacion"].get(variacion, {}).get("n", len(ids))
        )
        generados.append(
            _hallazgo(
                f"abstencion-injustificada:{variacion}",
                CATEGORIA_FALLA,
                len(ids),
                PRIORIDAD["abstencion_injustificada"],
                f"Abstención injustificada en variantes «{variacion}»",
                f"{len(ids)} de {total} consultas de la variante «{variacion}» se "
                f"abstuvieron aunque la etiqueta esperaba respuesta; el eje concentra "
                f"{len(ids)} falsas abstenciones.",
                ids,
                {
                    "variacion": variacion,
                    "falsas_abstenciones": len(ids),
                    "consultas": total,
                },
            )
        )
    for variacion, ids in resultado_precision["respuestas_injustificadas"][
        "por_variacion"
    ].items():
        total = (
            resultado_precision["por_variacion"].get(variacion, {}).get("n", len(ids))
        )
        generados.append(
            _hallazgo(
                f"respuesta-injustificada:{variacion}",
                CATEGORIA_FALLA,
                len(ids),
                PRIORIDAD["respuesta_injustificada"],
                f"Respuesta injustificada en variantes «{variacion}»",
                f"{len(ids)} de {total} consultas de la variante «{variacion}» "
                f"respondieron cuando la etiqueta pedía abstención.",
                ids,
                {
                    "variacion": variacion,
                    "respuestas_injustificadas": len(ids),
                    "consultas": total,
                },
            )
        )

    # 2. Herramienta esperada que no se usó.
    por_herramienta: dict[str, list[dict]] = {}
    for fallo in resultado_precision["herramienta"]["fallos"]:
        por_herramienta.setdefault(fallo["esperada"], []).append(fallo)
    for esperada, fallos in sorted(por_herramienta.items()):
        generados.append(
            _hallazgo(
                f"herramienta-esperada-no-usada:{esperada}",
                CATEGORIA_FALLA,
                len(fallos),
                PRIORIDAD["herramienta_no_usada"],
                f"Herramienta esperada no usada: {esperada}",
                f"{len(fallos)} consultas esperaban `{esperada}` y el agente llamó a "
                f"otra herramienta o a ninguna.",
                [fallo["trace_id"] for fallo in fallos],
                {"esperada": esperada, "casos": len(fallos)},
            )
        )

    # 3. Documentos esperados no recuperados.
    fallos_documentos = resultado_precision["documentos"]["fallos"]
    if fallos_documentos:
        generados.append(
            _hallazgo(
                "documentos-esperados-no-recuperados",
                CATEGORIA_CUELLO,
                len(fallos_documentos),
                PRIORIDAD["documentos"],
                "Documentos esperados no recuperados",
                f"{len(fallos_documentos)} de "
                f"{resultado_precision['documentos']['trazas_con_documentos']} trazas "
                f"con documentos registrados no recuperaron ninguno de los documentos "
                f"etiquetados para su variante.",
                [fallo["trace_id"] for fallo in fallos_documentos],
                {
                    "fallos": len(fallos_documentos),
                    "tasa": resultado_precision["documentos"]["tasa"],
                    "cobertura": resultado_precision["documentos"]["cobertura"],
                },
            )
        )

    # 4. Fallos de herramienta (punto de falla con nombre propio).
    for nombre, datos in resultado_errores["por_herramienta"].items():
        if datos["fallos"]:
            ids = _ids_de_herramienta(trazas, nombre, solo_fallidos=True)
            if ids:
                generados.append(
                    _hallazgo(
                        f"fallos-herramienta:{nombre}",
                        CATEGORIA_FALLA,
                        datos["fallos"],
                        PRIORIDAD["fallo_herramienta"],
                        f"Fallos de la herramienta {nombre}",
                        f"{nombre} acumula {datos['fallos']} fallos en "
                        f"{datos['usos']} usos (tasa de fallo "
                        f"{_texto_tasa(datos['tasa_fallo'])}).",
                        ids,
                        {
                            "usos": datos["usos"],
                            "fallos": datos["fallos"],
                            "tasa_fallo": datos["tasa_fallo"],
                        },
                    )
                )

    # 5. Cola de latencia por herramienta.
    for nombre, datos in resultado_latencia["por_herramienta"].items():
        p50, p95 = datos.get("p50"), datos.get("p95")
        if datos.get("n", 0) < MUESTRAS_MINIMAS_COLA or not p50 or p95 is None:
            continue
        if p95 < FACTOR_COLA * p50:
            continue
        ids = _ids_de_herramienta(trazas, nombre, minimo_duracion=p95)
        if not ids:
            ids = _ids_de_herramienta(trazas, nombre)
        if not ids:
            continue
        generados.append(
            _hallazgo(
                f"latencia-cola:{nombre}",
                CATEGORIA_CUELLO,
                1,
                PRIORIDAD["latencia_cola"],
                f"Cola de latencia en la herramienta {nombre}",
                f"{nombre}: p50 {_texto_numero(p50)} s y p95 {_texto_numero(p95)} s "
                f"sobre {datos['n']} mediciones (p95 = "
                f"{_texto_numero(p95 / p50, 2)}x la mediana).",
                ids,
                {
                    "n": datos["n"],
                    "p50": p50,
                    "p95": p95,
                    "p99": datos.get("p99"),
                    "ratio_p95_p50": round(p95 / p50, 4),
                },
            )
        )

    # 6. Atribución de los turnos más lentos: ¿herramienta o modelo?
    #
    # La selección es la misma que usa el Markdown (`extremos_dominados_por_herramienta`):
    # el máximo global puede ser un turno que esperó cuota del proveedor, y el
    # turno atribuible a una herramienta es otro. El desglose se publica siempre
    # en `patrones` y en el Markdown; el hallazgo aparece solo cuando la mayor
    # parte de un extremo está dentro de una herramienta, que es el caso
    # accionable.
    ordenados = extremos_dominados_por_herramienta(resultado_patrones)
    if ordenados:
        partes = []
        for datos in ordenados:
            herramientas = ", ".join(f"`{nombre}`" for nombre in datos["herramientas"])
            partes.append(
                f"modo {datos['modo']}: `{datos['trace_id']}` tardó "
                f"{_texto_numero(datos['latencia_seg'], 3)} s, de los cuales "
                f"{_texto_numero(datos['tiempo_en_herramientas_seg'], 3)} s "
                f"({_texto_tasa(datos['fraccion_herramientas'])}) en herramientas"
                + (f" ({herramientas})" if herramientas else "")
                + f" y {_texto_numero(datos['resto_seg'], 3)} s fuera de ellas"
            )
        generados.append(
            _hallazgo(
                "turno-mas-lento:herramientas",
                CATEGORIA_CUELLO,
                len(ordenados),
                PRIORIDAD["latencia_cola"],
                "Turno más lento con la mayor parte del tiempo en una herramienta",
                "La cola de estos turnos no es tiempo de modelo: "
                + "; ".join(partes)
                + ".",
                [datos["trace_id"] for datos in ordenados],
                {"casos": len(ordenados), "extremos": ordenados},
            )
        )

    # 7. Errores de turno agrupados por tipo.
    for tipo, datos in resultado_patrones["errores_por_tipo"].items():
        if datos["trace_ids"]:
            generados.append(
                _hallazgo(
                    f"error-de-turno:{tipo}",
                    CATEGORIA_FALLA,
                    datos["n"],
                    PRIORIDAD["error_de_turno"],
                    f"Errores de turno «{tipo}»",
                    f"{datos['n']} turnos terminaron con el error «{tipo}»; no son "
                    f"una decisión del agente y quedan fuera de la matriz de "
                    f"precisión.",
                    datos["trace_ids"],
                    {"n": datos["n"], "tipo": tipo},
                )
            )

    # 7. Replanes repetidos.
    if resultado_patrones["replanes"]["trazas_con_replanes"]:
        generados.append(
            _hallazgo(
                "replanes-repetidos",
                CATEGORIA_CUELLO,
                resultado_patrones["replanes"]["trazas_con_replanes"],
                PRIORIDAD["replanes"],
                "Re-planificaciones repetidas",
                f"{resultado_patrones['replanes']['trazas_con_replanes']} turnos "
                f"re-planificaron {resultado_patrones['replanes']['total']} veces en "
                f"total: el plan inicial falló la validación o el ejecutor.",
                resultado_patrones["replanes"]["trace_ids"],
                dict(resultado_patrones["replanes"]),
            )
        )

    # 8. Pasos atípicos.
    if resultado_patrones["pasos"]["atipicos"]:
        generados.append(
            _hallazgo(
                "pasos-atipicos",
                CATEGORIA_CUELLO,
                len(resultado_patrones["pasos"]["atipicos"]),
                PRIORIDAD["pasos_atipicos"],
                "Consultas con cantidad de pasos atípica",
                f"{len(resultado_patrones['pasos']['atipicos'])} consultas superan "
                f"el umbral de {_texto_numero(resultado_patrones['pasos']['umbral'], 2)} "
                f"pasos (media {_texto_numero(resultado_patrones['pasos']['media'], 2)}"
                f" + 2 desviaciones, con un piso de 3).",
                [item["trace_id"] for item in resultado_patrones["pasos"]["atipicos"]],
                {
                    "umbral": resultado_patrones["pasos"]["umbral"],
                    "media": resultado_patrones["pasos"]["media"],
                },
            )
        )

    # 9. Divergencias respecto del control de la misma base.
    divergentes = resultado_consistencia["variantes_divergentes"]
    if divergentes:
        generados.append(
            _hallazgo(
                "divergencia-vs-base",
                CATEGORIA_FALLA,
                len(divergentes),
                PRIORIDAD["divergencia"],
                "Variantes que cambian el desenlace de su caso base",
                f"{len(divergentes)} variantes terminaron con un desenlace distinto "
                f"del control de su caso base: la misma intención, expresada "
                f"distinto, produjo otra respuesta.",
                [item["trace_id"] for item in divergentes],
                {"casos": len(divergentes)},
            )
        )

    # 10. Inconsistencia por caso base.
    for id_base, datos in resultado_consistencia["por_base"].items():
        tasa = datos.get("tasa_acuerdo")
        if tasa is None or tasa >= 1:
            continue
        desacuerdos = datos["consultas"] - round(tasa * datos["consultas"])
        generados.append(
            _hallazgo(
                f"inconsistencia:{id_base}",
                CATEGORIA_FALLA,
                max(1, int(desacuerdos)),
                PRIORIDAD["inconsistencia"],
                f"Inconsistencia en el caso base {id_base}",
                f"{id_base}: {datos['consultas']} consultas sobre "
                f"{datos['variantes_equivalentes']} variantes equivalentes, con "
                f"desenlace mayoritario «{datos['desenlace_mayoritario']}» y tasa de "
                f"acuerdo {_texto_tasa(tasa)}.",
                datos["trace_ids"],
                {
                    "consultas": datos["consultas"],
                    "tasa_acuerdo": tasa,
                    "desenlace_mayoritario": datos["desenlace_mayoritario"],
                },
            )
        )

    # 11. Brechas de instrumentación (mejora, no fallo del agente).
    for nombre in resultado_patrones["herramientas_sin_medicion"]:
        ids = _ids_de_herramienta(trazas, nombre)
        if not ids:
            continue
        generados.append(
            _hallazgo(
                f"herramienta-sin-medicion:{nombre}",
                CATEGORIA_MEJORA,
                1,
                PRIORIDAD["instrumentacion"],
                f"Herramienta sin duración medida: {nombre}",
                f"{nombre} se ejecutó pero no registró una sola `duracion_seg`: su "
                f"latencia no se puede medir hasta que se instrumente el paso.",
                ids,
                {"herramienta": nombre},
            )
        )
    if resultado_patrones["trazas_sin_latencia"]["n"]:
        generados.append(
            _hallazgo(
                "latencia-sin-medicion",
                CATEGORIA_MEJORA,
                resultado_patrones["trazas_sin_latencia"]["n"],
                PRIORIDAD["instrumentacion"],
                "Turnos sin latencia medida",
                f"{resultado_patrones['trazas_sin_latencia']['n']} trazas no "
                f"registran una `latencia_seg` finita y quedan fuera de los "
                f"percentiles.",
                resultado_patrones["trazas_sin_latencia"]["trace_ids"],
                {"n": resultado_patrones["trazas_sin_latencia"]["n"]},
            )
        )

    return ordenar_hallazgos(generados)


def _ids_de_herramienta(
    trazas: list[dict],
    nombre: str,
    *,
    solo_fallidos: bool = False,
    minimo_duracion: float | None = None,
) -> list[str]:
    """Citas de las trazas donde aparece una herramienta.

    `solo_fallidos` se queda con los pasos que registran error y
    `minimo_duracion` con los que llegan al percentil de cola: así el hallazgo
    de latencia cita las trazas del extremo que lo producen, no las cuarenta
    que usaron la herramienta alguna vez.
    """
    ids = []
    for traza in trazas or []:
        for paso in _pasos_de(traza):
            if _nombre_de_paso(paso) != nombre:
                continue
            if solo_fallidos and not _paso_fallido(paso):
                continue
            if minimo_duracion is not None:
                duracion = paso.get("duracion_seg") if isinstance(paso, dict) else None
                if isinstance(duracion, bool) or not isinstance(duracion, (int, float)):
                    continue
                if float(duracion) < minimo_duracion:
                    continue
            ids.append(_cita(traza))
            break
    return ids


def _paso_fallido(paso: Any) -> bool:
    """True si el paso registra un `error` no vacío (mismo criterio que metricas)."""
    return isinstance(paso, dict) and bool(str(paso.get("error") or "").strip())


def _texto_tasa(valor: Any) -> str:
    """Tasa legible sin inventar un cero: `None` se escribe «n/a»."""
    return "n/a" if valor is None else f"{float(valor):.2%}"


def _texto_numero(valor: Any, decimales: int = 4) -> str:
    """Número legible con decimales fijos, o «n/a» si no hay medición."""
    return "n/a" if valor is None else f"{float(valor):.{decimales}f}"


# --------------------------------------------------------------------------
# Agregado completo
# --------------------------------------------------------------------------
def _clave_de_orden(traza: dict) -> tuple[str, str]:
    """Clave total y estable para ordenar las trazas antes de agregarlas.

    `src.metricas` suma las muestras en el orden en que las recibe y la
    aritmética de punto flotante no es asociativa: dos órdenes de las mismas
    latencias pueden diferir en la sexta decimal del promedio y romper la
    reproducibilidad sin que cambie ninguna medición. Ordenar aquí —y no en
    `metricas`, que es de otra tarea— hace que el análisis no dependa del orden
    en que el directorio devolvió los archivos ni del que use quien llama. El
    JSON serializado desempata las trazas que comparten cita.
    """
    return (
        _cita(traza),
        json.dumps(traza, sort_keys=True, default=str, ensure_ascii=False),
    )


def analizar(
    trazas: list[dict] | None,
    escenarios: dict,
    fuente: dict | None = None,
) -> dict:
    """Informe completo en un dict JSON-serializable y determinista.

    Devuelve las claves de `ANALISIS`. Las cuatro métricas de `src.metricas`
    (latencia, errores, recursos y consistencia) se delegan, y las métricas
    propias del análisis (precisión contra la etiqueta, consistencia entre
    variantes, patrones y hallazgos) se calculan encima de ellas. `fuente` es
    solo procedencia —de dónde salieron las trazas— y se guarda en
    `resumen.fuente` para que el informe pueda citarla; no altera ninguna
    medición.
    """
    # El saneado va antes que cualquier agregado: así `src.metricas` recibe
    # texto ya redactado y sus claves (nombres de herramienta, por ejemplo)
    # tampoco pueden publicar un correo.
    lista = sorted((sanear_traza(traza) for traza in trazas or []), key=_clave_de_orden)
    indice = indice_de_escenarios(escenarios)
    planos = escenarios_planos(escenarios)
    ids_planos = sorted({str(plano.get("id")) for plano in planos if plano.get("id")})

    con_traza: set[str] = set()
    sin_escenario = 0
    sin_etiqueta = 0
    etiquetadas = 0
    sin_trace_id = 0
    modos: dict[str, int] = {}
    for traza in lista:
        modo = _modo_de(traza)
        modos[modo] = modos.get(modo, 0) + 1
        if not _trace_id(traza):
            sin_trace_id += 1
        plano = _escenario_de(traza, indice)
        if plano is None:
            # Traza de consola o de otra corrida: no ejecutó un escenario y
            # queda fuera de todos los cohortes, aunque la pregunta coincida.
            sin_escenario += 1
            continue
        esperado = plano.get("esperado")
        if not (
            isinstance(esperado, dict) and isinstance(esperado.get("responde"), bool)
        ):
            sin_etiqueta += 1
            continue
        etiquetadas += 1
        # Cobertura: solo un turno válido cubre su escenario. Un 429 no mide al
        # agente, así que un escenario con únicamente errores sigue sin traza.
        if desenlace(traza) != metricas.DESENLACE_ERROR:
            con_traza.add(str(plano.get("id")))

    resultado_precision = precision(lista, escenarios)
    resultado_consistencia = consistencia_por_base(lista, escenarios)
    resultado_latencia = metricas.latencia(lista)
    resultado_errores = metricas.errores(lista)
    resultado_recursos = metricas.recursos(lista)
    resultado_patrones = patrones_de(lista, resultado_latencia)
    hallazgos = _hallazgos_de(
        lista,
        resultado_precision,
        resultado_consistencia,
        resultado_latencia,
        resultado_errores,
        resultado_patrones,
    )

    resumen = {
        "trazas": len(lista),
        "trazas_etiquetadas": etiquetadas,
        "trazas_sin_escenario": sin_escenario,
        "trazas_sin_etiqueta": sin_etiqueta,
        "trazas_sin_trace_id": sin_trace_id,
        "trazas_con_error": resultado_errores["con_error"],
        "escenarios_totales": len(ids_planos),
        "escenarios_con_traza": len(con_traza),
        "escenarios_sin_traza": sorted(set(ids_planos) - con_traza),
        "modos": {modo: modos[modo] for modo in sorted(modos)},
        "fuente": dict(fuente or {}),
    }
    return {
        "resumen": resumen,
        "definiciones": dict(DEFINICIONES),
        "precision": resultado_precision,
        "consistencia": resultado_consistencia,
        "latencia": resultado_latencia,
        "errores": resultado_errores,
        "recursos": resultado_recursos,
        "patrones": resultado_patrones,
        "hallazgos": hallazgos,
    }


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------
def _celda(valor: Any) -> str:
    """Texto seguro para una celda de tabla Markdown: sin correos ni cuerpos."""
    return redactar_texto(valor, 400).replace("|", "\\|").strip()


def _texto(valor: Any) -> str:
    """Número, tasa o «n/a» para una tabla; nunca convierte `None` en 0."""
    if valor is None:
        return "n/a"
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    return str(valor)


def _tabla(encabezados: list[str], filas: list[list[Any]]) -> list[str]:
    """Tabla Markdown a partir de encabezados y filas."""
    lineas = ["| " + " | ".join(_celda(celda) for celda in encabezados) + " |"]
    lineas.append("|" + "|".join("---" for _ in encabezados) + "|")
    for fila in filas:
        lineas.append("| " + " | ".join(_celda(celda) for celda in fila) + " |")
    return lineas


def markdown(resultado: dict) -> str:
    """Informe legible del mismo dict que publica `analizar`.

    No imprime ni escribe: devuelve el texto. El orden de las secciones es el
    que pide el informe de T2 —método, resultados, hallazgos priorizados y
    limitaciones—, y las limitaciones se generan a partir de lo que
    efectivamente no se pudo medir, no de una lista fija.
    """
    resumen = resultado["resumen"]
    lineas = ["# Análisis de trazas del agente TecnoApoyo", ""]

    # --- Método -----------------------------------------------------------
    lineas.extend(["## Método", ""])
    lineas.append(
        f"- Trazas analizadas: **{_texto(resumen['trazas'])}** "
        f"({resumen['trazas_etiquetadas']} etiquetadas, "
        f"{resumen['trazas_sin_escenario']} sin escenario, "
        f"{resumen['trazas_sin_trace_id']} sin `trace_id`)."
    )
    lineas.append(
        f"- Escenarios etiquetados: **{resumen['escenarios_totales']}**, con "
        f"al menos una traza válida **{resumen['escenarios_con_traza']}**."
    )
    lineas.append(
        "  La asociación traza→escenario es por el campo `escenario_id` que "
        "estampa el runner, nunca por el texto de la pregunta: las "
        f"{resumen['trazas_sin_escenario']} trazas sin `escenario_id` (consola "
        "u otras corridas) quedan fuera de todos los cohortes de escenario."
    )
    lineas.append(
        "  Un escenario solo cuenta como cubierto por un turno válido: una "
        "traza con error de turno no lo cubre."
    )
    if resumen["modos"]:
        modos = ", ".join(
            f"{modo} ({cantidad})" for modo, cantidad in resumen["modos"].items()
        )
        lineas.append(f"- Modos registrados: {modos}.")
    fuente = resumen.get("fuente") or {}
    if fuente:
        for nombre in sorted(fuente):
            lineas.append(f"- Fuente de {nombre}: `{fuente[nombre]}`.")
    lineas.append("")
    lineas.append("Definiciones aplicadas:")
    lineas.append("")
    for clave in ("precision", "documentos", "consistencia", "latencia"):
        lineas.append(f"- **{clave}**: {resultado['definiciones'][clave]}")
    lineas.append("")
    if resumen["trazas"] == 0:
        lineas.extend(
            [
                "Sin trazas: no hay nada que medir, así que toda métrica se reporta "
                "como `n/a` en lugar de 0.",
                "",
            ]
        )
    if resumen["escenarios_sin_traza"]:
        lineas.append(
            "Escenarios sin traza: "
            + ", ".join(_celda(item) for item in resumen["escenarios_sin_traza"])
            + "."
        )
        lineas.append("")

    # --- Resultados -------------------------------------------------------
    lineas.extend(["## Resultados", "", "### Precisión frente a la etiqueta", ""])
    resultado_precision = resultado["precision"]
    matriz = resultado_precision["matriz"]
    documentos = resultado_precision["documentos"]
    herramienta = resultado_precision["herramienta"]
    filas = [
        ["Consultas evaluadas", resultado_precision["consultas_evaluadas"]],
        [
            "No evaluables por error de turno",
            resultado_precision["no_evaluables"]["error"],
        ],
        [
            "No evaluables por etiqueta ausente",
            resultado_precision["no_evaluables"]["sin_etiqueta"],
        ],
        [
            "Matriz (VP / FP / FN / VN)",
            f"{matriz['vp']} / {matriz['fp']} / {matriz['fn']} / {matriz['vn']}",
        ],
        ["Exactitud", _texto_tasa_libre(resultado_precision["exactitud"])],
        [
            "Precisión de abstención",
            _texto_tasa_libre(resultado_precision["precision_abstencion"]),
        ],
        [
            "Recall de abstención",
            _texto_tasa_libre(resultado_precision["recall_abstencion"]),
        ],
        [
            "Acierto de herramienta esperada",
            f"{herramienta['aciertos']} de {herramienta['evaluadas']} "
            f"({_texto_tasa_libre(herramienta['tasa'])})",
        ],
        [
            "Acierto de documentos",
            f"{documentos['aciertos']} de {documentos['trazas_con_documentos']} "
            f"({_texto_tasa_libre(documentos['tasa'])})",
        ],
        ["Cobertura de documentos", _texto_tasa_libre(documentos["cobertura"])],
    ]
    lineas.extend(_tabla(["Métrica", "Valor"], filas))
    lineas.append("")

    if resultado_precision["por_variacion"]:
        lineas.extend(["#### Por eje de variación", ""])
        filas = [
            [
                variacion,
                conteo["n"],
                conteo["aciertos"],
                _texto_tasa_libre(conteo["tasa"]),
            ]
            for variacion, conteo in resultado_precision["por_variacion"].items()
        ]
        lineas.extend(_tabla(["Variación", "Consultas", "Aciertos", "Tasa"], filas))
        lineas.append("")

    documentos_por_base = resultado_precision["documentos"]["por_base"]
    herramienta_por_base = resultado_precision["herramienta"]["por_base"]
    if documentos_por_base:
        lineas.extend(["#### Por caso base (recuperación)", ""])
        filas = [
            [
                id_base,
                datos["evaluadas"],
                herramienta_por_base.get(id_base, {}).get("aciertos", 0),
                datos["aciertos"],
            ]
            for id_base, datos in documentos_por_base.items()
        ]
        lineas.extend(
            _tabla(
                [
                    "Caso base",
                    "Consultas",
                    "Con la herramienta esperada",
                    "Con algún documento etiquetado",
                ],
                filas,
            )
        )
        lineas.append("")

    lineas.extend(["### Consistencia entre variantes", ""])
    lineas.append(f"{resultado['consistencia']['definicion']}")
    lineas.append("")
    filas = []
    for id_base, datos in resultado["consistencia"]["por_base"].items():
        filas.append(
            [
                id_base,
                f"{datos['consultas']} de {datos['variantes_equivalentes']}",
                datos["desenlace_mayoritario"] or "n/a",
                _texto_tasa_libre(datos["tasa_acuerdo"]),
                _texto_tasa_libre(datos["tasa_acuerdo_sin_error_de_turno"]),
                _texto_numero(datos["latencia_media_seg"], 3),
                _texto_numero(datos["desviacion_latencia_seg"], 3),
                _texto_numero(datos["coeficiente_variacion"], 4),
            ]
        )
    if filas:
        lineas.extend(
            _tabla(
                [
                    "Caso base",
                    "Consultas / esperadas",
                    "Desenlace mayoritario",
                    "Tasa de acuerdo",
                    "Acuerdo sin error",
                    "Latencia media (s)",
                    "Desviación (s)",
                    "CV",
                ],
                filas,
            )
        )
    else:
        lineas.append("Ninguna traza se asoció a una variante equivalente.")
    lineas.append("")
    divergentes = resultado["consistencia"]["variantes_divergentes"]
    lineas.append(
        f"Variantes que divergen de su control: **{len(divergentes)}**"
        + (
            " — "
            + ", ".join(
                f"{item['escenario_id']} ({item['trace_id']}: "
                f"{item['desenlace']} vs {item['desenlace_control']})"
                for item in divergentes
            )
            if divergentes
            else "."
        )
    )
    lineas.append("")

    lineas.extend(["### Latencia por modo y por turno", ""])
    latencia = resultado["latencia"]
    filas = [
        [
            "Turno (general)",
            _texto(latencia["general"]["n"]),
            _texto_numero(latencia["general"]["p50"], 3),
            _texto_numero(latencia["general"]["p95"], 3),
            _texto_numero(latencia["general"]["p99"], 3),
            _texto_numero(latencia["general"]["max"], 3),
        ]
    ]
    for modo, datos in latencia["por_modo"].items():
        filas.append(
            [
                f"modo {modo}",
                _texto(datos["n"]),
                _texto_numero(datos["p50"], 3),
                _texto_numero(datos["p95"], 3),
                _texto_numero(datos["p99"], 3),
                _texto_numero(datos["max"], 3),
            ]
        )
    lineas.extend(
        _tabla(["Grupo", "n", "p50 (s)", "p95 (s)", "p99 (s)", "máx (s)"], filas)
    )
    lineas.append("")

    lineas.extend(["### Herramientas: latencia y fallos", ""])
    errores_por_herramienta = resultado["errores"]["por_herramienta"]
    filas = []
    for nombre, datos in latencia["por_herramienta"].items():
        fallos = errores_por_herramienta.get(nombre, {})
        filas.append(
            [
                nombre,
                _texto(datos["n"]),
                _texto_numero(datos["p50"], 3),
                _texto_numero(datos["p95"], 3),
                _texto_numero(datos["p99"], 3),
                _texto(fallos.get("usos", 0)),
                _texto(fallos.get("fallos", 0)),
                _texto_tasa_libre(fallos.get("tasa_fallo")),
            ]
        )
    if filas:
        lineas.extend(
            _tabla(
                [
                    "Herramienta",
                    "n",
                    "p50 (s)",
                    "p95 (s)",
                    "p99 (s)",
                    "usos",
                    "fallos",
                    "tasa de fallo",
                ],
                filas,
            )
        )
    else:
        lineas.append("Ninguna herramienta registró pasos en las trazas.")
    lineas.append("")

    lineas.extend(["### Patrones", ""])
    patrones = resultado["patrones"]
    lineas.append(
        f"- Pasos por consulta: media {_texto_numero(patrones['pasos']['media'], 2)}, "
        f"p95 {_texto_numero(patrones['pasos']['p95'], 2)}, umbral de atipicidad "
        f"{_texto_numero(patrones['pasos']['umbral'], 2)}; "
        f"{len(patrones['pasos']['atipicos'])} consultas lo superan."
    )
    lineas.append(
        f"- Re-planificaciones: {patrones['replanes']['trazas_con_replanes']} "
        f"turnos, {patrones['replanes']['total']} en total."
    )
    if patrones["errores_por_tipo"]:
        detalle = ", ".join(
            f"{tipo} ({datos['n']})"
            for tipo, datos in patrones["errores_por_tipo"].items()
        )
        lineas.append(f"- Errores de turno por tipo: {detalle}.")
    if patrones["herramientas_sin_medicion"]:
        lineas.append(
            "- Herramientas usadas sin duración medida: "
            + ", ".join(patrones["herramientas_sin_medicion"])
            + "."
        )
    lineas.append(
        f"- Turnos sin latencia medida: {patrones['trazas_sin_latencia']['n']}."
    )
    lento_global = patrones.get("turno_mas_lento")
    linea = _linea_de_extremo(lento_global, " (global)")
    if linea:
        lineas.append(linea)
    # Los extremos ya presentados no se repiten en el desglose por modo.
    presentados = {lento_global["trace_id"]} if lento_global else set()
    dominados = extremos_dominados_por_herramienta(patrones)
    if (
        dominados
        and lento_global
        and dominados[0]["trace_id"] != lento_global["trace_id"]
    ):
        dominante = dominados[0]
        presentados.add(dominante["trace_id"])
        herramientas = ", ".join(f"`{nombre}`" for nombre in dominante["herramientas"])
        # El veredicto del máximo global sale de SU fracción, no de la del turno
        # que se acaba de citar: usar otra cita afirmaba sobre el global algo
        # que su propio desglose desmiente.
        fraccion_global = lento_global["fraccion_herramientas"]
        veredicto_global = (
            "también está dominado por herramientas"
            if fraccion_global is not None
            and fraccion_global >= UMBRAL_DOMINIO_HERRAMIENTA
            else "no está dominado por herramientas"
        )
        lineas.append(
            f"- Turno más lento con herramienta dominante: "
            f"`{dominante['trace_id']}` en modo {dominante['modo']} con "
            f"{_texto_numero(dominante['latencia_seg'], 3)} s, de los cuales "
            f"{_texto_numero(dominante['tiempo_en_herramientas_seg'], 3)} s "
            f"({_texto_tasa_libre(dominante['fraccion_herramientas'])}) están dentro "
            f"de {herramientas or 'una herramienta'} y "
            f"{_texto_numero(dominante['resto_seg'], 3)} s fuera de ellas: esa cola "
            f"no es tiempo de modelo. El máximo global "
            f"(`{lento_global['trace_id']}`) {veredicto_global}: "
            f"{_texto_tasa_libre(fraccion_global)} de su "
            f"tiempo está dentro de ellas."
        )
    por_modo = patrones.get("turnos_mas_lentos_por_modo") or {}
    if len(por_modo) > 1:
        for modo, datos in por_modo.items():
            if not datos or datos["trace_id"] in presentados:
                continue
            linea = _linea_de_extremo(datos, f" en modo {modo}")
            if linea:
                lineas.append(linea)
    tokens = patrones["tokens"]
    lineas.append(
        f"- Tokens: total {_texto(tokens['total'])}, máximo "
        f"{_texto(tokens['maximo'])}"
        + (f" en `{tokens['trace_id_maximo']}`." if tokens["trace_id_maximo"] else ".")
    )
    lineas.append("")

    # --- Hallazgos --------------------------------------------------------
    lineas.extend(["## Hallazgos priorizados", ""])
    if not resultado["hallazgos"]:
        lineas.extend(
            [
                "Ningún patrón superó los criterios de hallazgo: no hay fallos de "
                "herramienta, colas de latencia, divergencias ni brechas de "
                "instrumentación en el conjunto analizado.",
                "",
            ]
        )
    else:
        lineas.append(
            "Ordenados por severidad (`10 x casos afectados + prioridad del "
            "tipo`), con desempate por clave."
        )
        lineas.append("")
        filas = [
            [
                posicion,
                item["severidad"],
                item["categoria"],
                item["titulo"],
                ", ".join(f"`{trace_id}`" for trace_id in item["evidencia"]),
            ]
            for posicion, item in enumerate(resultado["hallazgos"], 1)
        ]
        lineas.extend(
            _tabla(
                ["#", "Severidad", "Categoría", "Hallazgo", "Evidencia (trace_id)"],
                filas,
            )
        )
        lineas.append("")
        for posicion, item in enumerate(resultado["hallazgos"], 1):
            lineas.append(f"{posicion}. **{item['titulo']}** — {item['detalle']}")
        lineas.append("")

    # --- Limitaciones -----------------------------------------------------
    lineas.extend(["## Limitaciones", ""])
    limitaciones = [
        "El análisis es offline: mide desenlaces, latencia, errores y uso de "
        "recursos; no evalúa la calidad del texto de la respuesta.",
        "La precisión se mide solo sobre trazas cuya pregunta coincide con un "
        "escenario etiquetado; las trazas de la consola no tienen etiqueta.",
    ]
    if documentos["trazas_con_documentos"] == 0:
        limitaciones.append(
            "El acierto de documentos no se pudo medir: ninguna traza registró "
            "`documentos_recuperados`. Las trazas anteriores a T2 no guardan la "
            "lista de documentos y no se puede inferir del texto de la respuesta."
        )
    if resultado["consistencia"]["global"]["tasa_acuerdo"] is None:
        limitaciones.append(
            "No hay dos variantes equivalentes del mismo caso base ejecutadas, "
            "así que la consistencia no tiene denominador."
        )
    if resumen["trazas_sin_trace_id"]:
        limitaciones.append(
            f"{resumen['trazas_sin_trace_id']} trazas no tienen `trace_id` "
            f"(son anteriores a T1): se citan como `sin-trace-id@<timestamp>`, "
            f"que las identifica dentro de su archivo diario, pero no las "
            f"correlaciona con un paso individual."
        )
    if resumen["escenarios_totales"] == 0:
        limitaciones.append(
            "El archivo de escenarios no declara casos base: no se midió "
            "variabilidad de datos."
        )
    limitaciones.append(
        "La etiqueta de las variantes es una hipótesis derivada del dataset "
        "base y está documentada en `evaluation/escenarios_variabilidad.json`; "
        "una variante ambigua puede admitir más de un desenlace correcto."
    )
    limitaciones.append(
        "La latencia incluye el tiempo del proveedor y del motor RAG; la traza "
        "no separa el tiempo de red del tiempo de cómputo local."
    )
    for limitacion in limitaciones:
        lineas.append(f"- {limitacion}")
    lineas.append("")
    return "\n".join(lineas)


def _linea_de_extremo(datos: dict | None, etiqueta: str) -> str | None:
    """Línea del Markdown con el desglose de un extremo de latencia.

    `etiqueta` distingue el extremo global del de cada modo. La atribución se
    deriva de la fracción medida, no se escribe a mano: por debajo del umbral el
    tiempo no está en las herramientas y la línea lo dice.
    """
    if not datos:
        return None
    fraccion = datos["fraccion_herramientas"]
    atribucion = (
        "la cola la produce una herramienta"
        if fraccion is not None and fraccion >= UMBRAL_DOMINIO_HERRAMIENTA
        else "no la explica una herramienta"
    )
    herramientas = ", ".join(f"`{nombre}`" for nombre in datos["herramientas"])
    return (
        f"- Turno más lento{etiqueta}: `{datos['trace_id']}` con "
        f"{_texto_numero(datos['latencia_seg'], 3)} s, de los cuales "
        f"{_texto_numero(datos['tiempo_en_herramientas_seg'], 3)} s "
        f"({_texto_tasa_libre(fraccion)}) están en herramientas"
        + (f" ({herramientas})" if herramientas else "")
        + f" y {_texto_numero(datos['resto_seg'], 3)} s fuera de ellas: {atribucion}."
    )


def _texto_tasa_libre(valor: Any) -> str:
    """Tasa como porcentaje con dos decimales, o «n/a» sin denominador."""
    if valor is None:
        return "n/a"
    return f"{float(valor):.2%}"


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def escribir_salida(resultado: dict, directorio: Path) -> tuple[Path, Path]:
    """Escribe el par (JSON, Markdown) del análisis y lo devuelve.

    Solo el CLI llama a esta función: las funciones de biblioteca no escriben
    archivos. El JSON es el mismo dict de `analizar` —sirve para el dashboard y
    para el informe— y el Markdown, el mismo texto de `markdown`. Se escribe con
    `errors="replace"`: un surrogate suelto de un JSON viejo no puede tumbar la
    escritura del informe.
    """
    carpeta = Path(directorio)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_json = carpeta / "analisis_trazas.json"
    ruta_markdown = carpeta / "analisis_trazas.md"
    ruta_json.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        errors="replace",
    )
    ruta_markdown.write_text(markdown(resultado), encoding="utf-8", errors="replace")
    return ruta_json, ruta_markdown


def _parser() -> argparse.ArgumentParser:
    """Argumentos del análisis. Nada de red: solo directorios y formato."""
    parser = argparse.ArgumentParser(
        description="Analiza las trazas JSONL del agente contra los escenarios "
        "etiquetados y publica un informe con hallazgos priorizados.",
    )
    parser.add_argument(
        "--trazas",
        type=Path,
        default=config.RUTA_TRAZAS,
        help="Directorio de trazas JSONL (por defecto: el de config).",
    )
    parser.add_argument(
        "--escenarios",
        type=Path,
        default=RUTA_ESCENARIOS,
        help="Archivo de escenarios de variabilidad.",
    )
    parser.add_argument(
        "--formato",
        choices=("md", "json"),
        default="md",
        help="Formato de la salida por consola (por defecto: md).",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=None,
        help="Directorio donde escribir analisis_trazas.json y .md.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada del análisis. Imprime el informe y devuelve el código.

    Sale 2 si el archivo de escenarios no existe, no es JSON o no valida: un
    informe calculado sobre etiquetas rotas citaría números que no significan
    nada. El código 0 no depende de que haya hallazgos.
    """
    args = _parser().parse_args(argv)
    try:
        escenarios = cargar_escenarios(args.escenarios)
    except (OSError, ValueError) as exc:
        print(f"[analisis] {exc}", file=sys.stderr)
        return 2
    errores = validar_escenarios(escenarios)
    if errores:
        print("[analisis] el archivo de escenarios no es válido:", file=sys.stderr)
        for error in errores:
            print(f"  - {error}", file=sys.stderr)
        return 2

    trazas = metricas.cargar_trazas(args.trazas)
    resultado = analizar(
        trazas,
        escenarios,
        fuente={"trazas": str(args.trazas), "escenarios": str(args.escenarios)},
    )
    if args.formato == "json":
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(markdown(resultado))
    if args.salida is not None:
        ruta_json, ruta_markdown = escribir_salida(resultado, args.salida)
        print(f"[analisis] escrito {ruta_json}", file=sys.stderr)
        print(f"[analisis] escrito {ruta_markdown}", file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover - entrada por consola
    raise SystemExit(main())
