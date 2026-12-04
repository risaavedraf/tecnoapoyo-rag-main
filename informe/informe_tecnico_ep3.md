# Informe técnico EP3: observabilidad del agente TecnoApoyo

**Curso:** ISY1010, Ingeniería de Soluciones con IA · **Integrantes:** Ricardo Saavedra y Agustín Fernández
**Entrega:** Evaluación Parcial N°3 · Diciembre de 2026
**Repositorio:** https://github.com/risaavedraf/tecnoapoyo-rag-main

Este informe documenta la observabilidad implementada sobre el agente RAG de TecnoApoyo (EP1–EP2). El encargo pedía medir el comportamiento del agente en escenarios con variabilidad de datos (IL3.1), analizar sus registros de ejecución para identificar puntos de falla o mejora (IL3.2) y entregar un dashboard y un informe con recomendaciones justificadas por esas mediciones (IE3–IE5). El sistema no se reescribió: se instrumentó el turno, se agregaron métricas sobre las trazas y se construyó un dashboard que lee las mismas métricas. La unidad de medida es la traza de un turno; el corpus analizado tiene 91 trazas, 45 de ellas con `escenario_id` de una corrida de 42 escenarios.

## 1. Introducción y objetivos

El encargo de la EP3 es observar un agente de IA ya existente, no construir otro: aplicar métricas de observabilidad sobre el agente RAG de TecnoApoyo, analizar sus registros con herramientas de trazabilidad y usar ambos resultados para recomendar mejoras. Los objetivos se ordenan por indicador: **IL3.1** exige aplicar correctamente métricas de precisión, latencia y consistencia en escenarios con variabilidad de datos; **IL3.2**, analizar los registros de ejecución para identificar puntos de falla o de mejora en un flujo automatizado. La entrega cubre cinco métricas (precisión, latencia, consistencia, frecuencia de errores y uso de recursos), un corpus de escenarios con variabilidad controlada, un análisis reproducible de 30 hallazgos priorizados y un dashboard en Streamlit. Cada cifra del análisis proviene de `informe/hallazgos_trazabilidad.md`, cuya fuente son las trazas y la salida de `python scripts/analisis_trazas.py`; no hay valores de ejemplo.

## 2. Métricas de observabilidad implementadas (IE1–IE2, IL3.1)

El turno dejó de ser una línea de texto y pasó a ser una traza con identidad: `trace_id` (uuid4) por turno, copiado a cada paso, con `timestamp`, `modo`, `modelo`, `pregunta`, `respuesta`, `plan`, `pasos` (`herramienta`, `argumentos`, `ok`, `error`, `duracion_seg`), `tokens`, `latencia_seg`, `abstencion`, `error` y, en la corrida de escenarios, `escenario_id` y `documentos_recuperados`. La idea de un identificador de traza propagado a cada paso sigue el modelo de trazas y spans de OpenTelemetry (OpenTelemetry Authors, s.f.). `src/metricas.py` agrega esas trazas sin red y sin reloj: percentiles, tasas, recursos y consistencia. `scripts/analisis_trazas.py` añade lo que no se puede calcular sin la etiqueta: precisión contra el ground truth, acierto de documentos y consistencia por caso base. La división es deliberada: `src/metricas.py` no conoce el dataset y por eso no puede —ni debe— inventar una precisión.

**Tabla 1. Métricas implementadas y valor medido en la corrida.**

| Métrica | Definición aplicada | Implementación | Valor medido |
|---|---|---|---|
| Precisión de abstención | Matriz VP/FP/FN/VN contra el `responde` de la etiqueta, solo sobre el cohorte de escenarios; una traza con error de turno no es una decisión | `scripts/analisis_trazas.py` (`precision`) | Exactitud 76.19 %; matriz 8/4/6/24; precisión 66.67 %; recall 57.14 % |
| Latencia | Percentiles por rango más cercano sobre `latencia_seg` del turno y `duracion_seg` de cada paso | `src/metricas.py` (`latencia`) | p50 20.580 s; p95 61.041 s; p99 89.622 s (n = 91) |
| Consistencia | Acuerdo del desenlace con el mayoritario del grupo y dispersión de latencias; por pregunta normalizada en `src/metricas.py`, por caso base en el análisis | `src/metricas.py` (`consistencia`); `scripts/analisis_trazas.py` (`consistencia_por_base`) | V04 50 %; V01 75 % (100 % sin el `429`); V03 100 % |
| Frecuencia de errores | Turnos con `error`, o con un paso con `error` no vacío, sobre el total de trazas; tasa de fallo por herramienta | `src/metricas.py` (`errores`) | 20 de 91 (21.98 %); 14 abstenciones (15.38 %); `crear_caso` 3 de 6 |
| Uso de recursos | Tokens y pasos por turno; la traza no registra CPU ni memoria | `src/metricas.py` (`recursos`) | 369 054 tokens; 4 055.54 por turno; máximo 7 594; 0.82 pasos por consulta |

**Precisión.** La exactitud de 76.19 % sale de 42 consultas evaluables (3 quedaron fuera por error de turno `429`), y se descompone en 8 abstenciones correctas, 4 falsas abstenciones, 6 respuestas injustificadas y 24 respuestas correctas. El acierto de la herramienta esperada fue 16 de 28 (57.14 %) y el de documentos 11 de 21 (52.38 %), con una cobertura de 42.86 %. Esa distancia entre desenlace y fundamentación es el hallazgo que la exactitud esconde (§3).

**Latencia.** El p50 de 20.580 s y el p95 de 61.041 s se calculan sobre las 91 trazas, pero la corrida de escenarios estuvo limitada a ~2 solicitudes por minuto: el modo planificado (p50 59.888 s) mide el limitador, no al agente. La referencia sin limitador es el modo reactivo de consola: p50 2.400 s y p95 40.100 s sobre 24 trazas. Se informan ambos y se declara la cuota, porque una SLI sin su contexto de medición no es interpretable (Beyer et al., 2018).

**Consistencia y errores.** El acuerdo entre variantes equivalentes va del 50 % de V04 al 100 % de V03; V01 y V02 llegan al 100 % cuando no se cuentan los `429`, que no son decisiones del agente. En errores, 20 de 91 trazas registraron alguno (21.98 %) y hubo 14 abstenciones (15.38 %); los tipos son `RateLimitError` 8, `plan_invalido` 4 y `replan_agotado` 3. `buscar_documentacion` no falló ninguna vez en 40 usos; los fallos se concentran en herramientas de escritura y de casos.

**Recursos.** El corpus consumió 369 054 tokens en 91 trazas (4 055.54 por turno; máximo 7 594) y 0.82 pasos por consulta. No se midió CPU ni memoria: la traza no las registra y estimarlas habría sido inventar una medición; la métrica de recursos es, por ahora, tokens y pasos, y así se declara.

## 3. Análisis de registros y trazabilidad (IE3, IL3.2)

**Método.** Se construyeron 42 escenarios a partir de 6 casos base etiquetados (`evaluation/escenarios_variabilidad.json`), replicados en 7 ejes: control, typo, ruido, paráfrasis, ambigüedad, fuera de dominio e incompleto. Cada variante lleva su etiqueta esperada. La corrida usó `ministral-8b-latest` en modo planificado y `--solicitudes-por-minuto 2`; necesitó 45 intentos porque el proveedor rechazó 3 con `429`, y es reanudable: un rechazo no cuenta como escenario cumplido. El corpus tiene 91 trazas: 45 declaran `escenario_id` y 46 no (consola y corridas previas). La atribución es por `escenario_id`, nunca por el texto de la pregunta; las 46 sin identificador quedan fuera de precisión y consistencia, pero suman a latencia, errores y recursos. El análisis es offline y determinista: dos ejecuciones sobre el mismo directorio producen el mismo informe, y toda cadena se redacta al ingresar (correos, credenciales, `Bearer`, claves `sk-…`).

**Resultados.** La exactitud de abstención es 76.19 % (matriz 8/4/6/24), pero ese número esconde el hallazgo principal: en **10 de las 21 variantes respondibles** (V01–V03) la traza no recuperó ningún documento etiquetado, y en **9 de ellas el turno no llamó a ninguna herramienta**. El agente respondió sin buscar. V02 es el caso más nítido: solo el control reintentado recuperó documentos (`FAQ-001`, `FAQ-021`, `FAQ-022`); las otras seis variantes respondieron con cero recuperaciones. El acierto de documentos (11 de 21, 52.38 %) y la cobertura (42.86 %) muestran que la exactitud mide el desenlace, no la fundamentación.

Los 30 hallazgos se ordenan por severidad (`10 × casos afectados + prioridad del tipo`; no es una probabilidad). Los puntos de falla y cuellos de botella más fuertes son:

- **F1. Responder sin recuperación (hallazgos 1 y 2; severidad 101 y 93).** El planificador puede cerrar un turno sin `buscar_documentacion` y el agente sintetiza igual: 9 de 21 variantes respondibles, con las trazas de V01-ruido `00eda989…`, V02-typo `889a5949…` y V03-ambigüedad `5bbed87a…` como evidencia. La mejora es exigir recuperación o abstenerse.
- **F2. El guard de dominio falla en los dos sentidos (hallazgos 4, 7, 10 y 11; el de mayor severidad, 55).** Se evade con sinónimos: V04-paráfrasis («¿Reparan teléfonos móviles de cualquier marca?», `83e077d6…`) se respondió con `FAQ-021`, `PROC-004` y `FAQ-010` aunque la etiqueta es no respondible. Y se activa de más: V03-fuera_de_dominio (`4e59ce06…`) se abstuvo pese a recuperar `FAQ-016` y `PROC-005`, sus dos documentos etiquetados. V04 es la única base con 50 % de acuerdo real; en total, 5 variantes cambian el desenlace de su control.
- **F3. Dato faltante sin `pedir_datos` (hallazgos 22 y 27; severidad 18 y 13).** V05-incompleto («¿En qué estado está?», `b7abf16b…`) consultó el caso y buscó documentación, pero terminó absteniéndose; T16 y T21 del dataset esperan que pida el dato que falta.
- **F4. El plan JSON falla en `ministral-8b-latest` (hallazgos 5, 6 y 8; severidad 52, 47 y 37).** 4 turnos con `plan_invalido` y 3 con `replan_agotado`, 5 re-planes en 5 turnos y 2 consultas con 4 pasos frente al umbral de 3.00. Es un fallo del modo planificado, no del modelo RAG.

**Cuellos de botella.** `crear_caso` tiene p50 13.109 s y p95 78.734 s (6.01×) sobre 6 usos, con 3 fallos (50 %). El turno más lento con una herramienta dominante duró 82.650 s (modo reactivo, sin limitador): 78.734 s (95.26 %) estuvieron dentro de `crear_caso`, que terminó con el resultado «requiere confirmación explícita». La traza no registra si alguien esperó ni cuánto, así que no se puede separar espera humana de cómputo; por eso no se atribuye al modelo. En el resto del corpus las herramientas son rápidas: `buscar_documentacion` tiene p50 0.452 s y p99 2.933 s sobre 40 mediciones, sin fallos. El máximo global (89.622 s) pertenece a la corrida limitada a 2 rpm y registró 0.000 s en herramientas: no es el mismo turno.

![Figura 1. Matriz de abstención frente a la etiqueta: 8 VP, 4 FP, 6 FN y 24 VN sobre 42 consultas evaluables. Exactitud 76.19 %, precisión 66.67 % y recall 57.14 %.](figuras/matriz_abstencion.png)

![Figura 2. Top 10 de hallazgos por severidad. La severidad ordena la lista; no es una probabilidad ni una estimación de daño. El hallazgo 1 (documentos esperados no recuperados) y el 2 (herramienta esperada no usada) son los de mayor impacto.](figuras/hallazgos_top10.png)

## 4. Dashboard de monitoreo (IE4)

El dashboard es una app Streamlit (`dashboard/app.py`) sobre una capa de datos pura (`dashboard/datos.py`) que delega en `scripts/analisis_trazas.py` y `src/metricas.py`: una sola definición por métrica, para que la app y el informe no puedan publicar dos números distintos. Muestra tarjetas KPI con la definición aplicada y su cita (exactitud, precisión de abstención, p50 y p95, tasa de errores, tokens por turno, pasos por turno y acuerdo entre variantes), y cinco bloques: latencia (histograma con marcas p50/p95, tabla por modo y por herramienta, con el aviso de cuota), errores y abstenciones (tasa de fallo por herramienta con `fallos/usos`, tipos de error y línea de tiempo), precisión de abstención (matriz VP/FP/FN/VN), variabilidad y consistencia (por eje y por caso base, con y sin `429`) y hallazgos priorizados (Streamlit, s.f.).

La barra lateral filtra por rango de fechas, modo, eje y caso base; los filtros se aplican **antes** de agregar, y una combinación sin coincidencias declara cuántas trazas quedaron fuera en lugar de mostrar ceros. Las trazas sin `escenario_id` se excluyen de las vistas de escenario y se informa cuántas fueron. La app no calcula métricas por su cuenta: si el dashboard y este informe discreparan, uno de los dos estaría publicado con números irreproducibles.

**Ejecución local.** Desde la raíz del repositorio, `streamlit run dashboard/app.py` abre la app en `http://localhost:8501`; las figuras de este informe se regeneran con `python scripts/generar_figuras.py` (backend `Agg`, salida determinista en `informe/figuras/`). **Despliegue.** Streamlit Community Cloud, con `dashboard/app.py` como *main file path*, Python 3.11 y el manifiesto de dependencias que la plataforma descubre junto a la app (`dashboard/requirements.txt`) o, como respaldo, en la raíz. El corpus de `data/output/` está en `.gitignore`, así que el enlace público abre en estado «sin datos»: la app explica el vacío y muestra los escenarios versionados, pero no mediciones. Para la defensa se ejecuta en local con el corpus completo y el enlace de la nube se entrega como **vista previa vacía**; publicar cifras exigiría versionar un corpus saneado en una ruta fijada por `RUTA_TRAZAS`, que cambia el directorio, no el contenido.

![Figura 3. Distribución de la latencia del turno (n = 91), con p50 20.580 s y p95 61.041 s. La corrida de escenarios estuvo limitada a ~2 solicitudes por minuto: el modo planificado mide el limitador, no al modelo.](figuras/latencia_distribucion.png)

![Figura 4. Acuerdo por caso base, con y sin errores de turno. V04 es la única base con 50 % de acuerdo real; la diferencia entre barras en V01 y V02 es la huella de los rechazos 429.](figuras/consistencia_por_base.png)

![Figura 5. Tasa de fallo por herramienta (`fallos/usos`). Las herramientas de consulta documental no fallan; los fallos se concentran en escritura y casos. Un 100 % de una sola llamada no es un patrón.](figuras/tasa_fallos_por_herramienta.png)

## 5. Recomendaciones de optimización (IE5)

Cada recomendación nace de un hallazgo medido y declara la métrica con la que se verificará.

1. **Exigir recuperación antes de responder consultas documentales.** Propuesta: que el planificador no cierre un turno documental sin al menos un paso de `buscar_documentacion`, y que se abstenga en vez de sintetizar sin evidencia. Evidencia: 10 de 21 variantes respondibles no recuperaron ningún documento etiquetado y 9 de ellas no llamaron a ninguna herramienta (hallazgos 1 y 2; severidad 101 y 93); V02 solo recuperó en el control. Verificación: acierto de documentos (hoy 11 de 21, 52.38 %) y cobertura (42.86 %), sin bajar la exactitud de 76.19 %.
2. **Reformular el guard de dominio.** Propuesta: decidir el fuera de alcance por la consulta completa y sus sinónimos, no por la mención de un producto, y no abstenerse cuando la recuperación ya trajo evidencia suficiente. Evidencia: V04-paráfrasis se respondió con `FAQ-021`, `PROC-004` y `FAQ-010` aunque la etiqueta es no respondible; V03-fuera_de_dominio se abstuvo pese a recuperar sus dos documentos etiquetados. V04 es la única base con 50 % de acuerdo; en total, 5 variantes cambian el desenlace de su control (hallazgos 4 y 10). Verificación: acuerdo de V04 y falsas abstenciones (FP = 4).
3. **Tratar el dato faltante como pregunta, no como abstención.** Propuesta: cuando falta un identificador, llamar a `pedir_datos` y continuar el flujo; reservar la abstención para la falta de evidencia documental. Evidencia: V05-incompleto (`b7abf16b…`) consultó el caso y buscó documentación, pero terminó absteniéndose; T16 y T21 del dataset esperan `pedir_datos` (hallazgo 27). Verificación: `pedir_datos` usada en las variantes incompletas y reducción de FP sin aumentar FN (hoy 6).
4. **Desacoplar la confirmación de `crear_caso` y medirla.** Propuesta: agregar a la traza una fase de confirmación con marca de tiempo propia, separar la espera humana del cómputo de la herramienta y, con ese dato, decidir si el flujo de escritura se parte en dos pasos. Evidencia: `crear_caso` tiene p50 13.109 s contra p95 78.734 s (6.01×) en 6 usos y 3 fallos (50 %); el turno reactivo de 82.650 s tuvo 78.734 s (95.26 %) dentro de la herramienta y terminó en «requiere confirmación explícita» (hallazgos 29 y 30). Sin esa fase, optimizar sería adivinar: la traza no permite separar espera de cómputo.
5. **Validar el plan y caer a reactivo cuando el JSON no sea válido.** Propuesta: reintentar la planificación con un esquema más estricto o ejecutar el turno en modo reactivo tras un `plan_invalido`, en vez de gastar el re-plan. Evidencia: 4 turnos con `plan_invalido`, 3 con `replan_agotado`, 5 re-planes en 5 turnos y 2 consultas con 4 pasos frente al umbral de 3.00 (hallazgos 5, 6 y 8). Verificación: turnos con plan válido, re-planes y pasos por consulta (hoy 0.82 de media, p95 3).
6. **Aumentar la muestra y tratar la cuota como condición de operación.** Propuesta: repetir cada escenario al menos tres veces en ventanas sin limitador, separar la latencia de cuota de la latencia del agente en el reporte y usar reintento con espera y cola para la API. Evidencia: 8 `RateLimitError`, 3 rechazos que exigieron 45 intentos para 42 escenarios y una sola consulta por eje, insuficiente para estimar tasas con intervalo (limitaciones del informe de hallazgos). Sin repeticiones no se puede distinguir una variante inestable de un mal turno.

## 6. Uso de IA declarado

**Herramientas y alcance.** La declaración canónica del proyecto es `whitebox.md` («Declaración de uso de inteligencia artificial»), versionada en Git. Para esta entrega se usó Gentle AI sobre Gentle Shell (Pi) con DeepSeek V4.1 Flash (`deepseek-v4.1-flash`, proveedor `opencode-go`): el flujo `gentle-ai-worker` implementó T1–T3 y redactó este informe. `whitebox.md` incluye además OpenCode, GPT-6 Luna y Space Bunny como herramientas del proyecto. Los modelos del entorno no son los del producto: el agente mide con `ministral-8b-latest` y `mistral-embed`.

**Cómo se aplicó.** La IA apoyó la estructura, la redacción de la descripción técnica, las tablas, los pies de figura y el HTML de impresión, e implementó el script que genera las figuras a partir de la capa de datos del dashboard. El análisis crítico, las recomendaciones y sus justificaciones son del equipo, que definió el alcance, ejecutó la corrida, revisó cada cifra contra su artefacto y validó el texto. Las conclusiones de la §7 y las reflexiones individuales **no** se redactaron con IA.

**Validación y ética.** Toda cifra se contrastó con `informe/hallazgos_trazabilidad.md` y con la salida de `scripts/analisis_trazas.py`; las figuras se regeneran de forma determinista con `scripts/generar_figuras.py`. Las referencias se verificaron una por una y ninguna es inventada. El uso se declara conforme a la política de Duoc UC (s.f.) y la cita de herramientas de IA sigue la guía APA (McAdoo, 2023). El equipo revisará el texto final con una herramienta antiplagio antes de la entrega.

## 7. Conclusiones y reflexiones individuales

> **Reflexión personal — Ricardo Saavedra (redactar sin IA).**
>
> [Espacio reservado. Escribir aquí, sin apoyo de IA, el aprendizaje personal y la contribución al proyecto.]

> **Reflexión personal — Agustín Fernández (redactar sin IA).**
>
> [Espacio reservado. Escribir aquí, sin apoyo de IA, el aprendizaje personal y la contribución al proyecto.]

> **Conclusiones del equipo (redactar sin IA).**
>
> [Espacio reservado. Redactar en equipo, sin IA, a partir de estas preguntas guía; no son texto para entregar.]
>
> - ¿Qué cambió en la comprensión del agente al instrumentar el turno con `trace_id` y analizar 91 trazas con definiciones explícitas?
> - ¿Qué hallazgo contradijo la intuición del equipo: la exactitud de 76.19 % o las 10 de 21 variantes respondibles sin documentos?
> - ¿Cuál de las seis recomendaciones aplicarían primero y con qué métrica comprobarían la mejora?
> - ¿Qué límite reconocen: la cuota de 2 rpm, los 42 escenarios con una consulta por eje o que el análisis no evalúa el texto de la respuesta?

## Referencias

Beyer, B., Murphy, N. R., Rensin, D. K., Kawahara, S., & Thorne, A. (Eds.). (2018). *The site reliability workbook: Practical ways to implement SRE*. O'Reilly Media. https://sre.google/workbook/table-of-contents/

Duoc UC. (s.f.). *Uso de inteligencia artificial*. Bibliotecas Duoc UC. https://bibliotecas.duoc.cl/ia

McAdoo, T. (2023, 7 de abril). *How to cite ChatGPT*. APA Style. https://apastyle.apa.org/blog/how-to-cite-chatgpt

OpenTelemetry Authors. (s.f.). *Documentation*. OpenTelemetry. https://opentelemetry.io/docs/

Streamlit. (s.f.). *Streamlit documentation*. https://docs.streamlit.io/
