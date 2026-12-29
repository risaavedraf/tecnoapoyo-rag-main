# Arquitectura del asistente TecnoApoyo

Documentación técnica detallada. El resumen está en el [README](../README.md).

Proyecto del curso ISY0101 - Ingeniería de Soluciones con IA. TecnoApoyo es una
pyme ficticia de reparación de computadores en Santiago. El sistema responde
consultas de clientes a partir de la documentación oficial de la empresa
(procedimientos y preguntas frecuentes), se abstiene cuando no hay evidencia y,
desde RA2, opera como un agente con herramientas de consulta, escritura y
razonamiento, memoria de corto y largo plazo, y un modo de planificación
explícita con re-planificación acotada.

El motor de recuperación usa LangChain y FAISS sobre un endpoint compatible con
OpenAI. La configuración documentada apunta a la API de Mistral con
`ministral-8b-latest` para chat y `mistral-embed` para embeddings, y esos son
también los valores por defecto del código; el proveedor, el endpoint y los
modelos se pueden cambiar por variables de entorno. La clave (`LLM_API_KEY`) no
tiene valor por defecto: debe definirse en `.env`.

Los informes del proyecto son
[`informe/informe_tecnico.md`](../informe/informe_tecnico.md) (Evaluación Parcial 1,
asistente RAG),
[`informe/informe_tecnico_ep2.md`](../informe/informe_tecnico_ep2.md) (Evaluación Parcial 2,
agente, memoria y planificación),
[`informe/informe_tecnico_ep3.md`](../informe/informe_tecnico_ep3.md) (Evaluación Parcial 3,
observabilidad) y
[`informe/informe_tecnico_eft.md`](../informe/informe_tecnico_eft.md) (evaluación final
transversal).

## Qué es el proyecto

Un asistente de atención al cliente que combina un motor RAG con un agente
basado en *function calling*. El agente decide qué herramienta usar en cada
paso, puede consultar la documentación y los casos de soporte, calcular plazos
en días hábiles y proponer escrituras sobre los casos. Toda escritura sobre
casos requiere confirmación humana explícita en la consola; sin confirmación no
se modifica nada.

## Arquitectura

```mermaid
flowchart TD
    U[Persona en la consola] --> APP["src/app.py<br/>consola rich, comandos y menú de confirmación"]
    APP --> AG["src/agente.py<br/>AgenteTecnoApoyo: bucle de herramientas o modo planificado"]
    AG --> PLAN["src/planificador.py<br/>plan JSON, validación, ejecución y re-plan"]
    AG --> HERR["src/herramientas.py<br/>tools de consulta, escritura y razonamiento"]
    AG --> MEM["src/memoria.py<br/>corto plazo y largo plazo"]
    PLAN --> HERR
    HERR --> RAG["src/rag.py<br/>RAGEngine: FAISS, abstención y trazabilidad"]
    HERR --> CASOS["src/casos.py<br/>RepositorioCasos"]
    MEM --> SQLMEM[("SQLite<br/>data/output/memoria.db")]
    CASOS --> SQLCAS[("SQLite<br/>data/output/casos.db")]
    RAG --> PROV["Proveedor compatible con OpenAI<br/>chat y embeddings"]
    AG --> PROV
    PLAN --> PROV
```

La consola construye un `RAGEngine`, una `Memoria` y, en la primera consulta,
un `AgenteTecnoApoyo` con las herramientas ya cableadas al repositorio de casos
y al motor RAG. El agente no reemplaza al motor: lo expone como la herramienta
`buscar_documentacion`, de modo que el umbral de abstención y la recuperación
siguen siendo los del motor.

## Responsabilidades por módulo

| Módulo | Responsabilidad |
|---|---|
| `src/config.py` | Configuración central: rutas, proveedor y modelos, chunking, recuperación y variables de la capa de agentes. Resuelve rutas relativas contra la raíz y marca los valores inválidos que caen al default. |
| `src/rag.py` | `RAGEngine`: carga el índice FAISS, recupera fragmentos con score, arma el prompt fundamentado, decide la abstención por umbral o por respuesta del modelo, y devuelve documentos, latencia, tokens y error del proveedor. |
| `src/herramientas.py` | Contrato `ResultadoHerramienta`, funciones puras y tools registradas para el modelo, inyección del `Confirmador` y cálculo determinista de plazos en días hábiles. |
| `src/casos.py` | `RepositorioCasos` sobre SQLite: casos y notas, allowlist de estados y prioridades, ids secuenciales estables, siembra idempotente y `ErrorCaso`. |
| `src/agente.py` | `AgenteTecnoApoyo`: bucle de *tool calling* con tope de pasos, guard duro de abstención, integración con memoria, despacho al modo planificado y síntesis final sobre las salidas de las herramientas. |
| `src/memoria.py` | `MemoriaCortoPlazo` (buffer, ventana y resumen), `MemoriaLargoPlazo` (hechos, sesiones y turnos en SQLite), fachada `Memoria` y resumidor LLM con respaldo local. |
| `src/planificador.py` | Contrato `Plan`/`PasoPlan`, `validar_plan`, `EjecutorPlan`, `OrquestadorPlanificado` y `ErrorPlan` con códigos estables. |
| `src/observabilidad.py` | Traza por turno en JSONL con un archivo por día, saneado de claves sensibles, lectura tolerante, agregados para `/stats` y extracción de fuentes documentales. |
| `src/app.py` | Consola interactiva: comandos, confirmación de escrituras, traza por turno, fuentes documentales, estadísticas y gestión de sesiones guardadas. |
| `scripts/build_index.py` | Carga el corpus, compara configuraciones de chunking, genera embeddings y construye el índice FAISS con metadatos. |
| `scripts/generar_corpus.py` | Genera el corpus local y el dataset de evaluación sin llamar al proveedor. |
| `scripts/evaluate.py` | Evalúa el motor RAG sobre el dataset, calcula métricas, latencias y costo estimado. |
| `scripts/comparar_modos.py` | Ejecuta las mismas consultas en modo reactivo y planificado y guarda la comparación en `evaluation/results/`. |

## Estructura del proyecto

```text
.
├── data/
│   ├── corpus/
│   │   ├── procedimientos/       # 10 procedimientos en Markdown
│   │   └── faq/                  # 30 preguntas frecuentes en Markdown
│   ├── casos_semilla.json        # 10 casos de soporte versionados
│   ├── entidades.json            # entidades del negocio
│   └── output/                   # índice FAISS, bases SQLite, reportes y sesiones
├── evaluation/
│   ├── dataset_evaluacion.json   # consultas y documentos esperados
│   ├── escenarios_variabilidad.json  # 42 escenarios: 6 bases × 7 ejes
│   └── results/                  # resultados JSON/TXT por ejecución
├── scripts/
│   ├── generar_corpus.py         # corpus y dataset
│   ├── build_index.py            # chunking, embeddings e índice FAISS
│   ├── evaluate.py               # métricas del motor RAG y costos estimados
│   ├── comparar_modos.py         # reactivo vs. planificado
│   ├── evaluar_agente.py         # métricas del agente: herramienta, abstención y escritura
│   ├── demo_agente.py            # demo: resuelve, escribe y verifica el efecto
│   ├── ejecutar_escenarios.py    # agente real sobre los escenarios de variabilidad
│   ├── analisis_trazas.py        # precisión, patrones y hallazgos sobre las trazas
│   └── generar_figuras.py        # figuras PNG del informe desde dashboard/datos.py
├── src/
│   ├── arranque.py               # UTF-8 de consola y arranque sin clave
│   ├── capacidades.py            # capacidades declaradas y respuesta sin modelo
│   ├── config.py                 # configuración central
│   ├── configurar_clave.py       # setup: guarda la clave en .env
│   ├── credenciales.py           # escritura y validación de la clave
│   ├── persistencia.py           # infraestructura SQLite compartida
│   ├── rag.py                    # motor RAG, abstención y trazabilidad
│   ├── herramientas.py           # tools y contratos
│   ├── casos.py                  # repositorio SQLite de casos
│   ├── memoria.py                # memoria de corto y largo plazo
│   ├── planificador.py           # plan, validación, ejecución y re-plan
│   ├── puente_escritura.py       # datos del pedido de caso y preguntas
│   ├── observabilidad.py         # trazas JSONL, saneado y agregados
│   ├── metricas.py               # percentiles, tasas, recursos y consistencia
│   ├── agente.py                 # bucle reactivo y modo planificado
│   ├── app.py                    # interfaz de consola
│   ├── seleccion.py              # menú de selección con flechas
│   └── texto.py                  # plegado de tildes compartido
├── tests/                        # suite sin red
├── dashboard/                    # app Streamlit y capa de datos (ver dashboard/README.md)
├── docs/                         # documentación técnica del sistema
├── informe/                      # memoria técnica, hallazgos y figuras del proyecto
├── notebooks/                    # notebooks Colab de EP1, EP2 y EP3
├── .env.example                  # plantilla de variables de entorno
├── pyproject.toml                # configuración de ruff (solo errores reales)
├── requirements.txt
├── requirements-dashboard.txt    # dependencias del dashboard y de las figuras
├── requirements-dev.txt
└── whitebox.md                   # declaración de uso de IA en el desarrollo
```
