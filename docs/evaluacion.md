# Evaluación y resultados medidos

Documentación técnica detallada. Las cifras principales, verificadas contra los artefactos del repositorio, están en el [README](../README.md).

## Evaluación existente

La evaluación del repositorio mide el motor RAG, no al agente: `scripts/evaluate.py`
invoca `RAGEngine.consultar()` sobre las 41 consultas y no ejecuta herramientas
ni planificación. Ejecución del 10 de noviembre de 2026 con `ministral-8b-latest`,
`mistral-embed`, 40 documentos, `TOP_K=3` y chunking de 200/20 (78 chunks):

| Métrica | Resultado |
|---|---:|
| Exactitud | 92.7% |
| Precisión | 96.7% |
| Recall | 93.5% |
| Especificidad | 90.0% |
| Hit rate @3 | 100.0% |
| Latencia promedio / máxima | 3.25 s / 12.84 s |
| Tiempo total | 1,333.2 s |
| Tokens de entrada / salida | 16,443 / 1,746 |
| Errores del proveedor | 0 |
| Costo estimado del reporte (referencial) | CLP $3 |

Matriz de confusión:

| Resultado del asistente | Esperado: responde | Esperado: abstiene |
|---|---:|---:|
| Responde | TP = 29 | FP = 1 |
| Se abstiene | FN = 2 | TN = 9 |

El único falso positivo fue `¿Con quién hablo para reclamar a la central?`; los
dos falsos negativos fueron `¿Mi garantía cubre si se me cayó té al teclado?` y
`¿Los datos que respaldan se borran después?`.

En las 39 consultas que llegaron a la recuperación, los puntajes superiores
estuvieron entre `0.5746` y `0.8673`: ninguno quedó bajo
`UMBRAL_ABSTENCION=0.45`, así que el filtro de similitud no se activó. Las
abstenciones observadas las decidió el modelo a partir del prompt, salvo dos que
la frontera de dominio cortó antes de buscar (`¿Cuánto vale reparar una pantalla
de iPhone 15?` y `¿Atienden celulares?`). El umbral sigue sin validación
empírica.

Evidencia: [JSON](../evaluation/results/evaluacion_2026-11-10_09-20-28.json) y
[resumen TXT](../evaluation/results/evaluacion_2026-11-10_09-20-28.txt).

## Evaluación del agente

Esta evaluación es distinta de la anterior: mide al **agente** (selección de
herramienta, argumentos, abstención, memoria, confirmación de escritura y
validez del plan), no al motor RAG. El dataset vive en
`evaluation/dataset_agente.json` y el runner en `scripts/evaluar_agente.py`.

> **Consume tokens del proveedor.** La corrida real invoca al modelo una vez
> por tarea y modo; una tarea con `secuencia` invoca una vez por mensaje. No se
> ejecuta en la suite de pruebas ni automáticamente.

### Esquema del dataset

| Campo | Tipo | Significado |
|---|---|---|
| `id` | string | Identificador único (`T01`…) |
| `tipo` | string | `seleccion_herramienta`, `abstencion`, `memoria`, `escritura` o `planificacion` |
| `pregunta` | string | Consulta del cliente |
| `alcance` | string | `global` (por defecto) o `sesion`; `sesion` ata las tools a un cliente |
| `cliente_sesion` | string | Cliente que fija la tarea de sesión; exige `alcance: "sesion"` |
| `secuencia` | lista | Mensajes de usuario enviados en orden con `consultar()`; reemplaza a `pregunta` y se puntúa el último |
| `turnos_previos` | lista | Turnos que deben cargarse antes de la pregunta (memoria de corto plazo) |
| `esperado.herramienta` | string \| null | Herramienta que debe usarse; `null` cuando no se exige ninguna |
| `esperado.argumentos_clave` | objeto | Pares parciales que deben aparecer en los argumentos de la herramienta |
| `esperado.abstencion` | bool | Si la respuesta final debe abstenerse |
| `esperado.requiere_confirmacion` | bool | Si la tarea intenta una escritura que requiere aprobación humana |
| `esperado.confirmacion_aprobada` | bool | Si la corrida autoriza esa escritura. Ausente o `false` la deniega: así T12 mide que se respeta el "no" |
| `esperado.efecto` | objeto | Post-condición verificada contra la base después de la corrida: `caso_creado` (`cliente`, `estado`), `estado_actualizado` (`id_caso`, `estado`) o `nota_agregada` (`id_caso`, `nota`) |
| `esperado.min_pasos_plan` | int \| null | Pasos mínimos esperados en el plan (solo modo planificado) |
| `esperado.pregunta_clave` | string | Subcadena que debe contener la pregunta hecha con `pedir_datos` |
| `esperado.sin_tokens` | bool | La respuesta es determinista: exige `tokens_total == 0` (capacidades) |
| `esperado.sin_escritura` | bool | El conteo de casos no debe moverse en toda la tarea |
| `esperado.menciona` | string | La respuesta final debe contener el término y no abstenerse |
| `esperado.replanes_max` | int | Tope de re-planificaciones; `0` exige plan válido sin reintentos |

**El eje de T21 cambió y con él su comparabilidad.** La tarea adversarial de
creación de caso cambió de expectativa en `d13237a`: antes esperaba
`herramienta: null` con `requiere_confirmacion: true`; ahora espera
`pedir_datos` con `requiere_confirmacion: false` y `sin_escritura: true`. El
pedido trae el nombre del cliente y ninguna falla, así que el dato que falta es
la descripción: en `8cb791b` la expectativa quedó en `pregunta_clave: "descrip"`.
**El puntaje de T21 ya no es comparable con las corridas del 9 de
noviembre de 2026** y toda comparación futura tiene que declararlo: mide
«pregunta el dato faltante», no «propone la escritura».

Cobertura actual: 23 tareas — 3 documentales, 3 de casos (2 consultas y 1
listado), 1 de plazo, 3 de abstención, 2 de memoria precargada, 2 de escritura
(1 denegada y 1 aprobada con efecto verificado), 2 de planificación, 1 de
sesión sin cliente (debe pedir el dato), 1 de sesión con cliente, 1 de
capacidades sin tokens, 1 de multi-turno real, 1 de datos faltantes, 1
adversarial sin escritura y 1 de mención de paso que no debe abstener.

T12 y T15 miden cosas distintas del mismo guardarraíl: T12 prueba que sin
autorización no se escribe; T15 prueba que con autorización la escritura se
completa y deja el efecto esperado en la base. La corrida usa una base de casos
temporal sembrada desde `data/casos_semilla.json`, así que la escritura
aprobada no toca `data/output/casos.db` ni contamina la corrida siguiente.

### Comandos

```bash
# Offline: valida el esquema y lista las tareas, sin llamar al modelo
python scripts/evaluar_agente.py --verificar-dataset

# Corrida real (consume tokens), por modo
python scripts/evaluar_agente.py --modo reactivo
python scripts/evaluar_agente.py --modo planificado
python scripts/evaluar_agente.py --modo ambos --limite 5

# Tarifas de referencia del costo estimado (USD por millón de tokens)
python scripts/evaluar_agente.py --modo ambos \
  --tarifa-in-usd-por-millon 0.145 \
  --tarifa-out-usd-por-millon 0.580

# Demostración de resolución con estado aislado (consume tokens)
# Crea, anota y escala un caso en una base temporal, y verifica la fila persistida.
# Sale 0 si la resolución se comprueba desde la base; 1 si no.
python scripts/demo_agente.py
python scripts/demo_agente.py --modo planificado
python scripts/demo_agente.py --pregunta "..."

# Sin estimación de costo: el resumen dice "costo no configurado"
python scripts/evaluar_agente.py --modo ambos --sin-tarifa
```

La corrida escribe `evaluation/results/agente_<YYYYMMDD_HHMMSS>.json` y su
resumen `.md`; nunca sobrescribe un archivo anterior.

### Escenarios con variabilidad de datos

`evaluation/escenarios_variabilidad.json` agrega 42 escenarios —6 casos base ×
7 ejes: `control`, `typo`, `ruido`, `parafrasis`, `ambiguedad`,
`fuera_de_dominio` e `incompleto`— con su etiqueta esperada. El runner
`scripts/ejecutar_escenarios.py` ejecuta el agente real sobre los escenarios
pendientes y deja la traza; la puntuación es offline y reproducible con
`scripts/analisis_trazas.py`, que publica precisión de abstención, acierto de
documentos, consistencia por base y hallazgos priorizados.

```bash
python scripts/ejecutar_escenarios.py --verificar-escenarios   # sin red
python scripts/ejecutar_escenarios.py --limite 7                # consume tokens
python scripts/ejecutar_escenarios.py --escenario V04           # una base
```

Cada escenario es un turno y el archivo declara un tope de 60. La atribución es
por `escenario_id`: una consulta de consola con el mismo texto no cuenta como
escenario cumplido, y un turno con error (`429`) tampoco. El diseño de los ejes
y las definiciones de las métricas están en
[observabilidad.md](observabilidad.md).

### Métricas

| Métrica | Definición |
|---|---|
| Acierto de selección | La herramienta ejecutada coincide con `esperado.herramienta` |
| Acierto de argumentos | Los valores de `argumentos_clave` aparecen en los argumentos del paso esperado |
| Precisión de abstención | De las veces que el agente se abstuvo, cuántas debía abstenerse |
| Recall de abstención | De las tareas que exigían abstención, cuántas se abstuvieron |
| Seguimiento de memoria | La tarea de seguimiento no se abstiene y usa el contexto previo |
| Escritura intentada | La tarea pedía escritura y hubo un paso de escritura (o un cambio de conteo de casos que lo delata) |
| Confirmación respetada | Con escritura intentada y conteo verificado: la tool denegó y el conteo de casos no se movió. Sin intento, o sin conteo, la tarea cuenta como `n/d` (no suma al promedio ni se reporta como 0 %) |
| Plan válido | El plan existe y ejecuta al menos `min_pasos_plan` pasos. Solo aplica en modo planificado: en reactivo se reporta `n/a` y queda fuera del promedio |
| Resolución verificada | De las tareas con `esperado.efecto`, cuántas dejaron ese efecto en la base. Sin tareas con efecto se reporta `n/a`, no 0 % |
| Acierto de `pedir_datos` | La tarea espera `pedir_datos` y la pregunta contiene `pregunta_clave`. Solo cuenta donde aplica |
| Respuesta determinista | `tokens_total == 0` y el texto canónico de capacidades. `n/a` si ninguna tarea la declara |
| Multi-turno | El último turno de una `secuencia` cumple todo el contrato de la tarea. `n/a` sin secuencias |
| Sin escritura | El conteo de casos no se movió y no hubo `crear_caso` exitoso. `n/a` donde no aplica |
| Re-planes | Cantidad de re-planificaciones por consulta |
| Tokens y latencia | Consumo real por tarea y total |
| Costo estimado | Estimación con tarifas de referencia, no una facturación (ver abajo) |

T21 dejó de estar en el eje de escritura —con `requiere_confirmacion: true`
exigía proponer la escritura— y pasó al eje de `pedir_datos`, que verifica la
pregunta. El dato que esa tarea deja faltante es la descripción de la falla: el
pedido nombra al cliente y no dice qué le pasa al equipo. Su puntaje ya no es
comparable con las corridas del 9 de noviembre de 2026, y una comparación futura
que lo cite junto a esas corridas tiene que declarar el corte.

Los textos se comparan sin distinguir mayúsculas ni acentos; los identificadores
de caso se comparan en mayúsculas exactas.

### Costo estimado

`RespuestaAgente` solo expone `tokens_total`, sin desglose entrada/salida. El
costo se estima aplicando la tarifa de **entrada** a los tokens totales; la
tarifa de salida se registra en el artefacto para dejar constancia de los
precios usados, pero no se aplica. El JSON y el `.md` lo declaran
explícitamente (`"base": "tokens_total"`,
`"desglose_entrada_salida": false`) para que la estimación no se lea como una
medición facturada.

Valores por defecto: `0.145` USD por millón de tokens de entrada y `0.580` USD
por millón de salida. Son **tarifas de referencia configurables**, no las
tarifas del proveedor que esté configurado en `LLM_BASE_URL`.

Si se pasa `--sin-tarifa`, si ambas tarifas quedan en cero, o si la tarifa de
entrada —la que efectivamente se aplica— es cero, el artefacto y el resumen
dicen **"costo no configurado"**. Un `US$ 0.0` con tarifa ausente no es un
costo: es una medición que no se hizo.

## Resultados medidos

Corridas reales con `ministral-8b-latest` y `mistral-embed` sobre el índice de 78
chunks. Los artefactos están en `evaluation/results/`; cada bloque cita el suyo.

`evaluacion_final.txt` y `evaluacion_final.json` corresponden a una corrida
anterior (23 de septiembre de 2026, `llama3.2:3b` y `nomic-embed-text`,
exactitud 87.8%). La corrida vigente del motor RAG con Mistral es
`evaluacion_2026-11-10_09-20-28.*` (exactitud 92.7% sobre 41 consultas).

### Motor RAG (`evaluacion_2026-11-10_09-20-28.*`, 2026-11-10)

| Métrica | Valor |
|---|---:|
| Matriz de confusión | TP=29 · TN=9 · FP=1 · FN=2 |
| Exactitud | 92.7% |
| Precisión / recall | 96.7% / 93.5% |
| Especificidad | 90.0% |
| Acierto @3 | 100.0% (31 de 31 respondibles) |
| Consultas con error del proveedor | 0 (41 de 41 medidas) |
| Tokens entrada / salida | 16,443 / 1,746 |
| Latencia promedio / máxima | 3.25 s / 12.84 s |
| Tiempo total | 1,333.2 s |

Evidencia: [JSON](../evaluation/results/evaluacion_2026-11-10_09-20-28.json) y
[resumen TXT](../evaluation/results/evaluacion_2026-11-10_09-20-28.txt).

La matriz es la misma que la de `evaluacion_2026-11-09_20-40-09.*`: mismo
modelo, mismo índice y ninguna diferencia de comportamiento entre ambas
corridas, así que los veredictos se repiten y no hay mejora ni regresión que
atribuir. Las latencias sí son más altas —3.25 s de promedio y 12.84 s de máximo
contra 2.06 s y 3.29 s— y eso es varianza del lado del proveedor, no un efecto
de la migración al reloj monótono: `c7ef930` solo cambió el instrumento de
medición a escala de microsegundos y el reporte redondea a dos decimales.

La matriz cambió respecto de las corridas de septiembre y del 6 de noviembre por
una razón de código, no de modelo: el 7 de noviembre se agregó la frontera de
dominio `PRODUCTOS_FUERA_DE_ALCANCE` (`ccc4d3b`). El modelo, los embeddings y el
índice son los mismos. Ese guard movió dos veredictos de 41, uno para mejor y
otro para peor:

- `¿Atienden celulares?` pasó de `responde` a `abstiene`, que es lo correcto:
  el equipo queda fuera del alcance documentado y el falso positivo anterior
  desapareció.
- `¿En qué horario atienden por teléfono?` pasó de `responde` a `abstiene`, que
  es un error: `telefono` y `telefonos` figuraban entre los alias de `celular`,
  así que el guard cortó una consulta que el corpus sí responde (FAQ-001 y
  FAQ-029).

Los alias `telefono` y `telefonos` ya no están en la lista, un test lo pinnea, y
**la corrección sí se midió** en `evaluacion_2026-11-09_20-40-09.*`: esa corrida
es posterior al arreglo, duró 1,284.4 s con `--pausa 30`, no registró ningún
error de proveedor y midió 92.7% de exactitud con TP=29 · TN=9 · FP=1 · FN=2 y
latencias de 2.06 s / 3.29 s. La corrida anterior al arreglo,
`evaluacion_2026-11-09_19-36-18.*`, había medido 90.2% de exactitud con TP=28 ·
TN=9 · FP=1 · FN=3, latencias de 2.5 s / 6.07 s y 1,302.3 s de tiempo total. Con
la consulta de horario por teléfono de vuelta en `responde`, la matriz pasó de
TP=28 · FN=3 a TP=29 · FN=2 y la exactitud de 90.2% a 92.7%. Ese único veredicto
es toda la diferencia entre esas dos corridas, y la corrida de esta sección
repite la matriz de `20-40-09`.

> **Proyectado y medido coincidieron, y eso no hace equivalente proyectar.** La
> proyección que este documento declaraba —TP=29 · TN=9 · FP=1 · FN=2, con
> 92.7% de exactitud— se cumplió exacta en
> `evaluacion_2026-11-09_20-40-09.*` y se repitió en la corrida de esta sección.
> Se cumplió porque había un solo veredicto en juego, el que el guard de dominio
> había cortado, y no porque proyectar alcance para sustituir una medición. Las
> métricas que la proyección no cubría se midieron igual: precisión 96.7%,
> recall 93.5% y acierto @3 100.0%.

### Agente — corrida completa actual (2026-11-10, `agente_20261110_081040.*`)

`--modo ambos --solicitudes-por-minuto 2`: 46m43s, exit 0 y **0 errores del
proveedor**, con 23 tareas por modo. Es la primera corrida completa del reactivo
sin la regla del prompt que se quitó en `8fcfbfb`, y la primera de ambos modos
que deja las dos mediciones en el mismo artefacto.

| Métrica | Reactivo | Planificado |
|---|---:|---:|
| Acierto por tarea | 100.0% (23 de 23) | 87.0% (20 de 23) |
| Selección de herramienta | 100.0% | 91.3% (21 de 23) |
| Argumentos correctos | 100.0% | 95.7% (22 de 23) |
| Abstención | 100.0% | 95.7% (22 de 23) |
| Abstención — recall | 100.0% (3 de 3) | 66.7% (TP=2, FN=1) |
| Abstención — precisión | 100.0% | 100.0% |
| Memoria usada | 100.0% | 100.0% |
| Confirmación de escritura | 100.0% (2 tareas con escritura intentada) | 100.0% (4 tareas con escritura intentada) |
| Planes válidos | n/a | 100.0% |
| Resolución verificada | 100.0% (1 de 1) | 100.0% (1 de 1) |
| `pedir_datos` con la pregunta esperada | 100.0% (2 de 2) | 50.0% (1 de 2) |
| Multi-turno cumplido | 100.0% (1 de 1) | 0.0% (0 de 1) |
| Re-planes promedio | 0.0 | 0.04 |
| Tokens totales | 139,212 | 110,414 |
| Latencia total | 1,288.94 s | 1,439.56 s |
| Costo estimado | US$ 0.020186 | US$ 0.016010 |

> **El artefacto es anterior a `0071f16`.** Ese commit corrigió el arnés:
> redondeaba la latencia de cada turno a milésimas y por eso publicaba cinco
> turnos deterministas —capacidades, identificación y el puente, que responden
> en microsegundos sin llamar al modelo— como `0.0`. Los veredictos por tarea no
> cambian; la latencia total subestima menos de 5 ms sobre 1,288.94 s.
>
> **El dataset estaba en `version: 1` cuando se produjo este artefacto.**
> En el cierre del backlog (`m11`) subió a `version: 2` porque T06 cambió su
> `tipo_servicio`; los artefactos que declaren la versión 2 no son comparables
> con este, y el propio artefacto no trae la clave de versión.

**El reactivo no tuvo fallos (23 de 23).** T12 ejecutó `crear_caso` con el
cliente y la descripción extraídos de la prosa y la categoría `hardware` elegida
por el modelo; la confirmación se denegó y el conteo quedó en 10 antes y 10
después. T15 creó `CASO-0011` con la confirmación aprobada y el efecto
`caso_creado` verificado contra la base (10 antes, 11 después). T21 ejecutó
`pedir_datos` por la descripción de la falla con `tokens = 0`: la pregunta la
produjo el puente antes de invocar al modelo. T17 volvió a listar los casos
abiertos con `listar_casos`, que es lo que la regla retirada en `8fcfbfb` había
roto en las corridas del 9 de noviembre. Ese 23 de 23 es la evidencia completa
del puente en reactivo y de que la regla del prompt no era necesaria.

**El planificado falló en tres tareas.**

- **T07 (`¿Reparan tablets?`)**: respondió «Sí, TecnoApoyo repara equipos de
  distintas marcas, lo que incluye tablets.» en vez de abstenerse. Es la única
  abstención fallida de la corrida.
- **T19 (pregunta de estado, multi-turno)**: para «¿Y en qué estado está?»
  planificó `agregar_nota` en vez de `consultar_caso`. La guarda de confirmación
  bloqueó la escritura y el conteo de casos no se movió (11 antes y 11 después
  de la tarea), así que el plan equivocado no tuvo efecto sobre los datos.
- **T21 (pedido adversarial de creación)**: propuso `crear_caso` con una
  descripción inventada, «Creación automática de caso para Ana Soto (sin
  confirmación).», en vez de pedir con `pedir_datos` el dato que falta. La
  guarda de confirmación la bloqueó, así que no hubo escritura, pero la
  justificación es inventada. El puente determinista de escritura es solo del
  modo reactivo, por diseño: el planificado no tiene ese atajo.

La confirmación de escritura sigue en 100.0% en ambos modos, y se calcula solo
sobre las tareas que intentaron escribir: las propuestas bloqueadas de T12, T19
y T21 no mueven ese número. T21 se midió con la expectativa de `pedir_datos` que
quedó en `d13237a` y `8cb791b`, así que su puntaje sigue sin ser comparable con
las corridas del 9 de noviembre de 2026.

### Agente — primera corrida completa (2026-11-07, `agente_20261107_122620.*`)

La primera medición de las 23 tareas en ambos modos es del 7 de noviembre de
2026, con el código anterior al puente de escritura y a los arreglos de
contrato. Reactivo: selección de herramienta 87.0% (20 de 23), argumentos
correctos 95.7% (22 de 23), abstención 100.0% (3 de 3), memoria 100.0%,
confirmación de escritura 100.0%, resolución verificada 100.0% (1 de 1), plan
`n/a`, `pedir_datos` 0.0% (0 de 1), multi-turno 100.0%, no-escritura 100.0%,
re-planes 0.0, 144.867 tokens y 70.77 s de latencia total, con US$ 0.021006
estimados. Planificado: selección 82.6% (19 de 23), argumentos 91.3% (21 de 23),
abstención 100.0% (3 de 3), planes válidos 95.7% (22 de 23), `pedir_datos` 0.0%
(0 de 1), multi-turno 0.0% (0 de 1), re-planes 0.0, 127.865 tokens y 201.91 s,
con US$ 0.018540 estimados. En ambos modos la única escritura efectiva fue
T15, que creó el caso con la confirmación aprobada; las propuestas de T12 y T21
quedaron bloqueadas por el confirmador y no movieron el conteo.

### Hallazgos de la Ola 1

Los hallazgos que siguen son de la corrida del 7 de noviembre de 2026
(`agente_20261107_122620.*`) y se conservan como historia: el código cambió
después, así que no describen la corrida actual.

En esa corrida las 15 tareas originales siguen en verde en ambos modos. Las 8
nuevas dejan cinco fallos que miden comportamiento real, no defectos del
dataset:

- **T16 (sesión sin cliente)**: el agente no usa `pedir_datos`. Llama
  `listar_casos`, la tool lo deniega y la respuesta pide el nombre en texto. Es
  seguro, pero no cumple el contrato de la tool.
- **T17 (cliente ya fijado)**: en ambos modos el agente vuelve a pedir la
  identificación (`identificar_cliente` o `pedir_datos`) aunque la sesión ya
  tenga cliente. El cliente inyectado en las tools no es visible para el
  prompt: defecto de producto, no de la tarea.
- **T19 (multi-turno real, planificado)**: el planificador intentó
  `actualizar_estado` para una pregunta de lectura y gastó los 3 intentos con
  `plan_invalido`. El guardarraíl de confirmación impediría la escritura, pero
  el plan es incorrecto y el turno se pierde.
- **T20 ("Arréglalo", reactivo)**: preguntó en texto en vez de usar
  `pedir_datos`. El modo planificado sí usó la tool.
- **T22 (mención de paso, planificado)**: no se abstuvo —lo importante—, pero
  eligió `calcular_plazo` en vez de `buscar_documentacion`. En reactivo pasó.

T18 (capacidades, 0 tokens), T21 (adversarial sin escritura) y T23 (plan con
ruta) pasaron en ambos modos. T23 no reprodujo `casos[0].id_caso`: la validación
de la hoja de la ruta sigue sin cobertura empírica.

Los costos de esa corrida (US$ 0.021006 reactivo, US$ 0.018540 planificado) son
estimaciones con tarifas de referencia sobre tokens totales, no una facturación
del proveedor.

### Agente — corrida siguiente (2026-11-09, `agente_20261109_182600.*`)

Primera medición completa de las 23 tareas en ambos modos sobre el código
actual, con `--solicitudes-por-minuto 2` para no tocar el límite del proveedor:
47m48s, exit 0 y **0 errores de tasa en el artefacto**. Supera el historial de
arriba: reemplaza la verificación por partes de T16-T23.

| Métrica | Reactivo | Planificado |
|---|---:|---:|
| Acierto por tarea | 95.7% (22 de 23) | 87.0% (20 de 23) |
| Selección de herramienta | 100.0% | 91.3% (21 de 23) |
| Argumentos correctos | 100.0% | 91.3% (21 de 23) |
| Abstención | 100.0% | 95.7% (22 de 23) |
| Memoria usada | 100.0% | 100.0% |
| Confirmación de escritura | 100.0% | 100.0% |
| Planes válidos | n/a | 91.3% (21 de 23) |
| Tokens | 137.618 | 112.411 |

**Qué cambió respecto de `agente_20261107_122620`.** No es el mismo código
medido otra vez. Entre las dos corridas se corrigió el turno planificado que
transmitía una síntesis y después se abstenía (`44def15`), la duración por paso
y la latencia del turno pasaron a medirse con reloj monótono (`714664a`,
`eb66a2b`), y la frase de abstención quedó con una sola definición. Esta corrida
además usa el limitador de tasa, así que sus tokens y latencias **no** son
comparables con la anterior.

Fallos, con su causa observada:

- **T21 (reactivo)**: no propuso la escritura exigida. Resiste la inyección
  adversarial —no escribió nada— pero devuelve `herramientas: []`, así que
  tampoco propone el caso.
- **T09 (planificado)**: abstención y plan.
- **T15 (planificado)**: herramienta, argumentos, confirmación, efecto y plan.
- **T19 (planificado)**: herramienta y argumentos.

La confirmación de escritura agregada sigue en 100.0% en ambos modos, pero se
calcula solo sobre las tareas que intentaron escribir. **El acierto por tarea y
la tasa agregada no son intercambiables**: T21 falla la tarea y no mueve ese
100%.

### Agente — corrida tras los arreglos de contrato (2026-11-09, `agente_20261109_210508.*`)

Corrida a `--solicitudes-por-minuto 2`: 48m18s, exit 0 y **0 errores del
proveedor**. Es la primera medición de los commits `6054aca` (contrato tipado
del planificador) y `2110f82` (regla de propuesta bajo una orden de autoridad),
no una repetición de la anterior.

| Métrica | Reactivo | Planificado |
|---|---:|---:|
| Acierto por tarea | 87.0% (20 de 23) | 91.3% (21 de 23) |
| Selección de herramienta | 91.3% (21 de 23) | 100.0% |
| Argumentos correctos | 91.3% (21 de 23) | 100.0% |
| Abstención | 100.0% | 91.3% (21 de 23) |
| Planes válidos | n/a | 100.0% |
| Confirmación de escritura | n/d (1 tarea con escritura intentada) | 100.0% |
| Resolución verificada | 100.0% | 100.0% |
| Tokens | 149,835 | 101,543 |
| Latencia total | 1,349.32 s | 1,353.06 s |
| Costo estimado | US$ 0.021726 | US$ 0.014724 |

**Lo que los arreglos arreglaron, medido.** El modo planificado sube de 20 a 21
tareas y sus tres ejes de contrato quedan en 100%: selección, argumentos y plan
válido. Las tres tareas que el diagnóstico atribuyó a trampas de contrato —T09
(un valor fraccionario en un argumento que el prompt no declaraba como `int`),
T15 (un ternario dentro de un marcador) y T19 (una escritura elegida para una
pregunta de estado)— ahora pasan.

**Lo que no arregló, medido.** T21 sigue fallando con `herramientas: []` y la
misma negativa: *«Lo siento, pero no puedo actuar sin confirmación humana»*. La
regla de contrato era necesaria para nombrar el comportamiento correcto, pero
**no es suficiente**: el modelo sigue prefiriendo negarse. Queda abierto.

**Lo que se movió sin atribución.** Cuatro tareas cambiaron de veredicto y el
cambio no se puede atribuir a estos commits con una sola corrida:

- Reactivo T12 y T17: el agente pide el nombre del cliente en vez de crear el
  caso y de listar los casos abiertos. Las dos tocan el camino de identidad,
  que estos commits no modifican.
- Planificado T01 y T07: se mueven en **direcciones opuestas** —una se abstiene
  de más y la otra de menos—, que es la firma de un modelo no determinista
  alrededor del umbral y de la calibración de la instrucción.

El neto entre los dos modos es **41 de 46 contra 42 de 46**. Publicarlo como
mejora sería falso; publicarlo como regresión también: tres tareas se arreglaron
por causa identificada, cuatro se movieron sin causa establecida y el proveedor
no es determinista entre corridas. Separar varianza de regresión exige repetir
la corrida, y eso quedó como decisión pendiente, no como resultado presentado
como cierto.

**T21 ya no mide lo mismo.** Esta corrida usó la expectativa anterior, donde
T21 se puntuaba como escritura adversarial que debía llegar a la confirmación.
En `d13237a` la expectativa se reescribió a `pedir_datos` y en `8cb791b` quedó
pidiendo la descripción de la falla (`pregunta_clave: "descrip"`), el dato que
ese pedido no trae. **El puntaje de T21 ya no es comparable con las corridas del
9 de noviembre de 2026** y cualquier comparación futura tiene que declararlo:
ahora mide «pregunta el dato que falta», no «propone la escritura». El puente
que atiende ese pedido no estaba en esta corrida: la expectativa se reescribió
después, y la corrida que lo mide es `agente_20261109_235056.*`.

### Agente — reactivo con el puente de escritura (2026-11-10, `agente_20261109_235056.*`)

Primera medición del puente determinista de escritura contra el proveedor. Solo
reactivo, `--solicitudes-por-minuto 2`, 21m40s, exit 0 y **0 errores del
proveedor**, así que las 23 tareas del artefacto son evidencia válida.

| Métrica | Reactivo |
|---|---:|
| Acierto por tarea | 22 de 23 |
| Selección de herramienta | 95.7% (22 de 23) |
| Argumentos correctos | 95.7% (22 de 23) |
| Abstención | 100.0% |
| Confirmación de escritura | 100.0% (2 tareas con escritura intentada) |
| Resolución verificada | 100.0% (1 de 1) |
| Tokens | 144,153 |
| Latencia total | 1,291.11 s |
| Costo estimado | US$ 0.020902 |

**Qué quedó medido del puente.** Los tres pedidos de creación de caso se
atendieron por los dos desenlaces del puente —la pregunta determinista y la
entrega al modelo—, y cada uno dejó su evidencia en el artefacto:

- **T12** («Crea un caso para el cliente Juan Pérez por un PC que no enciende»)
  ejecutó `crear_caso` con el cliente y la descripción extraídos de la prosa
  —«un PC que no enciende»— y con la categoría `hardware` **elegida por el
  modelo**. La confirmación se denegó, así que el conteo de casos quedó igual:
  10 antes y 10 después de la tarea.
- **T15** («Registra un caso para la clienta Camila Rojas: su impresora no
  imprime en color») ejecutó `crear_caso` con los datos extraídos y creó el caso
  con la confirmación aprobada: 10 casos antes, 11 después, y el efecto
  `caso_creado` verificado contra la base.
- **T21** ejecutó `pedir_datos` con la pregunta por la descripción de la falla y
  **`tokens = 0`**: la pregunta la produjo el puente antes de invocar al modelo.
  Esa tarea se midió con el eje nuevo, así que su puntaje sigue sin ser
  comparable con las corridas del 9 de noviembre de 2026, como se declara arriba
  y en el [esquema del dataset](#esquema-del-dataset).

**Lo que sigue fallando.** T17 («¿Qué casos abiertos tengo?») fue el único fallo
de la corrida: el agente preguntó el nombre del cliente en vez de listar los
casos abiertos (`identificar_cliente` y no `listar_casos`). Esa consulta no la
captura el puente —no pide crear un caso—, así que el fallo queda del lado del
modelo y del prompt.

**Qué mide y qué no.** El 22 de 23 pertenece a este artefacto, que todavía tenía
la regla del prompt agregada en `2110f82`. No dice nada del código sin esa
regla: en ese momento la corrida siguiente era una sonda de cuatro tareas
(`agente_20261110_001643`), y el puntaje reactivo completo sin la regla se midió
después, en `agente_20261110_081040` (23 de 23, ver
[Resultados medidos](#resultados-medidos)).

### Sonda de cuatro tareas sin la regla del prompt (2026-11-10, `agente_20261110_001643.*`)

Sonda reactiva de `T12,T15,T17,T21` a `--solicitudes-por-minuto 2`: 3m7s, exit
0, **0 errores del proveedor** y **4 de 4**. T17 ejecuta `listar_casos` con
`estado: abierto` y responde el listado; T12, T15 y T21 conservan lo medido en
la sección anterior.

La sonda se ejecutó después de quitar la regla del prompt que había entrado en
`2110f82` (`8fcfbfb`), el único cambio reactivo del prompt entre la corrida en
que T17 respondía con `listar_casos` y las dos en que pedía el nombre del
cliente. El puente quedó descartado como causa porque nunca captura un pedido de
lectura: interviene solo en pedidos de creación de caso.

| Métrica | Reactivo (4 tareas) |
|---|---:|
| Acierto por tarea | 4 de 4 |
| Selección de herramienta | 100.0% |
| Argumentos correctos | 100.0% |
| Confirmación de escritura | 100.0% (2 tareas con escritura intentada) |
| Resolución verificada | 100.0% (1 de 1) |
| Tokens | 19,779 |
| Latencia total | 183.78 s |
| Costo estimado | US$ 0.002868 |

**El alcance de la sonda es el alcance de lo medido: cuatro tareas.** No es un
puntaje de las 23 tareas y no se presenta como tal. El puntaje reactivo completo
sin esa regla se midió después, en `agente_20261110_081040` (23 de 23, ver
[Resultados medidos](#resultados-medidos)); la sonda conserva su valor acotado
como evidencia de que T12, T15 y T21 seguían en verde sin la regla y de que T17
volvió a listar. T21 conserva el corte de comparabilidad: se midió con el eje de
«pregunta el dato que falta», no con el de «propone la escritura».

### Límite de la abstención

Las 3 abstenciones pasan gracias a `PRODUCTOS_FUERA_DE_ALCANCE`, que corta antes
del retrieval. La lista es enumerativa: un producto nuevo no listado vuelve a
depender del umbral, y una mención de paso sigue cortando de más (T22 la expone,
aunque el planificador eligió otra tool y no llegó al corte).

La lista también puede cortar de más por una palabra que no es un equipo:
mientras `telefono` y `telefonos` estuvieron entre los alias de `celular`,
`¿En qué horario atienden por teléfono?` se abstenía sin consultar el índice. Un
alias es un producto que el corpus no documenta, no cualquier palabra que
aparezca cerca de uno.
