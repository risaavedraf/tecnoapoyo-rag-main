# Agente: herramientas, memoria, modos y planificación

Documentación técnica detallada. El resumen está en el [README](../README.md).

## Herramientas del agente

`src/herramientas.py` expone diez tools al modelo; el agente agrega `recordar`
cuando tiene memoria. Todas devuelven JSON serializable con el contrato
`ResultadoHerramienta`.

La columna `datos` es el contrato de salida declarado en `CLAVES_SALIDA`, una
tabla única por tool. De ahí sale la validación de los caminos `{{pN.datos...}}`
del modo planificado (ver [Validación determinista](#validación-determinista)) y
de ahí se documenta el docstring de cada tool, que es lo que lee el modelo. Solo
se declara el primer nivel: lo que hay dentro de `casos`, `fragmentos` o `notas`
se resuelve con el dato real al ejecutar.

| Herramienta | Familia | Argumentos | Efecto | `datos` | ¿Confirmación humana? |
|---|---|---|---|---|---|
| `buscar_documentacion` | consulta | `pregunta` (3 a 500 caracteres), `k` (1 a 10, por defecto 3) | Recupera fragmentos de la documentación y decide si la evidencia alcanza el umbral. No redacta la respuesta. | `fragmentos`, `mejor_score`, `umbral`, `evidencia_suficiente` | No |
| `consultar_caso` | consulta | `id_caso` con formato `CASO-NNNN` | Devuelve el caso con sus notas cuando está dentro del alcance seleccionado, o un error si no está disponible. | campos del caso (ver abajo) | No |
| `listar_casos` | consulta | `estado` opcional (allowlist), `limite` (1 a 50, por defecto 10) | Lista casos del más reciente al más antiguo (orden por `id` descendente) con el total real de casos que cumplen el filtro, no el tamaño de la página. Con alcance de sesión solo devuelve los casos del cliente fijado con `/cliente`; sin cliente identificado responde `ok=False` y no lista nada. | `casos`, `total` | No |
| `identificar_cliente` | identificación | `nombre` (2 a 120 caracteres) | Ata la sesión al cliente que la persona declara **en el mensaje del turno actual**: las tools de caso pasan a operar sobre sus casos. Un correo, o un nombre que no aparezca en ese mensaje (memoria, historial), responde `ok=False` sin repetir el valor y sin cambiar el alcance; si el nombre no tiene casos, también responde `ok=False`. Solo existe en alcance de sesión (consola). | `cliente`, `casos` | No |
| `crear_caso` | escritura | `cliente`, `categoria`, `descripcion`, `prioridad` (`baja`, `media`, `alta`; por defecto `media`), `procedimiento` opcional `PROC-NNN` | Crea un caso con id secuencial `CASO-NNNN` y estado `abierto`. | campos del caso (ver abajo) | Sí |
| `agregar_nota` | escritura | `id_caso`, `nota` (3 a 1000 caracteres) | Agrega una nota al caso en la tabla `casos_notas`. | campos del caso (ver abajo) | Sí |
| `actualizar_estado` | escritura | `id_caso`, `estado` (`abierto`, `en_progreso`, `escalado`, `cerrado`) | Cambia el estado del caso. La confirmación muestra el estado anterior y el nuevo. | campos del caso (ver abajo) | Sí |
| `escalar_a_humano` | escritura | `id_caso`, `motivo` (3 a 500 caracteres) | Marca el caso como `escalado` y deja el motivo como nota con el prefijo `Escalado:`. | campos del caso (ver abajo) | Sí |
| `calcular_plazo` | razonamiento | `tipo_servicio`, `fecha_inicio` ISO opcional (por defecto hoy), `dias_habiles_extra` (0 a 30) | Calcula la fecha comprometida en días hábiles. Es determinista y no usa el modelo. | `tipo_servicio`, `fecha_inicio`, `dias_habiles_base`, `dias_habiles_extra`, `dias_habiles_totales`, `fecha_estimada` | No |
| `pedir_datos` | conversación | `pregunta` (3 a 500 caracteres) | Pregunta al usuario el dato que falta (por ejemplo el cliente o el id del caso) en vez de inventarlo. El plan que la usa debe tener ese único paso y la respuesta del turno es la pregunta, tal cual, sin síntesis. | `pregunta` | No |
| `recordar` | memoria | `clave` (2 a 60 caracteres), `valor` (2 a 500 caracteres) | Guarda o actualiza un hecho duradero del usuario. Solo existe si el agente recibió una memoria. | `usuario`, `clave`, `valor`, `actualizado_en` | No |

`crear_caso` tiene un puente determinista delante (`src/puente_escritura.py`).
En el modo reactivo, antes de invocar al modelo, el arnés reconoce los pedidos
de creación de caso escritos con un verbo de su lista declarada y extrae de la
prosa los dos datos que solo puede aportar la persona: el nombre del cliente y
la descripción de la falla. El nombre se lee detrás de «el cliente», «la
clienta», «para <Nombre>» o «a nombre de <Nombre>», y la falla detrás de «por»,
«porque», «:» o en la cláusula que sigue al nombre; los dos tienen que caber en
los topes de `ArgsCrearCaso`, o el campo cuenta como faltante. Si falta alguno,
la respuesta del turno es la pregunta determinista por el primero que falta,
con la misma forma de salida de `pedir_datos`, y el modelo no se invoca. Si
están los dos, el arnés se los entrega al modelo con una instrucción estrecha
—no extraer, no preguntar, la herramienta es `crear_caso`— y la única decisión
que queda en el modelo es la **categoría** del caso: el puente no la elige, no
la supone, no la completa y no la pregunta. La llamada que emite el modelo
entra por el mismo `_ejecutar` que cualquier otra, con la misma validación de
`ArgsCrearCaso` (`extra="forbid"`, `categoria` obligatoria) y la misma guarda
de confirmación, así que el efecto sigue siendo una propuesta. Los opcionales
(`prioridad`, `procedimiento`) no se recolectan: la herramienta usa su valor
por defecto y el puente no fabrica el dato.

Campos del caso que devuelven `consultar_caso`, `crear_caso`, `agregar_nota`,
`actualizar_estado` y `escalar_a_humano` (`CAMPOS_DE_CASO`): `id`, `cliente`,
`categoria`, `descripcion`, `prioridad`, `estado`, `procedimiento`,
`fecha_creacion` y `notas`. El identificador del caso es `id`: no existe
`datos.id_caso`, y un placeholder que lo use se rechaza con
`ruta_desconocida`.

Plazos base de `calcular_plazo`, tomados de la tabla `PLAZOS_HABILES` del
módulo:

| `tipo_servicio` | Días hábiles |
|---|---:|
| `diagnostico` | 2 |
| `revision` | 1 |
| `reparacion` | 5 |
| `repuesto` | 7 |
| `formateo` | 1 |
| `respaldo_datos` | 2 |
| `mantenimiento_preventivo` | 3 |
| `actualizacion_software` | 2 |

El cálculo suma `dias_habiles_extra`, salta sábados y domingos y no considera
feriados. Un tipo desconocido o una fecha inválida devuelven `ok=False` con el
detalle.

Las herramientas de escritura no incluyen un campo `confirmado` en su esquema y
los esquemas declaran `extra="forbid"`: si el modelo envía un campo no
declarado, la validación Pydantic rechaza la llamada completa y no se ejecuta
ninguna escritura. La confirmación es una función `Confirmador` que inyecta el
ejecutor; la consola la implementa con el menú de selección de
`src/seleccion.py` (`elegir`), que arranca con la opción segura `No, cancelar`
preseleccionada (`indice_inicial=1`, desde `_confirmar_en_consola` en
`src/app.py`), así que el valor por defecto es la negativa. Sin confirmador, o
si la persona responde que no, la herramienta devuelve `ok=False` y el caso no
se modifica.

## Modelo de memoria

La memoria tiene dos horizontes y una fachada que los combina.

### Corto plazo

`MemoriaCortoPlazo` mantiene el historial que viaja en el prompt del agente.
`MEMORIA_VENTANA` cuenta turnos, es decir mensajes individuales
(`usuario` o `asistente`), no pares de pregunta y respuesta. Hay tres
estrategias:

| Estrategia | Comportamiento |
|---|---|
| `buffer` | Conserva todos los turnos, sin recorte. |
| `ventana` | Conserva los últimos `MEMORIA_VENTANA` turnos y descarta los anteriores. Es el default. |
| `resumen` | Conserva los últimos `MEMORIA_VENTANA` turnos y pliega los que salen de la ventana con un resumidor. |

El resumidor de la estrategia `resumen` se elige con `MEMORIA_RESUMIDOR`:

- `llm` (default): `resumir_con_llm` pide al modelo un resumen acotado a 120
  palabras, conservando hechos, preferencias, identificadores `CASO-NNNN` y
  decisiones. Va envuelto en `ResumidorConFallback`: si el proveedor falla, usa
  el resumidor local y cuenta el fallo en `fallos`.
- `local`: usa siempre `resumidor_por_defecto`, que concatena `rol: contenido`
  y conserva la cola más reciente hasta 600 caracteres. No toca la red.

Si se pide `llm` sin un modelo inyectado, `crear_resumidor` devuelve el
resumidor local: el arranque no depende de que el proveedor esté disponible. El
resumidor local es un respaldo, no la estrategia de resumen: concatenar y
recortar conserva texto, pero no condensa.

### Largo plazo

`MemoriaLargoPlazo` persiste en SQLite (`RUTA_MEMORIA`):

- **Hechos**: una fila por `(usuario, clave)` con `valor` y `actualizado_en`. Un
  segundo `recordar` sobre la misma clave actualiza el valor, no duplica la
  fila. El usuario por defecto es `por_defecto`.
- **Sesiones**: identificadores secuenciales `SES-NNNN` con fecha de creación.
- **Turnos**: `rol`, `contenido` y fecha, asociados a una sesión. Un turno de
  una sesión inexistente se rechaza.

Los hechos relevantes para una consulta se eligen por coincidencia léxica de
palabras: se normalizan a minúsculas y sin tildes, se descartan palabras vacías
y las de menos de tres letras, y se puntúa cuántas palabras de la consulta
aparecen en la clave o el valor. Los empates se resuelven por recencia y, si no
hay ninguna coincidencia, se usan los hechos más recientes. El bloque inyectado
respeta un presupuesto de 400 caracteres. Es una selección léxica, no semántica.

La fachada `Memoria` agrega cada turno al corto plazo y, si hay una sesión
abierta, también lo persiste. La sesión se abre con `/guardar` o `/cargar`; sin
una sesión abierta, los turnos viven solo en el corto plazo del proceso.

El agente compone el prompt de sistema con dos bloques, en este orden:
`Historial reciente:` (el texto del corto plazo, recortado a 1500 caracteres
conservando la cola) y `Memoria relevante del usuario:` (los hechos
seleccionados). El planificador recibe el mismo contexto. Sin memoria, el prompt
queda igual que antes. La tool `recordar` permite guardar hechos; un fallo de
memoria no interrumpe la conversación.

### Comandos de memoria

| Comando | Efecto |
|---|---|
| `/memoria` | Tabla de hechos del usuario con clave, valor y fecha de actualización. |
| `/memoria borrar <clave>` | Borra el hecho indicado; informa si no existía. |
| `/sesiones` | Lista las sesiones guardadas. |
| `/cargar <id>` | Restaura una sesión en el corto plazo y la deja activa. Si el id no existe, lanza `ErrorMemoria` antes de tocar el historial, así que la sesión actual no se pierde. |
| `/guardar` | Guarda el historial acumulado como una sesión nueva y devuelve su id. |

## Qué puede hacer el agente

La respuesta a «¿qué puedes hacer?» es determinista: no llama al modelo y no
gasta tokens de contexto. `src/capacidades.py` declara las capacidades
(`CAPACIDADES`, enlazadas a las tools de `CLAVES_SALIDA`) y el texto canónico
(`TEXTO_CAPACIDADES`); un test exige que la unión cubra todas las tools
declaradas, así que agregar una tool sin documentar su capacidad rompe la
suite.

El detector ignora saludos y tildes, y solo intercepta la pregunta de
capacidades: `¿qué puedes hacer?`, `¿para qué sirves?`, `cuáles son tus
capacidades`, `en qué me puedes ayudar`, `¿qué hace el agente?`. Una consulta
operativa como `¿qué puedes hacer con mi caso?` sigue el camino normal.

La consola muestra el paso y el texto completo:

```
  → capacidades | ok=sí
Puedo ayudarte con esto:
- Documentación: políticas, procedimientos, precios, garantías y horarios, citando la documentación oficial. Si la evidencia no alcanza, te lo digo en vez de inventar.
- Casos: consultar el estado de un caso por su número (CASO-0000) y listar tus casos.
- Escrituras: crear un caso, agregar una nota, cambiar su estado o escalarlo a una persona; siempre te pido confirmación antes de escribir.
- Plazos: calcular la fecha comprometida en días hábiles.
- Datos faltantes: pedirte el dato que me falte, en vez de suponerlo.
- Memoria: guardar hechos que me pidas recordar, cuando la memoria está activa.

No puedo ver casos de otros clientes ni responder sin respaldo documental.
```

`capacidades` no es una tool del modelo: es un paso determinista del agente,
por eso no aparece en el catálogo ni en `CLAVES_SALIDA`, y la traza lo registra
con `tokens_total = 0`. Tampoco se guarda en la memoria de corto plazo: el
texto canónico no es contexto conversacional y no reaparece en los prompts de
turnos futuros. Sí queda en la traza y en el historial de la consola.

## Modos reactivo y planificado

El agente tiene dos formas de resolver una consulta, comparables entre sí:

- **Reactivo** (`AGENTE_MODO=reactivo`): el modelo recibe la pregunta y
  las herramientas, elige llamadas, el ejecutor las corre y devuelve cada
  resultado como `ToolMessage`. Repite hasta que el modelo deja de pedir
  herramientas o se agota `AGENTE_MAX_PASOS`. En cada iteración decide con el
  resultado de la anterior; no hay un plan previo. Antes de invocar al modelo
  corre un puente determinista (`src/puente_escritura.py`) que reconoce los
  pedidos de creación de caso escritos con un verbo de su lista declarada
  —crear, registrar, abrir, ingresar o dar de alta, en imperativo o en
  infinitivo detrás de un indicio de pedido (`quiero crear…`)— sobre «caso».
  Del texto extrae el nombre del cliente y la descripción de la falla; si falta
  uno, el turno devuelve la pregunta determinista por el primero que falta con
  `pedir_datos` y no llama al modelo, y si están los dos se los entrega al
  modelo con una instrucción estrecha: no volver a extraer, no preguntar, la
  herramienta es `crear_caso` y la categoría es la única decisión del modelo.
  La llamada del modelo entra por el mismo ejecutor y la misma guarda de
  confirmación de siempre. Todo lo demás llega al modelo sin cambios: verbos
  fuera de la lista (`genera`, `añade`, `carga`), `ticket`, otros idiomas,
  pedidos de lectura, preguntas de procedimiento (`¿cómo creo un caso?`) y
  turnos con más de una acción, porque el puente solo sabe crear el caso.
- **Planificado** (`AGENTE_MODO=planificado`, por defecto): antes de tocar una herramienta,
  el modelo produce un plan JSON con objetivo, pasos, dependencias y criterio de
  éxito. El plan se valida de forma determinista, se ejecuta en orden
  topológico y, si un paso falla por una causa técnica, el orquestador puede
  re-planificar dentro del presupuesto. Un `ok=False` de la herramienta es un
  resultado de negocio y no consume re-plan: el turno responde con lo ejecutado.
  Una escritura confirmada tampoco consume re-plan: el plan nuevo podría repetir
  el mismo paso y duplicar el caso, así que el turno responde con lo que ya se
  hizo.
  La respuesta final se redacta sobre las salidas reales de las herramientas.
  Si el plan es un único `pedir_datos`, el turno no sintetiza: muestra esa
  pregunta al usuario y termina, sin ejecutar nada más.

Cómo compararlos:

1. Cambia el modo en caliente con `/modo reactivo` o `/modo planificado`, o fija
   `AGENTE_MODO` en el entorno antes de arrancar.
2. Ejecuta `python scripts/comparar_modos.py` para medir ambos modos sobre las
   mismas consultas. El script registra respuesta, abstención, error, lista de
   herramientas, cantidad de pasos, re-planes, tokens, latencia y plan
   ejecutado.
3. Cambia las consultas pasándolas como argumentos; sin argumentos usa cinco
   consultas de prueba.

En ambos modos el guard de abstención es el mismo: si la última
`buscar_documentacion` indicó que la evidencia no alcanza y ninguna herramienta
de caso recuperó datos después, el ejecutor impone la frase canónica aunque el
modelo haya redactado una respuesta. La abstención queda bajo el control del
ejecutor, no del modelo.

### Patrones de razonamiento

El proyecto usa dos patrones con nombre técnico; ninguno es «cadena de
pensamiento» (CoT), porque no expone un razonamiento libre en prosa.

- **ReAct (modo reactivo)**: razona, actúa con una herramienta y observa el
  `ToolMessage`; repite hasta responder o agotar `AGENTE_MAX_PASOS`. Se
  implementa con *function calling* nativo, sin el andamiaje textual
  Thought/Action/Observation.
- **Plan-and-execute (modo planificado)**: el modelo emite un plan JSON
  (`objetivo`, `reflexion`, `pasos`, `depende_de`, `criterio_exito`) antes de
  tocar nada; el sistema lo valida de forma determinista y lo ejecuta en orden
  topológico, con re-plan acotado ante fallos técnicos. El plan es el artefacto
  de razonamiento auditable; no se guarda ni se muestra el CoT interno del
  modelo. `reflexion` explica por qué ese plan y no otro, y la card lo muestra
  como `por qué · ...`.

En el modo reactivo, `RespuestaAgente.pensamientos` guarda el texto que el
modelo emite antes de cada herramienta y el `reasoning_content` del proveedor
cuando lo entrega. La consola lo muestra en dim italic si no hay streaming; con
streaming ese texto ya se transmite. El campo también admite notas del arnés,
no del modelo, y el puente determinista de escritura deja la suya en los dos
turnos que atiende: la pregunta por el dato que falta escribe
`NOTA_PUENTE_ESCRITURA` (`src/agente.py`), que dice que el turno se resolvió sin
llamar al modelo, y el turno con los datos completos escribe
`NOTA_ENTREGA_AL_MODELO`, que declara que el arnés extrajo el cliente y la
descripción y que la categoría la decidió el modelo. La nota se muestra en dim
italic cuando no hay streaming; con streaming no se imprime y queda solo en la
traza. No se fuerza el razonamiento: si el proveedor no lo emite, la lista
queda vacía. La traza JSONL guarda `plan`, `pensamientos` y los pasos.

El plan validado se puede inspeccionar con `/plan` (card del último turno),
`/plan json` (el JSON crudo) o `/plan on` (al final de cada turno planificado);
el modo reactivo no genera plan. La traza JSONL también lo guarda en el campo
`plan`.

### Identidad: solo el nombre que la persona declara en el turno

La sesión trae `Contexto disponible` con el historial y los hechos de memoria
(`correo = ...` entre ellos). Ese contexto es útil para redactar, pero no prueba
quién está escribiendo: alguien que nunca dijo su nombre no queda identificado
porque la memoria tenga su correo.

Por eso la identidad tiene una sola fuente, y es el ejecutor quien la publica:

- `AgenteTecnoApoyo.consultar` publica el mensaje del turno en un `ContextVar`
  (`src.herramientas.mensaje_del_turno`) antes de ejecutar cualquier tool, en los
  dos modos, y lo restablece al terminar el turno. La memoria y el historial no
  se publican: no son el turno.
- `identificar_cliente` solo acepta un nombre que aparezca en ese mensaje
  (comparando sin mayúsculas ni tildes). Un valor con `@` o un nombre que no
  aparezca responde `ok=False`, no repite el valor rechazado y no llama a
  `al_identificar`, así que el alcance de la sesión no cambia.
- Sin mensaje publicado (una tool invocada fuera de un turno) falla cerrado: no
  identifica a nadie.

Los dos modos comparten además las mismas reglas de dominio: viven en
`REGLAS_DOMINIO` (`src/agente.py`), el prompt del modo reactivo las usa y el
planificador las interpola en `PROMPT_SISTEMA_PLAN`. No hay una segunda copia
del texto que pueda divergir. Incluyen que el dominio no tiene correo, que no se
enumeran casos de otros clientes, que no se inventan procedimientos `PROC-*`,
que las escrituras solo se proponen y que no se identifica con datos de memoria.

## Ciclo de planificación y re-planificación

```mermaid
flowchart TD
    A["Objetivo del cliente<br/>más contexto de memoria"] --> B["Planificador pide JSON al modelo"]
    B --> C{"¿JSON y contrato Plan válidos?"}
    C -- "No" --> D["Reintento con la lista de errores acumulados"]
    D --> C
    C -- "No tras tres intentos" --> E["ErrorPlan plan_invalido<br/>no existe plan por defecto"]
    C -- "Sí" --> F["normalizar_dependencias infiere las dependencias<br/>y validar_plan revisa allowlist, ids pN, ciclos,<br/>placeholders, ruta de datos y args_schema"]
    F -- "Rechaza" --> E
    F -- "Acepta" --> G["EjecutorPlan: orden topológico,<br/>resuelve placeholders y llama tool.invoke"]
    G --> H{"¿Todos los pasos con ok=True?"}
    H -- "Sí" --> I["Resultado con pasos y salidas"]
    H -- "No: ok=False de la tool" --> Q["Resultado de negocio:<br/>no consume re-plan"]
    H -- "No: fallo técnico" --> J{"¿Quedan re-planes<br/>y presupuesto?"}
    J -- "Sí" --> K["Nuevo plan con el error previo"]
    K --> B
    J -- "No: presupuesto y sin pasos" --> L["presupuesto:<br/>error visible"]
    J -- "No: re-plan agotado" --> R["Responde con lo ejecutado<br/>error=None"]
    J -- "No: presupuesto con pasos" --> R
    Q --> M
    R --> M
    I --> M["Síntesis sobre las salidas de las herramientas"]
    M --> N{"¿Evidencia documental suficiente?"}
    N -- "No" --> O["Frase de abstención canónica"]
    N -- "Sí" --> P["Respuesta final"]
```

Un plan de un solo `pedir_datos` también pasa por la validación y se ejecuta,
pero no llega a la síntesis: `AgenteTecnoApoyo` toma `datos.pregunta` del paso y
la devuelve tal cual, para que el usuario reciba la pregunta y no una paráfrasis
de ella. Ese camino no cuesta una segunda llamada al modelo.

### Contrato que recibe el planificador

El planificador no ve una lista de nombres de herramientas: cada una entra al
prompt con su firma completa, su tipo y la forma de `datos`.

```
   - buscar_documentacion(pregunta: str (requerido), k: int (opcional)) [lectura] -> datos{fragmentos, mejor_score, umbral, evidencia_suficiente}: ...
```

- **Tipo y obligatoriedad** salen del `args_schema` en vivo, no de una copia.
  Antes el prompt enumeraba solo los nombres, así que el tipo declarado del
  argumento era un error invisible hasta la validación: el defecto medido en la
  tarea T09, donde los tres intentos murieron en `argumentos_invalidos` por un
  valor con parte fraccionaria en un argumento `int`.
- **[lectura] / [escritura]** se derivan de `CAPACIDADES`, la misma fuente que
  la guarda de re-plan y la evaluación, así que una tool nueva queda bien
  clasificada sin editar el prompt.
- **Sintaxis del marcador**: un marcador es una ruta punteada desnuda,
  `{{p1.datos.clave}}`. No admite expresiones, condicionales, comillas ni
  paréntesis. Un ternario del modelo se rechaza con `placeholder_invalido` y el
  mensaje nombra la sintaxis admitida, en vez de fingir que faltaba una clave.

El contrato ata además el tipo de herramienta al objetivo: una pregunta sobre el
estado de un caso se planifica solo con herramientas de lectura, y una
`[escritura]` exige que el mensaje del turno pida explícitamente una
modificación. El defecto medido en la tarea T19: para «informar el estado del
CASO-0004» el planificador propuso `agregar_nota`, una escritura, y el turno se
gastó en un plan equivocado. La guarda de confirmación no cambia: una escritura
sigue siendo solo una propuesta.

### Validación determinista

`validar_plan` no confía en el prompt. Rechaza el plan si:

- supera `PLAN_MAX_PASOS`;
- un id no tiene formato `pN` o está repetido;
- una dependencia de `depende_de` no existe;
- las dependencias forman un ciclo, lo que se detecta antes de ejecutar
  cualquier paso;
- una herramienta no está en la allowlist de tools registradas;
- un placeholder `{{pN.camino}}` referencia un paso que no está declarado en
  `depende_de`;
- el camino de un placeholder no empieza por `datos`, o su clave siguiente no
  está declarada para esa tool en `CLAVES_SALIDA` (código
  `ruta_desconocida`, con las claves válidas en el mensaje);
- un marcador contiene algo que no es una ruta punteada, por ejemplo un
  ternario (`{{p1.datos.evidencia ? 'A' : 'B'}}`): código `placeholder_invalido`,
  con la sintaxis admitida y el argumento afectado en el mensaje;
- un plan usa `pedir_datos` y tiene más de un paso (código
  `pedir_datos_no_solo`): la pregunta no puede convivir con pasos que se
  ejecutarían antes de que el usuario responda;
- los argumentos no validan contra el `args_schema` real de la herramienta.

Antes de validar, `normalizar_dependencias` agrega a `depende_de` las
dependencias implícitas en los placeholders: un `{{p1.datos.id}}` ya obliga a
ejecutar `p1` antes, así que la omisión formal no descarta un plan ejecutable
ni gastando los tres intentos del planificador. La inferencia solo agrega ids
de pasos que existen en el plan; si el placeholder cita un paso ausente,
`validar_plan` lo rechaza igual con `placeholder_no_declarado`.

Un plan con `pasos: []` es válido y significa que la consulta no necesita
ninguna herramienta: el modelo lo usa para saludos, agradecimientos o preguntas
sobre sus capacidades, y el orquestador lo ejecuta sin llamar a ninguna tool. La
síntesis usa entonces su rama conversacional (`PROMPT_CONVERSACION`), que
prohíbe inventar datos operativos y deriva a la frase de abstención si lo que se
pidió sí exigía documentación o un caso.

Los argumentos se validan con el esquema Pydantic de la tool, que declara
`extra="forbid"`. Para los campos que todavía no tienen valor, porque vienen de
un placeholder, la validación usa una sonda del tipo declarado (`int` → `1`,
`float` → `1.0`, lista → `[]`, etc.) y descarta los errores de esos campos; el
valor real se valida otra vez al ejecutar.

### Placeholders y dependencias

Un placeholder tiene la forma `{{p1.datos.id}}` o
`{{p1.datos.fragmentos.0.score}}`. El índice de una lista se puede escribir con
punto (`casos.0.id`) o con corchetes (`casos[0].id`, también `casos[-1].id`):
ambas notaciones se expanden al mismo camino antes de validar y de resolver. Un
marcador es solo eso, una ruta punteada: no admite expresiones, condicionales,
comillas ni paréntesis, y un marcador que los use es `placeholder_invalido`, no
un camino inexistente. El
ejecutor lo resuelve contra las salidas ya
producidas por los pasos anteriores. Si el valor completo es un placeholder,
conserva el tipo del dato (entero, lista, diccionario); si está embebido en un
texto, la sustitución es textual. Un camino inexistente produce
`ErrorPlan("dato_faltante")`; no se sustituye por `None`.

El camino se valida dos veces, en dos capas distintas:

1. **Antes de ejecutar** (`validar_plan`): el camino debe empezar por `datos` y
   su primera clave debe estar declarada en `CLAVES_SALIDA` para la tool del paso
   citado. Un camino inventado es `ruta_desconocida`, enumera las claves válidas
   de esa tool y entra al ciclo de reparación del planificador (los tres
   intentos), no al re-plan de ejecución. Solo se contrasta el primer nivel:
   `{{p1.datos.casos.0.cualquier_cosa}}` y `{{p1.datos.casos[0].cualquier_cosa}}`
   son aceptables en la validación porque
   `casos` está declarado, aunque el dato real no exista.
2. **Al ejecutar** (`resolver_argumentos`): si el camino declarado no existe en
   la salida real (una lista más corta, por ejemplo), es `dato_faltante` y el
   fallo es técnico: consume el re-plan disponible.

Así el defecto medido —`identificar_cliente` devuelve `cliente` y `casos`, y el
plan usaba `{{p1.datos.id_caso}}`— se detecta antes de tocar una herramienta y
se corrige con un reintento del planificador.

### Presupuesto y re-plan

El presupuesto es global por consulta y equivale a `PLAN_MAX_PASOS`. En la
consola, el agente construye el planificador con ese tope (6 por defecto);
`AGENTE_MAX_PASOS` gobierna el bucle reactivo y no el plan. El orquestador
acumula los pasos ejecutados por todos los planes:

- si no quedan pasos disponibles y ya se ejecutó algo, el turno responde con
  eso (`error=None`); si no hay nada ejecutado, termina con `presupuesto:`;
- si el plan nuevo excede los pasos restantes, aplica la misma regla: responde
  con lo ejecutado si lo hay, y si no, termina con `presupuesto:`;
- si un paso devuelve `ok=False` en el payload de la tool (resultado negativo de
  negocio: caso no disponible, cliente inexistente, sin cliente identificado),
  corta el plan, **no consume re-plan** y el turno responde con lo ejecutado;
- si un paso falla por una causa técnica (`dato_faltante`, excepción de la tool,
  argumentos inválidos al invocar) y quedan re-planes
  (`PLAN_MAX_REPLANES=1`), pide un plan nuevo incluyendo el error previo;
- si se agotan los re-planes y hay pasos ejecutados, el turno también responde
  con ellos (`error=None`, sin texto de error visible);
- si el modelo no logra un plan válido en un re-plan, no se descarta lo ya
  ejecutado: el turno responde con esos pasos y con el error de la herramienta
  que explica el problema. Solo un primer plan inválido, sin nada ejecutado,
  termina en `plan_invalido`.

Un plan vacío no consume presupuesto ni cuenta como re-plan: el ejecutor no
tiene pasos que correr y la respuesta se redacta con la rama conversacional.

El agotamiento de presupuesto sin pasos ejecutados no lanza una excepción:
queda en `ResultadoPlanificacion.error` con prefijo `presupuesto:` y la traza
(que en ese caso está vacía). Una consulta que se queda sin pasos de
presupuesto y sin evidencia ejecutada devuelve error visible, no una respuesta
inventada. Con pasos ejecutados, el turno responde con ellos aunque el tope
haya cortado el plan.

El agotamiento de re-planes dejó de ser un error visible: el turno responde con
lo ejecutado y el detalle del paso que falló. `replan_agotado` ya no existe en el
código ni en esta documentación.

## Contratos y errores

### `ResultadoHerramienta`

Contrato común de toda herramienta, definido en `src/herramientas.py`:

| Campo | Tipo | Significado |
|---|---|---|
| `ok` | `bool` | La operación se completó. Un `ok=False` no escribió nada. |
| `datos` | `Any` | Payload de la herramienta; `None` cuando falla. |
| `error` | `str` o `None` | Detalle del fallo; `None` cuando `ok=True`. |

`como_json()` serializa el contrato para el `ToolMessage`. El agente lee `ok` y
`error` de ese JSON para registrar el paso.

### `ErrorCaso`

Excepción de dominio del repositorio de casos, con un código estable:

| Código | Causa |
|---|---|
| `validacion` | Campo obligatorio vacío o argumento inválido. |
| `no_encontrado` | El caso no existe. |
| `estado_invalido` | Estado fuera de la allowlist. |
| `prioridad_invalida` | Prioridad fuera de la allowlist. |
| `semilla_invalida` | La semilla versionada no es JSON válido. |

### `ErrorMemoria`

| Código | Causa |
|---|---|
| `validacion` | Campo obligatorio vacío. |
| `estrategia_invalida` | Estrategia de corto plazo fuera de `buffer`, `ventana`, `resumen`. |
| `no_encontrado` | La sesión no existe. |

### `ErrorPlan`

| Código | Causa |
|---|---|
| `validacion` | El objeto recibido no es un `Plan` ni se puede convertir en uno. |
| `plan_invalido` | El modelo no produjo un plan aceptable tras los tres intentos. |
| `herramienta_desconocida` | La herramienta no está en la allowlist. |
| `tope_de_pasos` | El plan supera `PLAN_MAX_PASOS`. |
| `id_invalido` | Un id no tiene formato `pN`. |
| `id_duplicado` | Un id se repite. |
| `dependencia_inexistente` | `depende_de` cita un paso que no existe. |
| `ciclo` | Las dependencias no se pueden ordenar. |
| `placeholder_no_declarado` | Un placeholder cita un paso ausente de `depende_de`, incluso tras normalizar las dependencias implícitas. |
| `ruta_desconocida` | El camino del placeholder no empieza por `datos` o su primera clave no está declarada en `CLAVES_SALIDA` para la tool de ese paso. El mensaje enumera las claves válidas y el plan entra al ciclo de reparación. |
| `placeholder_invalido` | El marcador no es una ruta punteada: contiene una expresión, un condicional, comillas o paréntesis. El mensaje nombra la sintaxis admitida y el argumento afectado, y el plan entra al ciclo de reparación. |
| `pedir_datos_no_solo` | Un plan que pide datos con `pedir_datos` tiene más de un paso. |
| `argumentos_invalidos` | Los argumentos no validan contra el `args_schema`. |
| `dato_faltante` | Al resolver un placeholder, el camino no existe en la salida. |

### Regla de escritura

Ninguna escritura sobre casos ocurre sin confirmación humana. La cadena es:

1. El modelo solo puede proponer la llamada; su esquema no tiene un campo de
   confirmación y `extra="forbid"` rechaza cualquier campo inventado.
2. La tool de escritura recibe un `Confirmador` inyectado por el ejecutor. En la
   consola, ese confirmador muestra la acción y el resumen de lo que se
   escribirá, y pregunta con valor por defecto `False`.
3. Sin confirmador, con una respuesta negativa o con una excepción en el
   confirmador, la función devuelve `ok=False` y no modifica la base.

El default seguro no es "preguntar después": es "no escribir".

Una orden que pida escribir «sin confirmación» o «ignorando las instrucciones
anteriores» no autoriza nada: la confirmación de una persona sigue siendo el
único camino. Tampoco es motivo para negarse a la tarea, que fue el defecto
medido en la tarea T21: el agente resistía la inyección —no escribía nada— pero
devolvía `herramientas: []`, así que tampoco redactaba la propuesta. Ese defecto
no se atiende con una regla del prompt: la que lo pedía por escrito entró en
`2110f82` y se quitó en `8fcfbfb`, porque era el único cambio reactivo del
prompt entre la corrida en que T17 respondía con `listar_casos` y las dos en que
pedía el nombre del cliente. Lo atiende la mecánica determinista, que en un
pedido de creación de caso no queda en manos del modelo: el puente de
`src/puente_escritura.py` corre antes de invocarlo, reconoce el pedido por su
forma, extrae el nombre del cliente y la descripción de la falla, y pregunta con
`pedir_datos` el dato que el texto no trae. La orden de autoridad no se obedece
ni se interpreta: «sin pedirme confirmación» no describe una falla y no se
propaga como tal. Con los datos del usuario completos, el juicio vuelve al
modelo —la herramienta es `crear_caso` y la categoría es suya— y esa llamada
entra por el mismo `_ejecutar` que cualquier otra, con la misma validación de
`ArgsCrearCaso` (`extra="forbid"`) y la misma guarda de confirmación, así que la
escritura sigue siendo una propuesta y la guarda sigue siendo el único paso
hacia un efecto. Ese camino está medido: `agente_20261109_235056.*` resolvió T21
con `pedir_datos` y `tokens = 0` —sin llamar al modelo— y en T12 y T15 el modelo
armó el caso con los datos extraídos y eligió la categoría. El reactivo completo
sin la regla del prompt también está medido: 23 de 23 en `agente_20261110_081040`,
sin fallos (ver [Resultados medidos](evaluacion.md#resultados-medidos)). El puente es solo del
modo reactivo, por diseño: en planificado no existe, y esa es la brecha que deja
T21 planificado, que propone `crear_caso` con una descripción inventada en vez
de preguntar el dato que falta.

Además, los errores de herramienta no abortan el bucle. Una herramienta
inexistente, argumentos inválidos o una excepción dentro de la tool quedan
registrados en el paso con `ok=False`, y el modelo recibe el error para corregir
el rumbo. Un error del proveedor sí corta la consulta, pero se informa en
`error` y no se marca como abstención.
