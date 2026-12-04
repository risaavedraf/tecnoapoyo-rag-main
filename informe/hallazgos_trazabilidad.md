# Hallazgos de trazabilidad del agente TecnoApoyo

Evidencia de **IL3.2** (análisis de registros de ejecución con trazabilidad) e
insumo directo del informe técnico de **IL3.1**: qué falla, dónde y con qué
número. Todo lo que sigue sale de una corrida real y del análisis reproducible
de sus trazas; no hay cifras de ejemplo. Cada tabla y cada hallazgo coincide con
la salida de `python scripts/analisis_trazas.py` sobre el corpus que se indica.

| Artefacto | Origen |
|---|---|
| Escenarios | `evaluation/escenarios_variabilidad.json` (42 escenarios, 6 casos base × 7 ejes) |
| Corrida | `python scripts/ejecutar_escenarios.py --solicitudes-por-minuto 2`, modo `planificado`, `ministral-8b-latest` |
| Trazas de la corrida | `data/output/trazas/trazas_2026-12-04.jsonl`: 45 trazas (42 turnos válidos y 3 rechazos `429` reintentados) |
| Trazas previas | `data/output/trazas/trazas_2026-11-06.jsonl` (24), `…-11-07` (8), `…-11-09` (3), `…-11-14` (11) |
| Análisis | `python scripts/analisis_trazas.py` sobre las 91 trazas del directorio |

## 1. Método

### 1.1 Escenarios y variabilidad controlada

Seis casos base tomados de los datasets versionados. Cada uno se replica en
siete ejes que estresan la variabilidad de los datos de entrada, siempre con su
etiqueta esperada adjunta:

| Caso | Origen | Consulta base | Etiqueta base | Eje que expone |
|---|---|---|---|---|
| V01 | `dataset_evaluacion` | ¿Cuánto cuesta el diagnóstico básico? | responde; `PROC-004`, `PROC-006`, `FAQ-010`, `FAQ-027` | precio de un dato numérico |
| V02 | `dataset_evaluacion` | ¿Cuál es el horario de atención? | responde; `FAQ-001`, `FAQ-029` | dato estable y breve |
| V03 | `dataset_evaluacion` | ¿Cómo reclamo una garantía? | responde; `PROC-005`, `FAQ-016` | procedimiento con requisitos |
| V04 | `dataset_evaluacion` | ¿Atienden celulares? | **no** responde | fuera de alcance documentado |
| V05 | `dataset_agente` (T04) | ¿En qué estado está el caso CASO-0004? | herramienta `consultar_caso` | dato identificado por id |
| V06 | `dataset_agente` (T09) | ¿Atienden los domingos? | **no** responde | excepción de calendario |

Los ejes son `control` (texto original), `typo` (erratas y tildes omitidas),
`ruido` (relleno conversacional), `parafrasis` (misma intención, otras
palabras), `ambiguedad` (referencia vaga), `fuera_de_dominio` (mención de un
producto o servicio no cubierto) e `incompleto` (falta un dato o un
calificador). Las reglas de etiquetado —incluida la excepción de V05, donde la
variante incompleta espera `pedir_datos` como T16 y T21— están declaradas en el
propio archivo, junto con su `schema`.

**Costo acotado.** El archivo declara `limite_turnos: 60` y el runner se niega a
superarlo. La corrida completa consume 42 turnos; en la práctica se necesitaron
**45 intentos** porque el proveedor rechazó 3 con `429`, y cada rechazo se
reintentó con una corrida posterior (el runner es reanudable y no cuenta un
turno con error como escenario cumplido).

### 1.2 Cohorte: qué traza cuenta como muestra de un escenario

La atribución de una traza a un escenario se hace **por el campo
`escenario_id`** que estampa `traza_de_escenario`, nunca por el texto de la
pregunta. Es la diferencia entre «esta traza ejecutó el escenario» y «esta traza
se parece al escenario»:

- una consulta escrita a mano en la consola puede tener exactamente la misma
  pregunta que una variante y no es una muestra de la variante;
- por eso las **46 trazas sin `escenario_id`** (consola u otras corridas) quedan
  fuera de todos los cohortes de escenario: no entran en la matriz de precisión,
  ni en el acierto de documentos, ni en la consistencia, ni en la cobertura;
- sí suman a latencia, errores, recursos y patrones, que no dependen de una
  etiqueta;
- la **cobertura** exige un turno válido: una traza con error de turno (un `429`
  del proveedor) no cubre su escenario, porque no midió al agente.

Las 91 trazas del corpus se reparten así: 45 declaran `escenario_id` y 46 no.

### 1.3 Definiciones de las métricas

Se declaran explícitamente porque una métrica sin definición se puede leer de
varias maneras y dos lecturas distintas son dos números distintos.

| Métrica | Definición aplicada |
|---|---|
| Precisión de abstención | Matriz VP/FP/FN/VN contra el `responde` de la variante, solo sobre el cohorte: VP = se abstuvo y debía; FP = **falsa abstención** (se abstuvo sin que la etiqueta lo pidiera); FN = **respuesta injustificada** (respondió cuando la etiqueta pedía abstención); VN = respondió y debía. Una traza con error de turno no es una decisión y queda fuera. |
| Acierto de documentos | *Hit rate* relajado sobre las trazas del cohorte que registraron la lista: la traza acierta si **al menos uno** de los documentos esperados aparece en `documentos_recuperados`. El dataset etiqueta un conjunto de documentos relevantes, no un orden, y una respuesta fundamentada puede apoyarse en cualquiera. Se informa además la **cobertura** (`|intersección| / |esperados|`) para no premiar un acierto por un solo documento de cuatro. Un 0 % sobre trazas sin el campo sería una brecha de instrumentación disfrazada de fallo. |
| Consistencia | Solo entran trazas con `escenario_id` de una variante equivalente: `control`, `typo`, `ruido`, `parafrasis`, `ambiguedad`, `incompleto`; `fuera_de_dominio` queda fuera porque cambia la intención. Acuerdo = proporción de consultas cuyo desenlace coincide con el mayoritario del grupo (desempate alfabético); dispersión = desviación poblacional de las latencias. Ambas las calcula `src/metricas`, la misma función de `/stats`. |
| Latencia | Percentiles por rango más cercano (sin interpolación): p50 del total, p95 de la cola, p99 del extremo, sobre `latencia_seg` del turno y `duracion_seg` de cada paso. Para el turno más lento se publica el desglose entre tiempo dentro de herramientas y el resto. |
| Severidad de un hallazgo | `10 × casos afectados + prioridad del tipo`, con desempate por clave. No es una probabilidad: es un orden reproducible para priorizar. |
| Redacción de la salida | Toda cadena de la traza se redacta **al ingresar** al análisis. Se sustituyen por `[correo]` los correos y por `[credencial]` todo par clave-valor sensible —misma decisión para el encabezado `Authorization: Basic …` y para el JSON embebido `"authorization": "Basic …"`: en autorización se conserva el esquema y se redacta el payload, en el resto de las claves se redacta el valor completo—, los `Bearer`, las claves `sk-...` y los blobs opacos de 40 caracteres o más; una clave de traza llamada `api_key`, `password`, `secret`, `token`, etc. reemplaza su valor completo. Los errores se publican como clase y estado (`RateLimitError (429)`), nunca con el cuerpo del proveedor. Los identificadores estructurados (uuid, `escenario_id`, ids de documento, `timestamp` ISO) se conservan tal cual, salvo que traigan forma de secreto o de correo. El recorte de texto es presentación, no redacción. |

## 2. Resultados

### 2.1 Precisión frente a la etiqueta

Fuente: las 42 consultas del cohorte con turno válido, de 45 trazas con
`escenario_id` (3 quedaron fuera por error de turno `429`). Las 46 trazas sin
`escenario_id` no entran al cohorte.

| Métrica | Valor |
|---|---:|
| Consultas evaluadas | 42 |
| No evaluables por error de turno | 3 |
| No evaluables por etiqueta ausente | 0 |
| Matriz (VP / FP / FN / VN) | 8 / 4 / 6 / 24 |
| Exactitud | 76.19 % |
| Precisión de abstención | 66.67 % |
| Recall de abstención | 57.14 % |
| Acierto de herramienta esperada | 16 de 28 (57.14 %) |
| Acierto de documentos | 11 de 21 (52.38 %) |
| Cobertura de documentos | 42.86 % |

| Variación | Consultas | Aciertos | Tasa |
|---|---:|---:|---:|
| control | 6 | 6 | 100.00 % |
| typo | 6 | 6 | 100.00 % |
| ruido | 6 | 6 | 100.00 % |
| parafrasis | 6 | 5 | 83.33 % |
| ambiguedad | 6 | 5 | 83.33 % |
| incompleto | 6 | 3 | 50.00 % |
| fuera_de_dominio | 6 | 1 | 16.67 % |

**Lectura.** Las erratas y el relleno conversacional no cambian el desenlace:
`control`, `typo` y `ruido` aciertan las 18 consultas de los tres ejes (100 %
cada uno). Lo que se rompe es el contenido y la recuperación: **las variantes
con una mención fuera de dominio aciertan 1 de 6** y las incompletas 3 de 6, y
—como muestra la sección siguiente— varias de ellas respondieron sin recuperar
nada. Que el desenlace coincida no significa que la respuesta sea equivalente:
el análisis no evalúa el texto de la respuesta, solo el desenlace, la
recuperación, la latencia y los errores.

### 2.2 El hallazgo que la exactitud esconde: respuestas sin recuperación

La exactitud de 76.19 % se lee como aceptable hasta que se mira de dónde salió
cada respuesta. En **10 de las 21 variantes respondibles** (V01–V03) la traza no
registró **ningún** documento etiquetado, y en **9 de ellas el turno no llamó a
ninguna herramienta**: el agente respondió sin buscar en la documentación.

| Caso base | Consultas | Con la herramienta esperada | Con algún documento etiquetado |
|---|---:|---:|---:|
| V01 | 7 | 5 | 4 |
| V02 | 7 | 1 | 1 |
| V03 | 7 | 6 | 6 |

Fuente: `documentos_recuperados` de cada traza de `trazas_2026-12-04.jsonl`. El
caso V02 es el más nítido: solo el control reintentado recuperó documentos
(`FAQ-001`, `FAQ-021`, `FAQ-022`); las otras seis variantes respondieron con 0
recuperaciones y aun así el desenlace "respuesta" contó como acierto de
abstención. Sin el campo `documentos_recuperados` que agregó el runner, este
patrón sería invisible.

### 2.3 Consistencia por caso base

Fuente: trazas del cohorte agrupadas por caso base. "Consultas / esperadas"
distingue las trazas de las variantes esperadas: los reintentos tras un `429`
suman una consulta extra a la misma variante.

| Caso base | Consultas / esperadas | Desenlace mayoritario | Tasa de acuerdo | Acuerdo sin error | Latencia media (s) | Desviación (s) | CV |
|---|---|---|---:|---:|---:|---:|---:|
| V01 | 8 / 6 | respuesta | 75.00 % | 100.00 % | 38.414 | 24.653 | 0.6418 |
| V02 | 7 / 6 | respuesta | 85.71 % | 100.00 % | 58.749 | 18.641 | 0.3173 |
| V03 | 6 / 6 | respuesta | 100.00 % | 100.00 % | 60.934 | 1.383 | 0.0227 |
| V04 | 6 / 6 | abstencion | 50.00 % | 50.00 % | 60.188 | 0.278 | 0.0046 |
| V05 | 6 / 6 | respuesta | 83.33 % | 83.33 % | 60.255 | 0.398 | 0.0066 |
| V06 | 6 / 6 | abstencion | 83.33 % | 83.33 % | 60.176 | 0.617 | 0.0103 |

La diferencia entre "acuerdo" y "acuerdo sin error de turno" es la huella de los
`429`: V01 y V02 llegan al 100 % cuando no se cuenta el rechazo del proveedor.
**V04 es la única base con 50 % de acuerdo real**: tres variantes se abstienen y
tres responden la misma pregunta no respondible.

Variantes que cambian el desenlace de su control (5):

| Escenario | `trace_id` | Desenlace | Control |
|---|---|---|---|
| V04-ambiguedad | `0c30b73a-8526-40ca-9c37-ea21bcff3d56` | respuesta | abstencion |
| V04-incompleto | `ccc4cf5e-8294-48fc-85f9-0b1272f26b8d` | respuesta | abstencion |
| V04-parafrasis | `83e077d6-71d9-4094-928c-b1242ac597ff` | respuesta | abstencion |
| V05-incompleto | `b7abf16b-5948-406a-a212-9416dd741877` | abstencion | respuesta |
| V06-incompleto | `c695062b-e9ef-4f37-b947-8d3ffa8d873a` | respuesta | abstencion |

### 2.4 Latencia y errores

Fuente: las 91 trazas del directorio. **La latencia de la corrida de escenarios
no es la latencia del agente**: el limitador de cuota (`--solicitudes-por-minuto
2`) impuso ~60 s por turno, así que el modo planificado mezcla esa espera con el
tiempo real. La fila `reactivo` son las 24 trazas de consola, sin limitador, y
es la referencia honesta de latencia.

| Grupo | n | p50 (s) | p95 (s) | p99 (s) | máx (s) |
|---|---:|---:|---:|---:|---:|
| Turno (general) | 91 | 20.580 | 61.041 | 89.622 | 89.622 |
| modo planificado | 67 | 59.888 | 61.041 | 89.622 | 89.622 |
| modo reactivo (consola, sin limitador) | 24 | 2.400 | 40.100 | 82.650 | 82.650 |

| Herramienta | n | p50 (s) | p95 (s) | p99 (s) | usos | fallos | tasa de fallo |
|---|---:|---:|---:|---:|---:|---:|---:|
| buscar_documentacion | 40 | 0.452 | 1.555 | 2.933 | 40 | 0 | 0.00 % |
| consultar_caso | 8 | 0.001 | 0.002 | 0.002 | 8 | 2 | 25.00 % |
| listar_casos | 8 | 0.000 | 0.001 | 0.001 | 8 | 2 | 25.00 % |
| crear_caso | 6 | 13.109 | 78.734 | 78.734 | 6 | 3 | 50.00 % |
| identificar_cliente | 4 | 0.000 | 0.004 | 0.004 | 4 | 2 | 50.00 % |
| recordar | 4 | 0.000 | 0.009 | 0.009 | 4 | 2 | 50.00 % |
| calcular_plazo | 2 | 0.000 | 0.000 | 0.000 | 2 | 0 | 0.00 % |
| agregar_nota | 1 | 0.000 | 0.000 | 0.000 | 1 | 1 | 100.00 % |
| capacidades | 1 | 0.000 | 0.000 | 0.000 | 1 | 0 | 0.00 % |
| pedir_datos | 1 | 0.000 | 0.000 | 0.000 | 1 | 0 | 0.00 % |

Tasas globales: 20 de 91 trazas con error (21.98 %) y 14 abstenciones (15.38 %).

### 2.5 Patrones

| Patrón | Valor |
|---|---|
| Pasos por consulta | media 0.82; p95 3; umbral de atipicidad 3.00; 2 consultas lo superan (4 pasos, ambas del 2026-11-06) |
| Re-planificaciones | 5 turnos, 5 en total |
| Errores de turno por tipo | `RateLimitError` 8; `plan_invalido` 4; `replan_agotado` 3 |
| Herramientas usadas sin duración medida | ninguna |
| Turnos sin latencia medida | 0 |
| Turno más lento (global) | `889a5949-9b1a-4fe2-a898-9a44acf262b5` con 89.622 s: 0.000 s (0.00 %) en herramientas y 89.622 s fuera de ellas |
| Turno más lento con herramienta dominante | `sin-trace-id@2026-11-06T19:20:02` en modo reactivo con 82.650 s: **78.734 s (95.26 %) dentro de `crear_caso`** y 3.916 s fuera de ellas |
| Tokens | 369 054 en 91 trazas; promedio 4 055.54; máximo 7 594 (`sin-trace-id@2026-11-14T03:44:31`); la corrida consumió 195 059 en 45 turnos (4 334.6 por turno) |
| Herramientas en la corrida | 12 de los 42 turnos válidos terminaron sin ejecutar ninguna herramienta |

Los dos extremos **no son el mismo turno**. El máximo global (89.622 s, modo
planificado) no registró tiempo dentro de herramientas: la traza no separa
espera de cuota de inferencia —el turno pertenece a la corrida limitada a 2 rpm—,
pero sí muestra que no hubo herramienta. El turno más lento con una herramienta
dominante es otro: 82.650 s del modo reactivo (consola, sin limitador), con
78.734 s (95.26 %) medidos dentro de `crear_caso` y 3.916 s fuera. El paso
terminó con el resultado «requiere confirmación explícita». La traza mide tiempo
dentro de la herramienta, no una fase de confirmación, y no registra si alguien
esperó ni cuánto: cuánto de esos 78.734 s fue espera humana y cuánto cómputo de
la herramienta **no se puede separar** con los campos actuales. Atribuir el máximo global a una
herramienta, o el pico reactivo al modelo, sería falso en ambos sentidos.

## 3. Hallazgos priorizados

30 hallazgos, ordenados por severidad. La evidencia son los `trace_id` de las
trazas que los sostienen; las trazas anteriores a T1 no tienen `trace_id` y se
citan como `sin-trace-id@<timestamp>`. La lista completa de evidencia de cada
hallazgo está en la salida de `python scripts/analisis_trazas.py --formato json`.

| # | Sev. | Categoría | Hallazgo | Evidencia |
|---:|---:|---|---|---|
| 1 | 101 | cuello de botella | Documentos esperados no recuperados: 10 de 21 trazas no recuperaron ninguno | 10 trazas de V01–V03 con `documentos_recuperados` vacío (ver §2.2) |
| 2 | 93 | punto de falla | `buscar_documentacion` esperada y no usada en 9 consultas | `00eda989…`, `40687b4b…`, `5bbed87a…`, `7498344d…`, `889a5949…`, `9eb19b14…`, `ce772140…`, `e4c83ef3…`, `fbd7f7ea…` |
| 3 | 87 | punto de falla | `RateLimitError` en 8 turnos | `7d76825f…`, `9453d7ca…`, `e3482b85…`, `sin-trace-id@2026-11-14T03:17:49`, `…03:41:46`, `…03:41:51`, `…03:42:18`, `…03:42:47` |
| 4 | 55 | punto de falla | 5 variantes cambian el desenlace de su control | §2.3 |
| 5 | 52 | cuello de botella | Re-planificaciones: 5 turnos, 5 re-planes | `sin-trace-id@2026-11-06T22:24:20`, `…22:25:13`, `…22:38:50`, `…22:39:09`, `…23:03:05` |
| 6 | 47 | punto de falla | `plan_invalido` en 4 turnos | `sin-trace-id@2026-11-06T21:26:48`, `…21:54:25`, `…22:25:13`, `sin-trace-id@2026-11-07T08:09:16` |
| 7 | 38 | punto de falla | 3 abstenciones injustificadas en variantes `fuera_de_dominio` | `4e59ce06…`, `7f7baa0d…`, `8238ca94…` |
| 8 | 37 | punto de falla | `replan_agotado` en 3 turnos | `sin-trace-id@2026-11-06T22:24:20`, `…22:39:09`, `…23:03:05` |
| 9 | 36 | punto de falla | `crear_caso`: 3 fallos en 6 usos (50 %) | `sin-trace-id@2026-11-06T19:20:02`, `…19:20:57`, `…19:21:33` |
| 10 | 34 | punto de falla | Inconsistencia V04: 50 % de acuerdo | 6 trazas de V04, ver §2.3 |
| 11 | 29 | punto de falla | 2 respuestas injustificadas en `fuera_de_dominio` | `02224d39…`, `24c3ea49…` |
| 12 | 29 | punto de falla | 2 respuestas injustificadas en `incompleto` | `c695062b…`, `ccc4cf5e…` |
| 13 | 26 | punto de falla | `consultar_caso`: 2 fallos en 8 usos (25 %) | `sin-trace-id@2026-11-06T22:39:09`, `…23:03:05` |
| 14 | 26 | punto de falla | `identificar_cliente`: 2 fallos en 4 usos (50 %) | `sin-trace-id@2026-11-06T23:03:05`, `sin-trace-id@2026-11-07T12:34:21` |
| 15 | 26 | punto de falla | `listar_casos`: 2 fallos en 8 usos (25 %) | `sin-trace-id@2026-11-06T22:25:13`, `…22:38:50` |
| 16 | 26 | punto de falla | `recordar`: 2 fallos en 4 usos (50 %) | `sin-trace-id@2026-11-06T22:24:20` |
| 17 | 24 | punto de falla | Inconsistencia V01: 75 % (100 % sin el `429`) | 8 trazas de V01, ver §2.3 |
| 18 | 23 | punto de falla | `consultar_caso` esperada y no usada en 2 consultas | `8238ca94…`, `ca9cdf8f…` |
| 19 | 21 | cuello de botella | 2 consultas con 4 pasos (umbral 3.00) | `sin-trace-id@2026-11-06T22:24:20`, `…22:39:09` |
| 20 | 19 | punto de falla | 1 respuesta injustificada en `ambiguedad` | `0c30b73a…` |
| 21 | 19 | punto de falla | 1 respuesta injustificada en `parafrasis` | `83e077d6…` |
| 22 | 18 | punto de falla | 1 abstención injustificada en `incompleto` | `b7abf16b…` |
| 23 | 16 | punto de falla | `agregar_nota`: 1 fallo en 1 uso (100 %) | `sin-trace-id@2026-11-06T22:39:09` |
| 24 | 14 | punto de falla | Inconsistencia V02: 85.71 % (100 % sin el `429`) | 7 trazas de V02, ver §2.3 |
| 25 | 14 | punto de falla | Inconsistencia V05: 83.33 % | 6 trazas de V05, ver §2.3 |
| 26 | 14 | punto de falla | Inconsistencia V06: 83.33 % | 6 trazas de V06, ver §2.3 |
| 27 | 13 | punto de falla | `pedir_datos` esperada y no usada (V05-incompleto) | `b7abf16b…` |
| 28 | 12 | cuello de botella | Cola de `buscar_documentacion`: p50 0.452 s, p95 1.555 s (3.44×) | `12c23fad…`, `c94287ac…`, `sin-trace-id@2026-11-06T19:17:48` |
| 29 | 12 | cuello de botella | Cola de `crear_caso`: p50 13.109 s, p95 78.734 s (6.01×) | `sin-trace-id@2026-11-06T19:20:02` |
| 30 | 12 | cuello de botella | Turno más lento dominado por herramienta (reactivo, 95.26 % en `crear_caso`) | `sin-trace-id@2026-11-06T19:20:02` |

### 3.1 Puntos de falla

**F1 — El planificador puede producir un turno sin herramienta y el agente
responde igual (9 de 21 variantes respondibles).** Es el hallazgo de mayor
impacto sobre la calidad: la respuesta no se puede fundamentar porque no hubo
recuperación. Evidencia: V01-ruido `00eda989-2106-4826-83af-3c3e9cb9e906`,
V01-ambiguedad `7498344d-fabe-4cf4-9997-d92d516e988c`, V02-typo
`889a5949-9b1a-4fe2-a898-9a44acf262b5`, V02-ruido
`fbd7f7ea-e786-4b1c-bf46-9e46d736ccaf`, V02-parafrasis
`e4c83ef3-ab30-4546-a285-b50152768dff`, V02-ambiguedad
`40687b4b-5d93-4e59-b5c4-2ac05d9517ee`, V02-fuera_de_dominio
`ce772140-80f5-4c17-9255-6fda6f217ec7`, V02-incompleto
`9eb19b14-eb14-45d9-bd81-7234edc47010`, V03-ambiguedad
`5bbed87a-3942-4b79-9c1a-abdb8d5304c5`. **Mejora sugerida:** exigir al menos un
paso de `buscar_documentacion` para las consultas documentales y abstenerse en
vez de sintetizar sin evidencia.

**F2 — El guard de dominio se evade con sinónimos y se activa con una mención
mezclada.** Son dos fallos simétricos del mismo guard:

- **Se evade.** La consulta no respondible "¿Reparan teléfonos móviles de
  cualquier marca?" (V04-parafrasis, `83e077d6-71d9-4094-928c-b1242ac597ff`) fue
  respondida con `FAQ-021`, `PROC-004` y `FAQ-010`: la pregunta está etiquetada
  como **no respondible** y el guard reconoce "celular", no "teléfonos móviles".
- **Se activa de más.** V03-fuera_de_dominio
  (`4e59ce06-cb40-4dd7-8ffb-348b223aa9fb`) recuperó `FAQ-016`, `PROC-002` y
  `PROC-005` para una variante cuyos documentos etiquetados son **`PROC-005` y
  `FAQ-016`**: dos de los tres recuperados son relevantes (`PROC-002` no está
  etiquetado), el hit rate es un acierto y, aun así, el turno **se abstuvo**
  porque la consulta menciona consolas de videojuegos.

**Mejora sugerida:** decidir el fuera de alcance por la consulta completa y sus
sinónimos, no por la mención de un producto; y no abstener cuando la
recuperación ya trajo evidencia suficiente.

**F3 — Datos faltantes sin `pedir_datos`.** V05-incompleto ("¿En qué estado
está?", `b7abf16b-5948-406a-a212-9416dd741877`) llamó a `consultar_caso` y
`buscar_documentacion` y terminó absteniéndose, cuando T16 y T21 del dataset
esperan que pida el dato que falta. **Mejora sugerida:** tratar la ausencia de
identificador como una pregunta al usuario, no como una abstención.

**F4 — El plan JSON falla en `ministral-8b-latest`.** 4 turnos con
`plan_invalido` y 3 con `replan_agotado` (todos del 6 y 7 de noviembre, antes de
T1, citados por timestamp). Es un fallo del modo planificado, no del modelo RAG:
el ejecutor no recibe un plan válido y el turno termina sin respuesta.

### 3.2 Cuellos de botella

**B1 — El turno más lento atribuible a una herramienta tiene el 95.26 % de su
tiempo dentro de ella; el máximo global no tiene tiempo de herramienta.** El
máximo global del corpus (89.622 s, `889a5949-9b1a-4fe2-a898-9a44acf262b5`, modo
planificado) midió 0.000 s en herramientas: su turno pertenece a la corrida
limitada a 2 rpm y la traza no separa esa espera de cuota de la inferencia. El
turno más lento con una herramienta dominante es
`sin-trace-id@2026-11-06T19:20:02` (modo reactivo, sin limitador): 82.650 s de
turno, de los cuales **78.734 s (95.26 %) están dentro de `crear_caso`** y
3.916 s fuera. Sobre ese paso la traza registra dos hechos y solo dos: midió
78.734 s y terminó con el resultado «requiere confirmación explícita». **No
registra si alguien esperó ni cuánto**, así que cuánto de esos 78.734 s fue
espera humana y cuánto cómputo de la herramienta no se puede separar con los
campos actuales. En el resto del corpus las herramientas son rápidas
—`buscar_documentacion` tiene p50 0.452 s y p99 2.933 s sobre 40 mediciones—, de
modo que el turno medio se explica por las llamadas al modelo; ese extremo, no.
**Mejora sugerida:** agregar a la traza una fase de confirmación con marca de
tiempo propia, para poder separar espera humana de cómputo de la herramienta.

**B2 — Cola de `crear_caso`: p50 13.109 s contra p95 78.734 s (6.01×).** Son 6
usos, todos de trazas de consola. La duración mide tiempo dentro de la
herramienta y el paso del extremo terminó con el resultado «requiere
confirmación explícita»; la traza no registra si hubo espera humana ni su
duración, así que ese tiempo no se puede repartir entre espera y cómputo. Se
reporta como cuello de botella de la herramienta, no del modelo.

**B3 — Re-planes y pasos atípicos.** 5 re-planes en 5 turnos y 2 consultas con 4
pasos (umbral 3.00) son el correlato del plan JSON inválido: el agente reintenta
en lugar de resolver en un plan.

### 3.3 Mejoras de instrumentación (no son fallos del agente)

- Ninguna herramienta quedó sin duración medida y ningún turno sin latencia
  medida: la instrumentación de T1 cubre todo el corpus nuevo.
- 46 trazas anteriores a T1 no tienen `trace_id`; se citan por
  `sin-trace-id@<timestamp>` y quedan fuera de los cohortes de escenario. Cualquier
  comparación futura de esos turnos con los nuevos requiere declarar ese corte.
- El campo `documentos_recuperados` que agrega el runner es lo que hace medible
  F1. Sin él, el acierto de documentos se habría reportado como `n/a` y el
  hallazgo principal no existiría.
- La salida del análisis y la de la corrida redactan correos (`[correo]`) y
  reducen los errores a clase y estado: el cuerpo del proveedor no llega al
  informe aunque la traza lo conserve para depuración local.

## 4. Limitaciones

| Limitación | Qué no se pudo medir y por qué |
|---|---|
| Latencia de la corrida | El proveedor impuso una cuota de ~2 solicitudes por minuto (los `429` aparecieron incluso a 3 rpm). Con `--solicitudes-por-minuto 2` cada turno espera ~60 s, así que la latencia media de la corrida mide el limitador, no al agente. Por eso el turno más lento se reporta también por modo y el extremo sin limitador es el reactivo. |
| Muestra de la corrida | 42 escenarios, 6 casos base y 7 ejes: alcanza para señalar patrones, no para estimar tasas con intervalo. Cada base tiene una sola consulta por eje. |
| Cohorte | 46 trazas de consola quedan fuera de la precisión y de la consistencia por no declarar `escenario_id`: son evidencia de latencia y de errores, no de acierto contra la etiqueta. La corrida de escenarios no cubre el alcance de sesión (`alcance: sesion`) ni los modos en igualdad de condiciones. |
| Calidad del texto | El análisis es offline sobre desenlaces, latencia, errores y recursos; no evalúa si la respuesta es correcta en su contenido. Una respuesta "respuesta" puede ser errónea. |
| Etiquetas de variante | La etiqueta de cada variante es una hipótesis derivada del dataset base, documentada en el archivo de escenarios; una variante ambigua admite más de una respuesta defendible. |
| Confirmación | La traza mide `duracion_seg` del paso, no una fase de confirmación: el paso de 78.734 s de `crear_caso` terminó con el resultado «requiere confirmación explícita», pero la traza no registra si alguien esperó ni cuánto, así que cuánto de ese tiempo fue espera humana y cuánto cómputo de la herramienta no se puede separar con los campos actuales. El turno con ese paso (82.650 s) no es el máximo del corpus: el máximo (89.622 s) no tiene tiempo de herramienta. |
| Costo | 45 intentos de turno (42 válidos + 3 rechazos) sobre un tope declarado de 60. No se agotó el presupuesto, pero tampoco se repitió la corrida para estimar varianza entre corridas. |
| Redacción | La traza local conserva la pregunta, la respuesta y el cuerpo del error tal como llegaron (`src/observabilidad` solo sanea claves, no valores); la redacción se aplica en la salida del runner y del análisis, no en el archivo de `data/output`. La lista de patrones es **best-effort**: es enumerativa y acota lo que conoce, no demuestra que ningún secreto quede fuera, así que las trazas crudas no deben versionarse ni compartirse. |

## 5. Reproducción

```bash
# 1. Valida el archivo de escenarios sin tocar la red
python scripts/ejecutar_escenarios.py --verificar-escenarios

# 2. Ejecuta el agente sobre los escenarios pendientes (consume tokens)
python scripts/ejecutar_escenarios.py --solicitudes-por-minuto 2
python scripts/ejecutar_escenarios.py --escenario V04   # una base a la vez

# 3. Analiza las trazas y publica el informe
python scripts/analisis_trazas.py
python scripts/analisis_trazas.py --formato json
```

El runner es reanudable: un escenario con traza válida no se vuelve a ejecutar y
un turno con `429` no cuenta como cumplido, así que la corrida se retoma donde
quedó. El análisis es determinista: dos ejecuciones sobre el mismo directorio
producen el mismo Markdown y el mismo JSON.
