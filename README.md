# Asistente documental y agente de soporte de TecnoApoyo

Asistente de atención al cliente para **TecnoApoyo**, una pyme ficticia de
reparación de computadores en Santiago. Responde con la documentación oficial
de la empresa (10 procedimientos y 30 preguntas frecuentes), **se abstiene**
cuando no hay evidencia y opera como un **agente** con herramientas de
consulta, escritura y razonamiento, memoria de corto y largo plazo, y un modo
de planificación con re-planificación acotada.

Cualquier escritura sobre casos de soporte pide **confirmación humana**. Sin
esa confirmación no se modifica nada.

Proyecto del curso ISY0101 - Ingeniería de Soluciones con IA.

## Qué hace

- Recupera fragmentos del corpus con RAG y redacta la respuesta sobre esa
  evidencia.
- Elige herramientas: buscar documentación, consultar o listar casos, calcular
  plazos en días hábiles, pedir un dato faltante y proponer escrituras.
- Mantiene memoria de la conversación y hechos persistidos en SQLite.
- Deja una traza JSONL por turno y publica métricas en un dashboard Streamlit.

Detalle de arquitectura: [docs/arquitectura.md](docs/arquitectura.md).
Capacidades del agente: [docs/agente.md](docs/agente.md).

## Stack

| Pieza | Tecnología |
|---|---|
| Lenguaje | Python (la guía documenta 3.10 o superior; el dashboard se verificó con 3.11) |
| Orquestación RAG y agente | LangChain, *function calling* |
| Índice vectorial | FAISS (`faiss-cpu`) |
| Modelos por defecto | `ministral-8b-latest` (chat) y `mistral-embed` (embeddings) |
| Proveedor por defecto | API de Mistral, endpoint compatible con OpenAI (`https://api.mistral.ai/v1`) |
| Persistencia | SQLite (casos y memoria) y JSONL (trazas) |
| Consola | `rich` |
| Dashboard | Streamlit, Plotly, pandas |
| Pruebas | `pytest` (sin red ni proveedor) y `ruff` |

El proveedor, el endpoint y los modelos se cambian por variables de entorno.
La clave `LLM_API_KEY` no tiene valor por defecto: hay que definirla en `.env`.

## Resultados clave

Cifras medidas en este repositorio. Cada bloque indica qué se evaluó y dónde
está el artefacto.

### Motor RAG — 41 consultas (10 de noviembre de 2026)

`scripts/evaluate.py` mide el motor RAG, no al agente. Dataset:
[`evaluation/dataset_evaluacion.json`](evaluation/dataset_evaluacion.json)
(41 consultas: 31 respondibles y 10 de abstención). Corrida con
`ministral-8b-latest`, `mistral-embed`, 40 documentos, `TOP_K=3` y chunking
200/20 (78 chunks).

| Métrica | Resultado |
|---|---:|
| Exactitud | **92.7%** |
| Precisión | 96.7% |
| Recall | 93.5% |
| Especificidad | 90.0% |
| Hit rate @3 | 100.0% (31 de 31 respondibles) |
| Matriz | TP=29 · TN=9 · FP=1 · FN=2 |
| Errores del proveedor | 0 |
| Latencia promedio / máxima | 3.25 s / 12.84 s |

Evidencia:
[JSON](evaluation/results/evaluacion_2026-11-10_09-20-28.json) y
[resumen TXT](evaluation/results/evaluacion_2026-11-10_09-20-28.txt).
La misma matriz y la misma exactitud aparecen en
[`evaluacion_2026-11-09_20-40-09.txt`](evaluation/results/evaluacion_2026-11-09_20-40-09.txt).

`evaluation/results/evaluacion_final.txt` es una corrida anterior (23 de
septiembre de 2026, `llama3.2:3b` / `nomic-embed-text`, exactitud 87.8%). La
cifra vigente del motor RAG es la de 92.7% sobre 41 consultas.

### Agente — 23 tareas (10 de noviembre de 2026)

[`evaluation/results/agente_20261110_081040.md`](evaluation/results/agente_20261110_081040.md),
modelo `ministral-8b-latest`, 23 tareas por modo, 0 errores del proveedor.

| Métrica | Reactivo | Planificado |
|---|---:|---:|
| Tareas cumplidas | 23 de 23 | 20 de 23 |
| Selección de herramienta | 100.0% | 91.3% |
| Abstención correcta | 100.0% | 95.7% |
| Confirmación de escritura | 100.0% | 100.0% |
| Planes válidos | n/a | 100.0% |

El modo planificado falló T07 (no se abstuvo en `¿Reparan tablets?`), T19
(planificó una escritura para una pregunta de estado) y T21 (propuso
`crear_caso` en vez de pedir el dato faltante). El detalle, las corridas
anteriores y las métricas están en [docs/evaluacion.md](docs/evaluacion.md).

### Variabilidad de datos — 42 escenarios

Sobre 42 escenarios (6 casos base × 7 ejes), el análisis publicado en
[`informe/hallazgos_trazabilidad.md`](informe/hallazgos_trazabilidad.md)
reporta exactitud 76.19% de desenlace frente a la etiqueta. Las variantes de
control, errata y ruido aciertan 6 de 6; las de fuera de dominio aciertan 1 de 6.

Estas muestras son pequeñas y describen las corridas versionadas.

## Cómo ejecutarlo

Desde la raíz del repositorio. Hace falta red y una clave del proveedor para
construir el índice y usar la consola. El corpus ya está en `data/corpus/`;
`python scripts/generar_corpus.py` lo regenera en local, sin llamar al
proveedor.

```bash
git clone https://github.com/risaavedraf/tecnoapoyo-rag-main.git
cd tecnoapoyo-rag-main
python --version
python -m venv .venv
```

Activa el entorno:

```bash
# Linux o macOS
source .venv/bin/activate

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
```

Instala, guarda la clave, construye el índice y abre la consola:

```bash
python -m pip install -r requirements.txt
python -m src.configurar_clave
python scripts/build_index.py
python -m src.app
```

`python -m src.configurar_clave` pide la clave con `getpass`, la valida contra
el endpoint y escribe `LLM_API_KEY` en `.env`. Si `.env` no existe, parte de
[`.env.example`](.env.example). Sin clave, `python -m src.app` se detiene e
indica ese comando. Sin índice, indica ejecutar `python scripts/build_index.py`.
`data/output/` no se versiona: el índice se reconstruye en cada clon.

Prueba dentro de alcance: `¿Cuánto cuesta el diagnóstico básico?`. Prueba de
abstención: `¿Cuál es el estado de mi orden de servicio 4590?`.

Pasos siguientes, evaluación y dashboard:
[docs/uso.md](docs/uso.md),
[docs/configuracion.md](docs/configuracion.md),
[docs/observabilidad-dashboard.md](docs/observabilidad-dashboard.md).

### Pruebas y lint

La suite no llama al proveedor.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check
```

`tests/test_generar_figuras.py` se omite si no están instaladas las
dependencias de [requirements-dashboard.txt](requirements-dashboard.txt).
La evidencia de una corrida de la suite está en
[informe/evidencia_pruebas.md](informe/evidencia_pruebas.md)
(1202 passed, 1 skipped el 5 de diciembre de 2026).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/README.md](docs/README.md) | Índice de la documentación técnica |
| [docs/arquitectura.md](docs/arquitectura.md) | Qué es el sistema, diagrama y módulos |
| [docs/configuracion.md](docs/configuracion.md) | Instalación completa y variables de entorno |
| [docs/uso.md](docs/uso.md) | Flujo de ejecución y comandos de la consola |
| [docs/agente.md](docs/agente.md) | Herramientas, memoria, modos, planificación y contratos |
| [docs/evaluacion.md](docs/evaluacion.md) | Datasets, métricas y resultados medidos |
| [docs/observabilidad.md](docs/observabilidad.md) | Trazas, métricas y diseño de escenarios |
| [docs/observabilidad-dashboard.md](docs/observabilidad-dashboard.md) | Uso de observabilidad, EP3 y dashboard |
| [docs/limites.md](docs/limites.md) | Límites y riesgos |
| [docs/curso.md](docs/curso.md) | Notebooks, informes e indicadores del curso |
| [dashboard/README.md](dashboard/README.md) | Dashboard Streamlit |
| [whitebox.md](whitebox.md) | Declaración de uso de IA en el desarrollo |

## Límites que conviene conocer

- La evaluación del agente (23 tareas) y la del motor RAG (41 consultas) son
  muestras acotadas.
- `scripts/comparar_modos.py` está disponible; no hay
  `evaluation/results/comparacion_modos_*.json` versionado.
- `/cliente` filtra por el nombre declarado en la consola: no es autenticación.
- `calcular_plazo` salta sábados y domingos; no modela feriados.
- El umbral de abstención (`UMBRAL_ABSTENCION=0.45`) no se activó en la corrida
  documentada del motor RAG.

Lista completa: [docs/limites.md](docs/limites.md).

## Estructura del proyecto

```text
.
├── data/                  # corpus (10 procedimientos + 30 FAQ), semilla de casos
├── evaluation/            # datasets y resultados de evaluación
├── scripts/               # corpus, índice, evaluación, escenarios y figuras
├── src/                   # motor RAG, agente, memoria, consola y observabilidad
├── tests/                 # suite sin red
├── dashboard/             # app Streamlit
├── docs/                  # documentación técnica
├── informe/               # informes, hallazgos y figuras
├── notebooks/             # notebooks Colab de EP1, EP2 y EP3
├── requirements.txt
├── requirements-dev.txt
├── requirements-dashboard.txt
└── whitebox.md
```

El árbol completo de módulos está al final de
[docs/arquitectura.md](docs/arquitectura.md).
