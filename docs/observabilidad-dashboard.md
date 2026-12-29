# Observabilidad y dashboard

Documentación técnica detallada. La arquitectura de métricas, trazas y dashboard está en [observabilidad.md](observabilidad.md). El resumen está en el [README](../README.md).

## Observabilidad

Cada turno deja una traza en `RUTA_TRAZAS`, en un archivo por día llamado
`trazas_AAAA-MM-DD.jsonl`. Cada línea es un objeto JSON independiente, de modo
que una línea corrupta no invalida el resto.

La traza contiene `timestamp`, `modo`, `pregunta`, `respuesta`, `plan`,
`pasos`, `replanes`, `presupuesto_usado`, `tokens`, `latencia_seg`,
`abstencion`, `error`, `estrategia_memoria` y `hechos_inyectados`. Cada paso
registra `herramienta`, `argumentos`, `ok`, `error` y `duracion_seg`. La
duración es una medición de verdad cuando el paso ejecutó una herramienta: los
dos modos, el reactivo y el planificado, la toman con el mismo reloj monótono
(`perf_counter`) alrededor de la llamada y la redondean a microsegundos. Un paso
que no ejecutó ninguna herramienta —herramienta desconocida, argumentos que no
se pudieron resolver, llamada rechazada— escribe `duracion_seg: null` y nunca un
`0.0`: «no se midió» y «fue instantáneo» no son lo mismo. La latencia del turno
(`latencia_seg`) se mide con ese mismo reloj y esa misma precisión: es el
intervalo real del turno, no la diferencia entre dos lecturas de fecha, así que
un turno resuelto por un atajo determinista —sin llamada al modelo— tampoco
escribe `0.0`. Las trazas viejas que ya tienen un número explícito se siguen
leyendo igual.

Un turno resuelto por el puente determinista de escritura con una pregunta
queda identificado en la traza por dos marcas que no puede producir el modelo:
`tokens` es `0` —no hubo llamada al proveedor— y `pensamientos` contiene
`NOTA_PUENTE_ESCRITURA`, la nota del arnés. El paso que la acompaña es el real:
`pedir_datos` con la pregunta por el dato que faltaba. El turno entregado al
modelo con los datos completos no lleva esas marcas: sus tokens son los del
proveedor y el paso es el que ejecutó el modelo, `crear_caso` con la categoría
que eligió. Lo que lo identifica es `NOTA_ENTREGA_AL_MODELO` como primera
entrada de `pensamientos`, la nota del arnés que declara qué extrajo el puente y
qué decidió el modelo. La consola muestra la nota en dim italic cuando no hay
streaming; el JSONL la guarda siempre.

`escribir_traza` nunca propaga una excepción: si el directorio no se puede
crear o un valor no es serializable, devuelve `None` y la respuesta continúa.
Antes de serializar se descartan, en cualquier nivel de anidamiento, las claves
cuyo nombre sea exactamente `token`, `access_token`, `bearer` o `authorization`
y las que contengan `api_key`, `apikey`, `token_secret`, `password` o `secret`.
Los contadores del turno (`tokens` y `tokens_total`) se conservan: son métricas,
no credenciales.

`/trazas` lee las últimas 10 trazas y `/stats` resume todo el directorio:
consultas, abstenciones, pasos, conteo por herramienta y conteo por modo. La
consola también muestra por turno los pasos, las fuentes documentales
(deduplicadas, con el mejor score por documento), el modo, los re-planes, los
tokens y la latencia.

Desde la EP3, cada traza lleva además `trace_id` (uuid4 por turno, copiado a
cada paso) y `modelo`, y `/stats` agrega los percentiles de latencia, las tasas
de error y abstención, el uso de tokens y pasos y el acuerdo entre consultas
repetidas. Los campos anteriores conservan nombre y significado: la ampliación
es aditiva, y una traza vieja sin los campos nuevos se sigue leyendo igual.

### Métricas agregadas (`src/metricas.py`)

`src/metricas.py` calcula sobre las trazas ya leídas, sin red y sin escribir
archivos:

| Familia | Qué mide |
|---|---|
| Latencia | `n`, media, mínimo, máximo, p50, p95 y p99 por turno, por modo y por herramienta. Percentil por rango más cercano, sin interpolar. |
| Errores y abstenciones | Tasa de error (turno o paso con `error`), tasa de abstención y, por herramienta, `usos`, `fallos` y `tasa_fallo`. |
| Recursos | Tokens totales, promedio y máximo; pasos totales y promedio. |
| Consistencia | Acuerdo de desenlace y dispersión de latencia entre consultas repetidas (pregunta normalizada). |

Una métrica sin muestras es `None`, no `0.0`: «no se midió» y «salió cero» no
son lo mismo, y un 0 % sobre un directorio vacío se leería como «no falla». La
precisión frente a la etiqueta no vive aquí —en el directorio de trazas no hay
ground truth— sino en `scripts/analisis_trazas.py`, contra
`evaluation/escenarios_variabilidad.json`.

La arquitectura completa —esquema de la traza y su contrato aditivo,
definiciones de cada métrica, pipeline y diseño de los escenarios— está en
[observabilidad.md](observabilidad.md).

## EP3: observabilidad y dashboard

La EP3 mide al agente sobre 42 escenarios con variabilidad de datos y publica
las métricas en una app de Streamlit y en las figuras del informe. La
arquitectura, el esquema de la traza y las definiciones están en
[observabilidad.md](observabilidad.md); los hallazgos medidos, en
[informe/hallazgos_trazabilidad.md](../informe/hallazgos_trazabilidad.md).

Ejecuta los pasos desde la raíz del repositorio y en este orden:

```bash
# 1. Corpus y dataset de evaluación (local, sin proveedor)
python scripts/generar_corpus.py

# 2. Índice FAISS (llama al proveedor: embeddings y una consulta de prueba)
python scripts/build_index.py

# 3. Valida el archivo de escenarios sin red y cuenta los turnos
python scripts/ejecutar_escenarios.py --verificar-escenarios

# 4. Ejecuta el agente sobre los escenarios pendientes (consume tokens)
python scripts/ejecutar_escenarios.py --solicitudes-por-minuto 2

# 5. Analiza las trazas: precisión, patrones y hallazgos priorizados (offline)
PYTHONIOENCODING=utf-8 python scripts/analisis_trazas.py
PYTHONIOENCODING=utf-8 python scripts/analisis_trazas.py --salida data/output/analisis

# 6. Dependencias del dashboard (una vez, con red) y figuras del informe (offline)
python -m pip install -r requirements-dashboard.txt
python scripts/generar_figuras.py

# 7. Dashboard interactivo
streamlit run dashboard/app.py
```

En PowerShell, `PYTHONIOENCODING=utf-8` no se puede anteponer al comando:
exporta `$env:PYTHONIOENCODING="utf-8"` antes del paso 5. Sin esa variable, en
Windows la salida redirigida se codifica en cp1252 y el informe —que contiene
`→`— no se puede guardar.

Qué produce cada paso:

| Paso | Artefacto |
|---|---|
| 1 | `data/corpus/` (10 procedimientos y 30 FAQ), `evaluation/dataset_evaluacion.json` y `data/entidades.json` |
| 2 | `data/output/indice_faiss/` y `data/output/chunking_report.json` |
| 3 | Informe en consola: 42 escenarios válidos y 42 turnos a ejecutar; código 2 si el archivo no valida |
| 4 | Trazas con `escenario_id` en `data/output/trazas/trazas_AAAA-MM-DD.jsonl`; es reanudable y se detiene ante un `429` conservando lo escrito |
| 5 | Informe Markdown en consola; con `--salida`, `data/output/analisis/analisis_trazas.json` y `.md`. Dos corridas sobre el mismo corpus producen el mismo archivo |
| 6 | `informe/figuras/*.png`: seis figuras deterministas (latencia, latencia por herramienta, tasa de fallos, matriz de abstención, consistencia por base y top de hallazgos) |
| 7 | App en `http://localhost:8501` con KPIs, gráficos, filtros y tabla de hallazgos |

`streamlit run` no requiere red, ni claves, ni el índice: lee las trazas y el
archivo de escenarios, y sin corpus muestra el estado «sin datos» en vez de
ceros. Los detalles —requisitos, filtros, figuras y despliegue en Streamlit
Community Cloud— están en [dashboard/README.md](../dashboard/README.md).

La suite completa corre sin proveedor y sin índice: `python -m pytest -q`. La
evidencia de la corrida (suites por unidad, comandos y resultados observados)
está en [informe/evidencia_pruebas.md](../informe/evidencia_pruebas.md).
