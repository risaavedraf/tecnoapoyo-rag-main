# Guion corto de defensa EP3 — TecnoApoyo

**Qué es.** Versión compacta de `informe/guion_defensa_ep3.md`: para cada una de las 14 diapositivas, solo las señales de **qué decir** y **cómo decirlo**, más una demostración lista para usar si la mesa la pide.
**Qué no es.** No reemplaza al guion largo: ese sigue siendo el respaldo palabra por palabra y el banco de preguntas, y se lleva impreso.
**Regla única.** Ninguna cifra se dice de memoria: todas salen de `informe/hallazgos_trazabilidad.md` y `informe/evidencia_pruebas.md`, y se dicen con su condición (`p50`, `sin el 429`, `modo reactivo`, `n`).

---

## Cronograma corto (6:30 de exposición)

| Inicio | Fin | Slide | Orador | Tema | Datos que no se pueden omitir |
|---:|---:|:---:|---|---|---|
| 0:00 | 0:30 | 1 | **[Ricardo]** | Portada y titular | 91 trazas · 42 escenarios · 76.19 % · 9 de 21 |
| 0:30 | 1:00 | 2 | **[Agustín]** | Encargo, mapa IE6–IE9 y unidad de medida | `trace_id` · `documentos_recuperados` · 45 con `escenario_id` / 46 sin |
| 1:00 | 1:25 | 3 | **[Ricardo]** | Método: 6 casos base × 7 ejes, cohorte y cuota | 42 · 45 intentos · 3 `429` · tope 60 |
| 1:25 | 1:55 | 4 | **[Ricardo]** | Precisión de abstención | 42 · 8/4/6/24 · 76.19 % · 66.67 % · 57.14 % · 16 de 28 |
| 1:55 | 2:25 | 5 | **[Agustín]** | IE6: el hallazgo que la exactitud esconde | 10 de 21 · 9 · 11 de 21 (52.38 %) · 42.86 % · severidad 101 y 93 |
| 2:25 | 2:55 | 6 | **[Agustín]** | IE6: ejes, guard y consistencia | 100 % × 3 ejes · 50 % · 16.67 % · V04 50 % · 5 variantes |
| 2:55 | 3:25 | 7 | **[Ricardo]** | IE9: latencia con contexto | p50 20.580 · planificado 59.888 · reactivo 2.400 |
| 3:25 | 3:55 | 8 | **[Ricardo]** | IE9: errores, herramientas y recursos | 20/91 (21.98 %) · 8/4/3 · 78.734 s (95.26 %) · 369 054 tok |
| 3:55 | 4:25 | 9 | **[Agustín]** | IE7: recomendaciones 1–3 | 11 de 21 · 42.86 % · V04 50 % · FP 4 · FN 6 |
| 4:25 | 4:55 | 10 | **[Agustín]** | IE7: recomendaciones 4–6 y sostenibilidad | 6.01× · 5 re-planes · 195 059 tok / 45 turnos / tope 60 |
| 4:55 | 5:20 | 11 | **[Ricardo]** | Dashboard y reproducibilidad | una definición por métrica · vista previa vacía · 1202 tests |
| 5:20 | 5:45 | 12 | **[Ricardo]** | IE8: privacidad y datos | `.gitignore` · `[correo]` · `[credencial]` · best-effort |
| 5:45 | 6:10 | 13 | **[Agustín]** | IE8: normativa y uso de IA | RGPD 5.1.c/25/32 · AI Act art. 50 · Ley 21.719 |
| 6:10 | 6:30 | 14 | **[Ricardo] 10 s + [Agustín] 10 s** | Mapa IE6–IE9 y cierre | slides 5–6, 9–10, 12–13, 4/7/8/11 |

**Cuenta:** 30 + 30 + 25 + 30 + 30 + 30 + 30 + 30 + 30 + 30 + 25 + 25 + 25 + 20 = **390 s = 6:30**. Reparto: Ricardo 205 s (52.6 %) y Agustín 185 s (47.4 %).

**Los 3:30 liberados no se rellenan:** alcanzan exactamente para las dos demostraciones a demanda (90 s + 90 s) y dejan 30 s de margen. Si no hay demo, ese tiempo es para preguntas.

**Tres reglas de escena, en una línea cada una:** quien tiene el turno habla y el otro controla el tiempo; las cifras se dicen con unidad y condición; si un dato no está medido, se dice «no lo medimos, está declarado como límite» y nunca se improvisa un número.

---

## Guion por diapositiva

### Slide 1 · Portada — [Ricardo] · 0:00–0:30 (30 s)

**Decir**
- «Buenas tardes: Ricardo Saavedra y Agustín Fernández. EP3, observabilidad del agente TecnoApoyo.»
- «La pregunta no fue si el agente funciona, sino cómo lo sabemos.»
- «Instrumentamos el turno y analizamos 91 trazas de 42 escenarios etiquetados.»
- «El titular es incómodo: 76.19 % de exactitud, y 9 de 21 variantes respondibles respondieron sin llamar a ninguna herramienta.»

**Cómo decirlo**
- Bajar el ritmo en «cómo lo sabemos» y hacer pausa de un segundo antes de «9 de 21». Cerrar mirando a la mesa, no al titular.

**Cifras obligatorias:** 91 trazas · 42 escenarios · 76.19 % · 9 de 21 · 30 hallazgos.
**No decir:** «el agente acierta el 76 %» — es exactitud de abstención, no calidad del texto.

### Slide 2 · Encargo y unidad de medida — [Agustín] · 0:30–1:00 (30 s)

**Decir**
- «La pauta pide cuatro cosas: IE6 analizar los registros, IE7 proponer mejoras, IE8 defender criterios éticos, IE9 comunicar. En ese orden.»
- «Lo primero no fue medir: fue decidir la unidad, el turno, y darle identidad con `trace_id`.»
- «La traza suma modo, modelo, plan, pasos con duración, tokens, latencia, abstención y error.»
- «Y un campo que hizo posible el hallazgo: `documentos_recuperados`.»
- «Cohorte por `escenario_id`: 45 trazas lo declaran, 46 no.»

**Cómo decirlo**
- Señalar la tabla de campos mientras se nombran; no leerla completa. «Documentos recuperados» se dice despacio: es la bisagra de toda la defensa.

**Cifras obligatorias:** `trace_id` uuid4 por turno · 45 con `escenario_id` / 46 sin.
**No decir:** «medimos todo» — no hay CPU, ni memoria, ni evaluación del texto de la respuesta.

### Slide 3 · Método — [Ricardo] · 1:00–1:25 (25 s)

**Decir**
- «Seis bases × siete ejes: 42 escenarios, todos etiquetados.»
- «Se atribuye por `escenario_id`, nunca por el texto: escribir la misma pregunta a mano no la vuelve muestra.»
- «Las 46 sin identificador quedan fuera de precisión y consistencia; suman a latencia y errores.»
- «Tope 60 turnos, 42 válidos, 45 intentos: el proveedor rechazó 3 con `429`.»
- «Cada métrica se define antes de medirse.»

**Cómo decirlo**
- Enumerar los siete ejes con la mano, sin leerlos. Tono de método, no de resultado: acá todavía no hay conclusiones.

**Cifras obligatorias:** 6 casos base × 7 ejes = 42 escenarios · 45 intentos · 3 rechazos `429` · tope 60 turnos.
**No decir:** «los 42 escenarios se ejecutaron sin problemas» — tres turnos no cubrieron su escenario.

### Slide 4 · Precisión — [Ricardo] · 1:25–1:55 (30 s)

**Decir**
- «42 consultas evaluables; 3 quedan fuera porque un error de turno no es una decisión del agente.»
- «La matriz es 8, 4, 6 y 24.»
- «De ahí: exactitud 76.19 %, precisión de abstención 66.67 %, recall 57.14 %.»
- «El acierto de la herramienta esperada fue 16 de 28.»
- «Guarden la matriz: la diapositiva siguiente explica qué esconde.»

**Cómo decirlo**
- Decir la matriz de corrido, sin explicar cada celda. Pausa breve después de 76.19 % y pasar de inmediato: acá no se defiende, se describe.

**Cifras obligatorias:** 42 evaluables · 3 fuera · 8/4/6/24 · 76.19 % · 66.67 % · 57.14 % · 16 de 28 (57.14 %).
**No decir:** que las 6 respuestas injustificadas «son errores menores».

### Slide 5 · IE6: el hallazgo — [Agustín] · 1:55–2:25 (30 s)

**Decir**
- «En 10 de 21 variantes respondibles la traza no registró ningún documento etiquetado; en 9 de ellas el turno no llamó a ninguna herramienta.»
- «El agente respondió sin buscar.»
- «V02 es el caso nítido: solo el control reintentado recuperó documentos.»
- «Acierto de documentos 11 de 21, 52.38 %; cobertura 42.86 %.»
- «Los hallazgos 1 y 2, severidad 101 y 93, son el mismo defecto visto dos veces.»

**Cómo decirlo**
- Bajar la voz en «respondió sin buscar» y dejar un segundo de silencio. Pausa antes de «10 de 21»: la cifra es el golpe, no el relleno.

**Cifras obligatorias:** 10 de 21 · 9 · 11 de 21 (52.38 %) · 42.86 % · severidad 101 y 93.
**No decir:** que la severidad es una probabilidad — es 10 × casos afectados + prioridad del tipo.

### Slide 6 · IE6: dónde se rompe — [Agustín] · 2:25–2:55 (30 s)

**Decir**
- «Erratas y ruido no mueven el desenlace: control, typo y ruido aciertan las 18 consultas, 100 % cada uno.»
- «Se rompe el contenido: incompleto 50 %, fuera de dominio 16.67 %.»
- «Consistencia: V04 es la única con 50 % de acuerdo real; V01, 75 %, y 100 % sin el `429`.»
- «5 variantes cambian el desenlace de su control.»
- «El guard falla en los dos sentidos: se evade con sinónimos y se activa de más.»

**Cómo decirlo**
- Una mano para cada fallo del guard. Tono quirúrgico: dos fallos simétricos, dos correcciones distintas.

**Cifras obligatorias:** 100 % × 3 ejes · 50 % · 16.67 % · V04 50 % · V01 75 % (100 % sin el `429`) · 5 variantes.
**No decir:** que el guard «no funciona» — falla en dos direcciones y cada una pide una corrección distinta.

### Slide 7 · IE9: latencia — [Ricardo] · 2:55–3:25 (30 s)

**Decir**
- «Sobre 91 trazas: p50 20.580 s, p95 61.041 s, p99 89.622 s.»
- «Pero ese p50 no es el agente: la corrida estuvo limitada a dos solicitudes por minuto.»
- «El modo planificado, 67 trazas, tiene p50 59.888 s: mide el limitador.»
- «La referencia honesta es el reactivo de consola: 24 trazas, p50 2.400 s y p95 40.100 s.»
- «Las herramientas son rápidas: `buscar_documentacion`, p50 0.452 s y p99 2.933 s sobre 40 mediciones.»

**Cómo decirlo**
- «Mide el limitador» se dice despacio y mirando a la mesa: es la frase que protege toda la sección. Nunca decir «20 segundos» a secas.

**Cifras obligatorias:** 91 · 20.580 / 61.041 / 89.622 · planificado 67 y 59.888 · reactivo 24, 2.400 y 40.100 · 0.452 / 2.933 sobre 40 usos.
**No decir:** «la latencia del agente es 20 segundos».

### Slide 8 · IE9: errores, herramientas y recursos — [Ricardo] · 3:25–3:55 (30 s)

**Decir**
- «20 de 91 trazas con error, 21.98 %; 14 abstenciones, 15.38 %.»
- «Tipos: `RateLimitError` 8, `plan_invalido` 4, `replan_agotado` 3.»
- «La búsqueda: 0 fallos en 40 usos. Los fallos están en escritura: `crear_caso`, 3 de 6, 50 %.»
- «Cola: 82.650 s con 78.734 s —95.26 %— dentro de `crear_caso`, que pidió confirmación explícita.»
- «No lo atribuimos: no separa espera humana de cómputo. El máximo, 89.622 s, es otro turno, sin herramienta.»
- «Recursos: 369 054 tokens, 4 055.54 por turno, 0.82 pasos por consulta.»

**Cómo decirlo**
- Marcar con las manos que son dos turnos distintos; no encadenar el 89.622 al `crear_caso`. En «no lo atribuimos» no bajar la vista.

**Cifras obligatorias:** 20/91 (21.98 %) · 14 (15.38 %) · 8/4/3 · 3 de 6 (50 %) · 82.650 s / 78.734 s (95.26 %) · 89.622 s · 369 054 / 4 055.54 / 0.82.
**No decir:** que los 78.734 s son cómputo de `crear_caso`; que los 89.622 s son de una herramienta.

### Slide 9 · IE7: recomendaciones 1–3 — [Agustín] · 3:55–4:25 (30 s)

**Decir**
- «Cada recomendación nace de un hallazgo y declara con qué se verifica.»
- «R1: recuperar antes de responder. Se mide con 11 de 21 y 42.86 %, sin bajar 76.19 %.»
- «R2: guard por consulta completa y sinónimos, sin abstenerse si hay evidencia. Se mide con V04 en 50 % y las falsas abstenciones, hoy 4.»
- «R3: el dato faltante es una pregunta. Se mide bajando los FP sin subir los FN, hoy 6.»

**Cómo decirlo**
- Contar con los dedos R1, R2, R3. Primero la acción, después la métrica: nunca al revés, porque ahí se pierde la mesa.

**Cifras obligatorias:** 11 de 21 · 42.86 % · 76.19 % · V04 50 % · FP 4 · FN 6.
**No decir:** «vamos a mejorar el agente» — cada mejora tiene métrica y umbral declarados.

### Slide 10 · IE7: recomendaciones 4–6 y sostenibilidad — [Agustín] · 4:25–4:55 (30 s)

**Decir**
- «R4: medir la confirmación de `crear_caso` en una fase propia. Hoy p50 13.109 s y p95 78.734 s, 6.01 veces.»
- «R5: validar el plan y caer a reactivo. Hoy 4 `plan_invalido`, 3 `replan_agotado`, 5 re-planes, 2 consultas con 4 pasos.»
- «R6: la cuota es condición de operación; repetir cada escenario tres veces sin limitador.»
- «Sostenibilidad medida: 195 059 tokens en 45 turnos, 4 334.6 por turno, tope 60.»
- «Escalar es aumentar la muestra, no reescribir el agente.»

**Cómo decirlo**
- Cerrar con la frase de escalar y hacer pausa: es el remate del bloque IE7, no una viñeta más.

**Cifras obligatorias:** p50 13.109 / p95 78.734 / 6.01× · 4 / 3 / 5 / 2 pasos / umbral 3.00 · 195 059 / 45 / 4 334.6 / tope 60.
**No decir:** que escalar exige reescribir el agente — exige más muestra y disciplina de cuota.

### Slide 11 · Dashboard y reproducibilidad — [Ricardo] · 4:55–5:20 (25 s)

**Decir**
- «No calcula: compone. Una sola definición por métrica, la misma del análisis y las figuras.»
- «Filtros antes de agregar; sin coincidencias, dice cuántas trazas quedaron fuera, no ceros.»
- «Las trazas sin `escenario_id` se excluyen informando cuántas son.»
- «`data/output/` está en `.gitignore`: el enlace público abre en vista previa vacía y la defensa va en local.»
- «Reproducir: 1202 pruebas en verde y seis figuras deterministas.»

**Cómo decirlo**
- Pasar rápido: las dos ideas que deben quedar son «no calcula, compone» y «vista previa vacía».

**Cifras obligatorias:** una definición por métrica · vista previa vacía · 1202 passed / 1 skipped · seis figuras.
**No decir:** que el enlace público muestra las cifras — no las muestra, y está declarado.

### Slide 12 · IE8: privacidad — [Ricardo] · 5:20–5:45 (25 s)

**Decir**
- «Una regla y un límite. La regla: la traza cruda es local; `data/output/` no se versiona.»
- «Lo publicado pasa por redacción: `[correo]`, `[credencial]`, `Bearer`, `sk-…` y blobs de 40 caracteres o más.»
- «Los errores salen como clase y estado: `RateLimitError (429)`, sin cuerpo del proveedor.»
- «El límite: es best-effort y enumerativa; no demuestra que ningún secreto quede fuera.»
- «En el repositorio no hay PII: el corpus es sintético.»

**Cómo decirlo**
- Separar con las manos «regla» y «límite». El límite se dice sin bajar la vista: es lo que da credibilidad a la regla.

**Cifras obligatorias:** `.gitignore` · `[correo]` · `[credencial]` · 40 caracteres o más · `RateLimitError (429)` · best-effort · sin PII.
**No decir:** «la redacción elimina todos los datos personales».

### Slide 13 · IE8: normativa y uso de IA — [Agustín] · 5:45–6:10 (25 s)

**Decir**
- «Del RGPD: 5.1.c, minimización, se cumple no publicando el corpus; 25, diseño, porque la redacción es parte del pipeline; y 32, seguridad.»
- «Del AI Act, art. 50: transparencia — se presenta como agente de IA y el informe declara qué mide.»
- «En Chile, Ley 21.719, el mismo principio de minimización.»
- «Uso de IA declarado en `whitebox.md`: apoyo en implementación y redacción; el análisis y las conclusiones son del equipo.»

**Cómo decirlo**
- Tono de criterio, no de cumplimiento: se dice «aplica», «declaramos», «no prometemos». Se citan las referencias del slide, no se recitan de memoria.

**Referencias normativas obligatorias (no son cifras medidas):** RGPD 5.1.c / 25 / 32 · AI Act art. 50 · Ley 21.719 · declaración en `whitebox.md`.
**No decir:** que el sistema está «certificado» o «en cumplimiento pleno» — declaramos criterios y límites, no una auditoría.

### Slide 14 · Mapa IE6–IE9 y cierre — [Ricardo] 10 s + [Agustín] 10 s · 6:10–6:30 (20 s)

**Decir**
- **[Ricardo]** «IE6 en las 5 y 6, IE7 en la 9 y la 10, IE8 en la 12 y la 13, IE9 en la 4, 7, 8 y 11.»
- **[Ricardo]** «Medir cambió la conclusión.»
- **[Agustín]** «76.19 % parecía aceptable; con `documentos_recuperados`: 10 de 21 sin evidencia y 9 que no buscaron.»
- **[Agustín]** «Muchas gracias.»

**Cómo decirlo**
- Ricardo termina seco en «medir cambió la conclusión». Agustín no repite el titular: solo el giro. Después, silencio y esperar la primera pregunta.

**Cifras obligatorias:** 76.19 % · 10 de 21 · 9.
**No decir:** resumir otra vez las 14 diapositivas.

---

## Demostración a demanda

**Cuándo.** Solo si la mesa la pide (o si sobró tiempo después de la pregunta 4). Se anuncia en una línea: «podemos mostrar las dos cosas en tres minutos: el dashboard y un turno del agente». Cada bloque dura ~90 s y los dos juntos caben en los 3:30 liberados.

### A. Dashboard Streamlit (~90 s)

**Lanzar (desde la raíz del repositorio, antes de la defensa):**

```bash
python -m pip install -r requirements-dashboard.txt   # una vez
streamlit run dashboard/app.py                        # abre en http://localhost:8501
```

Si el puerto está ocupado: `streamlit run dashboard/app.py --server.port 8502`. No necesita red, ni claves, ni el índice FAISS.

**Recorrido, en este orden:**

1. **Tarjetas KPI (arriba).** Señalar que cada tarjeta trae la definición aplicada y su cita al §1.3 de hallazgos → *«una sola definición por métrica: la app, las figuras y el informe no pueden dar dos números distintos».*
2. **Abrir primero Latencia.** Es la vista que protege la sección más vulnerable → *«acá está el p50 de 20.580 s, y en la misma pantalla el aviso de que la corrida estuvo limitada por cuota; por eso el modo planificado, 67 trazas, tiene p50 de 59.888 s, y el reactivo de consola, 24 trazas, baja a 2.400 s».*
3. **Precisión de abstención (matriz).** → *«la matriz es 8, 4, 6 y 24; la abstención es la clase positiva».*
4. **Errores y abstenciones → tasa de fallo por herramienta.** → *«`crear_caso`, 3 fallos en 6 usos; la búsqueda, 0 en 40».*
5. **Filtro por caso base V04.** → *«al activar un caso base, las trazas sin `escenario_id` quedan fuera y la app dice cuántas fueron: no muestra ceros».*
6. **Cerrar en Hallazgos priorizados**, ordenados por severidad → *«el 101 es el flujo sin recuperación; de ahí salen las recomendaciones»*.

**Frase de cierre del bloque (10 s):** «esto es lo que el análisis dice sobre 91 trazas; el deck solo trae las seis figuras».

### B. Agente en vivo (~90 s)

**Lanzar (requiere `LLM_API_KEY` en `.env`, índice FAISS construido y red):**

```bash
python scripts/build_index.py   # solo si el índice no existe
python -m src.app
```

Si no hay cuota o red, **no se intenta**: se declara y se pasa al bloque A o a las figuras del deck.

**Guion de un turno:**

1. `/trazo on` y `/modo reactivo` antes de escribir. Decir por qué: *«reactivo es la referencia honesta de latencia: 24 trazas sin limitador, p50 de 2.400 s».*
2. Consulta documental (V01 del corpus): `¿Cuánto cuesta el diagnóstico básico?`
3. Señalar la línea de paso `→ buscar_documentacion | ok=sí` y las fuentes con su relevancia → *«acá se ve el paso, su estado y el documento con el score»*.
4. `/trazas` → señalar las columnas **Modo, Pasos, Tokens, Abst. y Error** de la última fila → *«abstención y error quedan declarados por turno, no inferidos».*
5. Abrir la traza del día (`data/output/trazas/trazas_AAAA-MM-DD.jsonl`), última línea → señalar `trace_id`, `latencia_seg` y `abstencion`. Después abrir una línea de `data/output/trazas/trazas_2026-12-04.jsonl` —la corrida de escenarios— y mostrar `escenario_id` y `documentos_recuperados`. Aclarar: *«`documentos_recuperados` lo agrega el runner de escenarios, no la consola: por eso el campo está en la corrida y no en este turno».*
6. Consulta fuera de dominio documentado: `¿Atienden los domingos?` (V06, etiqueta «no responde») → mostrar la abstención y decir: *«el análisis mide el desenlace, no el texto; por eso una abstención cuenta y una respuesta sin evidencia también».*

**Si la abstención no ocurre,** no improvisar: *«esta variante tiene 83.33 % de acuerdo en V06: no es el 100 %, y ese margen es el hallazgo 25»*.

### Si la demo no arranca

Una línea, sin excusas: **«la app y la corrida quedaron en local —`data/output/` no se versiona por privacidad—; las mismas cifras están incrustadas en el deck: 10 de 21 sin evidencia en la diapositiva 5, latencia en la 7 y errores en la 8»**, y se sigue con el guion.

---

## Cierre

**Frase final:** «Medir no nos dijo que el agente falla; nos dijo exactamente dónde — y eso es lo que cambia la conclusión.»
