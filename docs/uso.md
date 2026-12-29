# Uso: flujo de ejecución y consola

Documentación técnica detallada. El arranque corto está en el [README](../README.md).

## Flujo de ejecución

Ejecuta los pasos desde la raíz del proyecto y en este orden.

El corpus y el dataset ya están versionados en `data/corpus/` y
`evaluation/dataset_evaluacion.json`. El paso 1 los regenera; no hace falta
correrlo en un clon limpio si esos archivos están presentes. Antes del paso 2
hace falta `LLM_API_KEY` en `.env` (`python -m src.configurar_clave`).

1. Genera el corpus y el dataset de evaluación. Es local, sin llamadas al
   proveedor:

   ```bash
   python scripts/generar_corpus.py
   ```

   Salida esperada: 10 procedimientos, 30 FAQ y 41 consultas (31 respondibles y
   10 de abstención), además de `data/entidades.json`.

2. Construye el índice FAISS. Solicita embeddings y ejecuta una consulta de
   prueba al modelo de chat, así que puede generar cargos reales:

   ```bash
   python scripts/build_index.py
   ```

   El script compara las tres configuraciones de chunking de
   `config.CONFIGURACIONES_CHUNKING` (200/20, 350/50 y 500/75), escribe el
   reporte en `data/output/chunking_report.json` y elige la configuración cuya
   longitud media queda más cerca de su `chunk_size`. El índice y sus metadatos
   quedan en `data/output/`. En la ejecución documentada se generaron 78 chunks
   con 200 caracteres y overlap de 20. Reconstruye el índice si cambia
   `EMBEDDING_MODELO` o el corpus.

3. Inicia la consola. La invocación como módulo debe ejecutarse desde la raíz y
   requiere el índice del paso anterior; sin él, `python -m src.app` falla con
   un `FileNotFoundError` que indica ejecutar `build_index.py`:

   ```bash
   python -m src.app
   ```

4. Ejecuta la evaluación del motor RAG sobre las 41 consultas. Llama al
   proveedor y escribe resultados con fecha y hora en `evaluation/results/`
   como `.json` y `.txt`:

   ```bash
   python scripts/evaluate.py --pausa 30
   ```

   `--pausa` duerme esos segundos entre consultas. El proveedor limita las
   solicitudes por minuto y este dataset son 41 llamadas seguidas: sin pausa
   termina en `429` y una corrida con errores de tasa no es evidencia válida.
   Con `30` la corrida tarda unos 22 minutos y no toca el límite.

5. Opcional: compara los dos modos del agente con las mismas consultas. Requiere
   red e índice construido, y escribe
   `evaluation/results/comparacion_modos_<marca>.json`:

   ```bash
   python scripts/comparar_modos.py
   python scripts/comparar_modos.py "¿Cuánto demora el diagnóstico?"
   ```

   Sin argumentos usa cinco consultas por defecto. Las escrituras se rechazan
   con un confirmador que siempre responde que no, de modo que la comparación
   mide selección de herramientas y orquestación, no la confirmación humana.

## Consola interactiva

La consola responde a través del agente, mantiene el historial de la sesión y
escribe una traza por turno en `RUTA_TRAZAS`. Los comandos se reconocen sin
distinguir mayúsculas.

Mientras corre una consulta, la consola imprime una línea por paso ejecutado
(`→ herramienta | ok=sí|no`) y escribe la respuesta final a medida que el modelo
la produce, ya formateada como Markdown en el mismo bloque: al terminar no se
repite. `LLM_STREAM=0` desactiva el streaming y vuelve al panel único. En modo
planificado las líneas de paso se agrupan por plan, porque el planificador
ejecuta el plan completo antes de devolver el control.

La confirmación de una escritura es un menú: `↑`/`↓` para mover, `Enter` para
elegir y `Esc` para cancelar; la opción preseleccionada es **No, cancelar**, así
que un Enter accidental no escribe nada. Si la terminal no entrega teclas (por
ejemplo con la entrada redirigida), cae a una lista numerada donde `Enter`
también cancela.

| Comando | Acción |
|---|---|
| `/ayuda` | Muestra los comandos disponibles. |
| `/trazo on` | Muestra los pasos ejecutados, su estado y las fuentes documentales con su relevancia. |
| `/trazo off` | Oculta la traza de pasos y fuentes. |
| `/plan` | Muestra el plan validado como card: pasos, argumentos y criterios. |
| `/plan json` | Muestra el JSON crudo del plan, para copiar. |
| `/plan on` | Muestra el plan al final de cada turno planificado. |
| `/plan off` | Deja de mostrarlo automáticamente. |
| `/modo` | Muestra el modo actual (`reactivo` o `planificado`). |
| `/modo reactivo` | Cambia al bucle reactivo para las siguientes consultas. |
| `/modo planificado` | Cambia al modo con plan y re-planificación. |
| `/cliente` | Muestra el cliente seleccionado para la sesión, o avisa que no hay ninguno. |
| `/cliente <nombre>` | Selecciona el nombre usado para filtrar los casos de la consola. Acepta nombres con espacios; no verifica la identidad. |
| `/cliente borrar` | Quita el cliente seleccionado. Sin cliente, las consultas de casos solicitan seleccionar uno. |
| `/guardar` | Abre una sesión nueva en `memoria.db` y escribe los turnos acumulados del motor (pregunta y respuesta de cada consulta). No acepta argumentos. |
| `/sesiones` | Lista las últimas 20 sesiones guardadas con su identificador y fecha de creación. |
| `/cargar <id>` | Restaura los turnos de una sesión en la memoria de corto plazo y la deja activa. Si no existe, no altera la memoria actual. |
| `/memoria` | Lista los hechos recordados del usuario con su fecha de actualización. |
| `/memoria borrar <clave>` | Borra un hecho recordado. Informa si la clave no existía. |
| `/trazas` | Muestra las últimas 10 trazas del día con hora, modo, cantidad de pasos, tokens, abstención y error. |
| `/stats` | Resume las trazas persistidas: consultas, abstenciones, pasos totales, distribución de herramientas y de modos. |
| `/salir` | Termina la aplicación. También acepta `/exit` y `/quit`. |

Cada `/guardar` crea una sesión nueva con el historial acumulado hasta ese
momento; no vacía el historial ni actualiza una sesión anterior.

`/modo` cambia `config.AGENTE_MODO` en memoria y el agente se reconstruye en la
siguiente consulta. El cambio no se persiste en `.env`: al reiniciar, vuelve al
valor de `AGENTE_MODO`.

`/cliente` fija el cliente de la sesión. El agente se reutiliza: las tools y el
propio agente leen el cliente con el mismo lector en vivo en cada turno, así que
el cambio de alcance no exige reconstruirlos. El valor vive solo en la sesión
(`config.CLIENTE_ACTUAL` en memoria) y no se escribe en `.env`.

El agente también puede identificar al cliente en la conversación con la tool
`identificar_cliente`, disponible solo en la consola: si el usuario declara su
nombre, la sesión queda atada a él sin escribir el comando. Las tools leen el
cliente en vivo, así que el mismo plan ya puede listar sus casos; si el nombre
no tiene casos, la tool no cambia el alcance y explica el motivo.

Con alcance de sesión, el listado y las operaciones sobre un caso por su ID se
limitan al nombre seleccionado. Sin cliente seleccionado, solicitan
`/cliente <nombre>`. Los scripts (`evaluar_agente.py`, `demo_agente.py`,
`comparar_modos.py`) usan alcance global y siguen viendo el dominio completo.

**Límite de privacidad:** `/cliente` y la tool `identificar_cliente` son un
filtro declarado por la persona que usa la consola, no un inicio de sesión ni
una verificación de identidad: se puede seleccionar otro nombre. Además, la
memoria, el historial y las sesiones guardadas no quedan aislados por cliente.
No uses este mecanismo como control de acceso ni con datos reales de varios
clientes sin autenticación y aislamiento adicionales.

Para una prueba rápida dentro del alcance documentado, consulta `¿Cuánto cuesta
el diagnóstico básico?`. Como prueba fuera de alcance, usa `¿Cuál es el estado
de mi orden de servicio 4590?`: la aplicación no consulta estados de órdenes y
el asistente debe abstenerse.
