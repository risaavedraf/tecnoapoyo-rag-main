# Bocetos de diseño

Wireframes de baja fidelidad: la consola y el flujo de una consulta que el proyecto **ya
tiene**, más la vista de evaluación y comparación de modos, que hoy se lee en artefactos y
en la salida de los scripts y que el boceto 03 ordena en una sola página. No son prototipos
de una interfaz futura ni capturas de la aplicación: son bocetos para documentar el diseño
con cajas, etiquetas y las cadenas reales del producto.

| Archivo | Lienzo | Tamaño | Qué muestra |
|---|---|---|---|
| `01-consola-sesion.html` / `.png` | 1200×800 CSS, escala 2 → 2400×1600 px | 332 483 B | Sesión de consola: arranque, turno, pasos, plan, respuesta, pie de métricas y confirmación de escritura |
| `02-flujo-consulta.html` / `.png` | 1200×800 CSS, escala 2 → 2400×1600 px | 245 103 B | Una consulta completa: pregunta → recuperación y tool → respuesta con fuentes · o abstención |
| `03-evaluacion-comparacion.html` / `.png` | 1200×800 CSS, escala 2 → 2400×1600 px | 286 885 B | Evaluación y comparación: reactivo frente a planificado y evaluación del motor RAG |

## Requisito de la pauta que sostienen

La pauta ISY0101 (EP2) exige, entre los aspectos formales del repositorio:

> «todo el código fuente desarrollado, junto con documentación sobre su funcionamiento,
> **bocetos de diseño** y evidencia de pruebas de software realizadas»

Esta carpeta es el entregable de T6 de `odd/tasks/ep2-entrega.md` (spec S2). Los tres
bocetos se apoyan además en dos exigencias vecinas de la misma pauta:

- **Documentación técnica y diagramas de orquestación de componentes** (S3): el boceto 02
  dibuja la integración motor RAG → tools → agente, y el 01 el ciclo de la consola.
- **Apoyo visual para la demo en vivo** (S5): el boceto 03 es la vista de resultados que se
  proyecta al mostrar la comparación de modos.

## Reglas con las que se dibujaron

1. **Baja fidelidad a propósito.** Gris y un solo acento (`#2f5f8f`) para las marcas de
   llamada y las barras del modo planificado. Cajas, bordes y etiquetas; sin logotipos, sin
   sombras, sin cromo de producto.
2. **Cada elemento dibujado existe en el código.** Las tablas de abajo dan `ruta:línea` por
   elemento; lo que no se pudo justificar se quitó.
3. **Ninguna cifra inventada.** Los números son de artefactos versionados en
   `evaluation/results/` o de la configuración del proyecto. Donde el dato vive en una traza
   de ejecución que no se versiona, el boceto deja «…» en vez de una cifra.
4. **Los textos de ejemplo se declaran.** La respuesta del modelo, los valores de argumentos
   y el caso de la confirmación son contenido de ejemplo: ilustran la forma, no una corrida
   registrada. Los campos, claves y formatos sí son los del código.
5. **Español como el producto.** Las etiquetas, los títulos de panel y los mensajes son los
   que imprime la consola. Los identificadores técnicos (`buscar_documentacion`,
   `evidencia_suficiente`, `mejor_score`) quedan en inglés porque así están en el código.

## Boceto 01 — Sesión de consola

**Qué muestra.** Una sesión real de `python -m src.app`: el panel de arranque con modelo,
embeddings, modo, memoria y cantidad de chunks; la ayuda de comandos; el comando `/plan on`
y su confirmación; un turno con el aviso de cada herramienta ejecutada; la respuesta; el pie
de métricas; y, al final del turno, la card del plan. A la derecha, el momento de la
confirmación de escritura y las notas del boceto.

El turno usa la tarea T06 del dataset del agente (`¿Cuál es el plazo de una reparación con
repuesto que empieza el 2026-03-06?`) y el plan que esa corrida registró: `p1
buscar_documentacion` y `p2 calcular_plazo ← p1`. Los valores de los argumentos son de
ejemplo; las claves son las del esquema de la tool.

**Elementos y evidencia.**

| Elemento dibujado | Evidencia |
|---|---|
| Barra de la ventana «CONSOLA · python -m src.app» | Cromo del boceto; el comando es el uso documentado en `src/app.py:30-31` |
| Panel de arranque: título «RAG - EP1 Ingeniería de Soluciones con IA» | `src/app.py:588` |
| Líneas «Asistente documental de TecnoApoyo» y «Asistente de atención al cliente basado en RAG (…)» | `src/app.py:580-582` |
| Línea «Modelo: … \| Embeddings: … \| Modo: … \| Memoria: … \| Chunks: …» | `src/app.py:583-587` |
| «Escribe tu consulta. Usa /ayuda para ver los comandos.» | `src/app.py:618` |
| Prompt «Tú > » | `src/app.py:626` |
| «/plan on» y «Plan: activado» | `src/app.py:666-683` |
| «Consultando…» | `src/app.py:849` |
| «→ buscar_documentacion \| ok=sí» (y el mismo aviso para `calcular_plazo`) | `src/app.py:853-854` |
| Panel «Asistente» con la respuesta | `src/app.py:522-546` (título en `:542`) |
| Pie «Modo: … \| pasos: … \| re-planes: … \| tokens: … \| latencia: …s» | `src/app.py:572-575` |
| Card «Plan · 2 pasos»: título, objetivo, `p1`/`p2`, flecha `← p1`, argumentos, `criterio de éxito` | `src/app.py:492-520` (título en `:509`) y formato en `:414-467` |
| Impresión de la card al final del turno con `/plan on` | `src/app.py:910-912` |
| Panel «Escritura propuesta» + acción en negrita + un campo por línea | `src/app.py:253-266` |
| «—» para un campo vacío o ausente | `src/app.py:106` y `:241-249` |
| Menú «¿Confirmas la escritura?», opciones «Sí, escribir» / «No, cancelar», descripción y pie «↑/↓ mover · Enter elegir · Esc «…»» | `src/app.py:268-286`; pintado en `src/seleccion.py:185-204` |
| Opción segura preseleccionada (`No, cancelar`) | `src/app.py:277-284` (`predeterminada=True`, `indice_inicial=1`) |
| Respaldo numerado «Pulsa Enter para «No, cancelar».» + prompt `> ` | `src/seleccion.py:257-300` |
| Lista de comandos de `/ayuda` | `src/app.py:637-654` |
| Valores de configuración del arranque | `src/config.py:45` (modelo), `:51` (embeddings), `:148` (modo), `:122` (memoria) |
| «Chunks: 78» | `data/output/documentos.json` → `num_chunks` (artefacto de ejecución, no versionado) |
| Claves del resumen de `crear_caso` (`cliente`, `categoria`, `descripcion`, `prioridad`, `procedimiento`) | `src/herramientas.py:499-502`; validadores en `:353-386` |

**Sobre la confirmación «s/n».** El pedido de la tanda decía «la confirmación de escritura
`s/n`». Esa línea ya no existe: el código la reemplazó por un menú de flechas justamente
porque `rich.prompt.Confirm` interpreta «y/n» y una «s» válida se rechazaba. El boceto dibuja
lo que el producto hace hoy:

- `src/app.py:254-261` — «La pregunta es un menú de flechas (`src.seleccion`), no una línea
  «s/n»: la opción segura queda preseleccionada, Escape y un Enter vacío cancelan».
- `src/seleccion.py:1-6` — «El asistente pide confirmaciones de escritura y el mensaje visible
  habla de «s/n». `rich.prompt.Confirm` asume «y/n» (…) Este módulo reemplaza esa pregunta por
  un menú de flechas con cursor visible y un respaldo numerado».
- El único «s/n» que queda en el producto es el mensaje de la tool cuando no hay confirmador
  (`src/herramientas.py:79-82`), que no se dibuja como pantalla.

**Recorte declarado.** El turno se corta antes de la tabla «Fuentes documentales»
(`src/app.py:558-571`) para no duplicar el boceto 02, donde se dibuja completa.

## Boceto 02 — Flujo completo de una consulta

**Qué muestra.** Los cuatro estados del recorrido de una consulta, con el resultado de la
recuperación a la vista:

1. **Turno del usuario** — la pregunta y el aviso «Consultando…».
2. **Recuperación y herramienta** — argumentos de `buscar_documentacion` y su salida:
   `fragmentos`, `mejor_score`, `umbral`, `evidencia_suficiente`; más la forma del fragmento.
3. **Respuesta con fuentes** — panel «Asistente» y tabla «Fuentes documentales».
4. **Abstención** — la frase canónica cuando la evidencia no alcanza.

Cierra con una franja de invariantes del bucle tomados del encabezado de `src/agente.py`.

**Elementos y evidencia.**

| Elemento dibujado | Evidencia |
|---|---|
| «Tú > ¿Cuánto demora un diagnóstico?» | Prompt en `src/app.py:626`; la pregunta es del dataset de evaluación (`evaluation/dataset_evaluacion.json`, 41 consultas) |
| «Consultando…» | `src/app.py:849` |
| «→ buscar_documentacion \| ok=sí» | `src/app.py:853-854`; la tool se registra en `src/herramientas.py:779` |
| «argumentos: pregunta = … · k = 3» | `src/herramientas.py:296-299` (`pregunta`, `k` con `default=3`) |
| Panel `buscar_documentacion → datos` con `fragmentos`, `mejor_score`, `umbral`, `evidencia_suficiente` | `src/herramientas.py:445-472` (claves en `:465-471`) |
| `fragmento = {texto, score, document_id, titulo, tema, version, fecha}` | `src/rag.py:265-273` |
| Panel «Asistente» con el texto de la respuesta | `src/app.py:522-546`; el texto es el de `data/corpus/faq/FAQ-003.md` (ejemplo) |
| Tabla «Fuentes documentales» con columnas Documento / Título / Relevancia | `src/app.py:558-571` |
| Relevancia con 4 decimales (`0.8009`) | `src/app.py:568` (`f"{…:.4f}"`); el `score` se redondea a 4 en `src/rag.py:267` |
| Títulos «Pregunta frecuente» (FAQ) y «Procedimiento de recepción de equipos» (PROC-001) | `scripts/build_index.py:45` y `:49`; `data/corpus/procedimientos/PROC-001.md:1` |
| Panel de abstención y frase «No tengo información suficiente en la documentación de TecnoApoyo para responder eso.» | Frase en `src/rag.py:47-48`; panel con borde de alerta en `src/app.py:517-542` |
| Salida de la abstención: `fragmentos: []`, `mejor_score: 0.0`, `umbral: 0.45`, `evidencia_suficiente: false` | `src/herramientas.py:465-471`; frontera de dominio que vacía la recuperación en `src/rag.py:110-118` y `:293-296`; umbral en `src/config.py:82` |
| Guard que impone la frase aunque el modelo insista | `src/agente.py:1514-1520` |
| Franja «Invariantes del flujo» (4 invariantes) | `src/agente.py:8-26`; tope de pasos en `src/config.py:107` |
| Franja inferior: `1→2→3` si `evidencia_suficiente = true`, `1→2→4` si `false` | `src/herramientas.py:783-785` (si es False «el agente debe abstenerse») y `src/agente.py:1514-1520` |
| «el turno se guarda igual en `data/output/trazas/`» | `src/app.py:895-907` |

**Cifras y su artefacto.** `0.8009`, la lista `FAQ-003 · FAQ-022 · PROC-001` y, en la
abstención, `top_score` 0.0 con 0 documentos recuperados provienen de
`evaluation/results/evaluacion_2026-11-10_09-20-28.json` (campo `detalle`). El `0.45` es
`UMBRAL_ABSTENCION` por defecto (`src/config.py:82`). Las relevancias del segundo y tercer
fragmento no están en ese artefacto —quedan en la traza del turno— y se dibujan como «…».

## Boceto 03 — Evaluación y comparación

**Qué muestra.** La información con la que el proyecto reporta sus mediciones, ordenada
como una vista: la tabla de métricas del agente en los dos modos sobre las mismas 23 tareas,
las tres brechas mayores graficadas, las tareas que fallaron, la evaluación del motor RAG
(matriz de confusión y métricas), los comandos que reproducen las corridas y el formato de la
comparación por consulta.

El proyecto no tiene una UI de evaluación: reporta con los `.md`/`.txt`/`.json` de
`evaluation/results/` y con la tabla de stdout de `scripts/comparar_modos.py`. Este boceto
propone el orden de esa información en una sola página; no dibuja un panel que exista hoy.

**Elementos y evidencia.**

| Elemento dibujado | Evidencia |
|---|---|
| Tabla «Mismas tareas, dos modos» y todos sus valores | `evaluation/results/agente_20261110_081040.md`; la tabla la genera `scripts/evaluar_agente.py:1845-1878` |
| «n/a» en tasa de plan válido del modo reactivo | `scripts/evaluar_agente.py:1772-1776` (sin plan no es 0 %) |
| Cabeceras `reactivo` / `planificado` | `src/config.py:145` (`MODOS_AGENTE`) |
| «Tareas con fallos (3)» y las tareas T07, T19, T21 | `evaluation/results/agente_20261110_081040.md`, sección «Tareas con fallos (3)» del modo planificado |
| Barras de las tres brechas mayores (100.0/91.3, 100.0/66.7, 100.0/0.0) | Mismos valores de la tabla; barra proporcional al valor reportado |
| Matriz TP=29 TN=9 FP=1 FN=2 y métricas del motor | `evaluation/results/evaluacion_2026-11-10_09-20-28.txt` (`evaluation/results/…json`: `matriz_confusion`, `exactitud`, `precision`, `sensibilidad_recall`, `especificidad`, `tasa_acierto_at_k`) |
| «41 consultas», «31 / 10», «0 con error del proveedor» | Mismo `.txt` (`total_consultas`, `respondibles_esperadas`, `abstenciones_esperadas`, `consultas_con_error_proveedor`) |
| Comandos `python scripts/evaluate.py`, `evaluar_agente.py`, `comparar_modos.py` | Los tres scripts existen en `scripts/` |
| Tabla «Comparación por consulta» con columnas consulta / modo / pasos / repl / tok / lat / abst | `scripts/comparar_modos.py:90-91` (formato de `print`) |
| Consultas por defecto del script | `scripts/comparar_modos.py:28-34` |
| El JSON de comparación no está versionado | `git ls-files evaluation/results` no incluye `comparacion_modos_*` |

**Cifras y su artefacto.** Ninguna cifra del boceto es estimada por quien dibuja: todas se
transcriben de los dos artefactos de la tabla anterior. El costo es la estimación que el
propio artefacto declara como tal («estimación con tarifas de referencia sobre tokens
totales, no una facturación»).

## Cómo se regeneran los PNG

Los HTML son autocontenidos (sin hojas de estilo ni fuentes externas). Se renderizan con
Chrome en modo headless, a 1200×800 CSS y escala 2. Los comandos exactos con los que se
generaron estas imágenes (la ruta del repositorio tiene un espacio, por eso va como `%20`):

```bash
CHROME="C:/Program Files/Google/Chrome/Application/chrome.exe"
BASE="file:///E:/Duoc/Ing%20IA/tecnoapoyo-rag-main/informe/bocetos"
for f in 01-consola-sesion 02-flujo-consulta 03-evaluacion-comparacion; do
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --screenshot="informe/bocetos/$f.png" --window-size=1200,800 --force-device-scale-factor=2 "$BASE/$f.html"
done
```

Cada HTML incluye al final un medidor oculto (`#medida`) que informa el viewport, el alto del
documento, los desbordes internos y cualquier elemento que quede fuera del lienzo. Para leerlo
sin abrir un navegador (`--window-size=1216,895` compensa el cromo de la ventana headless en
Windows y deja un viewport de exactamente 1200×800):

```bash
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --window-size=1216,895 --dump-dom "$BASE/01-consola-sesion.html" | tr -d '\n' | sed -n 's/.*id="medida" hidden="">\([^<]*\)<.*/\1/p'
```

La medición de los tres archivos en la corrida que generó estas imágenes:

```text
01: viewport=1200x800 | scroll=1200x800 | page=800 | col0=709 | col1=709 | outside=0
02: viewport=1200x800 | scroll=1200x800 | page=800 | card0=74..363 | card2=373..662 | anot4=672..759 | outside=0
03: viewport=1200x800 | scroll=1200x800 | col0=75..757 | col1=75..757 | outside=0
```

`scroll=1200x800` y `outside=0` significan que nada queda fuera del lienzo ni recortado, y
que ninguna tarjeta desborda su alto.

## Notas de alcance

- Las marcas numéricas (①②③) y el pie de cada tarjeta son anotaciones del boceto, no
  elementos de la interfaz.
- El ancho de la consola real depende del terminal; el boceto fija 1200 px para que las
  tablas y las cards entren completas.
- El boceto 01 no dibuja la tabla de fuentes y el 02 no dibuja la card del plan: cada uno
  muestra el fragmento de interfaz que le toca, para no repetir el mismo turno dos veces.
- Los criterios de éxito, los argumentos y las respuestas son texto de ejemplo; los campos,
  claves y formatos son los del código, citados en las tablas.
