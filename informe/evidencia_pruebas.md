# Evidencia de pruebas — EP2

Registro de la corrida de pruebas y de los artefactos de evaluación que cita `informe/informe_tecnico_ep2.md`.

## Corrida de pruebas

- **Fecha:** 2026-11-14
- **Comando:** `.venv/Scripts/python.exe -m pytest -q`, ejecutado desde la raíz del repositorio.
- **Resultado (línea final, verbatim):**

```text
929 passed, 1 skipped in 17.81s
```

La suite no llama al proveedor: los tests del agente y del planificador inyectan un modelo falso y un motor falso (`README.md`, «Requisitos e instalación»).

`whitebox.md` registra `908 passed, 1 skipped` de una corrida anterior; la línea de arriba es la corrida vigente al 2026-11-14.

## Artefactos de evaluación citados por el informe

| Artefacto | Qué evidencia |
|---|---|
| `evaluation/results/evaluacion_2026-11-10_09-20-28.json` y `.txt` | Motor RAG sobre 41 consultas: exactitud 92,7 %, precisión 96,7 %, sensibilidad 93,5 %, especificidad 90,0 %, acierto @3 100,0 %, latencias y tokens. |
| `evaluation/results/agente_20261110_081040.md` y `.json` | Agente sobre 23 tareas en ambos modos: selección, argumentos, abstención, memoria, confirmación, plan válido, re-planes, tokens, latencia y costo; detalle de los pasos de T15. |
| `evaluation/dataset_evaluacion.json` | 41 consultas etiquetadas del motor RAG. |
| `evaluation/dataset_agente.json` | 23 tareas etiquetadas del agente. |

## Documentos de referencia citados

- `README.md`: comportamiento, contratos y resultados medidos.
- `whitebox.md`: declaración de uso de IA, verificación y riesgos abiertos.
- `informe/informe_tecnico.md`: informe de la EP1 (motor RAG, migración y resultados).
