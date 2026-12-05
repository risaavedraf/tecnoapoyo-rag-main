# Evidencia de pruebas — EP2 y EP3

Registro de la corrida de pruebas y de los artefactos de evaluación que citan
`informe/informe_tecnico_ep2.md`, `informe/hallazgos_trazabilidad.md` y
`README.md`, «EP3: observabilidad y dashboard».

## Corrida de pruebas

- **Fecha:** 2026-12-05.
- **Comando:** `python -m pytest -q`, ejecutado desde la raíz del repositorio.
- **Resultado (línea final, verbatim):**

```text
1202 passed, 1 skipped in 52.80s
```

- **Único test omitido:**

```text
SKIPPED [1] tests\test_credenciales.py:114: permisos POSIX
```

La omisión es del entorno, no del código: la validación de permisos POSIX no
aplica en Windows. No hay tests marcados `skip` por falta de dependencias en
esta corrida, porque `requirements-dashboard.txt` está instalado (matplotlib
3.11.1). En una instalación solo-agente, `tests/test_generar_figuras.py` se
salta con `pytest.importorskip` y la colección no falla.

La suite no llama al proveedor ni toca la red: los tests del agente y del
planificador inyectan un modelo falso y un motor falso (`tests/conftest.py`,
`ModeloFalso` y `MotorFalso`), y las pruebas de dashboard y figuras usan trazas
sintéticas en `tmp_path`.

Cortes de la rama `ep3-observabilidad`, misma suite: EP2 cerró con `929 passed,
1 skipped` (2026-11-14, ver «Corrida previa de la EP2»), T1 con `954 passed,
1 skipped` y T2 con `1120 passed, 1 skipped`. La línea de arriba es la corrida
vigente: la suite completa después de los cortes T3/T5 y de los arreglos del
módulo de trazas, que la ampliaron.

## Suites agregadas en la EP3

| Suite | Unidad que cubre | Tests |
|---|---|---:|
| `tests/test_metricas.py` | Percentiles, tasas de error y abstención, recursos, consistencia y el agregado `resumen`. | 16 |
| `tests/test_agente_observabilidad.py` | `trace_id` por turno propagado a los pasos y lectura de la traza con las métricas, de punta a punta y sin red. | 2 |
| `tests/test_analisis_trazas.py` | Escenarios etiquetados, cohorte por `escenario_id`, precisión, patrones, hallazgos, redacción y determinismo del análisis. | 127 |
| `tests/test_analisis_trazas_regresion.py` | Regresión de los hallazgos congelados de la revisión de T2b: redacción idempotente, citas sin el texto de la pregunta y `trace_id` inválido publicado como digest. | 41 |
| `tests/test_escenarios_variabilidad.py` | Validación del archivo de escenarios (42 = 6 × 7), reanudación del runner y parada por cuota. | 40 |
| `tests/test_dashboard_datos.py` | Capa de datos del dashboard: filtros, KPIs, matriz VP/FP/FN/VN, series y tablas. | 30 |
| `tests/test_generar_figuras.py` | Generador de figuras: nombres estables, PNG no vacíos y salida «sin datos». | 8 |

Comando y resultado observados (las seis suites del comando, juntas; la de regresión va en la corrida completa):

```bash
python -m pytest tests/test_metricas.py tests/test_agente_observabilidad.py \
  tests/test_analisis_trazas.py tests/test_escenarios_variabilidad.py \
  tests/test_dashboard_datos.py tests/test_generar_figuras.py -q
```

```text
223 passed in 4.91s
```

## Resultados observados de los comandos de la EP3

Todos son offline salvo donde se indica. Se ejecutaron desde la raíz del
repositorio sobre el corpus de trazas del entorno local
(`data/output/trazas/`, que no se versiona).

| Comando | Resultado observado |
|---|---|
| `python scripts/ejecutar_escenarios.py --verificar-escenarios` | Código 0. Línea: `[escenarios] 42 escenarios válidos en E:\Duoc\Ing IA\tecnoapoyo-rag-main\evaluation\escenarios_variabilidad.json; se ejecutarían 42 turnos.` |
| `PYTHONIOENCODING=utf-8 python scripts/analisis_trazas.py` | Código 0. Informe Markdown de 180 líneas: 91 trazas, 42 escenarios cubiertos, matriz 8/4/6/24 y 30 hallazgos priorizados. |
| `PYTHONIOENCODING=utf-8 python scripts/analisis_trazas.py --salida <directorio>` | Código 0. Escribe `analisis_trazas.json` (45.633 bytes) y `analisis_trazas.md` (20.220 bytes). |
| `python scripts/generar_figuras.py` | Código 0. Escribe las seis figuras en `informe/figuras/`: `latencia_distribucion.png` (59.884 bytes), `latencia_por_herramienta.png` (94.393), `tasa_fallos_por_herramienta.png` (86.824), `matriz_abstencion.png` (63.627), `consistencia_por_base.png` (75.226) y `hallazgos_top10.png` (100.320). |
| `python -m pytest -q` | `1202 passed, 1 skipped in 52.80s`. |

Encabezado del análisis que sostiene el 42/42 (verbatim de la corrida):

```text
- Trazas analizadas: **91** (45 etiquetadas, 46 sin escenario, 46 sin `trace_id`).
- Escenarios etiquetados: **42**, con al menos una traza válida **42**.
```

## Comprobaciones operativas

| Comprobación | Evidencia observada |
|---|---|
| Corrida de escenarios completa | 42 de 42 escenarios con al menos una traza válida, de 45 trazas con `escenario_id` (las 3 restantes son rechazos `429` reintentados; no cubren su escenario). Fuente: `scripts/analisis_trazas.py` e `informe/hallazgos_trazabilidad.md`, §1.2. |
| Reproducibilidad del análisis | Dos ejecuciones del mismo comando sobre el mismo corpus producen el mismo informe: `sha256` idéntico `e6f5ef2113d2e927a609d15ceb62466a0729448b5caa0a6ef5960e9bba41e3a7`. Con `--salida`, el par JSON/Markdown también es idéntico entre dos corridas (`analisis_trazas.json` = `d1d197db…5d6d`). |
| Determinismo de las figuras | La corrida a un directorio temporal produjo los mismos seis `sha256` que los PNG versionados y la corrida por defecto los reescribió sin cambios (`git status --short informe/figuras` vacío). |
| Codificación en Windows | Sin `PYTHONIOENCODING=utf-8`, redirigir `analisis_trazas.py` falla en cp1252: `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`. Con la variable exportada, la salida se guarda sin cambios y el archivo coincide con la salida por consola. Queda documentado en `README.md` y `docs/observabilidad.md`. |
| Dashboard sin corpus | La app y las figuras tratan el corpus vacío como «sin datos», no como cero: `tests/test_dashboard_datos.py` y `tests/test_generar_figuras.py` lo fijan. |

## Artefactos de la EP3

| Artefacto | Qué evidencia |
|---|---|
| `evaluation/escenarios_variabilidad.json` | 42 escenarios etiquetados: 6 casos base × 7 ejes, con `schema`, reglas de etiquetado y `limite_turnos: 60`. |
| `data/output/trazas/trazas_2026-12-04.jsonl` (local, no versionado) | Corrida de escenarios: 45 trazas, 42 turnos válidos y 3 rechazos `429` reintentados. |
| `scripts/analisis_trazas.py` (salida por consola) | Precisión, consistencia, latencia, errores, recursos, patrones y los 30 hallazgos priorizados con su `trace_id`. |
| `informe/hallazgos_trazabilidad.md` | Hallazgos de IL3.2 y su método, con las limitaciones declaradas. |
| `informe/figuras/*.png` | Seis figuras deterministas que el informe de T4 incrusta. |
| `docs/observabilidad.md` | Arquitectura: esquema de la traza, definiciones de las métricas, pipeline y diseño de escenarios. |

## Corrida previa de la EP2

Al cierre de la EP2 (2026-11-14), con el comando
`.venv/Scripts/python.exe -m pytest -q`, la línea final fue:

```text
929 passed, 1 skipped in 17.81s
```

`whitebox.md` registra `908 passed, 1 skipped` de una corrida anterior a esa.

## Artefactos de evaluación de la EP2

| Artefacto | Qué evidencia |
|---|---|
| `evaluation/results/evaluacion_2026-11-10_09-20-28.json` y `.txt` | Motor RAG sobre 41 consultas: exactitud 92,7 %, precisión 96,7 %, sensibilidad 93,5 %, especificidad 90,0 %, acierto @3 100,0 %, latencias y tokens. |
| `evaluation/results/agente_20261110_081040.md` y `.json` | Agente sobre 23 tareas en ambos modos: selección, argumentos, abstención, memoria, confirmación, plan válido, re-planes, tokens, latencia y costo; detalle de los pasos de T15. |
| `evaluation/dataset_evaluacion.json` | 41 consultas etiquetadas del motor RAG. |
| `evaluation/dataset_agente.json` | 23 tareas etiquetadas del agente. |

## Documentos de referencia citados

- `README.md`: comportamiento, contratos, resultados medidos y comandos de la EP3.
- `docs/observabilidad.md`: arquitectura de la observabilidad de la EP3.
- `dashboard/README.md`: requisitos, uso y despliegue del dashboard.
- `informe/hallazgos_trazabilidad.md`: análisis de trazas y hallazgos priorizados.
- `whitebox.md`: declaración de uso de IA, verificación y riesgos abiertos.
- `informe/informe_tecnico.md`: informe de la EP1 (motor RAG, migración y resultados).
