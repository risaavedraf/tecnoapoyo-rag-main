# Instalación y configuración

Documentación técnica detallada. Los pasos cortos para ejecutar el sistema están en el [README](../README.md).

## Requisitos e instalación

- Python 3.10 o superior. El dashboard se verificó con Python 3.11
  (`dashboard/README.md`); `pyproject.toml` apunta ruff a `py311`.
- Acceso de red y una clave válida del proveedor para construir el índice, usar
  la consola, ejecutar la evaluación y comparar modos. La generación del corpus
  es local y no llama al proveedor.
- Los comandos de esta guía funcionan en cualquier shell con el entorno virtual
  activado. En Windows también sirven en PowerShell.

Clona el repositorio con Git y entra en la carpeta del proyecto. Los comandos
siguientes se ejecutan desde ahí:

```bash
git clone https://github.com/risaavedraf/tecnoapoyo-rag-main.git
cd tecnoapoyo-rag-main
python --version
python -m venv .venv
```

Activa el entorno virtual:

```bash
# Linux o macOS
source .venv/bin/activate

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
```

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt   # solo para ejecutar las pruebas
python -m src.configurar_clave                  # guarda LLM_API_KEY en .env
```

Si el entorno virtual ya existe con otro nombre, reemplaza `.venv` en la ruta
de activación por el nombre real de la carpeta. Por ejemplo, en PowerShell con
un entorno llamado `venv`, usa `.\venv\Scripts\Activate.ps1`. En Linux o macOS,
`source venv/bin/activate`.

Si `.env` no existe, `python -m src.configurar_clave` parte de `.env.example`.
El corpus ya está versionado en `data/corpus/`. El índice FAISS vive en
`data/output/`, que no se versiona: hay que construirlo con
`python scripts/build_index.py` antes de abrir la consola.

Las pruebas se ejecutan desde la raíz del proyecto:

```bash
python -m pytest -q
```

El lint cubre solo los errores reales de Python —nombres indefinidos, imports y
variables muertas, f-strings sin placeholders— y se ejecuta desde la raíz:

```bash
ruff check
```

La configuración vive en `pyproject.toml`. Las reglas de estilo quedan fuera a
propósito: el proyecto no eligió una política de estilo y una lista larga de
advertencias cosméticas termina enseñando a ignorar las que importan.

La suite no llama al proveedor: el modelo y el motor se inyectan como dobles en
los tests del agente y del planificador.

## Configuración

`src/config.py` carga `RAIZ/.env` con `python-dotenv` si el archivo existe. Un
valor no definido toma el default de la tabla; una ruta relativa se resuelve
contra la raíz del proyecto, no contra el directorio de trabajo.

El archivo `.env.example` del repositorio ya incluye las variables de la
capa de agentes, pero no todas las de esta sección; esta tabla sigue siendo
la fuente de verdad de las variables y de sus valores por defecto.

### Proveedor y recuperación

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `LLM_BASE_URL` | `https://api.mistral.ai/v1` | Endpoint compatible con OpenAI para chat y embeddings. |
| `LLM_API_KEY` | vacío | Clave del endpoint. Obligatoria: sin ella el cliente no se construye. |
| `LLM_MODELO` | vacío: usa `LLM_MODEL`; si tampoco está, `ministral-8b-latest` | Modelo de chat del motor RAG y de la síntesis. |
| `LLM_MODEL` | `ministral-8b-latest` (solo si `LLM_MODELO` está vacío) | Nombre alternativo del modelo de chat, por compatibilidad con el material del curso. |
| `EMBEDDING_MODELO` | `mistral-embed` | Modelo de embeddings. El índice queda atado a este valor: si cambia, hay que reconstruirlo. |
| `TEMPERATURA` | `0.1` | Temperatura del chat. |
| `LLM_TIMEOUT_SEG` | `60` | Tope de espera de una llamada al proveedor, en segundos. Sin él el cliente hereda el default del proveedor (600 s) y una consulta queda minutos en silencio. |
| `LLM_MAX_REINTENTOS` | `1` | Reintentos del cliente ante 429/5xx/timeout. Un valor negativo se acota a 0. |
| `LLM_STREAM` | `1` | Respuesta en streaming por la consola. Solo `0`, `false`, `no` u `off` lo desactivan y vuelven al panel único. |
| `TOP_K` | `3` | Cantidad de fragmentos que recupera el motor RAG. |
| `UMBRAL_ABSTENCION` | `0.45` | Similitud mínima para intentar responder. Debe recalibrarse si cambia el modelo de embeddings. |

`LLM_MODEL_SMALL` no se lee en el código. `OPENAI_API_KEY` tampoco: el runtime
usa `LLM_BASE_URL` y `LLM_API_KEY`. Las variables `LANGCHAIN_TRACING_V2`,
`LANGCHAIN_API_KEY` y `LANGCHAIN_PROJECT` las consume LangSmith cuando la
librería está instalada y el trazado está activo; el proyecto no las lee
directamente.

### Clave del proveedor desde la consola

Con `LLM_API_KEY` vacía la app no arranca: `src/app.py` corta el arranque con
una instrucción, no con el traceback de `OpenAIError`. Para guardarla en `.env`:

```
python -m src.configurar_clave
```

El comando la pide con `getpass` (no se muestra y no queda en el historial de
la shell), la valida contra `GET {LLM_BASE_URL}/models` —sin consumir tokens— y
escribe **solo** la línea `LLM_API_KEY=` en `.env`, conservando el resto del
archivo. Un 401/403 no se guarda; un fallo de red se guarda con advertencia,
para poder configurar sin conexión. Nunca acepta la clave como argumento: un
`--clave VALOR` quedaría en el historial de la shell y en la lista de procesos.

`load_dotenv` no sobrescribe una variable ya presente en el entorno: si
`LLM_API_KEY` está exportada en la shell, esa gana sobre `.env`, y el comando lo
advierte al guardar.

### Capa de agentes, memoria y planificación

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `AGENTE_MAX_PASOS` | `6` | Tope de iteraciones del bucle reactivo. Es independiente de `PLAN_MAX_PASOS`, que gobierna el plan. Un valor menor que 1 se eleva a 1. |
| `AGENTE_MODELO` | vacío: usa `LLM_MODELO` | Modelo que decide las llamadas a herramientas. |
| `PLAN_MODELO` | vacío: usa `AGENTE_MODELO` | Modelo que produce el plan en modo planificado. |
| `MEMORIA_ESTRATEGIA` | `ventana` | Estrategia de corto plazo: `buffer`, `ventana` o `resumen`. Un valor no reconocido cae a `ventana`. |
| `MEMORIA_VENTANA` | `6` | Turnos conservados por la estrategia de ventana. Un valor menor que 1 se eleva a 1. |
| `MEMORIA_RESUMIDOR` | `llm` | Resumidor de la estrategia `resumen`: `llm` (con respaldo local) o `local` (sin red). Un valor no reconocido cae a `llm`. |
| `AGENTE_MODO` | `planificado` | Modo inicial: `reactivo` o `planificado`. Un valor no reconocido cae a `planificado`. |
| `PLAN_MAX_PASOS` | `6` | Tope de pasos de un plan y presupuesto global por consulta en modo planificado. Es independiente de `AGENTE_MAX_PASOS`, que gobierna el bucle reactivo. |
| `PLAN_MAX_REPLANES` | `1` | Re-planificaciones permitidas por consulta. `0` desactiva el re-plan. |
| `RUTA_CASOS` | `data/output/casos.db` | Base SQLite de casos de soporte. |
| `RUTA_MEMORIA` | `data/output/memoria.db` | Base SQLite de hechos y sesiones. |
| `RUTA_TRAZAS` | `data/output/trazas` | Directorio de trazas: un archivo JSONL por día (`trazas_AAAA-MM-DD.jsonl`). |

### Evaluación

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `TARIFA_IN_CLP` | `145` | CLP por millón de tokens de entrada, usados por `scripts/evaluate.py` para el costo estimado. |
| `TARIFA_OUT_CLP` | `580` | CLP por millón de tokens de salida. |

No son tarifas verificadas del proveedor: son referencias configurables. Antes
de interpretar el costo como representativo, define ambas con las tarifas
vigentes.

Rutas fijas, no configurables por entorno: `data/corpus/`,
`evaluation/dataset_evaluacion.json`, `evaluation/results/`,
`data/output/indice_faiss/`, `data/output/documentos.json` y la semilla de casos
`data/casos_semilla.json`.
