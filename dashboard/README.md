# Dashboard de observabilidad (IE4 / S3)

Dashboard del agente TecnoApoyo construido con Streamlit sobre las métricas de
observabilidad de T1 (`src/metricas.py`) y el análisis de trazas de T2
(`scripts/analisis_trazas.py`). Muestra el comportamiento del agente según las
métricas implementadas —precisión de abstención, latencia, errores, recursos,
consistencia y variabilidad de los datos de entrada— y exporta las figuras PNG
que el informe técnico de T4 incrusta.

| Archivo | Qué hace |
|---|---|
| `dashboard/datos.py` | Capa de datos pura (sin Streamlit): filtros, KPIs, series, matriz, tablas y paleta. Una sola definición por métrica. |
| `dashboard/app.py` | La app: barra lateral con filtros, tarjetas KPI, gráficos y tabla de hallazgos. Solo compone; no calcula métricas. |
| `scripts/generar_figuras.py` | Figuras PNG del informe con matplotlib (`Agg`) sobre la misma capa de datos. |
| `requirements-dashboard.txt` | Dependencias exclusivas de estas dos salidas. No reemplaza a `requirements.txt`. |
| `tests/test_dashboard_datos.py`, `tests/test_generar_figuras.py` | Pruebas sin red de la capa de datos y del generador de figuras. |

## 1. Requisitos

- Python 3.11 (el proyecto apunta a 3.11 en `pyproject.toml`).
- El corpus de trazas en `data/output/trazas/trazas_YYYY-MM-DD.jsonl` (lo escribe
  el agente y el runner de escenarios). Sin trazas la app funciona igual, pero
  muestra el estado «sin datos».
- `evaluation/escenarios_variabilidad.json`, que está versionado.

Instalación de las dependencias del dashboard. No hacen falta para el agente; de
la suite las usa solo `tests/test_generar_figuras.py`, que se salta si no están
instaladas:

```bash
python -m pip install -r requirements-dashboard.txt
```

El archivo declara seis paquetes: `streamlit`, `plotly`, `matplotlib` y `pandas`
(las que este código importa) más `jinja2` (Styler de pandas, que pandas solo
trae como extra) y `python-dotenv` (lo importa `src/config.py`, del que depende
`dashboard/datos.py`). Junto con el `requirements.txt` de la raíz, que cubre al
agente, ese conjunto es suficiente para `streamlit run dashboard/app.py`.

Verificado con Python 3.11, streamlit 1.63.0, plotly 7.0.0, matplotlib 3.11.1,
pandas 3.0.3, jinja2 3.1.6 y python-dotenv 1.2.2. No requiere red, ni claves de
API, ni el índice FAISS: el dashboard lee archivos, no llama al modelo.

## 2. Ejecutar la app en local

Desde la **raíz del repositorio**:

```bash
streamlit run dashboard/app.py
```

Se abre en `http://localhost:8501`. Si el puerto está ocupado:

```bash
streamlit run dashboard/app.py --server.port 8502
```

Qué se ve, de arriba hacia abajo:

1. **Tarjetas KPI** con la definición aplicada y su cita (§1.3 de
   `informe/hallazgos_trazabilidad.md`): exactitud, precisión de abstención,
   latencia p50 y p95, tasa de errores, tokens por turno, pasos por turno y
   acuerdo entre variantes.
2. **Latencia**: distribución del turno con las marcas de p50/p95, tabla por modo
   y latencia por herramienta. Incluye el aviso de que la corrida de escenarios
   estuvo limitada por cuota (§4 del informe): el modo `planificado` mide el
   limitador, no al modelo.
3. **Errores y abstenciones**: tasa de fallo por herramienta (con `fallos/usos`),
   tipos de error y línea de tiempo por día.
4. **Precisión de abstención**: matriz VP/FP/FN/VN del cohorte de escenarios y sus
   tasas. Filas = etiqueta esperada del escenario, columnas = decisión observada
   en la traza, con la abstención como clase positiva: VP (se abstuvo y debía) y
   FN (respondió cuando debía abstenerse) en la fila «no responde»; FP (falsa
   abstención) y VN (respondió y debía) en la fila «responde».
5. **Variabilidad y consistencia**: tabla por eje (control, typo, ruido,
   paráfrasis, ambigüedad, fuera de dominio, incompleto) y acuerdo por caso base,
   con la diferencia entre contar o no los `429` del proveedor.
6. **Hallazgos priorizados**: tabla ordenada por severidad, con la banda
   coloreada y el número de trazas que sostienen cada hallazgo.

### Filtros (barra lateral)

- **Rango de fechas**: por el `timestamp` de la traza. Una traza sin fecha
  ubicable no entra a un rango y se cuenta como excluida.
- **Modo del turno**: `reactivo` (consola, sin limitador), `planificado` u otro
  declarado por la traza.
- **Eje de variabilidad** y **caso base**: se resuelven contra
  `evaluation/escenarios_variabilidad.json` por el campo `escenario_id`, nunca
  por el texto de la pregunta. Al activarlos, las trazas sin `escenario_id`
  quedan fuera de la página y se informa cuántas fueron.

Los filtros se aplican **antes** de agregar: cada cifra de la página usa el mismo
subconjunto. El botón «Limpiar filtros» los quita todos. Si una combinación no
coincide con nada, la página dice cuántas trazas quedaron fuera y por qué, en
lugar de mostrar ceros.

### Otro corpus

`src/config.py` permite cambiar el directorio de trazas por entorno:

```bash
RUTA_TRAZAS=/ruta/a/mis/trazas streamlit run dashboard/app.py
```

(En PowerShell: `$env:RUTA_TRAZAS="C:\ruta\a\mis\trazas"; streamlit run dashboard/app.py`.)

## 3. Generar las figuras del informe

```bash
python scripts/generar_figuras.py
```

Escribe en `informe/figuras/` (los nombres no llevan fecha: cada corrida
sobrescribe los mismos seis archivos):

| Figura | Contenido |
|---|---|
| `latencia_distribucion.png` | Histograma del turno con p50/p95 y el aviso de la cuota. |
| `latencia_por_herramienta.png` | Barras p50/p95 por herramienta, de mayor p95 a menor. |
| `tasa_fallos_por_herramienta.png` | Tasa de fallo por herramienta con `fallos/usos`. |
| `matriz_abstencion.png` | Matriz VP/FP/FN/VN con exactitud, precisión y recall. |
| `consistencia_por_base.png` | Acuerdo por caso base, con y sin errores de turno. |
| `hallazgos_top10.png` | Top 10 de hallazgos por severidad, coloreado por banda. |

Opciones:

```bash
python scripts/generar_figuras.py --salida informe/figuras
python scripts/generar_figuras.py --trazas data/output/trazas --hallazgos 10
python scripts/generar_figuras.py --escenarios evaluation/escenarios_variabilidad.json
```

El script usa el backend `Agg` (no abre ventana) y es determinista: el mismo
corpus produce las mismas figuras, sin marcas de tiempo en el nombre ni en los
metadatos del PNG.

## 4. Despliegue en Streamlit Community Cloud

El despliegue lo hace el equipo; este documento solo describe los pasos.

### 4.1 Qué archivo de dependencias instala la plataforma

Streamlit Community Cloud **no tiene un selector de archivo de requisitos**: el
build descubre un `requirements.txt` solo y sigue este orden:

1. **El manifiesto junto al archivo de entrada.** Para `dashboard/app.py` busca
   `dashboard/requirements.txt`. Si existe, es el que se instala y **tiene
   precedencia** sobre el de la raíz.
2. **El de la raíz del repositorio**, como respaldo cuando no existe el local.

Streamlit se instala por defecto en Community Cloud, así que la app arranca
incluso sin declararlo; se declara igual para fijar el piso de versión que usa
el código (`st.metric(..., border=True)` y `width="stretch"` necesitan una
versión reciente, y la instalada por defecto no tiene por qué serlo). De los
paquetes que este proyecto necesita, los que **no** vienen por defecto son
`plotly` (app, en tiempo de ejecución), `python-dotenv` (se importa como `dotenv`
y lo carga `src/config.py`) y `matplotlib` (solo para exportar las figuras del
informe, no para levantar la app). `jinja2` (Styler de pandas, en la app) sí
llega de forma transitiva, porque Altair —dependencia de Streamlit— la requiere:
se declara igual para que esa función no cuelgue de la cadena de un tercero, no
porque falte. `pandas` también llega con Streamlit.

`requirements-dashboard.txt` es de instalación manual (`pip -r`): la plataforma
no lo lee por su nombre. Antes de desplegar, el equipo tiene que hacer una de
estas dos cosas (acciones del equipo; este documento no las ejecuta):

- **Opción B (la que corresponde a este layout):** crear
  `dashboard/requirements.txt` junto a `app.py` con el mismo contenido de
  `requirements-dashboard.txt`. Es el archivo que la plataforma descubre primero
  y no toca el entorno del agente:

  ```bash
  cp requirements-dashboard.txt dashboard/requirements.txt
  ```

- **Opción A (alternativa):** fusionar esas seis líneas en el `requirements.txt`
  de la raíz. Funciona como respaldo, con el costo de instalar las dependencias
  del dashboard en el entorno del agente.

Modo de falla real: el build termina bien y, si el manifiesto que la plataforma
eligió —el local de la opción B o el de la raíz de la opción A— deja Plotly sin
instalar, la app se cae **al arrancar** con `ModuleNotFoundError: No module
named 'plotly'`, el primer import de `dashboard/app.py` que no viene por
defecto. Ambas opciones de arriba declaran Plotly, así que ese error aparece
solo cuando el manifiesto seleccionado está incompleto o cuando no existe
ninguno. **No** es un error de Streamlit: esa instalación ya viene resuelta por
la plataforma. Si falta `matplotlib`, el que falla es
`python scripts/generar_figuras.py`, no la app.

### 4.2 Pasos

1. Sube el repositorio a GitHub (público, o privado con la cuenta autorizada).
2. Aplica la **opción B** (crear `dashboard/requirements.txt`) o, si prefieres
   una sola lista de dependencias, la **opción A** (fusionar en la raíz) en la
   rama que vas a desplegar.
3. Entra a <https://share.streamlit.io> e inicia sesión con GitHub.
4. Pulsa **Create app** → **Deploy a public app from GitHub**.
5. Completa:
   - **Repository:** `usuario/tecnoapoyo-rag-main`
   - **Branch:** la rama que tenga el dashboard (la rama por defecto de este repositorio es `master`)
   - **Main file path:** `dashboard/app.py`
6. Abre **Advanced settings**:
   - **Python version:** `3.11`
   - **Secrets:** ver 4.3 (solo si quieres cambiar `RUTA_TRAZAS`).
   - No hay campo para elegir el archivo de requisitos: se descubre como se
     explica en 4.1.
7. Pulsa **Deploy** y espera el build (2–5 minutos la primera vez).
8. Revisa el log del build: además de Streamlit (por defecto), debe instalar
   `plotly`, `matplotlib`, `jinja2`, `python-dotenv` y `pandas`. Si falta
   alguno, el manifiesto que usó la plataforma no es el de 4.1.
9. Cuando termine, la app queda en `https://<nombre-de-la-app>.streamlit.app`.
   Verifica que el acceso sea público: ese enlace es el que se entrega.
10. En **Settings → Sharing** deja la app pública; cualquier cambio en la rama
    se redespliega automáticamente.

### 4.3 Datos en la nube y `RUTA_TRAZAS`

Streamlit Community Cloud solo ve **los archivos versionados** del repositorio.
`data/output/` está en `.gitignore`, así que el corpus de trazas no se publica y
la app desplegada arranca en el estado «sin datos» (explicado en pantalla). Eso
es intencional: las trazas crudas conservan la pregunta, la respuesta y el cuerpo
de los errores, y el §4 de `informe/hallazgos_trazabilidad.md` recomienda no
versionarlas ni compartirlas.

`RUTA_TRAZAS` **sí** se puede configurar en Community Cloud: `src/config.py` la
lee del entorno (`os.getenv`) y la plataforma expone los Secrets de primer nivel
como variables de entorno. En **Settings → Secrets**:

```toml
RUTA_TRAZAS = "data/trazas_publicadas"
```

Lo que eso **no** resuelve es el contenido: un Secret es un valor de
configuración, no almacenamiento de archivos. En la nube solo existen los
archivos de la rama desplegada, así que apuntar `RUTA_TRAZAS` a un directorio
que no está en el repositorio deja la app, otra vez, en «sin datos».

Qué se puede esperar del enlace público: como el corpus no está versionado, la
app de la nube arranca en el estado «sin datos». Hay dos caminos:

- **Recomendado para la defensa:** ejecutar el dashboard en local (`streamlit run
  dashboard/app.py`) con el corpus completo —ahí están todas las mediciones— y
  entregar el enlace de la nube como **vista previa vacía**: la app abre, explica
  el vacío y muestra los escenarios versionados, pero no muestra mediciones.
- **Enlace público con mediciones:** la única forma de que el enlace muestre
  cifras es versionar a propósito, en la rama desplegada, un corpus revisado y
  saneado, en una ruta fijada con `RUTA_TRAZAS`, sin preguntas, respuestas ni
  cuerpos de error de personas reales (latencia, tokens, modo, desenlace,
  herramienta, `trace_id`, `escenario_id`). Las trazas crudas de `data/output/`
  no se publican nunca, ni siquiera con la redacción automática del análisis, que
  es best-effort.

## 5. Pruebas

```bash
python -m pytest tests/test_dashboard_datos.py tests/test_generar_figuras.py -q
python -m pytest -q          # suite completa
```

Las pruebas no tocan red ni el corpus real: usan trazas sintéticas, un dict con
la forma de `analizar()` y el archivo versionado de escenarios para comprobar la
lectura. Las figuras se escriben en `tmp_path` y se valida que sean PNG no
vacíos, no su contenido en píxeles.

`tests/test_generar_figuras.py` importa matplotlib: si `requirements-dashboard.txt`
no está instalado, el módulo se salta con `pytest.importorskip` (la colección no
falla y el resto de la suite corre igual). `tests/test_dashboard_datos.py` no
necesita ningún paquete del dashboard.

Comprobación rápida de que la app importa sin levantar el servidor:

```bash
python -c "import dashboard.app"
```

## 6. Decisiones de diseño

- **Una sola fuente por métrica.** La app y las figuras consumen
  `dashboard/datos.py`, que delega en `scripts.analisis_trazas.analizar()` y en
  `src/metricas.py`. No hay un segundo cálculo de un percentil ni de una tasa:
  si el dashboard y el informe discreparan, uno de los dos estaría publicado con
  números irreproducibles.
- **Lo no medido no es cero.** Un `None` del análisis se muestra como «sin
  datos»; el cero solo aparece cuando es una medición (por ejemplo, cero pasos
  en un turno).
- **El vacío se declara.** Corpus vacío, filtro sin coincidencias y lista de
  hallazgos vacía tienen su propio mensaje; ninguna sección se cae ni inventa
  datos.
- **Definiciones a la vista.** Cada tarjeta lleva la definición aplicada y su
  cita del informe; cada gráfico, una nota con el criterio.
- **Una paleta para las dos salidas.** Los colores viven en `dashboard/datos.py`
  (`PALETA`, `COLOR_BANDA`), así que las figuras del informe y la app no
  divergen.
- **Una sola grilla para la matriz.** La app y la figura del informe consumen
  `panel["matriz"]["valores"]`/`["claves"]` (filas = etiqueta esperada,
  columnas = decisión observada, abstención como clase positiva). FP y FN no se
  colocan a mano en cada renderer: intercambiarlos publica el hallazgo contrario
  y fue un defecto real de la primera versión.
- **La limitación de latencia, donde se lee.** El aviso de la cuota aparece en la
  sección de latencia, junto a las cifras que podrían interpretarse mal.
