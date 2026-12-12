# Guion de ensayo · Defensa EFT de TecnoApoyo

**Cada integrante ensaya el recorrido completo.** La defensa es individual, simula una reunión con la dirección y tiene un máximo de 10 minutos por estudiante. Objetivo de ensayo: **7:30 de exposición y demo + 2:30 de margen para preguntas**. Este guion es para ustedes; al profesor se le proyecta la [presentación](Presentacion_TecnoApoyo_EFT_Ricardo_Saavedra_Agustin_Fernandez.html).

**La secuencia en una línea:** problema → cómo responde el agente → consulta real → dashboard → resultado, riesgo y mejora → preguntas.

## Recorrido por las diapositivas

| Tiempo | Diapositiva | Qué decir o mostrar |
|---|---|---|
| 0:00–0:50 | **1–2 · Portada y caso** | «TecnoApoyo asiste a la persona que atiende un taller de reparación. Puede consultar procedimientos, garantías y plazos a partir de documentación interna». Expliquen con sus palabras qué requerimiento del caso atiende la solución. |
| 0:50–1:35 | **3 · Prompts y RAG** | «Recuperamos fragmentos del corpus y los pasamos al modelo como contexto. La instrucción le pide responder con lo recuperado o abstenerse si no hay respaldo». Muestren una instrucción real del [prompt del RAG](../src/rag.py) que hayan verificado. Aclaren que el corpus es interno y que el proveedor del modelo no es una fuente documental. |
| 1:35–2:35 | **4–5 · Arquitectura y agente** | Sigan el diagrama desde la consola, no lean todas las cajas: consulta → agente → herramienta → respuesta y traza. Distingan memoria de conversación de documentos del RAG. Expliquen que el reactivo decide paso a paso y que el planificado arma un plan antes de ejecutar. Para defender una decisión, usen su propia razón y una prueba que recuerden. |
| 2:35–3:55 | **6 · Demo del agente** | Cambien a la consola ya abierta, hagan la consulta del diagnóstico y señalen el resultado. Vuelvan a la diapositiva sin abrir el JSONL ni mostrar credenciales. |
| 3:55–5:15 | **6 · Demo del dashboard** | Cambien al navegador. Señalen el conjunto de trazas, expliquen una tarjeta, apliquen un filtro y muestren qué cambió. Vuelvan a la diapositiva 7. |
| 5:15–6:30 | **7 · Resultados y mejora** | Expliquen un hallazgo con su denominador. Digan **qué mejora eligió el equipo**, qué resultado la motivó y qué medirían para comprobarla. No presenten la mejora como implementada si es una propuesta. |
| 6:30–7:30 | **8–9 · Seguridad y cierre** | Muestren dónde entra la confirmación humana y qué datos no exponen. Expliquen con sus palabras un riesgo que queda abierto y cómo lo abordarían. Cierren en «Preguntas». |
| 7:30–10:00 | **Preguntas y margen** | Respuesta directa → evidencia → límite de esa evidencia. Si algo no se midió, díganlo. |

## Qué hacer en la demo

### 1. Agente: una consulta documental comprobable

Antes de proyectar, abran la consola desde la raíz del repositorio, con el índice construido y las credenciales configuradas. Para preparar el equipo, sigan el [README del proyecto](../README.md), no instalen dependencias ni configuren claves frente al profesor.

```bash
python -m src.app
```

1. Usen `/modo reactivo` y `/trazo on`. Comprueben en el ensayo qué detalle se muestra en su consola.
2. Pregunten: **`¿Cuánto cuesta el diagnóstico básico?`** El [corpus interno](../data/corpus/procedimientos/PROC-004.md) establece **$15.000 CLP** y dice que se descuenta si se realiza la reparación en TecnoApoyo. Esa es la **respuesta a comprobar**, no un resultado garantizado de la llamada en vivo.
3. Señalen la herramienta de consulta documental si aparece y relacionen la respuesta con el documento. Si la consola no muestra la referencia, tengan el procedimiento abierto aparte: distingan entre **verificar contra el corpus** y **haber mostrado una cita emitida por el agente**. Pueden usar `/trazas` para mostrar el turno reciente si en el ensayo verificaron que la vista no expone nada privado.
4. Si sobra tiempo y ya ensayaron el caso, muestren una propuesta de escritura con datos ficticios **sin confirmarla**. No es necesario guardar un caso para explicar el control; no usen datos de clientes reales.

**Frase de transición:** «Acabamos de ver un turno. El dashboard nos permite observar un conjunto de turnos, no solo este ejemplo».

### 2. Dashboard: una métrica y un filtro

Ábranlo antes de empezar, en otra ventana. Usen el [dashboard local](../dashboard/README.md) con trazas de evaluación autorizadas. No necesita clave del LLM ni índice FAISS.

```bash
streamlit run dashboard/app.py
```

1. **Empiecen sin filtros.** Señalen cuántas trazas hay y qué conjunto corresponde a la métrica. Para las cifras históricas del informe, usen el conjunto de evaluación original; el turno que acaban de mostrar no forma parte automáticamente de ese conjunto etiquetado.
2. **Muestren exactitud y precisión de abstención.** En la corrida documentada: **76,19 % de exactitud en 42 consultas evaluables** y **66,67 % de precisión de abstención**. La segunda responde «de las veces que el agente se abstuvo, ¿cuántas veces debía abstenerse?». Esa matriz mide decisiones de responder o abstenerse, **no** la calidad del texto.
3. **Apliquen un solo filtro**, por ejemplo «Modo del turno → reactivo». Señalen que cambió el conjunto y que las tarjetas se recalculan sobre él. Si un filtro deja fuera las trazas etiquetadas, no interpreten la ausencia de métricas como cero. Usen «Limpiar filtros» para volver al conjunto original.
4. **Cierren la demo** señalando la sección «Variabilidad y consistencia» o el gráfico de latencia, no ambos en detalle. Si mencionan **p50 20,580 s y p95 61,041 s**, identifíquenlos como cifras del total histórico de **91 trazas**, con latencia condicionada por la cuota. La coma es decimal. Para el desglose, consulten [hallazgos de trazabilidad](hallazgos_trazabilidad.md).

### Si algo falla durante la defensa

- **Agente con `429` o sin conexión:** no gasten el margen en reintentos. Expliquen que falló el proveedor y muestren una captura o un video de un ensayo autorizado. Digan que es evidencia de un ensayo, no una ejecución en vivo. Es respaldo, no sustituto planificado de la demo funcional.
- **Dashboard vacío:** primero limpien los filtros y comprueben que abrieron la instancia local con el conjunto autorizado. Si no vuelve, muestren la matriz y las figuras del informe, indicando que son resultados ya registrados. No mezclen datos sintéticos o de otra corrida con las cifras históricas.

## Tres respuestas que cada uno prepara con sus palabras

- **Decisión técnica:** qué alternativa consideraron, por qué eligieron la actual y con qué prueba la respaldan.
- **Mejora:** qué hallazgo priorizan, qué cambiarían y qué métrica usarían. Evidencia para discutir: en **10 de 21** variantes respondibles no apareció el documento etiquetado como correcto; en **9 de esas 10** no se llamó a ninguna herramienta. No confundan ambos resultados.
- **Ética:** qué riesgo queda, quién podría verse afectado y qué medida o verificación tomarían. El guion no redacta la reflexión, la conclusión ni la justificación técnica por ustedes.

## Lista para el ensayo

- [ ] Cada uno hizo el recorrido completo con cronómetro, incluida la demo, sin repartirse las diapositivas.
- [ ] Presentación, consola y dashboard están abiertos; quedó ensayado el cambio de ventana.
- [ ] La consulta devuelve el dato esperado y el dashboard tiene un conjunto que se puede proyectar sin exponer información privada.
- [ ] El equipo ya puede explicar la mejora elegida y cómo la mediría. Cada integrante prepara sus razones y su reflexión ética.
- [ ] Tienen un respaldo del ensayo y saben explicar sus límites.

Fuente de los requisitos de defensa: [pauta EFT, ítem II, páginas 4–5](EFT_ISY0101_Estudiante.pdf#page=4).
