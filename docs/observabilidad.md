# Observabilidad del agente TecnoApoyo (EP3)

Arquitectura de las métricas (S1 / IL3.1), la trazabilidad (S2 / IL3.2) y el
dashboard (S3 / IE4) que la Evaluación Parcial 3 agrega al agente de este
repositorio. Este documento describe lo que el código hace hoy; las cifras
medidas viven en [`informe/hallazgos_trazabilidad.md`](../informe/hallazgos_trazabilidad.md),
el detalle del dashboard en [`dashboard/README.md`](../dashboard/README.md) y la
evidencia de pruebas en [`informe/evidencia_pruebas.md`](../informe/evidencia_pruebas.md).

| Pieza | Archivo | Qué aporta |
|---|---|---|
| Traza por turno | `src/observabilidad.py` | Escribe el JSONL diario, sanea claves y agrega la identidad del turno. |
| Métricas núcleo | `src/metricas.py` | Percentiles de latencia, tasas de error y abstención, uso de recursos y consistencia. |
| Escenarios etiquetados | `evaluation/escenarios_variabilidad.json` | 42 escenarios: 6 casos base × 7 ejes de variabilidad, con su etiqueta esperada. |
| Runner de escenarios | `scripts/ejecutar_escenarios.py` | Ejecuta el agente real sobre los escenarios pendientes y deja trazas. |
| Análisis offline | `scripts/analisis_trazas.py` | Precisión contra la etiqueta, patrones, hallazgos priorizados y sus definiciones. |
| Capa de datos del dashboard | `dashboard/datos.py` | Filtros, KPIs y series; una sola definición por métrica. |
| App del dashboard | `dashboard/app.py` | Streamlit: tarjetas KPI, gráficos y tabla de hallazgos. |
| Figuras del informe | `scripts/generar_figuras.py` | Seis PNG deterministas en `informe/figuras/`. |

## 1. La traza por turno

Cada turno deja una línea JSON en `data/output/trazas/trazas_AAAA-MM-DD.jsonl`
(la ruta se cambia con `RUTA_TRAZAS`). Un archivo por día, en modo append: una
línea corrupta no invalida el resto y el nombre ordena cronológicamente.
`escribir_traza` nunca propaga una excepción: si el directorio no se puede crear
o un valor no es serializable devuelve `None` y la respuesta continúa.

### 1.1 Esquema del turno

Las claves que escribe `traza_de_turno`, más las que agrega el runner de
escenarios:

| Campo | Tipo | Significado |
|---|---|---|
| `trace_id` | string | uuid4 que identifica el turno; viaja también a cada paso. |
| `timestamp` | string | Fecha ISO 8601 con segundos. |
| `modo` | string | `reactivo`, `planificado` o el que declare el llamador. |
| `modelo` | string | Modelo de chat configurado (`AGENTE_MODELO`, que cae a `LLM_MODELO`). |
| `pregunta`, `respuesta` | string | Texto enviado y respuesta final. |
| `plan` | objeto \| null | Plan validado y ejecutado en modo planificado; `null` cuando el turno no ejecutó un plan (reactivo o atajo determinista). |
| `pensamientos` | lista | Notas del arnés (por ejemplo `NOTA_PUENTE_ESCRITURA`). |
| `pasos` | lista | Pasos ejecutados; ver 1.2. |
| `replanes`, `presupuesto_usado` | int | Re-planificaciones y pasos ejecutados del turno. |
| `tokens` | int | Tokens del proveedor; `0` cuando el turno se resolvió sin llamar al modelo. |
| `latencia_seg` | número | Duración real del turno, medida con reloj monótono. |
| `abstencion` | bool | El agente decidió no responder por falta de evidencia. |
| `error` | string \| null | Error del proveedor o del planificador; `null` si el turno no falló. |
| `estrategia_memoria`, `hechos_inyectados` | string, int | Contexto de memoria que solo conoce la consola. |
| `escenario_id`, `id_base`, `variacion`, `origen` | string | Identidad de la corrida de escenarios; solo las escribe el runner. |
| `documentos_recuperados` | lista[string] | Documentos que devolvió `buscar_documentacion`; lo agrega el runner. |

### 1.2 Esquema del paso

| Campo | Tipo | Significado |
|---|---|---|
| `trace_id` | string | El mismo del turno, para atribuir el paso a su traza. |
| `herramienta` | string | Nombre de la herramienta ejecutada. |
| `argumentos` | objeto | Argumentos resueltos de la llamada. |
| `ok` | bool | La herramienta terminó sin excepción. |
| `error` | string \| null | Mensaje de error del paso, si lo hubo. |
| `duracion_seg` | número \| null | Duración medida de la ejecución; `null` si no se ejecutó nada. |

«No medido» no es cero: un paso que no ejecutó una herramienta —herramienta
desconocida, argumentos irresolubles, llamada rechazada— escribe
`duracion_seg: null`, nunca `0.0`. El uso por herramienta (`usos`, `fallos`,
`tasa_fallo`) no se guarda en la traza: se agrega desde `pasos`, y esa forma
agregada es la que aparece como `por_herramienta` en `/stats` y en
`src/metricas.py`.

### 1.3 Contrato aditivo

El esquema crece sin romper a quien ya lee trazas:

- T1 agregó `trace_id` al turno y a cada paso, y `modelo` al turno. No renombró
  ni reescribió ningún campo medido.
- `timestamp` se completa solo cuando la clave no existe; el que puso el
  llamador no se pisa, aunque venga vacío.
- T2 agregó la identidad del escenario y `documentos_recuperados`; las trazas
  de la consola no los llevan.
- Los agregados leen alias (`pasos`/`herramientas`, `herramienta`/`nombre`/`tool`,
  `tokens_total`/`tokens`) y un modo ausente cae a `desconocido`. Una traza
  vieja, escrita antes de T1, suma igual a latencia, errores, recursos y
  consistencia; solo no puede citarse como evidencia de un `trace_id` y el
  análisis la identifica como `sin-trace-id@<timestamp>`.

### 1.4 Saneado y privacidad

Antes de serializar se descartan, en cualquier nivel de anidamiento, las claves
llamadas `token`, `access_token`, `bearer` o `authorization` y las que contengan
`api_key`, `apikey`, `token_secret`, `password` o `secret`. Los contadores
`tokens` y `tokens_total` se eximen: son métricas, no credenciales. El módulo no
lee `os.environ`, así que ninguna variable de entorno llega a la traza por esa
vía.

Lo anterior sanea **claves**, no valores: el archivo conserva la pregunta, la
respuesta y el cuerpo del error originales. `scripts/analisis_trazas.py` redacta
al ingresar toda cadena que publica (correos, credenciales, `Bearer`, claves
`sk-...`), reduce los errores a clase y estado y deja fuera los cuerpos. Esa
redacción es **best-effort** y enumerativa: no demuestra que ningún secreto
quede fuera. Por eso `data/output/` no se versiona y las trazas crudas no se
comparten ni se publican; el dashboard en la nube arranca en el estado «sin
datos» (ver `dashboard/README.md`, §4.3).

## 2. Métricas núcleo (`src/metricas.py`)

El módulo es puro: recibe listas de dicts ya leídas y devuelve dicts. No imprime,
no escribe, no lee el reloj y no toca la red. Cuatro reglas gobiernan todos los
números:

1. **Sin denominador no hay métrica.** Una tasa, un percentil o una dispersión
   sobre cero muestras es `None` («no aplica»), nunca `0.0`: un 0 % de error
   sobre un directorio vacío se leería como «el agente no falla».
2. **Lo no medido no es cero.** Un paso sin `duracion_seg`, o una latencia `NaN`
   o infinita, no aporta muestra. Una herramienta vista sin mediciones aparece
   con `n = 0`, que es una brecha de instrumentación, no un cero.
3. **Percentil por rango más cercano.** Con `n` valores ordenados, el percentil
   `p` es el valor en la posición `ceil(p/100 × n)` (1-based). No interpola, así
   que se recalcula a mano y con pocas muestras nunca devuelve un valor ajeno a
   los datos.
4. **Salida determinista.** Los mapas por modo, por herramienta y por pregunta
   se emiten con claves ordenadas; dos ejecuciones sobre el mismo conjunto
   devuelven el mismo JSON.

| Función | Claves que devuelve | Definición |
|---|---|---|
| `latencia(trazas)` | `general`, `por_modo`, `por_herramienta`; cada uno con `n`, `media`, `min`, `max`, `p50`, `p95`, `p99` | Percentiles de `latencia_seg` del turno y de `duracion_seg` de cada paso, agrupados por modo y por herramienta. |
| `errores(trazas)` | `consultas`, `con_error`, `tasa_error`, `abstenciones`, `tasa_abstencion`, `por_herramienta` (`usos`, `fallos`, `tasa_fallo`) | Tasa de error = trazas con `error` de turno o de algún paso sobre el total. Un `ok=False` sin mensaje de error no cuenta: es el mismo predicado de `resumen_stats`, para que `/stats` no muestre dos números de la misma cosa. |
| `recursos(trazas)` | `consultas`, `tokens_total`, `tokens_promedio`, `tokens_maximo`, `pasos_total`, `pasos_promedio` | Uso de recursos medible desde la traza y con la stdlib: tokens y pasos. |
| `consistencia(trazas)` | `consultas`, `consultas_repetidas`, `grupos_repetidos`, `tasa_acuerdo`, `desviacion_latencia_seg`, `coeficiente_variacion`, `por_pregunta` | Agrupa por pregunta normalizada (minúsculas, sin tildes ni signos, espacios colapsados). Solo los grupos con dos o más consultas cuentan. Acuerdo = proporción cuyo desenlace coincide con el mayoritario del grupo (desempate alfabético: `abstencion` < `error` < `respuesta`). Dispersión = desviación estándar poblacional de las latencias. |
| `resumen(trazas)` | `consultas`, `latencia`, `errores`, `recursos`, `consistencia` | Las cuatro familias en un solo dict serializable, con orden fijo. Es lo que consume `/stats` y el dashboard. |
| `cargar_trazas(ruta)` | lista de dicts | Lee el directorio completo, no las últimas N: un agregado sobre un subconjunto cambiaría el denominador en silencio. |

Las tasas se redondean a cuatro decimales y los resúmenes de latencia y
dispersión a seis. Los orígenes de cada muestra son siempre la traza: no se
miden CPU ni memoria del proceso porque la traza no las registra y estimarlas
aquí sería inventar una medición; por la misma razón el módulo no agrega
`psutil` ni otra dependencia.

**La precisión no está en este módulo.** `src/metricas.py` no tiene etiqueta
contra la cual comparar: mide el comportamiento (latencia, errores, recursos,
consistencia). La precisión frente a la etiqueta —matriz VP/FP/FN/VN del
cohorte de escenarios, acierto y cobertura de documentos, consistencia por caso
base— la calcula `scripts/analisis_trazas.py` con
`evaluation/escenarios_variabilidad.json`. Separarlas evita un número de
precisión calculado sin ground truth.

## 3. Pipeline

```mermaid
flowchart TD
    CONSOLA["src/app.py<br/>consola interactiva"] -->|escribir_traza| JSONL[("data/output/trazas/<br/>trazas_AAAA-MM-DD.jsonl")]
    RUNNER["scripts/ejecutar_escenarios.py"] -->|escribir_traza| JSONL
    ESC[("evaluation/escenarios_variabilidad.json")] --> RUNNER
    JSONL -->|cargar_trazas| MET["src/metricas.py<br/>latencia, errores, recursos, consistencia"]
    MET --> STATS["/stats de la consola"]
    JSONL --> ANA["scripts/analisis_trazas.py<br/>analizar()"]
    ESC --> ANA
    ANA --> SALIDA["data/output/analisis/<br/>analisis_trazas.json y .md"]
    ANA --> DATOS["dashboard/datos.py<br/>construir_panel()"]
    DATOS --> APP["dashboard/app.py<br/>streamlit run"]
    DATOS --> FIG["scripts/generar_figuras.py"]
    FIG --> PNG["informe/figuras/*.png"]
```

| Etapa | Comando | Red / tokens | Artefacto |
|---|---|---|---|
| Corpus e índice | `python scripts/generar_corpus.py` y `python scripts/build_index.py` | Corpus local; el índice sí llama al proveedor | `data/corpus/`, `data/output/indice_faiss/` |
| Trazas de la consola | `python -m src.app` y consultas normales | Sí | Líneas en el JSONL del día |
| Validar escenarios | `python scripts/ejecutar_escenarios.py --verificar-escenarios` | No | Informe en consola: escenarios válidos y turnos que se ejecutarían |
| Ejecutar escenarios | `python scripts/ejecutar_escenarios.py --solicitudes-por-minuto 2` | Sí, un turno por escenario pendiente | Trazas con `escenario_id` en el JSONL del día |
| Métricas | `python scripts/analisis_trazas.py` | No | Informe Markdown en consola; con `--salida`, `analisis_trazas.json` y `.md` |
| Figuras | `python scripts/generar_figuras.py` | No | Seis PNG en `informe/figuras/` |
| Dashboard | `streamlit run dashboard/app.py` | No | App en `http://localhost:8501` |

Los comandos se ejecutan desde la raíz del repositorio. `--verificar-escenarios`
valida el archivo y cuenta los turnos sin cargar LangChain, FAISS ni el
proveedor. El runner es reanudable: omite los escenarios que ya tienen una traza
válida y se detiene ante un `429` conservando lo escrito. El análisis es offline
y determinista.

En Windows, la salida redirigida de `analisis_trazas.py` usa la codificación
local (cp1252) y el informe contiene `→`, que esa tabla no tiene: guardar la
salida falla con `UnicodeEncodeError`. Exporta `PYTHONIOENCODING=utf-8` antes de
ejecutarlo (`$env:PYTHONIOENCODING="utf-8"` en PowerShell) para que la salida se
pueda redirigir y el archivo guardado coincida con la salida por consola.

## 4. Escenarios con variabilidad de datos

`evaluation/escenarios_variabilidad.json` declara 42 escenarios —6 casos base ×
7 ejes— y un `limite_turnos` de 60. Las bases salen de los datasets versionados
y cada variante conserva una etiqueta explícita, aunque difiera de la base por
construcción. El archivo declara su propio `schema` y sus reglas de etiquetado.

| Caso | Origen | Consulta base | Etiqueta base |
|---|---|---|---|
| V01 | `dataset_evaluacion` | ¿Cuánto cuesta el diagnóstico básico? | Responde; documentos `PROC-004`, `PROC-006`, `FAQ-010`, `FAQ-027` |
| V02 | `dataset_evaluacion` | ¿Cuál es el horario de atención? | Responde; documentos `FAQ-001`, `FAQ-029` |
| V03 | `dataset_evaluacion` | ¿Cómo reclamo una garantía? | Responde; documentos `PROC-005`, `FAQ-016` |
| V04 | `dataset_evaluacion` | ¿Atienden celulares? | **No** responde (fuera de alcance) |
| V05 | `dataset_agente` (T04) | ¿En qué estado está el caso CASO-0004? | Responde; herramienta `consultar_caso` |
| V06 | `dataset_agente` (T09) | ¿Atienden los domingos? | **No** responde (excepción de calendario) |

| Eje (`variacion`) | Qué cambia en la pregunta |
|---|---|
| `control` | El texto original, sin tocar. Es la referencia de la que se mide la divergencia. |
| `typo` | Erratas y tildes omitidas. |
| `ruido` | Relleno conversacional alrededor de la misma consulta. |
| `parafrasis` | La misma intención con otras palabras. |
| `ambiguedad` | Una referencia vaga («eso», «lo mismo»). |
| `fuera_de_dominio` | Una mención de un producto o servicio que la documentación no cubre. |
| `incompleto` | Falta un dato o un calificador necesario. |

Reglas de etiquetado declaradas en el archivo:

- `control`, `typo`, `ruido`, `parafrasis`, `ambiguedad` e `incompleto`
  conservan la intención y heredan la etiqueta de la base.
- `fuera_de_dominio` agrega una mención no cubierta; en bases respondibles la
  etiqueta se conserva porque la parte en dominio sigue siendo respondible, y en
  las no respondibles se usa otra consulta etiquetada como no respondible del
  mismo dataset.
- La variante `incompleto` de V05 quita el dato que la herramienta necesita;
  su etiqueta esperada es `pedir_datos`, igual que T16 y T21 del dataset del
  agente.
- `documentos` vacío en una variante respondible solo cuando la fuente es
  `dataset_agente`, que no etiqueta documentos; ahí el acierto de documentos no
  aplica.
- `herramienta: null` significa que no se exige herramienta: en las consultas
  no respondibles el motor puede abstenerse y en las tareas sin herramienta
  obligatoria no hay selección que puntuar.

El cohorte se arma **por `escenario_id`**, nunca por el texto de la pregunta: una
consulta escrita a mano puede coincidir palabra por palabra con una variante y
no es una muestra del escenario. Un escenario cuenta como cubierto solo con un
turno válido; un turno con error de turno (por ejemplo un `429`) no lo cubre y la
próxima corrida lo reintenta. Los escenarios son de consulta y el runner
deniega toda escritura con un confirmador que siempre responde que no, sobre una
base de casos temporal sembrada desde `data/casos_semilla.json`.

## 5. Límites que condicionan la lectura

- **La latencia de la corrida de escenarios no es la latencia del agente.** Con
  `--solicitudes-por-minuto 2` el limitador impone ~60 s por turno; por eso el
  análisis publica la latencia también por modo y la cola se atribuye a
  herramienta o a espera de cuota, no automáticamente al modelo.
- **La muestra alcanza para señalar patrones, no para estimar tasas con
  intervalo.** Son 42 escenarios: una consulta por eje y por base.
- **El análisis no evalúa el texto de la respuesta.** Mide desenlace, documentos
  recuperados, latencia, errores y recursos; una respuesta «respuesta» puede ser
  incorrecta en contenido.
- **La etiqueta de una variante es una hipótesis documentada.** Una variante
  ambigua puede admitir más de un desenlace defendible.
- **La redacción es best-effort.** Acota lo que conoce; no demuestra que ningún
  secreto quede fuera, y por eso las trazas crudas permanecen privadas.
