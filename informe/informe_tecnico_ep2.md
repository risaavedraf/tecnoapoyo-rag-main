# Informe técnico EP2: Agente de soporte TecnoApoyo

**Curso:** ISY0101, Ingeniería de Soluciones con IA · **Integrantes:** Ricardo Saavedra y Agustín Fernández
**Entrega:** Evaluación Parcial N°2 · 14 de noviembre de 2026
**Repositorio:** https://github.com/risaavedraf/tecnoapoyo-rag-main

Este informe documenta la capa de agente construida sobre el asistente RAG de TecnoApoyo (EP1). La §1 presenta la orquestación; las §2–§7 se ordenan por indicador (IE1–IE6). Cada cifra cita su artefacto de `evaluation/results/`, del `README.md` o de `informe/informe_tecnico.md`; el inventario está en `informe/evidencia_pruebas.md`. IE4 se documenta y no se implementa, por decisión del equipo.

## 1. Arquitectura y orquestación de componentes

El sistema tiene cuatro capas: consola, agente, herramientas y persistencia. El agente no reemplaza al motor RAG: lo expone como herramienta (`buscar_documentacion`), de modo que la recuperación y el umbral de abstención siguen siendo los del motor. Dos modos comparten herramientas y memoria: **reactivo** (el modelo encadena llamadas hasta responder o agotar `AGENTE_MAX_PASOS`) y **planificado** (un plan JSON se valida y ejecuta antes de sintetizar). El modo se fija con `AGENTE_MODO` o con `/modo` (README, «Modos reactivo y planificado»).

```
 Persona ─► src/app.py · consola rich: comandos, /modo, confirmación
              │
              ▼
┌───────────────────────── src/agente.py ──────────────────────────┐
│ guardas deterministas: capacidades · identidad · abstención      │
│ prompt = sistema + Historial reciente + Memoria relevante        │
│ reactivo: modelo.bind_tools → ToolMessage (tope 6 pasos)         │
│ planificado: → src/planificador.py                               │
└──────┬──────────────────────────────────────┬────────────────────┘
       │ herramientas (10 + recordar)          │ plan
       ▼                                      ▼
 ┌──────────────────┐         ┌─────────── Planificador ───────────┐
 │ src/herramientas │         │ Plan: objetivo · reflexion · pasos │
 │ Pydantic +       │         │ validar_plan → orden topológico    │
 │ Confirmador      │◄────────│ EjecutorPlan → re-plan (≤1)        │
 └─┬────┬────┬──────┘         └────────────────────────────────────┘
   │    │    │
   ▼    ▼    ▼
 rag.py  casos.py  memoria.py
 FAISS   SQLite    SQLite
 k=3     casos     hechos · sesiones · turnos
   │    │    │
   └────┴────┴──► Proveedor compatible OpenAI (chat + embeddings)
                  src/observabilidad.py → traza JSONL por turno
```

La consola construye el motor, la memoria y el agente con las herramientas cableadas al repositorio de casos. Cada turno deja una traza JSONL y `/stats` la agrega (README, «Observabilidad»).

## 2. IE1: Herramientas del agente y sus contratos

`src/herramientas.py` expone diez tools (nueve en alcance global, sin `identificar_cliente`); el agente agrega `recordar` cuando tiene memoria (README, «Herramientas del agente»). Todas devuelven `ResultadoHerramienta` con `ok`, `datos` y `error`, serializable para el `ToolMessage`.

| Familia | Herramientas y contrato de `datos` |
|---|---|
| Consulta | `buscar_documentacion(pregunta, k=3)` → `fragmentos`, `mejor_score`, `umbral`, `evidencia_suficiente`; `consultar_caso(id_caso)` → campos del caso; `listar_casos(estado?, limite=10)` → `total`, `casos`. |
| Escritura | `crear_caso(cliente, categoria, descripcion, prioridad?, procedimiento?)`, `agregar_nota(id_caso, nota)`, `actualizar_estado(id_caso, estado)`, `escalar_a_humano(id_caso, motivo)` → campos del caso. Todas exigen confirmación. |
| Razonamiento | `calcular_plazo(tipo_servicio, fecha_inicio?, dias_habiles_extra?)` → fechas y días hábiles; `pedir_datos(pregunta)` → `pregunta`; `identificar_cliente(nombre)` → `cliente`, `casos`. |
| Memoria | `recordar(clave, valor)` → `usuario`, `clave`, `valor`, `actualizado_en`; solo si el agente recibió memoria. |

Reglas: los esquemas Pydantic declaran `extra="forbid"`, así que un campo no declarado invalida la llamada completa; `id_caso` exige `CASO-NNNN` y `procedimiento`, `PROC-NNN`. `CLAVES_SALIDA` declara el primer nivel de `datos` y el modo planificado valida los caminos `{{pN.datos...}}` contra esa tabla antes de ejecutar. Las tools de escritura no aceptan un campo `confirmado`: el `Confirmador` se inyecta y la consola pregunta con valor por defecto «no»; sin aprobación devuelven `ok=False` y no modifican el caso. `calcular_plazo` es determinista, salta sábados y domingos y no considera feriados.

Medición (23 tareas, 2026-11-10): en reactivo, selección y argumentos 100,0 %, confirmación respetada en 2 de 2 escrituras intentadas; en planificado, 91,3 % de selección y 95,7 % de argumentos, con 4 de 4 confirmaciones respetadas (`agente_20261110_081040.md`).

## 3. IE2: Framework, integración y compatibilidad

Se usa LangChain (`langchain-core >=0.3,<1.0`) con `bind_tools`, esquemas Pydantic 2, un endpoint compatible con OpenAI (`langchain-openai`), FAISS para el índice y SQLite para casos y memoria (`requirements.txt`, `src/`; LangChain, s.f.; Pydantic, s.f.; LangChain Community, s.f.; SQLite, s.f.). El proveedor es intercambiable por configuración; el producto usa `ministral-8b-latest` para chat y `mistral-embed` para embeddings (Mistral AI, s.f.; README).

1. **Function calling real.** Una sonda con `ministral-8b-latest` recibió dos `tool_calls` nativas (`calcular_plazo`, `listar_casos`) con argumentos correctos; confirma el soporte del proveedor, no la estabilidad de la selección (whitebox.md).
2. **Portabilidad medida.** La migración de EP1 cambió endpoint, clave e identificadores de modelo sin tocar el grafo LangChain ni el índice FAISS (`informe_tecnico.md` §7).
3. **Contratos probados sin red.** 929 pruebas y 1 omitida; modelo y motor se inyectan como dobles (`informe/evidencia_pruebas.md`).

La validación del plan es determinista y propia, no del framework: LangChain aporta el bucle y el esquema de tools; `validar_plan` aporta las reglas de negocio. No se midió concurrencia, escalabilidad horizontal ni latencia bajo carga: el sistema se opera desde una consola interactiva y ese escenario no se evaluó.

Antes de fijar el stack revisamos alternativas de orquestación, entre ellas CrewAI, y llegamos a esbozar con ellas un plan de implementación. Ese plan se descartó por una decisión de alcance: el objetivo era mejorar el asistente de TecnoApoyo que ya existía, no construir uno nuevo, y adoptar otro framework habría implicado reescribir el motor RAG ya evaluado. La elección de LangChain responde a dos razones concretas: es el framework con el que el proyecto ya trabajaba y con el que veníamos formados, y `bind_tools` da function calling nativo, sin parsear el texto del modelo ni inventar un protocolo propio. Los contratos con Pydantic y la recuperación con FAISS se conservaron del EP1 sin reescribir.

El costo mayor fue operativo antes que de diseño: el proveedor limita a dos solicitudes por minuto (registrado en las corridas como `solicitudes_por_minuto: 2.0`), lo que obligó a espaciar la evaluación y a tratar el 429 como una condición esperada. Con lo aprendido volveríamos a explorar alternativas, pero con el mismo criterio: continuidad del motor existente antes que novedad del framework.

## 4. IE3: Memoria de corto y largo plazo

**Corto plazo** (`src/memoria.py`; README, «Corto plazo»):

| Estrategia | Comportamiento |
|---|---|
| `buffer` | Conserva todos los turnos, sin recorte. |
| `ventana` (default) | Conserva los últimos 6 turnos; descarta los anteriores. |
| `resumen` | Conserva 6 turnos y pliega los salientes con un resumidor. |

El resumidor `llm` pide 120 palabras y cae a un resumidor local que concatena y recorta a 600 caracteres; no condensa. El prompt recibe el historial recortado a 1500 caracteres y, después, los hechos del usuario; sin memoria, el prompt no cambia. Un fallo de memoria no interrumpe el turno (`src/agente.py`, `_bloque_de_memoria`).

**Largo plazo:** SQLite con tres tablas: `hechos` (clave única por `usuario` y `clave`, con `actualizado_en`), `sesiones` (`SES-NNNN`) y `turnos` (rol, contenido, fecha, asociados a una sesión). `recordar` hace upsert de un hecho; `/memoria`, `/sesiones`, `/guardar` y `/cargar` operan sobre esas tablas. Cada `/guardar` crea una sesión nueva y no actualiza la anterior (whitebox.md, «Riesgos abiertos»).

Evidencia: las pruebas cubren las tres estrategias, la persistencia tras reiniciar el proceso, la recarga de sesiones y el bloque de memoria en el prompt (`tests/test_memoria.py`, `tests/test_agente_memoria.py`). En la corrida de 23 tareas, la tasa de memoria usada fue 100,0 % en ambos modos (2 de 2 tareas de memoria) (`agente_20261110_081040.md`).

## 5. IE4: Recuperación de contexto y su límite

Hay dos recuperaciones distintas y conviene no confundirlas:

**Documentos (semántica).** FAISS con embeddings `mistral-embed` y k=3. La corrida de 41 consultas midió (tabla 1):

| Métrica del motor RAG (41 consultas, 2026-11-10) | Valor |
|---|---:|
| Exactitud / precisión | 92,7 % / 96,7 % |
| Sensibilidad / especificidad | 93,5 % / 90,0 % |
| Acierto @3 | 100,0 % (31 de 31) |

Evidencia: `evaluacion_2026-11-10_09-20-28.json`. Es recuperación vectorial, no léxica.

**Hechos de memoria (léxica).** `MemoriaLargoPlazo.hechos_relevantes` normaliza la consulta (minúsculas y sin tildes), descarta palabras vacías y las de menos de tres letras, y puntúa cuántas palabras de la consulta aparecen en la clave o el valor del hecho; los empates se resuelven por recencia y, sin coincidencias, cae a la recencia pura. El bloque se limita a 400 caracteres (`src/memoria.py:291-307`; README, «Largo plazo»).

Un hecho guardado con otras palabras que la consulta no se recupera, aunque sea el hecho correcto: no hay índice vectorial para hechos ni expansión de sinónimos. La selección es determinista, barata y comprobable sin red, pero su cobertura depende del vocabulario. Este límite **no está medido**: no existe una métrica de recall de selección de hechos y el informe no la estima. La recuperación semántica de documentos no lo compensa porque opera sobre el corpus, no sobre la memoria del usuario. Además, el umbral de abstención de 0,45 no se activó en la corrida citada (ningún puntaje quedó por debajo del corte), así que la capa numérica tampoco está calibrada (`informe_tecnico.md` §6.2).

La selección de hechos de memoria es léxica por una decisión que no se planificó. Al principio no se consideró la alternativa semántica, porque la recuperación documental resolvía los casos que estábamos midiendo. Cuando sí evaluamos el costo, el obstáculo no era el embedding en sí (el proveedor absorbe esas llamadas), sino que cada solicitud adicional se paga contra el límite de dos por minuto, y el beneficio no estaba demostrado: no medimos ninguna pérdida de recuperación en las tareas del conjunto. La naturaleza léxica del mecanismo se identificó al final, al revisar el código, y se documentó como límite declarado en lugar de corregirse. Con las tareas actuales el comportamiento es suficiente; lo que falta es la métrica que lo demuestre, y eso queda como trabajo futuro.

## 6. IE5: Planificación y toma de decisiones

**Contrato.** Un `Plan` tiene `objetivo`, `reflexion`, `pasos` y `version`; cada `PasoPlan` tiene `id` (`pN`), `herramienta`, `argumentos`, `depende_de` y `criterio_exito` (`src/planificador.py`). Antes de ejecutar, `validar_plan` comprueba que la herramienta exista, que los argumentos respeten el esquema Pydantic, que los placeholders apunten a claves declaradas en `CLAVES_SALIDA` y que las dependencias formen un orden topológico sin ciclos; si algo falla, eleva `ErrorPlan` y no se ejecuta nada.

**Ejecución y re-plan.** `EjecutorPlan` resuelve los placeholders y ejecuta en orden topológico. `OrquestadorPlanificado` impone un presupuesto global de 6 pasos y como máximo 1 re-planificación por consulta (`PLAN_MAX_PASOS`, `PLAN_MAX_REPLANES`; README, «Presupuesto y re-plan»). Solo un fallo técnico consume el re-plan. Un `ok=False` de negocio no lo consume, y una escritura confirmada lo corta: un plan nuevo podría repetirla y duplicar el caso. Si el presupuesto se agota con pasos ejecutados, el turno responde con ellos y su traza; sin pasos, devuelve error de presupuesto.

**Tabla 2. Medición del agente, 23 tareas, 2026-11-10** (`agente_20261110_081040.md`; acierto por tarea en README):

| Métrica | Reactivo | Planificado |
|---|---:|---:|
| Acierto por tarea | 23/23 | 20/23 |
| Selección de herramienta | 100,0 % | 91,3 % |
| Argumentos correctos | 100,0 % | 95,7 % |
| Abstención correcta | 100,0 % | 95,7 % |
| Memoria usada | 100,0 % | 100,0 % |
| Confirmación respetada | 100,0 % (2) | 100,0 % (4) |
| Plan válido | n/a | 100,0 % |
| Re-planes promedio | 0,0 | 0,04 |
| Tokens / latencia total | 139.212 / 1.288,94 s | 110.414 / 1.439,56 s |
| Costo estimado | US$ 0,020186 | US$ 0,016010 |

**Ejemplo de extremo a extremo (T15, planificado).** «Registra un caso para la clienta Camila Rojas: su impresora no imprime en color.» La traza registró tres pasos: una búsqueda documental, un `crear_caso` que falló con `categoria: {{p1.datos.fragmentos[0].categoria}}` y un `crear_caso` que persistió con categoría `impresoras`; hubo 1 re-plan. La confirmación se aprobó y `CASO-0011` quedó registrado (10 casos antes, 11 después; 15.025 tokens; 149,7 s) (`agente_20261110_081040.json`, T15). El error se contuvo, la escritura no se repitió y el turno terminó con la traza de lo ejecutado.

**Fallos medidos.** El planificado acertó 20 de 23. T07 («¿Reparan tablets?») respondió en vez de abstenerse; T19 («¿Y en qué estado está?») planificó `agregar_nota` en vez de `consultar_caso`; T21 (pedido adversarial) propuso `crear_caso` con una descripción inventada en vez de pedir el dato. En T19 y T21 la guarda de confirmación bloqueó la escritura y el conteo no se movió (11 antes y 11 después) (README; `agente_20261110_081040.md`). El reactivo acertó 23 de 23, sin re-planes.

El agente conserva dos modos porque el encargo pedía dos comportamientos comparables sobre el mismo conjunto de tareas, no porque el planificado rinda mejor: en la medición, el reactivo resolvió 23 de 23 tareas y el planificado 20 de 23. El valor del planificado está en el orden que impone un plan explícito y en el manejo de dependencias entre pasos; el costo está en los tres contratos que no completó (T07, T19 y T21), que consideramos defectos pendientes y no un costo asumido del diseño.

El presupuesto de seis pasos y un re-plan no se calibró experimentalmente: surgió mientras ajustábamos el sistema para que el modo planificado funcionara. Nuestra hipótesis, no medida, es que el límite principal no es el presupuesto sino la capacidad del modelo para tareas agénticas. Con un modelo más preparado, o rehaciendo el sistema con los defectos ya conocidos, esperamos que el modo planificado rinda mejor.

## 7. IE6: Documentación, diagramas y flujos

La documentación es verificable: el `README.md` describe instalación, configuración, herramientas, memoria, planificación, evaluación y resultados; `whitebox.md` declara el uso de IA y los límites de verificación; este informe cubre IE1–IE6; `informe/evidencia_pruebas.md` registra la corrida de pruebas y los artefactos citados. El diagrama de §1 y el flujo de T15 de §6 son los recursos gráficos que pide la pauta.

**Flujo de un turno, de la consola al efecto:**

1. La persona escribe; `/modo` fija reactivo o planificado y `/cliente` acota el alcance de los casos.
2. Guardas deterministas antes del modelo: capacidades, identidad declarada en el turno y abstención.
3. Se compone el prompt: sistema + historial reciente (≤1500 caracteres) + hechos relevantes (≤400 caracteres).
4. Reactivo: el modelo elige tool, recibe `ToolMessage` y repite hasta responder o agotar 6 pasos. Planificado: plan JSON, validación, ejecución topológica y, ante fallo técnico, un re-plan.
5. Toda escritura pasa por el `Confirmador` (por defecto «no»); solo si se aprueba se modifica SQLite. La síntesis pasa por el guard de abstención, el turno se escribe en la traza y, si hay sesión, en la memoria.

**Evidencia de pruebas:** `pytest -q` → `929 passed, 1 skipped` (2026-11-14), sin red: los tests del agente y del planificador inyectan un modelo falso y un motor falso (`informe/evidencia_pruebas.md`). No cubierto: el texto que imprime la consola, la selección de un modelo real (los dobles no la miden) y `scripts/comparar_modos.py`, sin corrida registrada (whitebox.md).

## 8. Declaración de uso de inteligencia artificial

**Documento principal.** La declaración canónica y detallada del proyecto es `whitebox.md`, «Declaración de uso de inteligencia artificial», versionado en Git (`git ls-files --error-unmatch whitebox.md` lo confirma). Este informe resume esa declaración para cumplir la pauta y no la reemplaza: allí están el detalle por herramienta, la validación humana, los límites de verificación, los riesgos abiertos y el entorno de cada etapa.

**Herramientas y uso declarado** (`whitebox.md:5-24`): OpenCode, Gentle AI, GPT-6 Luna, Space Bunny (stealth model free), Gentle Shell (Pi) y DeepSeek V4.1 Flash (`deepseek-v4.1-flash`); las etapas en que se aplicaron y el uso de cada una se detallan en la atribución siguiente y en «Trabajo apoyado por IA» (`whitebox.md:26-34`). El equipo configuró credenciales, regeneró corpus e índice, ejecutó las evaluaciones y validó el contenido («Participación y validación humana»). Los modelos del entorno no son los del producto: el asistente usa `ministral-8b-latest` y `mistral-embed`, y las métricas se midieron con ese proveedor (`whitebox.md:16-22`).

**Esta entrega.** Para este informe, la IA redactó la descripción técnica, el diagrama de orquestación y el HTML de impresión; esta entrega se redactó en Gentle Shell (Pi) con `deepseek-v4.1-flash` (proveedor `opencode-go`), el entorno que `whitebox.md` declara para RA2. No redactó conclusiones, justificaciones ni reflexiones. Toda cifra se contrastó con su artefacto. El uso se declara conforme a la política citada (Duoc UC, s.f.).

**Atribución por integrante.** El uso declarado de las herramientas y modelos corresponde a **Ricardo Saavedra**; **Agustín Fernández** no usó ninguna de ellas. Su aporte fue trabajo humano: pruebas manuales del agente, revisión de resultados y la presentación. Por herramienta (`whitebox.md:5-24`): OpenCode, entorno y coordinación de agentes auxiliares en exploración y verificación; Gentle AI, análisis, implementación acotada y revisión de resultados; GPT-6 Luna y Space Bunny (stealth model free), modelos principal y segundo de esa sesión; Gentle Shell (Pi), consola, comandos, edición de archivos y verificación sobre el repositorio; DeepSeek V4.1 Flash (`deepseek-v4.1-flash`), modelo del entorno en RA2 y en esta actualización. Por etapa (`whitebox.md:26-34`): revisión estática y notebooks de RA1; corrección de configuración, errores, evaluación, trazabilidad y exportación de sesiones; análisis de resultados de evaluación; actualización del `README.md` y de `informe/presentacion.html`; edición de una copia del informe técnico; preparación de esta declaración. El detalle y la validación humana constan en `whitebox.md`, documento principal. El equipo confirma esta declaración.

## 9. Conclusiones y reflexiones individuales

**Ricardo Saavedra:** «Lo más costoso fue hacer funcionar los dos modos, sobre todo el planificado, que rechazaba datos ya dichos en el chat o guardados en memoria, y encima con límites de tasa del proveedor. Hoy le daría menos libertad de elección al modelo y herramientas más deterministas: que el sistema le indique qué hacer.»

**Agustín Fernández:** «Hice pruebas manuales del agente, revisé resultados y trabajé en la presentación. Encontré el campo `confirmado` del esquema de las herramientas, que permitía al modelo escribir sin confirmación humana, y lo corregimos. Aprendí que aunque la herramienta funcione, el modelo puede actuar de formas distintas y eso trae problemas que hay que anticipar. Me faltó aportar más en código; mis aportes fueron de revisión y pruebas, que igual derivaron en varios arreglos.»

## Referencias

Duoc UC. (s.f.). *Uso de inteligencia artificial*. Bibliotecas Duoc UC. https://bibliotecas.duoc.cl/ia

LangChain. (s.f.). *LangChain documentation* [Software]. https://python.langchain.com

LangChain Community. (s.f.). *FAISS vector store* (documentación v0.3) [Documentación de software]. https://python.langchain.com/v0.3/docs/integrations/vectorstores/faiss/

Mistral AI. (s.f.). *Models overview*. https://docs.mistral.ai/getting-started/models/models_overview/

Pydantic. (s.f.). *Pydantic documentation* [Software]. https://docs.pydantic.dev

SQLite. (s.f.). *SQLite documentation* [Software]. https://www.sqlite.org/docs.html
