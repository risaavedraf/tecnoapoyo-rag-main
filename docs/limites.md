# Límites y riesgos

Documentación técnica detallada. El resumen está en el [README](../README.md).

## Límites y riesgos

- **La evaluación del agente ya está ejecutada** (`agente_20261110_081040.*`),
  con 23 tareas: sigue siendo una muestra, no una medición con intervalo de
  confianza. Los tests del agente prueban el ejecutor con modelos falsos; las
  corridas reales usan el proveedor configurado.
- **La comparación de modos no está ejecutada.** `scripts/comparar_modos.py`
  requiere red e índice construido, y no hay archivo
  `evaluation/results/comparacion_modos_*.json` en el repositorio. La
  comparación es una capacidad disponible, no un resultado medido.
- **`calcular_plazo` ignora los feriados.** Solo salta sábados y domingos. Un
  plazo comprometido puede caer en un feriado; el cálculo es determinista, pero
  no conoce el calendario legal chileno.
- **La memoria de largo plazo es léxica, no semántica.** Selecciona hechos por
  coincidencia de palabras normalizadas y cae a recencia cuando no hay
  coincidencias. Dos formas de decir lo mismo con vocabulario distinto no se
  relacionan.
- **El resumidor local es un respaldo.** Concatena y recorta; no condensa. Si el
  proveedor falla durante la estrategia `resumen`, el historial se conserva
  degradado y el contador `fallos` aumenta, pero la consola no lo muestra.
- **El umbral de abstención no está calibrado.** Depende del modelo de
  embeddings y en la corrida documentada no se activó. Cambiar
  `EMBEDDING_MODELO` obliga a reconstruir el índice y a revisar el umbral.
- **El índice queda atado al modelo de embeddings.** Construirlo y consultarlo
  con modelos distintos produce resultados sin sentido.
- **La clave del proveedor no tiene valor por defecto.** El endpoint y los
  modelos por defecto son los de Mistral, pero `LLM_API_KEY` debe definirse en
  `.env`: sin clave el cliente falla al construirse y el motor no arranca.
- **Costo y disponibilidad dependen del proveedor.** Las tarifas del evaluador
  son referencias configurables, no una factura. Las llamadas de chat y
  embeddings pueden fallar por cuota, red o timeout; el motor y el agente
  informan el error, pero no reintentan.
- **La persistencia de turnos requiere una sesión abierta.** Sin `/guardar` o
  `/cargar`, el historial vive solo en memoria y se pierde al cerrar el proceso.
- **Cada `/guardar` duplica el historial acumulado en una sesión nueva.** No
  actualiza la sesión anterior ni vacía el historial.
