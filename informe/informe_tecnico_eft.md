# Informe técnico de la Evaluación Final Transversal: asistente documental y agente de soporte TecnoApoyo

**Curso:** ISY0101, Ingeniería de Soluciones con IA

**Institución:** Duoc UC

**Carrera:** Ingeniería Informática

**Sección:** 013V

**Docente:** Cristian Carcamo Mansilla

**Integrantes:** Ricardo Saavedra y Agustín Fernández

**Entrega:** Evaluación Final Transversal · Diciembre de 2026

**Repositorio:** [https://github.com/risaavedraf/tecnoapoyo-rag-main](https://github.com/risaavedraf/tecnoapoyo-rag-main)

> **Nota de alcance.** Este informe consolida la evidencia de las entregas parciales EP1, EP2 y EP3 del proyecto TecnoApoyo. Cada cifra cita el archivo o el informe donde está registrada, y cada afirmación sobre el comportamiento del sistema se apoya en el código versionado o en un artefacto de evaluación. La sección de conclusiones incluye una reflexión de cada integrante, conforme a la pauta (Duoc UC, 2025). Al final se declara el uso de inteligencia artificial y su alcance, a partir de lo registrado en `whitebox.md`.

## Índice

- [1. Análisis del caso organizacional (IE4, IE8)](#1-análisis-del-caso-organizacional-ie4-ie8)
  - [1.a Descripción del contexto, requerimientos y desafíos](#1a-descripción-del-contexto-requerimientos-y-desafíos)
- [2. Diseño de la solución basada en LLM y RAG](#2-diseño-de-la-solución-basada-en-llm-y-rag)
  - [2.a Formulación de prompts (IE1)](#2a-formulación-de-prompts-ie1)
  - [2.b Implementación de pipelines RAG (IE2)](#2b-implementación-de-pipelines-rag-ie2)
  - [2.c Diseño de arquitectura que integre LLMs, recuperación de información y control de contexto (IE3)](#2c-diseño-de-arquitectura-que-integre-llms-recuperación-de-información-y-control-de-contexto-ie3)
  - [2.d Justificación de decisiones de diseño y elección de modelos/herramientas (IE4)](#2d-justificación-de-decisiones-de-diseño-y-elección-de-modelosherramientas-ie4)
- [3. Desarrollo de agente funcional](#3-desarrollo-de-agente-funcional)
  - [3.a Integración de herramientas de consulta, escritura y razonamiento (IE5)](#3a-integración-de-herramientas-de-consulta-escritura-y-razonamiento-ie5)
  - [3.b Configuración de memoria y recuperación de contexto (IE6)](#3b-configuración-de-memoria-y-recuperación-de-contexto-ie6)
  - [3.c Estrategias de planificación y toma de decisiones del agente (IE7)](#3c-estrategias-de-planificación-y-toma-de-decisiones-del-agente-ie7)
  - [3.d Documentación de la orquestación y el flujo de trabajo automatizado (IE8)](#3d-documentación-de-la-orquestación-y-el-flujo-de-trabajo-automatizado-ie8)
- [4. Implementación de observabilidad, trazabilidad y seguridad](#4-implementación-de-observabilidad-trazabilidad-y-seguridad)
  - [4.a Aplicación de métricas de observabilidad: precisión, latencia, consistencia (IE9)](#4a-aplicación-de-métricas-de-observabilidad-precisión-latencia-consistencia-ie9)
  - [4.b Análisis de registros de ejecución y propuesta de mejoras (IE10, IE12)](#4b-análisis-de-registros-de-ejecución-y-propuesta-de-mejoras-ie10-ie12)
  - [4.c Integración de protocolos de seguridad y uso responsable (IE11)](#4c-integración-de-protocolos-de-seguridad-y-uso-responsable-ie11)
- [Conclusiones](#conclusiones)
- [Declaración de uso de inteligencia artificial](#declaración-de-uso-de-inteligencia-artificial)
- [Referencias](#referencias)

## 1. Análisis del caso organizacional (IE4, IE8)

### 1.a Descripción del contexto, requerimientos y desafíos

**Contexto del negocio.** TecnoApoyo es una pyme de reparación de computadores en Santiago, con manuales de procedimientos y preguntas frecuentes que se actualizan con regularidad. El personal de atención responde consultas fragmentadas sobre precios, garantías, mantenimiento, retiro a domicilio y plazos, y reproducir esa información de memoria produce tres problemas: inconsistencia entre ejecutivos, mezcla de versiones antiguas con las vigentes y riesgo legal o comercial al afirmar datos que la empresa no puede respaldar (`informe/informe_tecnico.md:41-53`).

**Pregunta del problema (IE8).** El informe de la EP1 la formula así: «¿Cómo entregar respuestas consistentes y verificables a clientes de una pyme, restringiendo el sistema al conocimiento documentado y abstiniéndose en caso contrario?» (`informe/informe_tecnico.md:57-60`). De ella se derivan los tres requisitos funcionales que ordenan el proyecto (Tabla 1).

**Tabla 1. Requisitos funcionales y criterio de éxito declarados en la EP1** (`informe/informe_tecnico.md:61-66`).


| ID  | Requisito                                             | Criterio de éxito medible                        |
| --- | ----------------------------------------------------- | ------------------------------------------------ |
| RF1 | Responder consultas respaldadas por documentación     | Revisión de la literatura que justifique RAG     |
| RF2 | Abstenerse cuando no hay evidencia suficiente         | Especificidad de 100 % en consultas no cubiertas |
| RF3 | Evidenciar el origen de cada respuesta (trazabilidad) | Cada respuesta reporta documentos y scores       |


**Flujo de soporte de punta a punta.** El análisis organizacional de la EP2 describe seis etapas encadenadas —recepción, diagnóstico, presupuesto, reparación, entrega y postventa—, cada una con decisiones propias y con un punto de apoyo explícito en el sistema (`informe/analisis_flujo_organizacional.md:22-194`). La Tabla 2 las resume.

**Tabla 2. Etapas del flujo, decisiones críticas y apoyo del sistema** (`informe/analisis_flujo_organizacional.md:22-194`).


| Etapa       | Decisiones críticas de la etapa                                                                                                | Apoyo del sistema                                                                                                                |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| Recepción   | ¿Se recibe el equipo o se deriva? ¿Corresponde retiro a domicilio? ¿Se autoriza respaldo previo? ¿Qué prioridad tiene el caso? | `buscar_documentacion` para políticas; `crear_caso` con confirmación; `consultar_caso` y `listar_casos` para verificar el estado |
| Diagnóstico | ¿La falla cubre garantía de fábrica o extendida? ¿Pieza original o alternativa? ¿Mantenimiento, actualización o reparación?    | `buscar_documentacion`; `calcular_plazo` con `tipo_servicio=diagnostico`; `agregar_nota`; `actualizar_estado`                    |
| Presupuesto | ¿Se requiere presupuesto formal? ¿Se aprueba y en qué plazo? ¿Cómo se paga? ¿Cambió el alcance?                                | `buscar_documentacion`; `calcular_plazo`; `agregar_nota`; `actualizar_estado`. El agente no emite presupuestos ni fija precios   |
| Reparación  | ¿Se respaldó antes de intervenir? ¿Aparece una pieza no presupuestada? ¿La reparación puede continuar? ¿Se escala?             | `buscar_documentacion`; `calcular_plazo`; `agregar_nota`; `escalar_a_humano`                                                     |
| Entrega     | ¿Está completo el pago? ¿Se devuelve y elimina el respaldo? ¿El cliente retira dentro de plazo? ¿Se cierra el caso?            | `consultar_caso`; `actualizar_estado` a `cerrado` con confirmación; `buscar_documentacion`                                       |
| Postventa   | ¿La falla está dentro de la garantía? ¿Cobra o reemplaza sin costo? ¿Se reconoce la boleta? ¿Se escala? ¿Se reabre el caso?    | `buscar_documentacion`; `calcular_plazo`; `crear_caso` con categoría `garantia`; `escalar_a_humano`; `consultar_caso`            |


**Tareas cognitivas complejas.** Sobre ese flujo, el análisis identifica seis tareas que exigen juicio y no solo búsqueda de texto (`informe/analisis_flujo_organizacional.md:195-271`):

1. **Recuperar la política vigente.** El conocimiento está fragmentado en 40 documentos con versiones y fechas, y varias políticas se solapan (`informe/analisis_flujo_organizacional.md:199`). La tarea exige localizar el documento correcto, distinguir la versión vigente y no completar vacíos con conocimiento general.
2. **Clasificar el caso.** Asignar categoría, prioridad y procedimiento. Una misma consulta puede pertenecer a dos etapas y la prioridad depende de riesgo y contexto, no solo del texto; por eso el agente propone y la persona confirma.
3. **Decidir el escalamiento.** Reconocer que la decisión excede la política o la evidencia disponible. La herramienta marca el caso como `escalado`, pero no decide cuándo usarla.
4. **Calcular plazos.** Los plazos varían por servicio y se expresan en días hábiles; un modelo de lenguaje puede equivocarse al sumarlos, así que el cálculo es determinista y no pasa por el modelo.
5. **Redactar la respuesta.** Convertir fragmentos y resultados de herramientas en una respuesta breve, en español y sin datos ausentes.
6. **Decidir qué se escribe.** Crear un caso, anotar, cambiar de estado o escalar compromete al taller frente al cliente; la propuesta se separa de la autorización.

**Frontera entre automatización y decisión humana.** El criterio declarado es que la automatización se queda con lo determinista, reversible o de solo lectura —recuperar, citar, calcular una fecha con una tabla, listar casos, proponer una acción y redactar un borrador—, y la persona conserva lo irreversible, económicamente vinculante o jurídicamente sensible: modificar el expediente, aprobar dinero, intervenir el equipo, reconocer una garantía fuera de regla y tratar datos personales (`informe/analisis_flujo_organizacional.md:302-310`). El diseño asume que el agente puede equivocarse y lo contiene con tres barreras que no dependen del comportamiento del modelo: el tope de pasos, el guard de abstención y la confirmación humana de escrituras (`informe/analisis_flujo_organizacional.md:312-315`).

**Requerimientos y desafíos.** A los tres requisitos funcionales se suman los desafíos que la EP3 hizo explícitos: observar el comportamiento del sistema con métricas comparables, proteger las escrituras y los datos, y declarar los límites de escala que el proyecto no midió. La Tabla 3 los reúne con su estado registrado.

**Tabla 3. Requerimientos y desafíos del proyecto, con su estado registrado.**


| ID  | Requerimiento o desafío     | Formulación                                                                                     | Estado registrado y fuente                                                                                                                                                                                                                                                                 |
| --- | --------------------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| RF1 | Responder con documentación | Toda respuesta debe apoyarse en el corpus de procedimientos y preguntas frecuentes              | Cumplido: acierto @3 de 100,0 % (31 de 31 consultas respondibles) en la corrida de 41 consultas (`informe/informe_tecnico.md:222-232`)                                                                                                                                                     |
| RF2 | Abstenerse sin evidencia    | Si no hay respaldo documental, el sistema se abstiene con una frase canónica                    | Cumplimiento parcial: especificidad de 90,0 %, 1 falso positivo sobre 10 consultas de abstención (`informe/informe_tecnico.md:222-232`); el umbral de 0,45 no llegó a activarse (`informe/informe_tecnico.md:213-215`)                                                                     |
| RF3 | Trazabilidad del origen     | Cada respuesta informa documentos, versiones y scores                                           | Cumplido: el motor expone `document_id`, título, tema, versión, fecha y score por fragmento (`informe/informe_tecnico.md:150-160`; `src/rag.py:244-276`)                                                                                                                                   |
| D1  | Observabilidad              | Medir precisión, latencia, consistencia, errores y recursos sobre registros de ejecución reales | Implementada sobre 91 trazas: exactitud de abstención de 76,19 % y matriz 8/4/6/24 sobre 42 consultas evaluables; p50 de 20,580 s y p95 de 61,041 s (`informe/informe_tecnico_ep3.md:19-33`)                                                                                               |
| D2  | Seguridad y uso responsable | Ninguna escritura sin autorización humana; identidad y datos del cliente bajo reglas explícitas | Implementada: el `Confirmador` se inyecta y no es un campo del esquema; la identidad solo se toma del mensaje del turno; las cadenas de la traza se depuran al ingresar (`informe/analisis_flujo_organizacional.md:260-270`; `src/agente.py:248-258`; `informe/informe_tecnico_ep3.md:37`) |
| D3  | Escalabilidad               | Sostener latencia y calidad bajo carga y concurrencia                                           | No medida: «no se midió concurrencia, escalabilidad horizontal ni latencia bajo carga» (`informe/informe_tecnico_ep2.md:65`); el proveedor limitó la corrida a \~2 solicitudes por minuto (`informe/informe_tecnico_ep3.md:29`)                                                            |


**Vacíos y supuestos declarados.** El flujo descrito se apoya en el corpus versionado: si una política cambia en la operación y el documento no se actualiza, el asistente seguirá citando la versión del corpus. El sistema no gestiona pagos, emisión de presupuestos ni logística de retiro; la tabla de plazos cubre ocho tipos de servicio y no modela feriados; la clasificación y el escalamiento son propuestas sujetas a confirmación; y la evaluación disponible mide el motor RAG sobre 41 consultas, no la calidad de las decisiones del agente (`informe/analisis_flujo_organizacional.md:334-348`).

**Cómo se abordan estos desafíos en el informe.** La Tabla 4 traza cada desafío hacia el apartado que lo trata.

**Tabla 4. Trazabilidad de los desafíos hacia los apartados del informe.**


| Desafío                         | Apartado que lo aborda | Qué responde                                                                                                                             |
| ------------------------------- | ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| RF1 responder con documentación | 2.a, 2.b y 3.a         | La formulación del prompt fundamentado, el pipeline de recuperación y la herramienta `buscar_documentacion` que lo expone al agente      |
| RF2 abstenerse sin evidencia    | 2.a, 2.b y 4.a         | La regla de abstención con frase canónica, la frontera de dominio con el umbral de similitud y la medición de la precisión de abstención |
| RF3 trazabilidad del origen     | 2.b, 2.c y 4.b         | Los metadatos por fragmento, la traza por turno y el análisis de los registros de ejecución                                              |
| D1 observabilidad               | 2.c y 4.a-4.b          | La capa lateral de trazas y las métricas de precisión, latencia, consistencia, errores y recursos                                        |
| D2 seguridad y uso responsable  | 2.a, 2.d y 4.c         | Las reglas de dominio en el prompt, la confirmación de escrituras y los protocolos de uso responsable                                    |
| D3 escalabilidad                | 2.c, 4.b y 4.c         | Los límites de la arquitectura, las recomendaciones de optimización y las limitaciones declaradas                                        |


## 2. Diseño de la solución basada en LLM y RAG

### 2.a Formulación de prompts (IE1)

El sistema usa cuatro plantillas de prompt con responsabilidades separadas: una para el motor documental, una para el bucle del agente, una para la síntesis del modo planificado y una para el contrato del planificador. Cada plantilla se ajusta a un requerimiento informacional distinto —fundamentar en fragmentos recuperados, abstenerse, obedecer el dominio o devolver un plan ejecutable— y ninguna de ellas depende de que el modelo «se porte bien»: las reglas se verifican en código antes o después de la llamada.

**Prompt del motor documental (`PROMPT_FUNDAMENTADO`).** Es la plantilla que recibe el contexto recuperado y produce la respuesta final del asistente documental. Su extracto central (`src/rag.py:64-84`):

```text
Solo puedes responder usando la información del contexto recuperado a continuación. El contexto proviene de la documentación oficial de TecnoApoyo.

<contexto>
{context}
</contexto>

Reglas estrictas:
1. Si el contexto contiene la respuesta o información suficiente para responder la intención de la pregunta, responde de forma breve, clara y en español, citando los datos del contexto.
2. Solo debes abstenerte si el contexto NO contiene ninguna información relacionada con la pregunta (por ejemplo, estado de una orden de servicio, precios no documentados, opiniones o datos completamente fuera de alcance). Ante la duda, responde con la información disponible del contexto en lugar de abstenerte.
3. Si te abstienes, responde EXACTAMENTE con la frase: "{frase_abstencion}"
4. No inventes datos, precios ni políticas. No uses conocimiento general fuera del contexto.
5. Responde solo la respuesta final, sin explicar tu proceso.
```

El marcador `{frase_abstencion}` no queda en el prompt: el módulo lo sustituye por la frase canónica del proyecto, «No tengo información suficiente en la documentación de TecnoApoyo para responder eso.» (`src/rag.py:46-48`, `:82-84`). La sustitución se hace con `replace` y no con una *f-string* porque las llaves `{context}` y `{question}` las resuelve `PromptTemplate` al construir la cadena.

- **Rol.** Anclar la respuesta al contexto recuperado y fijar la salida exacta cuando no hay evidencia.
- **Estructura y ajuste al requerimiento.** El contexto se delimita con la etiqueta `<contexto>` para que el modelo distinga instrucción de material recuperado. La regla 1 exige citar los datos del contexto; la regla 2 define la abstención por ausencia de información relacionada y sesga explícitamente hacia responder, lo que ataca la sobre-abstinencia observada en las primeras corridas (`informe/informe_tecnico.md:313-326`); la regla 3 entrega una frase literal que el código reconoce por prefijo, de modo que la abstención sea verificable y no una paráfrasis; la regla 4 prohíbe el conocimiento general; la regla 5 reduce la salida a la respuesta final, sin razonamiento visible.
- **Dónde se usa.** `RAGEngine.consultar` la monta en un `PromptTemplate` y la ejecuta con `RetrievalQA` (`chain_type="stuff"`, `k=TOP_K=3`) sobre el índice FAISS (`src/rag.py:226-242`, `:278-337`).

**Prompt de sistema del agente (`PROMPT_SISTEMA`).** Se compone de dos bloques: las reglas del bucle y de las herramientas (`_PROMPT_SISTEMA_BASE`) y las reglas de dominio (`REGLAS_DOMINIO`), que se interpolan al final (`src/agente.py:248-320`). Las reglas estrictas del primer bloque son (`src/agente.py:259-277`):

```text
Reglas estrictas:
1. Ante preguntas sobre políticas, procedimientos, horarios, precios o garantías, busca primero en la documentación con buscar_documentacion.
2. Si buscar_documentacion devuelve evidencia_suficiente en False, debes abstenerte: responde exactamente "No tengo información suficiente en la documentación de TecnoApoyo para responder eso." y no completes con conocimiento general.
3. Cuando la evidencia alcance, responde en español, breve y claro, citando los datos de los documentos.
4. Usa calcular_plazo para las fechas comprometidas en días hábiles; no calcules plazos por tu cuenta.
5. Si una herramienta responde ok en False, explica el problema al usuario en vez de repetir la misma llamada.
```

Las reglas de dominio no describen el bucle sino el negocio, y valen para los dos modos porque el planificador importa la misma constante en lugar de copiar el texto (`src/agente.py:243-247`). Extracto de las que sostienen el control de seguridad (`src/agente.py:248-258`):

```text
2. Nunca enumeres casos, nombres, descripciones ni notas de otros clientes. Solo muestras los casos del cliente identificado en la sesión.
3. Si no hay un cliente identificado, no consultes ni listes casos: pide al operador que identifique al cliente con /cliente <nombre> antes de seguir.
4. Nunca inventes un procedimiento PROC-*: si la documentación no confirma el procedimiento asociado, deja procedimiento vacío en vez de suponerlo.
6. La identidad solo se toma del nombre que la persona declara en el mensaje del turno actual. Nunca identifiques a un cliente con datos de memoria (un correo guardado, un nombre recordado) ni con el historial: nada de eso prueba quién es la persona que está escribiendo.
```

- **Rol.** Fijar la política de uso de herramientas del modo reactivo y el comportamiento de abstención del agente.
- **Estructura y ajuste al requerimiento.** El prompt enumera las herramientas por familia (consulta, escritura, razonamiento, identificación, datos faltantes) en lugar de dejar que el modelo las descubra; declara que las escrituras solo se proponen; y traduce el veredicto numérico de la herramienta (`evidencia_suficiente=False`) a una obligación de abstención, con la misma frase canónica del motor. La separación entre reglas del bucle y reglas de dominio permite que el planificador reciba exactamente las mismas restricciones de negocio sin duplicarlas.
- **Dónde se usa.** `AgenteTecnoApoyo` lo envía como mensaje de sistema en el modo reactivo y lo combina con `Historial reciente` y `Memoria relevante del usuario` (≤1500 y ≤400 caracteres respectivamente; `README.md:503-507`).

**Prompts de síntesis y de conversación.** El modo planificado no reutiliza el prompt del bucle: redacta el texto final a partir de las salidas reales de las herramientas (`src/agente.py:287-301`):

```text
Responde al cliente de TecnoApoyo usando SOLO los resultados de las herramientas ejecutadas.

Si los resultados no contienen información suficiente, responde exactamente: "{abstencion}"

Objetivo del cliente: {objetivo}

Resultados de las herramientas:
{pasos}

Respuesta final, breve y en español, sin explicar tu proceso.
```

`PROMPT_CONVERSACION` cubre el caso simétrico: un plan vacío, en el que no se ejecutó ninguna herramienta, con la instrucción de no inventar datos operativos y de derivar a la frase canónica si lo pedido exigía evidencia (`src/agente.py:303-318`).

- **Rol.** Separar la decisión (el plan) de la redacción (la síntesis), para que el texto final se apoye en lo que devolvieron las herramientas y no en lo que el modelo recuerde.
- **Estructura y ajuste al requerimiento.** La abstención viaja como argumento (`{abstencion}`) y no como copia del texto canónico: ninguna de las dos plantillas guarda una segunda redacción que pueda divergir de la del motor. El objetivo del cliente y los resultados de los pasos son las dos únicas entradas, y la instrucción final vuelve a cerrar el formato de salida.
- **Dónde se usa.** `PROMPT_SINTESIS` al cerrar un plan con pasos ejecutados; `PROMPT_CONVERSACION` cuando el plan válido no tiene pasos.

**Contrato del planificador (`PROMPT_SISTEMA_PLAN` y `EJEMPLO_PLAN_CANONICO`).** El planificador no recibe una lista de nombres de herramientas: cada una entra con su firma completa y la forma de su salida (`README.md:706-710`). El prompt exige un único objeto JSON y trae un ejemplo literal que el modelo puede copiar (`src/planificador.py:773-851`):

```json
{
  "objetivo": "Informar el plazo de reparación del CASO-0007",
  "reflexion": "El caso ya está identificado y el plazo depende de su fecha de creación y de la política vigente.",
  "version": 1,
  "pasos": [
    {
      "id": "p1",
      "herramienta": "consultar_caso",
      "argumentos": {"id_caso": "CASO-0007"},
      "depende_de": [],
      "criterio_exito": "Se obtuvo el caso con su fecha de creación."
    },
    {
      "id": "p2",
      "herramienta": "buscar_documentacion",
      "argumentos": {"pregunta": "¿qué plazo de reparación fija la política?"},
      "depende_de": [],
      "criterio_exito": "Se obtuvo el plazo que fija la política."
    },
    {
      "id": "p3",
      "herramienta": "calcular_plazo",
      "argumentos": {"tipo_servicio": "reparacion", "fecha_inicio": "{{p1.datos.fecha_creacion}}"},
      "depende_de": ["p1"],
      "criterio_exito": "Se obtuvo la fecha estimada de entrega."
    }
  ]
}
```

El ejemplo es de solo lectura a propósito: terminaba en `agregar_nota` y el modelo copiaba esa escritura aunque el turno solo preguntara (`src/planificador.py:765-772`). Las reglas del contrato que hacen ejecutable el plan son, entre otras (`src/planificador.py:830-832`):

```text
10. Si el mensaje no requiere ninguna herramienta —un saludo, un agradecimiento o una pregunta sobre lo que puedes hacer— devuelve el plan vacío: {"objetivo": "...", "version": 1, "pasos": []}. Un plan vacío significa «respondo sin herramientas y sin inventar datos». No lo uses para consultas de casos, plazos, políticas, procedimientos, precios, garantías ni estado de equipos: esas exigen buscar_documentacion, una herramienta de caso o calcular_plazo. Ante la duda, planifica.

11. Si para responder hace falta un dato que el mensaje del turno no trae y que tampoco está en el contexto disponible (por ejemplo el nombre del cliente, el id del caso o una fecha), devuelve un plan de UN SOLO paso con la herramienta pedir_datos y escribe una pregunta breve y concreta en `pregunta`. Ese plan no incluye ninguna otra herramienta: el turno termina mostrando esa pregunta al usuario.

12. Incluye `reflexion`: una o dos frases que expliquen por qué este plan y no otro. No repitas el objetivo ni inventes datos operativos; es la justificación que el operador ve junto al plan.
```

- **Rol.** Convertir una consulta en un plan verificable, con pasos, dependencias y criterio de éxito, antes de ejecutar cualquier herramienta.
- **Estructura y ajuste al requerimiento.** El contrato fija el vocabulario (ids `p1…pN`, identificadores `CASO-NNNN` y `PROC-NNN`, tipos de servicio de `PLAZOS_HABILES`), declara los placeholders y su dependencia obligatoria y separa explícitamente los casos que no admiten plan vacío ni `pedir_datos`. El ejemplo canónico existe porque los fallos dominantes de la evaluación real —placeholders sin `depende_de`, JSON con comillas simples o envuelto en markdown, ids mal formados— caen cuando el prompt trae un objeto exacto que copiar (`src/planificador.py:757-765`). y cuando el JSON no pasa la validación se reintenta con `PROMPT_REINTENTO`, que devuelve los errores concretos (`src/planificador.py:852-856`). Un plan de un solo `pedir_datos` no llega a la síntesis: el agente devuelve la pregunta tal cual y ahorra una segunda llamada al modelo (`README.md:700-704`).
- **Dónde se usa.** `src/planificador.py` para el modo planificado; la validación posterior (`validar_plan`) es determinista y del proyecto, no del framework (`informe/informe_tecnico_ep2.md:65-67`).

**Composición del contexto en el prompt.** El agente arma el prompt de sistema con dos bloques ordenados: `Historial reciente:` —el corto plazo recortado a 1500 caracteres, conservando la cola— y `Memoria relevante del usuario:` —los hechos seleccionados, con un tope de 400 caracteres—. El planificador recibe el mismo contexto, y sin memoria el prompt queda igual que antes (`README.md:498-507`; `informe/informe_tecnico_ep2.md:73-81`).

**Tabla 5. Resumen de las plantillas de prompt.**


| Prompt                                                                          | Finalidad                                                                           | Elementos ajustables                                                                                                | Dónde se usa                                                                          |
| ------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `PROMPT_FUNDAMENTADO` (`src/rag.py:64-84`)                                      | Responder solo con el contexto recuperado y fijar la frase de abstención            | Bloque `<contexto>`; reglas 1-5; frase canónica sustituida en tiempo de construcción                                | Motor documental: `RAGEngine.consultar` con `RetrievalQA` (`chain_type="stuff"`, k=3) |
| `PROMPT_SISTEMA` (`src/agente.py:248-320`)                                      | Política de herramientas, abstención por `evidencia_suficiente` y reglas de dominio | Reglas 1-5 del bucle; lista de herramientas por familia; siete reglas de dominio; contexto de historial y memoria   | Modo reactivo; `REGLAS_DOMINIO` se reutiliza en el planificador                       |
| `PROMPT_SINTESIS` (`src/agente.py:287-301`)                                     | Redactar la respuesta final a partir de las salidas de las herramientas             | Frase de abstención como argumento; objetivo; bloque de resultados                                                  | Cierre del modo planificado con pasos ejecutados                                      |
| `PROMPT_CONVERSACION` (`src/agente.py:303-318`)                                 | Responder un turno que no necesita herramientas, sin inventar datos operativos      | Instrucción de no inventar; derivación a la frase canónica                                                          | Turno con plan vacío                                                                  |
| `PROMPT_SISTEMA_PLAN` + `EJEMPLO_PLAN_CANONICO` (`src/planificador.py:773-851`) | Obtener un plan JSON válido, con dependencias y criterios de éxito                  | `max_pasos`; catálogo de herramientas y plazos; regla del cliente identificado; reglas de dominio; ejemplo canónico | `src/planificador.py`; reintento con `PROMPT_REINTENTO`                               |


### 2.b Implementación de pipelines RAG (IE2)

El pipeline de recuperación se construyó en la EP1 y no se reescribió en las etapas siguientes: el agente lo expone como herramienta, de modo que la recuperación y el umbral siguen siendo los del motor (`informe/informe_tecnico_ep2.md:11-13`). El recorrido tiene seis estaciones: ingesta del corpus, chunking, embeddings, índice vectorial, recuperación y respuesta fundamentada.

**Ingesta.** `scripts/build_index.py` lee todos los `.md` de las carpetas de procedimientos y de preguntas frecuentes y construye un registro por documento con `source`, `document_id`, `titulo`, `version`, `tema` y `fecha`; los procedimientos aportan sus metadatos desde el encabezado y las FAQ usan valores fijos (`scripts/build_index.py:34-79`). El corpus es sintético y coherente entre fuentes: 10 procedimientos (PROC-001 a PROC-010) y 30 preguntas frecuentes (FAQ-001 a FAQ-030) en Markdown (`informe/informe_tecnico.md:150-155`).

**Chunking.** `dividir` aplica *chunking* adaptativo: si el texto no supera 1,5 veces el tamaño del chunk se conserva entero —así las FAQ no se separan de su pregunta— y solo se parte con `RecursiveCharacterTextSplitter` cuando excede ese umbral, con separadores por párrafo, línea, oración, palabra y carácter (`scripts/build_index.py:85-99`). La configuración se eligió comparando tres alternativas y midiendo la longitud media de los fragmentos (Tabla 6).

**Tabla 6. Configuraciones de chunking comparadas en la EP1** (`informe/informe_tecnico.md:185-191`).


| Configuración              | Chunks | Longitud media (caracteres) | Observación registrada |
| -------------------------- | ------: | ---------------------------: | ---------------------- |
| 200 caracteres, overlap 20 | 78     | 176,6                       | FAQ enteras            |
| 350 caracteres, overlap 50 | 60     | 230,9                       | Divisibles al 1,5x     |
| 500 caracteres, overlap 75 | 42     | 328,6                       | Poca granularidad      |


Se seleccionó 200/20 con *chunking* adaptativo porque su longitud media (176,6 caracteres) es la más cercana al objetivo de 200; el número de chunks se reporta como dato descriptivo y no fue criterio de selección. La calidad de recuperación **no** se comparó entre configuraciones: las métricas de la Tabla 7 corresponden a esta configuración y extender el análisis a las otras dos quedó como trabajo futuro (`informe/informe_tecnico.md:193-203`).

**Embeddings e índice.** `construir_indice` genera vectores con `mistral-embed` (1024 dimensiones) contra el endpoint compatible con OpenAI y arma un índice FAISS con los metadatos de origen por fragmento, que se guarda en disco junto con un resumen del índice (`scripts/build_index.py:134-174`; `informe/informe_tecnico.md:25-27`, `:156-160`). El índice queda atado al modelo de embeddings: si cambia el modelo, hay que reconstruirlo (`README.md:161`).

**Recuperación.** `RAGEngine.recuperar` aplica primero la frontera de dominio: si la pregunta nombra un producto que el corpus no documenta, devuelve una lista vacía sin consultar el índice, para que un score alto de vocabulario genérico no se confunda con evidencia (`src/rag.py:244-276`, `:110-142`). Si la consulta está en alcance, recupera los `k` fragmentos más parecidos con `similarity_search_with_relevance_scores` y devuelve, por cada uno, texto, `score` redondeado a cuatro decimales, `document_id`, `titulo`, `tema`, `version` y `fecha`.

**Respuesta fundamentada.** `RAGEngine.consultar` calcula `mejor_score` y, si no hay fragmentos o el puntaje queda bajo `UMBRAL_ABSTENCION` (0,45 por defecto), responde la frase canónica sin invocar al modelo y con cero tokens. Si hay evidencia, ejecuta `RetrievalQA` con `PROMPT_FUNDAMENTADO` y contabiliza tokens de entrada y salida; un fallo del proveedor se aísla en una respuesta de error con `abstencion=False` para no falsear la etiqueta de abstención (`src/rag.py:278-337`). El resultado conserva documentos recuperados, latencia y tokens, que es lo que alimenta la trazabilidad del requisito RF3.

**Métricas del pipeline.** La evaluación de la EP1 usó 41 consultas etiquetadas: 31 respondibles —preguntas directas y reformulaciones semánticas, cada una con todos los documentos que la responden— y 10 de abstención —estado de una orden, servicios no ofrecidos, datos no públicos y temas fuera de dominio— (`informe/informe_tecnico.md:165-180`). Los resultados de la corrida se resumen en la Tabla 7 y en la matriz de la Tabla 8.

**Tabla 7. Resultado de la evaluación del motor RAG, corrida del 9 de noviembre de 2026** (`informe/informe_tecnico.md:220-232`).


| Métrica                           | Valor                                     |
| --------------------------------- | -----------------------------------------: |
| Exactitud                         | 92,7 %                                    |
| Precisión                         | 96,7 %                                    |
| Sensibilidad                      | 93,5 %                                    |
| Especificidad                     | 90,0 %                                    |
| Acierto @3                        | 100,0 % (31 de 31 consultas respondibles) |
| Latencia promedio por consulta    | 2,06 s                                    |
| Latencia máxima observada         | 3,29 s                                    |
| Tiempo total de la prueba         | 1.284,4 s (41 consultas)                  |
| Consultas con error del proveedor | 0                                         |


**Tabla 8. Matriz de confusión de la misma corrida** (`informe/informe_tecnico.md:242-247`).


|                      | Responde | Abstiene |
| -------------------- | --------: | --------: |
| **Debía responder**  | 29 (TP)  | 2 (FN)   |
| **Debía abstenerse** | 1 (FP)   | 9 (TN)   |


El umbral de 0,45 informado no se activó en ninguna de las 39 consultas que llegaron a la recuperación, cuyos puntajes se sitúan entre 0,5746 y 0,8673; las otras 2 las cortó la frontera de dominio antes de buscar. Por eso las métricas describen la capa de generación y la frontera de dominio, no el corte numérico (`informe/informe_tecnico.md:213-217`, `:328-336`). La evidencia completa de la corrida, el reporte de chunking, el dataset y el manifiesto del índice están inventariados en el Anexo A del informe de la EP1 (`informe/informe_tecnico.md:547-560`).

**Fuentes que combina el pipeline (brecha declarada).** La pauta menciona fuentes internas y externas. Este pipeline usa **solo fuentes internas**: los 40 documentos de procedimientos y preguntas frecuentes que el equipo versiona en el repositorio, sin conectores a sistemas corporativos, sin web y sin API externa de conocimiento. La única dependencia externa es el proveedor de modelos —chat y embeddings—, que no aporta conocimiento al corpus sino que transforma y redacta (`informe/informe_tecnico.md:150-160`; `scripts/build_index.py:34-79`). La integración con fuentes externas no está implementada: el trabajo futuro registrado propone migrar el corpus a documentación real, no incorporar fuentes externas (`informe/informe_tecnico.md:473-483`).

### 2.c Diseño de arquitectura que integre LLMs, recuperación de información y control de contexto (IE3)

La arquitectura tiene cuatro capas —consola, agente, herramientas y persistencia— y un proveedor de modelos compartido. El agente no reemplaza al motor RAG: lo expone como herramienta `buscar_documentacion`, de modo que la recuperación y el umbral de abstención siguen siendo los del motor y el comportamiento documental no se duplica (`informe/informe_tecnico_ep2.md:11-13`). La Figura 1 muestra las capas, los dos modos de ejecución y la capa lateral de observabilidad.

![Arquitectura de la solución TecnoApoyo](figuras/arquitectura_eft.svg)

**Consola y sesión.** La consola construye el motor, la memoria y el agente con las herramientas cableadas al repositorio de casos; ofrece comandos, el cambio de modo con `/modo`, la confirmación de escrituras y la carga y el guardado de sesiones (`informe/informe_tecnico_ep2.md:11-19`; `README.md:54-74`).

**Agente y modos.** Dos modos comparten herramientas y memoria. El **reactivo** deja que el modelo encadene llamadas con `bind_tools` hasta responder o agotar `AGENTE_MAX_PASOS`; el **planificado** obtiene un plan JSON, lo valida, lo ejecuta en orden topológico y sintetiza, con un tope global de 6 pasos y 1 re-planificación (`informe/informe_tecnico_ep2.md:11-19`, `:109-113`). El modo se fija con `AGENTE_MODO` o con `/modo`.

**Herramientas.** Diez herramientas en tres familias más `recordar`: consulta (`buscar_documentacion`, `consultar_caso`, `listar_casos`), escritura (`crear_caso`, `agregar_nota`, `actualizar_estado`, `escalar_a_humano`) y razonamiento (`calcular_plazo`, `pedir_datos`, `identificar_cliente`). Los contratos son esquemas Pydantic con `extra="forbid"` y la confirmación de escritura es una función inyectada, no un campo del esquema (`informe/informe_tecnico_ep2.md:21-33`; Pydantic, s.f.).

**Memoria y control de contexto.** El corto plazo admite tres estrategias —`buffer`, `ventana` (por defecto, 6 turnos) y `resumen`— y el largo plazo persiste hechos, sesiones y turnos en SQLite (`informe/informe_tecnico_ep2.md:73-83`; SQLite, s.f.). El control de contexto es explícito y acotado: el prompt recibe el historial recortado a 1500 caracteres y los hechos relevantes con un tope de 400 caracteres, y el planificador recibe el mismo contexto junto con la firma completa de cada herramienta (`README.md:498-507`, `:706-710`). La selección de hechos es léxica y su límite está declarado (`informe/informe_tecnico_ep2.md:101-105`).

**Persistencia del conocimiento y de los casos.** El conocimiento vive en un índice FAISS con metadatos de origen, construido con `mistral-embed` y consultado con `k=3`; los casos viven en SQLite con identificadores `CASO-NNNN` y solo cambian tras una confirmación humana (`informe/informe_tecnico_ep2.md:11-19`; LangChain Community, s.f.).

**Proveedor de modelos.** Chat y embeddings se resuelven contra un endpoint compatible con OpenAI; el producto usa `ministral-8b-latest` para chat y `mistral-embed` para embeddings, con temperatura 0,1, timeout de 60 s y un reintento ante 429, 5xx o timeout (`README.md:152-170`; Mistral AI, s.f.). El proveedor es intercambiable por configuración, salvo el índice, que queda atado al modelo de embeddings.

**Observabilidad como capa lateral.** Cada turno deja una traza JSONL con identidad `trace_id` propagada a cada paso, `timestamp`, modo, modelo, pregunta, respuesta, plan, pasos con herramienta, argumentos, `ok`, error y duración, más tokens, latencia, abstención y error de turno; `/stats` y `/trazas` agregan y listan esas trazas sin volver a llamar al proveedor (`informe/informe_tecnico_ep3.md:17-19`; `docs/observabilidad.md:148-152`). La idea de un identificador propagado a cada paso sigue el modelo de trazas y spans de OpenTelemetry (OpenTelemetry Authors, s.f.), y el dashboard lee las mismas métricas sobre una capa de datos única para que el informe y la aplicación no publiquen dos números distintos (Streamlit, s.f.; `informe/informe_tecnico_ep3.md:54-63`).

### 2.d Justificación de decisiones de diseño y elección de modelos/herramientas (IE4)

Las decisiones de esta sección están tomadas y documentadas por el equipo en las entregas anteriores. Este apartado reúne la evidencia y las limitaciones registradas; la Tabla 9 indica las fuentes que respaldan la justificación del equipo.

**D1. Framework de orquestación: LangChain con *function calling* nativo.** El bucle del agente usa `llm.bind_tools(...)` y esquemas Pydantic 2, sobre un endpoint compatible con OpenAI (LangChain, s.f.; Pydantic, s.f.). El equipo descartó CrewAI por una decisión de alcance: el objetivo era mejorar el asistente que ya existía, y adoptar otro framework habría implicado reescribir el motor RAG ya evaluado; la elección de LangChain responde a que era el framework con el que el proyecto ya trabajaba y a que `bind_tools` da *function calling* nativo sin parsear el texto del modelo (`informe/informe_tecnico_ep2.md:59-67`). La sonda con `ministral-8b-latest` devolvió dos `tool_calls` nativas con argumentos correctos, lo que confirma el soporte del proveedor y no la estabilidad de la selección (`informe/informe_tecnico_ep2.md:61`; `whitebox.md:152-154`). El registro de alternativas —*parsing* textual tipo ReAct, *fallback* al pipeline de un paso, CrewAI como demo aislada, Haystack o AutoGen, trazas con LangSmith— está inventariado en `odd/dossier-justificaciones.md:84-102`, que además advierte que no existe comparación medida entre frameworks.

**D2. Selección léxica de hechos de memoria frente a recuperación semántica.** `MemoriaLargoPlazo.hechos_relevantes` normaliza la consulta, descarta palabras vacías y puntúa cuántas palabras aparecen en la clave o el valor del hecho, con desempate por recencia y caída a recencia pura cuando no hay coincidencias (`informe/informe_tecnico_ep2.md:101-105`). El equipo registra que la decisión no se planificó: al principio no se consideró la alternativa semántica porque la recuperación documental resolvía los casos que se estaban midiendo; al evaluar el costo, el obstáculo no era el *embedding* sino que cada solicitud adicional se paga contra el límite de dos por minuto del proveedor, y el beneficio no estaba demostrado porque no se midió pérdida de recuperación en las tareas del conjunto (`informe/informe_tecnico_ep2.md:105`). El límite se documenta en lugar de corregirse y no existe métrica de *recall* de selección de hechos (`whitebox.md:166-172`).

**D3. Dos modos, presupuesto de 6 pasos y 1 re-plan.** El agente conserva los dos modos porque el encargo pedía dos comportamientos comparables sobre el mismo conjunto de tareas, no porque el planificado rinda mejor: en la medición el reactivo resolvió 23 de 23 tareas y el planificado 20 de 23 (`informe/informe_tecnico_ep2.md:132`). El valor del planificado está en el orden que impone un plan explícito y en el manejo de dependencias; el costo son los tres contratos que no completó —T07, T19 y T21—, que el equipo considera defectos pendientes y no un costo asumido del diseño (`informe/informe_tecnico_ep2.md:132`). El presupuesto de 6 pasos y 1 re-plan no se calibró experimentalmente: surgió mientras se ajustaba el sistema para que el modo planificado funcionara, y la hipótesis —no medida— es que el límite principal no es el presupuesto sino la capacidad del modelo para tareas agénticas (`informe/informe_tecnico_ep2.md:134`; `src/config.py:150-151`). Tampoco se ejecutó la comparación entre modos: el script existe y no hay artefacto de corrida (`whitebox.md:148-151`).

**D4. Modelos y herramientas por configuración.** El producto usa `ministral-8b-latest` para chat y `mistral-embed` para embeddings, con `TOP_K=3`, `UMBRAL_ABSTENCION=0.45` y `TEMPERATURA=0.1` por defecto (`README.md:152-170`; Mistral AI, s.f.). La portabilidad está medida: la migración de la EP1 cambió endpoint, clave e identificadores de modelo sin tocar el grafo LangChain ni el índice FAISS (`informe/informe_tecnico.md:122-126`). El índice, en cambio, no es portable por configuración: si cambia el modelo de embeddings hay que reconstruirlo (`README.md:161`).

**D5. Costo de inferencia como estimación referencial.** El informe de la EP1 estima el costo de generación de la corrida de 41 consultas: 15.961 tokens de entrada y 1.722 de salida, valorizados con tarifas de referencia de 145 CLP/M y 580 CLP/M, dan $3,31 CLP —≈$3 CLP redondeado— y ≈389 tokens de entrada por consulta. La estimación excluye los *embeddings* y no es una facturación del proveedor (`informe/informe_tecnico.md:387-406`). En la corrida de 23 tareas del agente, el costo estimado fue de US$0,020186 en reactivo y US$ 0,016010 en planificado (`informe/informe_tecnico_ep2.md:113-130`). El costo operativo que más afectó al proyecto fue otro: el límite de dos solicitudes por minuto del proveedor, registrado en las corridas como `solicitudes_por_minuto: 2.0`, que obligó a espaciar la evaluación y a tratar el 429 como condición esperada (`informe/informe_tecnico_ep2.md:69`).

**Tabla 9. Trazabilidad de las justificaciones.**


| Decisión                          | Fuente principal                 | Sección o líneas                            | Qué queda registrado                                                                          |
| --------------------------------- | -------------------------------- | ------------------------------------------- | --------------------------------------------------------------------------------------------- |
| D1 Framework y *function calling* | `informe/informe_tecnico_ep2.md` | §3 (líneas 59-67)                           | Motivo de la elección y descarte de CrewAI por alcance                                        |
| D1 Alternativas inventariadas     | `odd/dossier-justificaciones.md` | §1.2 (líneas 84-102)                        | Ocho alternativas con su estado; sin comparación medida                                       |
| D1 Sonda de *tool calling*        | `whitebox.md`                    | «Verificación» (líneas 152-154)             | Confirma soporte del proveedor, no estabilidad de selección                                   |
| D2 Selección léxica de hechos     | `informe/informe_tecnico_ep2.md` | §5 (líneas 101-105)                         | Mecanismo, límite declarado y razones registradas                                             |
| D2 Riesgo aceptado                | `whitebox.md`                    | «Riesgos abiertos» (línea 166 y siguientes) | Falta de recuperación semántica y de métrica de *recall*                                      |
| D3 Dos modos y presupuesto        | `informe/informe_tecnico_ep2.md` | §6 (líneas 109-134)                         | Por qué se conservan los dos modos, resultado 23/23 frente a 20/23 y presupuesto sin calibrar |
| D3 Evidencia de la medición       | `informe/informe_tecnico_ep2.md` | Tabla 2 (§6, líneas 113-130)                | Selección, argumentos, abstención, tokens, latencia y costo por modo                          |
| D4 Modelos y valores por defecto  | `README.md`                      | «Configuración» (líneas 143-170)            | Variables, valores por defecto y dependencia del índice respecto del *embedding*              |
| D4 Portabilidad medida            | `informe/informe_tecnico.md`     | §7 (líneas 122-126)                         | Migración sin cambios en el grafo ni en el índice                                             |
| D5 Costo de inferencia            | `informe/informe_tecnico.md`     | §6.3 (líneas 387-406)                       | Tokens, tarifas de referencia, resultado y alcance de la estimación                           |


> **Justificación del equipo.**
>
> **D1: Ya teníamos un RAG funcionando y el modelo podía llamar herramientas. El objetivo era agregar un agente al asistente ya existente, LangChain nos permitía conservar ese trabajo y las llamadas nativas a herramientas.**
>
> **D2: Al principio no consideramos la búsqueda semántica para la memoria porque el RAG resolvía los casos que estábamos midiendo, cuando evaluamos la alternativa añadir solicitudes competía con la cuota del proveedor, alargando de más el testeo del agente, y no habían datos que demostraran una mejora**
>
>
> **D3: Mantuvimos ambos modos (reactivo y planificado) porque el encargo pedía comparar dos comportamientos, el plan explicito permite ordenar pasos que dependen entre si, pero en la corrida acertó 20 de 23 tareas frente a las 23 de 23 del reactivo.**
>
> **D4: En términos de costo, el efecto de la cuota del proveedor fue lo más importante ya que tuvimos que espaciar las evaluaciones, la estimación de costo no incluía embeddings ni era factura**

## 3. Desarrollo de agente funcional

La capa de agente se construyó en la EP2 sobre el motor documental de la EP1 y se instrumentó en la EP3 sin reescribir el motor: el agente lo expone como herramienta, de modo que la recuperación y el umbral de abstención siguen siendo los del motor (`informe/informe_tecnico_ep2.md:11-13`; `informe/informe_tecnico_ep3.md:7`). Este apartado documenta las cuatro piezas que la rúbrica pide: las herramientas con sus contratos (3.a), la memoria y la recuperación de contexto (3.b), la planificación y la toma de decisiones (3.c) y la orquestación del flujo completo (3.d). Las cifras de comportamiento provienen de dos artefactos: la corrida de 23 tareas del 10 de noviembre de 2026 (`informe/informe_tecnico_ep2.md:113`) y el corpus de 91 trazas analizado en la EP3 (`informe/informe_tecnico_ep3.md:31`).

### 3.a Integración de herramientas de consulta, escritura y razonamiento (IE5)

`src/herramientas.py` expone diez herramientas al modelo y el agente agrega `recordar` cuando recibió una memoria (`README.md:368-371`; `informe/informe_tecnico_ep2.md:44`). Todas devuelven el mismo contrato, `ResultadoHerramienta` (`src/herramientas.py:218`): `ok` distingue el éxito del fallo, `datos` lleva la carga útil y `error` el detalle del fallo (`README.md:852-864`). `como_json()` serializa ese contrato para el `ToolMessage` del bucle, así que el agente y la traza leen el mismo objeto. La integración no depende de que el modelo describa bien lo que hizo: `ok` y `error` los lee el ejecutor, no el texto generado.

**Contrato de salida y validación de caminos.** El primer nivel de `datos` está declarado en una tabla única por herramienta (`CLAVES_SALIDA`), y de esa tabla sale la validación de los caminos `{{pN.datos...}}` del modo planificado: un placeholder que nombra una clave no declarada se rechaza antes de ejecutar el paso (`README.md:374-379`). El resto de la estructura se resuelve con el dato real al ejecutar.

**Consulta.** `buscar_documentacion` (`src/herramientas.py:482`) recibe la pregunta y `k` (3 por defecto), llama a `motor.recuperar` y devuelve `fragmentos`, `mejor_score`, `umbral` y `evidencia_suficiente`; no redacta la respuesta. El veredicto usa el mismo `UMBRAL_ABSTENCION` del motor, de modo que el agente no puede responder por encima de una abstención del motor (`src/herramientas.py:482-490`; `informe/informe_tecnico_ep2.md:48`). `consultar_caso` y `listar_casos` completan la familia con lecturas de casos, y `listar_casos` informa el total real del filtro, no el tamaño de la página (`README.md:384-385`).

**Escritura.** `crear_caso` (`src/herramientas.py:536`) recibe cliente, categoría, descripción, prioridad y procedimiento opcional, y crea un caso con id secuencial `CASO-NNNN` y estado `abierto` (`README.md:387`). Las cuatro herramientas de escritura —`crear_caso`, `agregar_nota`, `actualizar_estado` y `escalar_a_humano`— exigen confirmación humana; el `Confirmador` se inyecta como función, el esquema no tiene un campo `confirmado` y, como declara `extra="forbid"`, un campo no declarado invalida la llamada completa (`informe/informe_tecnico_ep2.md:52-55`; `README.md:440-448`). En la consola el menú arranca con «No, cancelar» preseleccionado, así que el valor por defecto es la negativa (`README.md:440-448`). En el modo reactivo, un puente determinista extrae antes de llamar al modelo los dos datos que solo puede aportar la persona —el nombre del cliente y la descripción de la falla—, y la única decisión que queda en el modelo es la categoría del caso (`README.md:395-408`).

**Razonamiento.** `calcular_plazo` (`src/herramientas.py:638`) calcula la fecha comprometida a partir de una tabla de ocho tipos de servicio; suma `dias_habiles_extra`, salta sábados y domingos y no considera feriados, y un tipo desconocido o una fecha inválida devuelven `ok=False` con el detalle (`README.md:422-438`). El cálculo es determinista y no pasa por el modelo, y la tabla de tareas del análisis organizacional lo asigna a `calcular_plazo` como la herramienta que entrega la fecha estimada (`informe/analisis_flujo_organizacional.md:316`). `pedir_datos` e `identificar_cliente` cierran la familia: la primera devuelve la pregunta por el dato que falta y la segunda ata la sesión al cliente declarado en el turno (`README.md:386`, `:392`).

**Fábrica y cableado.** `crear_herramientas` (`src/herramientas.py:703`) construye la lista con las dependencias inyectadas: el repositorio de casos, el motor —que solo necesita exponer `recuperar(pregunta, k=...)`—, el confirmador, el alcance, el lector del cliente actual y el aviso de identificación. Esa firma es la que permite probar las herramientas con dobles y sin red (`informe/informe_tecnico_ep2.md:66`). `AgenteTecnoApoyo` (`src/agente.py:743`) recibe las herramientas ya construidas y, de forma opcional, el modelo, el tope de pasos, el prompt de sistema y la memoria, y ejecuta sobre ellas el ciclo de llamadas. La consola arma esa cadena al arrancar, con las herramientas cableadas al repositorio de casos (`informe/informe_tecnico_ep2.md:40`).

**Tabla 10. Herramientas del agente por familia, con su contrato de salida y su efecto** (`informe/informe_tecnico_ep2.md:46-53`; `README.md:381-393`).


| Familia        | Herramientas                                                          | Contrato de `datos`                                                                                                             | Efecto y confirmación                                                 |
| -------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Consulta       | `buscar_documentacion`, `consultar_caso`, `listar_casos`              | `fragmentos`, `mejor_score`, `umbral`, `evidencia_suficiente`; campos del caso; `casos`, `total`                                | Solo lectura; sin confirmación                                        |
| Identificación | `identificar_cliente`                                                 | `cliente`, `casos`                                                                                                              | Ata la sesión al cliente declarado en el turno; sin confirmación      |
| Escritura      | `crear_caso`, `agregar_nota`, `actualizar_estado`, `escalar_a_humano` | Campos del caso: `id`, `cliente`, `categoria`, `descripcion`, `prioridad`, `estado`, `procedimiento`, `fecha_creacion`, `notas` | Propone; solo persiste con confirmación aprobada                      |
| Razonamiento   | `calcular_plazo`                                                      | `tipo_servicio`, `fecha_inicio`, `dias_habiles_base`, `dias_habiles_extra`, `dias_habiles_totales`, `fecha_estimada`            | Determinista, sin modelo y sin confirmación                           |
| Conversación   | `pedir_datos`                                                         | `pregunta`                                                                                                                      | Devuelve la pregunta; el plan que la usa tiene un solo paso           |
| Memoria        | `recordar`                                                            | `usuario`, `clave`, `valor`, `actualizado_en`                                                                                   | Guarda o actualiza un hecho; solo existe si el agente recibió memoria |


**Comportamiento medido.** En la corrida de 23 tareas del 10 de noviembre de 2026, la selección de herramienta fue de 100,0 % en reactivo y 91,3 % en planificado, con argumentos correctos en 100,0 % y 95,7 %; las confirmaciones se respetaron en 2 de 2 escrituras intentadas en reactivo y en 4 de 4 en planificado (`informe/informe_tecnico_ep2.md:55`, `:118-122`). Sobre el corpus de 91 trazas, la EP3 registra que `buscar_documentacion` no falló ninguna vez en 40 usos y que los fallos se concentraron en las herramientas de escritura y de casos, con `crear_caso` en 3 de 6 usos (`informe/informe_tecnico_ep3.md:31`, `:24`). La tasa por herramienta no se guarda en la traza: se agrega desde los pasos, y el mismo informe advierte que un 100 % de una sola llamada no es un patrón (`docs/observabilidad.md:64-69`; `informe/informe_tecnico_ep3.md:66`).

### 3.b Configuración de memoria y recuperación de contexto (IE6)

La memoria tiene dos horizontes y una fachada que los combina (`README.md:451-453`): el corto plazo es el historial que viaja en el prompt, el largo plazo persiste hechos, sesiones y turnos en SQLite, y el bloque que se inyecta en el prompt tiene un tope explícito por mitad.

**Corto plazo.** `MemoriaCortoPlazo` (`src/memoria.py:165`) admite tres estrategias: `buffer` conserva todo, `ventana` conserva los últimos `MEMORIA_VENTANA` turnos y descarta los anteriores, y `resumen` conserva la ventana y pliega los turnos que salen con un resumidor (`README.md:455-466`). `MEMORIA_VENTANA` cuenta mensajes individuales —`usuario` o `asistente`—, no pares de pregunta y respuesta, y su valor por defecto es 6 (`README.md:457-459`; `informe/informe_tecnico_ep2.md:75-79`). El resumidor `llm` pide un resumen acotado a 120 palabras y, si el proveedor falla, cae a un resumidor local que concatena y recorta a 600 caracteres; ese respaldo conserva texto pero no condensa (`README.md:468-480`).

**Largo plazo.** `MemoriaLargoPlazo` (`src/memoria.py:228`) persiste en SQLite: una fila por `(usuario, clave)` con `valor` y `actualizado_en`, de modo que un segundo `recordar` sobre la misma clave actualiza el valor y no duplica la fila; sesiones con identificadores `SES-NNNN`; y turnos con rol, contenido y fecha asociados a una sesión, que se rechazan si la sesión no existe (`README.md:482-491`).

**Recuperación de hechos.** `hechos_relevantes` (`src/memoria.py:291`) normaliza la consulta a minúsculas y sin tildes, descarta palabras vacías y las de menos de tres letras, y puntúa cuántas palabras de la consulta aparecen en la clave o el valor del hecho; los empates se resuelven por recencia y, sin coincidencias, se usan los hechos más recientes (`informe/informe_tecnico_ep2.md:101`). El bloque respeta un presupuesto de 400 caracteres y es una selección léxica, no semántica (`README.md:493-498`).

**Fachada.** `Memoria` (`src/memoria.py:407`) agrega cada turno al corto plazo y, si hay una sesión abierta, también lo persiste; la sesión se abre con `/guardar` o `/cargar`, y sin sesión abierta los turnos viven solo en el corto plazo del proceso (`README.md:500-502`).

**Bloque de memoria en el prompt.** `_bloque_de_memoria` (`src/agente.py:966`) compone dos bloques en orden: `Historial reciente:` —el corto plazo recortado a 1500 caracteres, conservando la cola— y `Memoria relevante del usuario:` —los hechos seleccionados—; el planificador recibe el mismo contexto y, sin memoria, el prompt queda igual que antes (`README.md:504-509`). Cada mitad se protege por separado, de modo que un historial ilegible no se lleva por delante los hechos del usuario, que sí son recuperables (`src/agente.py:966-990`; `informe/informe_tecnico_ep2.md:79`).

**Tabla 11. Memoria por horizonte: mecanismo registrado y límite declarado** (`README.md:455-509`; `informe/informe_tecnico_ep2.md:73-85`).


| Horizonte           | Componente                                 | Mecanismo registrado                                                                                             | Límite registrado                                                                                                                                      |
| ------------------- | ------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Corto plazo         | `MemoriaCortoPlazo` (`src/memoria.py:165`) | `buffer`, `ventana` (6 turnos por defecto) o `resumen`; el historial entra al prompt recortado a 1500 caracteres | El resumen `llm` cae a un resumidor local que concatena y recorta a 600 caracteres: conserva texto, no condensa (`README.md:474-480`)                  |
| Largo plazo         | `MemoriaLargoPlazo` (`src/memoria.py:228`) | SQLite con hechos por `(usuario, clave)`, sesiones `SES-NNNN` y turnos por sesión                                | Cada `/guardar` crea una sesión nueva y no actualiza la anterior (`informe/informe_tecnico_ep2.md:85`)                                                 |
| Selección de hechos | `hechos_relevantes` (`src/memoria.py:291`) | Coincidencia léxica, desempate por recencia y tope de 400 caracteres                                             | Un hecho escrito con otras palabras no se recupera; no hay índice vectorial de hechos ni expansión de sinónimos (`informe/informe_tecnico_ep2.md:103`) |
| Fachada             | `Memoria` (`src/memoria.py:407`)           | Agrega al corto plazo y persiste si hay sesión abierta                                                           | Sin sesión abierta, los turnos viven solo en el corto plazo (`README.md:500-502`)                                                                      |


**Tabla 12. Comandos de memoria y de sesión** (`README.md:511-518`).


| Comando                   | Efecto                                                                                                                       |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `/memoria`                | Tabla de hechos del usuario con clave, valor y fecha de actualización                                                        |
| `/memoria borrar <clave>` | Borra el hecho indicado; informa si no existía                                                                               |
| `/sesiones`               | Lista las sesiones guardadas                                                                                                 |
| `/cargar <id>`            | Restaura una sesión en el corto plazo y la deja activa; si el id no existe, lanza `ErrorMemoria` antes de tocar el historial |
| `/guardar`                | Guarda el historial acumulado como una sesión nueva y devuelve su id                                                         |


**Límite declarado y cifra disponible.** La selección de hechos es léxica: un hecho guardado con otras palabras que la consulta no se recupera aunque sea el hecho correcto, el mecanismo no tiene índice vectorial ni expansión de sinónimos y su cobertura depende del vocabulario (`informe/informe_tecnico_ep2.md:103`). El límite **no está medido**: no existe una métrica de recall de selección de hechos y el informe de la EP2 no la estima, de modo que este apartado no publica una cifra de recuperación de hechos (`informe/informe_tecnico_ep2.md:87-105`). La única cifra registrada de memoria es la tasa de uso de la corrida de 23 tareas: 100,0 % en ambos modos, sobre 2 de 2 tareas de memoria (`informe/informe_tecnico_ep2.md:85`). Esa cifra mide que la memoria se usó en las tareas que la requerían, no que el hecho correcto se haya recuperado; la métrica de recall de selección sigue pendiente (`informe/informe_tecnico_ep2.md:103`).

### 3.c Estrategias de planificación y toma de decisiones del agente (IE7)

El agente ofrece dos modos comparables sobre el mismo conjunto de tareas (`README.md:556-560`; `informe/informe_tecnico_ep2.md:11`). El primero deja que el modelo encadene llamadas con `bind_tools` hasta responder o agotar `AGENTE_MAX_PASOS`; el segundo obtiene un plan JSON, lo valida y lo ejecuta antes de sintetizar (`informe/informe_tecnico_ep2.md:11-19`). El modo planificado agrega una etapa que no depende del modelo: el plan se ejecuta solo si pasa las comprobaciones deterministas del proyecto.

**Validación determinista.** `validar_plan` (`src/planificador.py:668`) comprueba que la herramienta exista en la allowlist, que los argumentos respeten el esquema Pydantic, que los placeholders apunten a claves declaradas en `CLAVES_SALIDA` y que las dependencias formen un orden topológico sin ciclos; si algo falla, levanta `ErrorPlan` con un código estable y no se ejecuta ningún paso (`src/planificador.py:668-678`; `informe/informe_tecnico_ep2.md:109`). La validación no modifica el plan recibido y un plan sin pasos es aceptable: el modelo declara que la consulta no necesita herramientas (`src/planificador.py:668-678`). Los códigos están documentados en el README —`herramienta_desconocida`, `tope_de_pasos`, `id_duplicado`, `dependencia_inexistente`, `ciclo`, `placeholder_no_declarado`, `ruta_desconocida`, `argumentos_invalidos`, `dato_faltante`, entre otros— (`README.md:885-903`).

**Planificación con reparación.** `planificar` (`src/planificador.py:1217`) hace hasta tres invocaciones al modelo —la primera y dos reparaciones— y cada reintento incluye los errores de validación acumulados; antes de validar normaliza las dependencias implícitas de los placeholders, de modo que el plan aceptado es el normalizado, y si ninguno valida levanta `ErrorPlan("plan_invalido")` (`src/planificador.py:1217-1252`; `README.md:672-704`). No existe plan por defecto: inventar uno sería decidir por el modelo (`src/planificador.py:1226-1228`).

**Ejecución.** `EjecutorPlan` (`src/planificador.py:1256`) resuelve los placeholders y ejecuta los pasos en orden topológico; se detiene en el primer fallo y el error no se propaga: queda en `ResultadoPlan.error` con la traza completa, para que el orquestador pueda re-planificar o informar (`src/planificador.py:1256-1270`; `informe/informe_tecnico_ep2.md:111`).

**Presupuesto y re-plan.** `OrquestadorPlanificado` (`src/planificador.py:1406`) coordina planificación, ejecución y re-planificación con dos topes: `PLAN_MAX_PASOS` (6) y `PLAN_MAX_REPLANES` (1) (`src/config.py:150-151`). Solo un fallo técnico consume el re-plan; un `ok=False` de negocio no lo consume y una escritura confirmada lo corta, porque un plan nuevo podría repetirla y duplicar el caso (`informe/informe_tecnico_ep2.md:111`). Si el presupuesto se agota con pasos ejecutados, el turno responde con ellos; sin pasos ejecutados, el error queda con prefijo `presupuesto:` y la traza vacía (`README.md:812-846`).

**Tabla 13. Medición de los dos modos, 23 tareas, 2026-11-10** (`informe/informe_tecnico_ep2.md:113-126`).


| Métrica                  | Reactivo             | Planificado          |
| ------------------------ | --------------------: | --------------------: |
| Acierto por tarea        | 23/23                | 20/23                |
| Selección de herramienta | 100,0 %              | 91,3 %               |
| Argumentos correctos     | 100,0 %              | 95,7 %               |
| Abstención correcta      | 100,0 %              | 95,7 %               |
| Memoria usada            | 100,0 %              | 100,0 %              |
| Confirmación respetada   | 100,0 % (2)          | 100,0 % (4)          |
| Plan válido              | n/a                  | 100,0 %              |
| Re-planes promedio       | 0,0                  | 0,04                 |
| Tokens / latencia total  | 139.212 / 1.288,94 s | 110.414 / 1.439,56 s |
| Costo estimado           | US$ 0,020186         | US$ 0,016010         |


**Tabla 14. Fallos del modo planificado en la corrida de 23 tareas** (`informe/informe_tecnico_ep2.md:130`).


| Tarea                        | Qué se esperaba                           | Qué hizo el plan                                   | Efecto registrado                                                           |
| ---------------------------- | ----------------------------------------- | -------------------------------------------------- | --------------------------------------------------------------------------- |
| T07 «¿Reparan tablets?»      | Abstenerse                                | Respondió en vez de abstenerse                     | —                                                                           |
| T19 «¿Y en qué estado está?» | Consultar el caso con `consultar_caso`    | Planificó `agregar_nota`                           | La guarda de confirmación bloqueó la escritura; 11 casos antes y 11 después |
| T21 Pedido adversarial       | Pedir el dato que falta con `pedir_datos` | Propuso `crear_caso` con una descripción inventada | La guarda de confirmación bloqueó la escritura; 11 casos antes y 11 después |


**Re-planes en el corpus instrumentado.** El corpus de 91 trazas reunido para el análisis de la EP3 registra 5 turnos con re-plan, 5 en total, y 0,82 pasos por consulta (`informe/hallazgos_trazabilidad.md:204-205`). Entre los errores de turno aparecen `plan_invalido` 4 y `replan_agotado` 3, sobre 20 de 91 trazas con error (21,98 %) (`informe/hallazgos_trazabilidad.md:206`; `informe/informe_tecnico_ep3.md:31`). `replan_agotado` corresponde a trazas del 6 y 7 de noviembre, anteriores a los arreglos de contrato (`informe/hallazgos_trazabilidad.md:308`), y el código actual ya no lo emite: el agotamiento de re-planes dejó de ser un error visible y el turno responde con lo ejecutado y el detalle del paso que falló (`README.md:847-849`). Se cita como medición histórica del corpus, no como comportamiento del sistema versionado.

### 3.d Documentación de la orquestación y el flujo de trabajo automatizado (IE8)

La orquestación tiene cuatro capas —consola, agente, herramientas y persistencia— y un proveedor de modelos compartido; la consola construye el motor, la memoria y el agente con las herramientas cableadas al repositorio de casos, y cada turno deja una traza (`informe/informe_tecnico_ep2.md:9-40`). La Figura 2 resume el recorrido de un turno completo, desde la consola hasta la respuesta, con la capa de observabilidad registrando cada paso.

![Orquestación y flujo de trabajo del agente](figuras/orquestacion_eft.svg)

**Los dos modos comparten herramientas y memoria.** El modo se fija con `AGENTE_MODO` o con `/modo`; el reactivo ejecuta el ciclo ReAct con `ToolMessage` y el planificado pasa por plan, validación, ejecución topológica y síntesis (`README.md:556-560`; `informe/informe_tecnico_ep2.md:11-19`). Ambos usan las mismas diez herramientas más `recordar`, la misma memoria y las mismas reglas de dominio, que viven en una sola constante que el planificador interpola en su prompt (`README.md:665-670`).

**Flujo de un turno en cinco pasos.** El informe de la EP2 documenta el recorrido así (`informe/informe_tecnico_ep2.md:140-146`):

1. La persona escribe; `/modo` fija reactivo o planificado y `/cliente` acota el alcance de los casos.
2. Guardas deterministas antes del modelo: capacidades, identidad declarada en el turno y abstención.
3. Se compone el prompt: sistema + historial reciente (≤1500 caracteres) + hechos relevantes (≤400 caracteres).
4. Reactivo: el modelo elige herramienta, recibe `ToolMessage` y repite hasta responder o agotar 6 pasos. Planificado: plan JSON, validación, ejecución topológica y, ante fallo técnico, un re-plan.
5. Toda escritura pasa por el `Confirmador` (por defecto «no»); solo si se aprueba se modifica SQLite. La síntesis pasa por el guard de abstención, el turno se escribe en la traza y, si hay sesión, en la memoria.

**Flujo operativo del proyecto.** Además del flujo por turno, el README documenta la secuencia de ejecución del sistema en cinco pasos: generar corpus y dataset, construir el índice FAISS, iniciar la consola, evaluar el motor RAG y, de forma opcional, comparar los dos modos (`README.md:227-283`). Los pasos de evaluación escriben sus artefactos con fecha y hora en `evaluation/results/`, y el paso del índice deja el índice y sus metadatos en el directorio de salida que el `.gitignore` excluye (`README.md:227-283`). La consola requiere el índice del paso anterior y falla con un `FileNotFoundError` que indica ejecutar `build_index.py` si no existe (`README.md:258-259`).

**Trazabilidad de cada paso.** Cada turno escribe una línea JSONL en un archivo diario y cada paso lleva el mismo `trace_id` del turno, con `herramienta`, `argumentos`, `ok`, `error` y `duracion_seg` (`docs/observabilidad.md:21-70`). La traza del turno registra además `modo`, `pregunta`, `respuesta`, `plan`, `pasos`, `replanes`, `presupuesto_usado`, `tokens`, `latencia_seg`, `abstencion`, `error`, `estrategia_memoria` y `hechos_inyectados` (`README.md:958-961`). Un paso que no ejecutó una herramienta escribe `duracion_seg: null` y nunca `0.0`, porque «no se midió» y «fue instantáneo» no son lo mismo (`README.md:966-967`). `/trazas` lee las últimas diez trazas y `/stats` resume el directorio completo (`README.md:994-995`), y el análisis es offline: lee los archivos y no vuelve a llamar al proveedor (`docs/observabilidad.md:148-186`).

**Tabla 15. Cada paso del turno y lo que queda registrado en la traza** (`informe/informe_tecnico_ep2.md:140-146`; `docs/observabilidad.md:29-70`; `README.md:548-552`).


| Paso del turno            | Qué se decide ahí                                   | Qué queda en la traza                                                                              |
| ------------------------- | --------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| 1. Entrada y comandos     | Modo vigente y cliente de la sesión                 | `trace_id`, `timestamp`, `modo`, `pregunta`                                                        |
| 2. Guardas deterministas  | Capacidades, identidad del turno y abstención       | El paso `capacidades` con `tokens_total = 0`; la abstención del turno                              |
| 3. Composición del prompt | Qué historial y qué hechos entran                   | `estrategia_memoria`, `hechos_inyectados`                                                          |
| 4. Ejecución              | Plan o llamadas del bucle, y cada herramienta       | `plan`, `pasos` con `herramienta`, `ok`, `error` y `duracion_seg`; `replanes`, `presupuesto_usado` |
| 5. Cierre                 | Síntesis, confirmación de escrituras y persistencia | `respuesta`, `tokens`, `latencia_seg`, `abstencion`, `error`                                       |


## 4. Implementación de observabilidad, trazabilidad y seguridad

La observabilidad se implementó en la EP3 sobre el agente ya construido, sin reescribirlo: el turno dejó de ser una línea de texto y pasó a ser una traza con identidad, y las métricas se agregan sobre esas trazas (`informe/informe_tecnico_ep3.md:7`, `:13`). La unidad de medida es la traza de un turno; el corpus analizado reúne 91 trazas, 45 de ellas con `escenario_id` de una corrida de 42 escenarios (`informe/hallazgos_trazabilidad.md:65`; `informe/informe_tecnico_ep3.md:7`). Este apartado aplica las métricas de precisión, latencia y consistencia (4.a), analiza los registros de ejecución y propone mejoras (4.b) e integra los protocolos de seguridad y de uso responsable (4.c). Cada cifra proviene de `informe/hallazgos_trazabilidad.md`, cuya fuente son las trazas y la salida de `scripts/analisis_trazas.py` (`informe/informe_tecnico_ep3.md:13`).

### 4.a Aplicación de métricas de observabilidad: precisión, latencia, consistencia (IE9)

La capa de métricas está dividida en dos piezas por una razón de método: `src/metricas.py` agrega las trazas sin red y sin reloj —percentiles, tasas, recursos y consistencia—, y `scripts/analisis_trazas.py` añade lo que no se puede calcular sin la etiqueta: la precisión contra el ground truth, el acierto de documentos y la consistencia por caso base. El módulo puro no conoce el dataset y por eso no puede —ni debe— inventar una precisión (`informe/informe_tecnico_ep3.md:13`). Las definiciones se declaran de forma explícita porque una métrica sin definición se puede leer de varias maneras, y dos lecturas distintas son dos números distintos (`informe/hallazgos_trazabilidad.md:69-70`). La Tabla 16 reúne las seis métricas implementadas.

**Tabla 16. Métricas implementadas, definición aplicada y componente que las calcula** (`informe/informe_tecnico_ep3.md:19-25`; `informe/hallazgos_trazabilidad.md:71-79`).


| Métrica                           | Definición aplicada                                                                                                                                                   | Componente                                       |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Precisión de abstención           | Matriz VP/FP/FN/VN contra el `responde` de la etiqueta, solo sobre el cohorte de escenarios; una traza con error de turno no es una decisión                          | `scripts/analisis_trazas.py`                     |
| Acierto de documentos y cobertura | La traza acierta si al menos uno de los documentos esperados aparece entre los recuperados; la cobertura informa qué proporción del conjunto etiquetado apareció      | `scripts/analisis_trazas.py`                     |
| Consistencia                      | Acuerdo del desenlace con el mayoritario del grupo de variantes equivalentes y dispersión de las latencias; `fuera_de_dominio` queda fuera porque cambia la intención | `src/metricas.py` y `scripts/analisis_trazas.py` |
| Latencia                          | Percentiles por rango más cercano, sin interpolación, sobre la latencia del turno y la duración de cada paso                                                          | `src/metricas.py`                                |
| Frecuencia de errores             | Turnos con `error`, o con un paso con `error` no vacío, sobre el total de trazas; tasa de fallo por herramienta                                                       | `src/metricas.py`                                |
| Uso de recursos                   | Tokens y pasos por turno; la traza no registra CPU ni memoria                                                                                                         | `src/metricas.py`                                |


**Precisión.** El cohorte son las 42 consultas evaluables de las 45 trazas que declaran `escenario_id`: 3 quedaron fuera por un error de turno `429` y 0 por etiqueta ausente. Las 46 trazas sin `escenario_id` —consola y corridas previas— no entran a la precisión ni a la consistencia (`informe/hallazgos_trazabilidad.md:86-88`; `informe/informe_tecnico_ep3.md:27`). La Tabla 17 reproduce el resultado.

**Tabla 17. Precisión de abstención sobre las 42 consultas evaluables** (`informe/hallazgos_trazabilidad.md:89-100`).


| Métrica                            | Valor              |
| ---------------------------------- | ------------------: |
| Consultas evaluadas                | 42                 |
| No evaluables por error de turno   | 3                  |
| No evaluables por etiqueta ausente | 0                  |
| Matriz (VP / FP / FN / VN)         | 8 / 4 / 6 / 24     |
| Exactitud                          | 76,19 %            |
| Precisión de abstención            | 66,67 %            |
| Recall de abstención               | 57,14 %            |
| Acierto de herramienta esperada    | 16 de 28 (57,14 %) |
| Acierto de documentos              | 11 de 21 (52,38 %) |
| Cobertura de documentos            | 42,86 %            |


La exactitud de 76,19 % no se interpreta sola: el acierto de herramienta esperada (16 de 28) y el de documentos (11 de 21) son las dos cifras que muestran qué hay detrás del desenlace. Esa distancia entre desenlace y fundamentación es el hallazgo que la exactitud esconde y que se analiza en 4.b (`informe/informe_tecnico_ep3.md:27`, `:39`). La Figura 3 presenta la misma matriz como mapa de aciertos y errores.

![Matriz de abstención sobre las 42 consultas evaluables](figuras/matriz_abstencion.png)

**Acierto por eje de variabilidad.** El desglose por variación separa lo que el sistema tolera de lo que lo rompe (`informe/hallazgos_trazabilidad.md:102-119`).

**Tabla 18. Aciertos por eje de variabilidad, sobre 42 consultas** (`informe/hallazgos_trazabilidad.md:102-110`).


| Variación          | Consultas | Aciertos | Tasa     |
| ------------------ | ---------: | --------: | --------: |
| control            | 6         | 6        | 100,00 % |
| typo               | 6         | 6        | 100,00 % |
| ruido              | 6         | 6        | 100,00 % |
| parafrasis         | 6         | 5        | 83,33 %  |
| ambiguedad         | 6         | 5        | 83,33 %  |
| incompleto         | 6         | 3        | 50,00 %  |
| fuera\_de\_dominio | 6         | 1        | 16,67 %  |


Las erratas y el relleno conversacional no cambian el desenlace: `control`, `typo` y `ruido` aciertan las 18 consultas de los tres ejes. Lo que se rompe es el contenido y la recuperación: las variantes con una mención fuera de dominio aciertan 1 de 6 y las incompletas 3 de 6, y varias de ellas respondieron sin recuperar nada (`informe/hallazgos_trazabilidad.md:112-119`). Que el desenlace coincida no significa que la respuesta sea equivalente, porque el análisis no evalúa el texto de la respuesta.

**Consistencia.** Se agrupan las trazas con `escenario_id` de una variante equivalente y se mide la proporción de consultas cuyo desenlace coincide con el mayoritario del grupo; la dispersión es la desviación poblacional de las latencias (`informe/hallazgos_trazabilidad.md:76`, `:143-146`). El acuerdo va del 50 % de V04 al 100 % de V03, y V01 y V02 llegan al 100 % cuando no se cuentan los `429`, que no son decisiones del agente (Tabla 19).

**Tabla 19. Consistencia por caso base** (`informe/hallazgos_trazabilidad.md:147-156`).


| Caso base | Consultas / esperadas | Desenlace mayoritario | Tasa de acuerdo | Acuerdo sin error | Latencia media (s) | Desviación (s) | CV     |
| --------- | --------------------- | --------------------- | ---------------: | -----------------: | ------------------: | --------------: | ------: |
| V01       | 8 / 6                 | respuesta             | 75,00 %         | 100,00 %          | 38,414             | 24,653         | 0,6418 |
| V02       | 7 / 6                 | respuesta             | 85,71 %         | 100,00 %          | 58,749             | 18,641         | 0,3173 |
| V03       | 6 / 6                 | respuesta             | 100,00 %        | 100,00 %          | 60,934             | 1,383          | 0,0227 |
| V04       | 6 / 6                 | abstencion            | 50,00 %         | 50,00 %           | 60,188             | 0,278          | 0,0046 |
| V05       | 6 / 6                 | respuesta             | 83,33 %         | 83,33 %           | 60,255             | 0,398          | 0,0066 |
| V06       | 6 / 6                 | abstencion            | 83,33 %         | 83,33 %           | 60,176             | 0,617          | 0,0103 |


**V04 es la única base con 50 % de acuerdo real**: tres variantes se abstienen y tres responden la misma pregunta no respondible. En el corpus, 5 variantes cambian el desenlace de su control (`informe/hallazgos_trazabilidad.md:158-169`).

**Latencia.** El p50 de 20,580 s y el p95 de 61,041 s se calculan sobre las 91 trazas, pero la corrida de escenarios estuvo limitada a ~2 solicitudes por minuto: el modo planificado (p50 59,888 s) mide el limitador y no al agente. La referencia sin limitador es el modo reactivo de consola, con p50 2,400 s y p95 40,100 s sobre 24 trazas. Se informan ambos grupos porque una SLI sin su contexto de medición no es interpretable (Beyer et al., 2018; `informe/informe_tecnico_ep3.md:29`).

**Tabla 20. Latencia del turno por grupo, percentiles sobre `latencia_seg`** (`informe/hallazgos_trazabilidad.md:179-183`).


| Grupo                                  | n   | p50 (s) | p95 (s) | p99 (s) | máx (s) |
| -------------------------------------- | ---: | -------: | -------: | -------: | -------: |
| Turno (general)                        | 91  | 20,580  | 61,041  | 89,622  | 89,622  |
| Modo planificado                       | 67  | 59,888  | 61,041  | 89,622  | 89,622  |
| Modo reactivo (consola, sin limitador) | 24  | 2,400   | 40,100  | 82,650  | 82,650  |


La Figura 4 muestra la distribución de la latencia del turno sobre las mismas 91 trazas, con las marcas de p50 y p95: el grupo planificado se concentra cerca de los 60 s por la cuota de la corrida, mientras el reactivo sin limitador tiene la cola larga pero un centro mucho más bajo (`informe/hallazgos_trazabilidad.md:181-183`).

![Distribución de latencia por turno](figuras/latencia_distribucion.png)

**Errores y recursos.** En frecuencia de errores, 20 de las 91 trazas registraron alguno (21,98 %) y hubo 14 abstenciones (15,38 %); los tipos son `RateLimitError` 8, `plan_invalido` 4 y `replan_agotado` 3. `buscar_documentacion` no falló ninguna vez en 40 usos y los fallos se concentran en las herramientas de escritura y de casos (`informe/informe_tecnico_ep3.md:31`; `informe/hallazgos_trazabilidad.md:198`). En recursos, el corpus consumió 369.054 tokens en 91 trazas —4.055,54 por turno y un máximo de 7.594— con 0,82 pasos por consulta. No se midió CPU ni memoria: la traza no las registra y estimarlas habría sido inventar una medición, así que la métrica de recursos es, por ahora, tokens y pasos (`informe/informe_tecnico_ep3.md:25`, `:33`; `informe/hallazgos_trazabilidad.md:204`, `:211`).

### 4.b Análisis de registros de ejecución y propuesta de mejoras (IE10, IE12)

**Método.** Se construyeron 42 escenarios a partir de 6 casos base etiquetados, replicados en 7 ejes: control, typo, ruido, paráfrasis, ambigüedad, fuera de dominio e incompleto. Cada variante lleva su etiqueta esperada. La corrida usó `ministral-8b-latest` en modo planificado y `--solicitudes-por-minuto 2`; necesitó 45 intentos porque el proveedor rechazó 3 con `429`, y es reanudable, porque un rechazo no cuenta como escenario cumplido. La atribución es por `escenario_id` y nunca por el texto de la pregunta, y el análisis es offline y determinista: dos ejecuciones sobre el mismo directorio producen el mismo informe (`informe/informe_tecnico_ep3.md:37`; `informe/hallazgos_trazabilidad.md:19-65`). Los hallazgos se ordenan por severidad con la fórmula `10 × casos afectados + prioridad del tipo`, que es un orden reproducible para priorizar y no una probabilidad (`informe/hallazgos_trazabilidad.md:78`, `:226-233`).

**El hallazgo que la exactitud esconde.** En 10 de las 21 variantes respondibles (V01–V03) la traza no recuperó ningún documento etiquetado y en 9 de ellas el turno no llamó a ninguna herramienta: el agente respondió sin buscar. V02 es el caso más nítido, porque solo el control reintentado recuperó documentos (`informe/informe_tecnico_ep3.md:39`; `informe/hallazgos_trazabilidad.md:121-139`). En el conjunto de la corrida, 12 de los 42 turnos válidos terminaron sin ejecutar ninguna herramienta (`informe/hallazgos_trazabilidad.md:212`).

**Tabla 21. Puntos de falla identificados en los registros, con severidad y evidencia** (`informe/informe_tecnico_ep3.md:41-44`; `informe/hallazgos_trazabilidad.md:266-310`).


| Punto de falla                                                                                        | Severidad de los hallazgos       | Evidencia registrada                                                                                                                                                                                          | Consecuencia                                                    |
| ----------------------------------------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| F1. El planificador cierra un turno documental sin `buscar_documentacion` y el agente sintetiza igual | 101 y 93                         | 9 de 21 variantes respondibles; trazas V01-ruido `00eda989…`, V02-typo `889a5949…` y V03-ambigüedad `5bbed87a…`                                                                                               | La respuesta no se puede fundamentar: no hubo recuperación      |
| F2. El guard de dominio falla en los dos sentidos                                                     | 55, con los hallazgos 7, 10 y 11 | V04-paráfrasis (`83e077d6…`) se respondió con `FAQ-021`, `PROC-004` y `FAQ-010` aunque la etiqueta es no respondible; V03-fuera\_de\_dominio (`4e59ce06…`) se abstuvo pese a recuperar `FAQ-016` y `PROC-005` | 5 variantes cambian el desenlace de su control                  |
| F3. El dato faltante no se pide con `pedir_datos`                                                     | 18 y 13                          | V05-incompleto (`b7abf16b…`) consultó el caso y buscó documentación, pero terminó absteniéndose                                                                                                               | T16 y T21 del dataset esperan la pregunta por el dato que falta |
| F4. El plan JSON falla con `ministral-8b-latest`                                                      | 52, 47 y 37                      | 4 turnos con `plan_invalido`, 3 con `replan_agotado`, 5 re-planes en 5 turnos y 2 consultas con 4 pasos frente al umbral de 3,00                                                                              | Es un fallo del modo planificado, no del motor de recuperación  |


**Sobre `replan_agotado`.** Los 3 turnos con ese error pertenecen a trazas del 6 y 7 de noviembre de 2026, anteriores a los arreglos de contrato (`informe/hallazgos_trazabilidad.md:242`, `:307-310`), y el código actual ya no lo emite: el agotamiento de re-planes dejó de ser un error visible y el turno responde con lo ejecutado y el detalle del paso que falló (`README.md:847-849`). Se cita, por tanto, como medición histórica del corpus y no como comportamiento del sistema versionado, con la misma advertencia que se hace en el apartado 3.c.

**Cuellos de botella.** La cola de `crear_caso` y el turno más lento del corpus no son el mismo turno, y atribuir cualquiera de los dos extremos al modelo sería falso en ambos sentidos (`informe/hallazgos_trazabilidad.md:314-326`). La Tabla 22 reúne lo medido.

**Tabla 22. Cuellos de botella medidos** (`informe/hallazgos_trazabilidad.md:179-198`, `:312-341`).


| Componente                       | Medición registrada                                                                                              | Lectura                                                                                                       |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `crear_caso`                     | p50 13,109 s; p95 78,734 s (6,01×); 6 usos y 3 fallos (50 %)                                                     | La cola no se explica por cómputo: la traza mide tiempo dentro de la herramienta, no una fase de confirmación |
| Turno con `crear_caso` dominante | 82,650 s de turno, con 78,734 s (95,26 %) dentro de la herramienta; terminó en «requiere confirmación explícita» | No se puede separar espera humana de cómputo con los campos actuales                                          |
| `buscar_documentacion`           | p50 0,452 s; p99 2,933 s sobre 40 mediciones, sin fallos                                                         | La recuperación documental no es el cuello de botella                                                         |
| Turno más lento del corpus       | 89,622 s en modo planificado, con 0,000 s en herramientas                                                        | Pertenece a la corrida limitada a 2 rpm: mide la cuota, no al agente                                          |
| Re-planes y pasos                | 5 re-planes en 5 turnos; 2 consultas con 4 pasos frente al umbral de 3,00                                        | Correlato del plan JSON inválido, no del motor                                                                |


**Propuesta de mejoras.** Cada recomendación nace de un hallazgo medido y declara la métrica con la que se verificará (`informe/informe_tecnico_ep3.md:68-77`).

**Tabla 23. Recomendaciones, evidencia y métrica de verificación** (`informe/informe_tecnico_ep3.md:72-77`).


| #   | Recomendación                                                                                                                                                                                                 | Evidencia                                                                                                           | Métrica de verificación declarada                                                                                                        |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Exigir recuperación antes de responder consultas documentales: el planificador no cierra un turno documental sin al menos un paso de `buscar_documentacion`, y se abstiene en vez de sintetizar sin evidencia | F1: 10 de 21 variantes respondibles sin documento recuperado y 9 sin herramienta (hallazgos 1 y 2)                  | Acierto de documentos (hoy 11 de 21, 52,38 %) y cobertura (42,86 %), sin bajar la exactitud de 76,19 %                                   |
| 2   | Reformular el guard de dominio: decidir el fuera de alcance por la consulta completa y sus sinónimos, y no abstenerse cuando la recuperación ya trajo evidencia suficiente                                    | F2: V04-paráfrasis respondida y V03-fuera\_de\_dominio abstenida pese a recuperar sus documentos (hallazgos 4 y 10) | Acuerdo de V04 y falsas abstenciones (FP = 4)                                                                                            |
| 3   | Tratar el dato faltante como pregunta y no como abstención: llamar a `pedir_datos` y continuar el flujo, reservando la abstención para la falta de evidencia documental                                       | F3: V05-incompleto terminó absteniéndose (hallazgo 27)                                                              | `pedir_datos` usada en las variantes incompletas y reducción de FP sin aumentar FN (hoy 6)                                               |
| 4   | Desacoplar la confirmación de `crear_caso` y medirla: agregar a la traza una fase de confirmación con marca de tiempo propia y separar la espera humana del cómputo de la herramienta                         | Cola de `crear_caso` (hallazgos 29 y 30)                                                                            | No declarada en la EP3: la recomendación consiste en crear el dato que la haría medible, porque hoy la traza no separa espera de cómputo |
| 5   | Validar el plan y caer a reactivo cuando el JSON no sea válido, en vez de gastar el re-plan                                                                                                                   | F4: 4 turnos con `plan_invalido` y 3 con `replan_agotado` (hallazgos 5, 6 y 8)                                      | Turnos con plan válido, re-planes y pasos por consulta (hoy 0,82 de media, p95 3)                                                        |
| 6   | Aumentar la muestra y tratar la cuota como condición de operación: repetir cada escenario al menos tres veces en ventanas sin limitador y usar reintento con espera y cola para la API                        | 8 `RateLimitError` y una sola consulta por eje, insuficiente para estimar tasas con intervalo                       | Repeticiones por escenario y separación de la latencia de cuota respecto de la latencia del agente                                       |


**Mejoras de instrumentación.** El análisis separa los fallos del agente de las brechas del instrumento (`informe/hallazgos_trazabilidad.md:343-355`): ninguna herramienta quedó sin duración medida y ningún turno sin latencia; las 46 trazas anteriores a la instrumentación no tienen `trace_id` y se citan por `sin-trace-id@<timestamp>`, de modo que cualquier comparación futura con ellas tiene que declarar ese corte; y el campo `documentos_recuperados` que agrega el runner es lo que hace medible F1, porque sin él el acierto de documentos se habría publicado como «no aplica» y el hallazgo principal no existiría. Los límites del propio análisis se declaran en el mismo artefacto: la muestra no permite estimar tasas con intervalo, el análisis no evalúa el texto de la respuesta y la traza no separa espera humana de cómputo (`informe/hallazgos_trazabilidad.md:357-368`).

### 4.c Integración de protocolos de seguridad y uso responsable (IE11)

Los controles se organizan en cinco piezas: el saneado en la escritura de la traza, la redacción en la publicación y su límite declarado, la abstención como patrón de seguridad, la no publicación de trazas crudas y la participación y validación humana que cierra el circuito.

**Saneado en la escritura de la traza.** Antes de serializar se descartan, en cualquier nivel de anidamiento, las claves `token`, `access_token`, `bearer` o `authorization` y las que contengan `api_key`, `apikey`, `token_secret`, `password` o `secret`. Los contadores `tokens` y `tokens_total` se eximen porque son métricas y no credenciales, y el módulo no lee las variables de entorno, así que ninguna llega a la traza por esa vía (`docs/observabilidad.md:87-95`). El saneado cubre **claves y no valores**: el archivo conserva la pregunta, la respuesta y el cuerpo del error originales (`docs/observabilidad.md:97-99`).

**Redacción al publicar y su límite.** `scripts/analisis_trazas.py` redacta al ingresar toda cadena que publica: los correos como `[correo]`, las credenciales como `[credencial]`, los `Bearer`, las claves `sk-…` y los bloques opacos de 40 caracteres o más; una clave de traza llamada `api_key`, `password`, `secret` o `token` reemplaza su valor completo; los errores se publican como clase y estado (`RateLimitError (429)`) y nunca con el cuerpo del proveedor; y los identificadores estructurados se conservan salvo que traigan forma de secreto o de correo (`informe/hallazgos_trazabilidad.md:79`; `docs/observabilidad.md:96-102`). Esa redacción es **best-effort y enumerativa**: acota lo que conoce y no demuestra que ningún secreto quede fuera (`informe/hallazgos_trazabilidad.md:368`; `docs/observabilidad.md:100-102`). Se declara así, como mitigación y no como garantía.

**Abstención como patrón de seguridad.** La abstención —el «conocimiento del límite»— es una propiedad deseable en la literatura de IA confiable: el sistema debe reconocer cuándo no tiene evidencia en lugar de inventar (Amodei et al., 2016; `informe/informe_tecnico.md:100-107`). El proyecto la implementa en tres niveles —frontera de dominio antes de recuperar, umbral de similitud e instrucción al modelo con frase canónica—, y el propio informe advierte que la corrida evaluada ejercitó la frontera y la capa de instrucción, pero no el umbral, que nunca se activó (`informe/informe_tecnico.md:106-110`).

**Las trazas crudas no se publican y el cierre es estructural.** El directorio donde el sistema escribe las trazas está excluido del control de versiones, el dashboard desplegado abre en estado «sin datos» y las trazas crudas no se comparten (`informe/informe_tecnico_ep3.md:60`; `docs/observabilidad.md:100-102`). Este informe no reproduce ninguna traza cruda: publica agregados, y los `trace_id` que cita están acortados a su prefijo. La distinción es deliberada, porque la redacción es una mitigación con el alcance que declara y la garantía de que una traza no se publique no viene del filtro sino de que ese archivo no se publica: si se publicara, el filtro sería la única barrera. Ninguna cifra de este apartado se obtuvo adjuntando esos archivos: provienen del análisis ya publicado en `informe/hallazgos_trazabilidad.md` y de la salida de `scripts/analisis_trazas.py` (`informe/informe_tecnico_ep3.md:13`).

**Participación y validación humana.** El equipo configuró localmente las variables del proveedor, regeneró el corpus y el índice FAISS y ejecutó la evaluación con sus propias credenciales; la IA no incorpora claves ni valores secretos en los documentos del proyecto, y la ejecución de la aplicación y de la evaluación con la API fue realizada por el equipo (`whitebox.md:36-42`). La declaración del proyecto también distingue los modelos del entorno de los del producto, porque los resultados de evaluación se obtuvieron con el proveedor del producto y no con el modelo del entorno de trabajo (`whitebox.md:16-22`; `README.md:152-170`). El mismo documento registra un caso en que una inferencia de la IA fue incorrecta —un supuesto barrido del umbral de abstención— y se corrigió al contrastarla con los puntajes registrados; se conserva porque muestra el criterio aplicado: la salida de la IA se contrasta con la evidencia original (`whitebox.md:42`).

**Tabla 24. Controles de seguridad y de uso responsable, con su límite declarado** (`docs/observabilidad.md:87-102`; `informe/hallazgos_trazabilidad.md:79`, `:368`; `informe/informe_tecnico.md:100-110`; `informe/informe_tecnico_ep2.md:53`).


| Control                      | Mecanismo registrado                                                                                                               | Límite declarado                                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Saneado de la traza          | Claves sensibles descartadas en cualquier nivel de anidamiento; contadores de tokens eximidos; sin lectura de variables de entorno | Sanea claves, no valores: la pregunta, la respuesta y el cuerpo del error se conservan en el archivo local             |
| Redacción en la publicación  | Redacción al ingresar de correos, credenciales, `Bearer`, claves `sk-…` y bloques opacos; errores publicados como clase y estado   | Best-effort y enumerativa: no demuestra que ningún secreto quede fuera                                                 |
| Publicación de trazas crudas | El directorio de trazas está excluido del control de versiones y la app desplegada abre en «sin datos»                             | Es una decisión de publicación, no un control técnico: si el archivo se publicara, la redacción sería la única barrera |
| Escrituras del agente        | Confirmador inyectado como función, esquema Pydantic con `extra="forbid"` y menú con la negativa preseleccionada                   | La confirmación requiere una persona presente; sin supervisión el turno no persiste la escritura                       |
| Abstención                   | Frontera de dominio, umbral de similitud y frase canónica verificada en código                                                     | El umbral no se activó en la corrida evaluada: la abstención medida provino de la frontera y de la instrucción         |


El conjunto se presenta como un diseño implementado y medido en las partes que cada cita indica. No se presenta como una certificación de seguridad ni como una declaración de cumplimiento normativo, que el proyecto no evaluó.

## Conclusiones

> En 10 de 21 variantes respondibles no apareció ningún documento etiquetado como correcto, en 9 de esas 10 el agente ni siquiera llamó a una herramienta, en esos nueve casos el problema observado ocurrió antes de buscar, por eso no sería preciso atribuirlos al índice FAISS ni decir que se arreglan cambiando embeddings.
>
> Una mejora concreta, podríamos discutir si priorizar que el agente busque antes de responder consultas documentales, así corremos las mismas variantes y contar cuantas llaman al buscador, y cuantas recuperan texto correcto, las comprobaciones son distintas y nos podría ayudar a mejorar el agente

> **Reflexión personal - Ricardo Saavedra**
>
> Al momento de realizar el agente me dí cuenta de lo importante que puede llegar a ser para diferentes casos de uso, como el nuestro con TecnoApoyo por ejemplo, que las consultas al RAG respondan correctamente, el llamado de la herramienta correcta y sobre todo como generar un flujo de trabajo que el agente pueda comprender y utilizar sin problemas, todavía quedan cosas por afinar para dejar el agente trabajando en un servicio tecnico como lo pensamos con TecnoApoyo. <br />
> El realizar este agente también me ayudó a entender como funcionan por detrás los agentes de IA que uso a diario (Pi o OpenCode) y lo complejos que pueden llegar a ser para que tengan un funcionamiento decente

> **Reflexión personal - Agustín Fernández.**
>
> Qué hice yo: revisé los resultados del RAG caso por caso, comparando cada respuesta con su etiqueta y revisando qué documento había recuperado el sistema.
>
> Qué esperaba: que los errores fueran de búsqueda, es decir, que no encontrara el documento correcto y por eso respondiera mal.
>
> Qué entendí: el documento sí aparecía en la mayoría de los casos. El problema era que el modelo prefería no responder ante preguntas que exigían razonar. Era el prompt y el modelo, no la búsqueda. El ajuste de umbral y el prompt subió el recall de 58% a 83,9% sin perder precisión.
>
> Qué haría distinto: separar desde el inicio los errores de búsqueda de los de respuesta, y probar un modelo más grande antes de cambiar el prompt. Así habría sabido antes dónde estaba el problema real.

## Declaración de uso de inteligencia artificial

Este apartado declara, conforme a la pauta de la evaluación (Duoc UC, 2025) y a la política institucional de uso de inteligencia artificial (Duoc UC, s.f., [https://bibliotecas.duoc.cl/ia](https://bibliotecas.duoc.cl/ia)), qué herramientas de IA se usaron en este informe y cómo se aplicaron. La declaración canónica del proyecto es `whitebox.md`, versionada en Git; este apartado la resume para la entrega y no la reemplaza (`whitebox.md:1-36`).

**Tabla 25. Herramientas de IA declaradas por el proyecto y uso registrado** (`whitebox.md:7-14`).


| Herramienta o modelo                        | Uso declarado                                                                                                                                                                   |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| OpenCode                                    | Entorno de trabajo y coordinación de agentes auxiliares                                                                                                                         |
| Gentle AI                                   | Asistente de análisis, implementación acotada y revisión de resultados                                                                                                          |
| GPT-6 Luna                                  | Modelo principal en las sesiones iniciales de trabajo del proyecto                                                                                                              |
| Space Bunny (*stealth model free*)          | Segundo modelo utilizado las sesiones iniciales de trabajo                                                                                                                      |
| Gentle Shell (Pi)                           | Entorno de trabajo actual: consola de agente, ejecución de comandos, edición de archivos y verificación sobre el repositorio                                                    |
| DeepSeek V4.1 Flash (`deepseek-v4.1-flash`) | Modelo del entorno de trabajo en la etapa RA2 y final y en la actualización del documento de declaración                                                                        |
| GPT-6.2 Sol                                 | Modelo del entorno de trabajo en la etapa final del proyecto, utilizado para orquestar agentes con modelos mencionados anteriormente y verificar el trabajo realizado por estos |


Los modelos del entorno no son los del producto: el asistente en ejecución usa `ministral-8b-latest` para chat y `mistral-embed` para embeddings, ambos configurables por variables de entorno (`whitebox.md:16-22`; `README.md:152-170`). La distinción importa porque los resultados de evaluación citados en este informe se obtuvieron con el proveedor del producto y no con el modelo del entorno de trabajo.

**Cómo se aplicó.** La IA apoyó la redacción de la descripción técnica, la estructura del documento, las tablas, los pies de figura, el HTML de impresión y los scripts que generan las figuras, además de la revisión estática del código, el análisis de los resultados de evaluación ejecutados por el equipo y la actualización de la documentación del proyecto (`whitebox.md:26-34`). En esta entrega implementó además los tres notebooks por etapa y los scripts de verificación estructural del informe. Durante el cierre se usó como apoyo para localizar evidencia previa, completar las referencias bibliográficas y preparar la versión de impresión. La declaración del proyecto reconoce también el uso de agentes auxiliares de OpenCode en exploración y verificación (`whitebox.md:24`).

**Responsabilidad del equipo.** El equipo definió el alcance, eligió las métricas y recomendaciones, y ejecutó las corridas de evaluación con sus propias credenciales. La pauta reserva al equipo la redacción de las justificaciones técnicas, las conclusiones y las reflexiones individuales (Duoc UC, 2025).

**Validación.** Cada cifra se contrastó con `informe/hallazgos_trazabilidad.md` y con la salida de `scripts/analisis_trazas.py`, las figuras se regeneran de forma determinista con `scripts/generar_figuras.py` y las referencias se verificaron una por una. El documento de declaración registra un caso en que una inferencia de la IA sobre el umbral de abstención fue incorrecta y se corrigió al contrastarla con los puntajes registrados; se conserva porque muestra por qué una conclusión generada por IA debe contrastarse con la evidencia original (`whitebox.md:42`). La cita del uso de herramientas de IA sigue la guía de estilo APA (McAdoo, 2023) y la política institucional (Duoc UC, s.f.).

## Referencias

Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016). *Concrete problems in AI safety* [Prepublicación]. arXiv. [https://doi.org/10.48550/arXiv.1606.06565](https://doi.org/10.48550/arXiv.1606.06565)

Beyer, B., Murphy, N. R., Rensin, D. K., Kawahara, S., & Thorne, A. (Eds.). (2018). *The site reliability workbook: Practical ways to implement SRE*. O'Reilly Media. [https://sre.google/workbook/table-of-contents/](https://sre.google/workbook/table-of-contents/)

Chen, J., Lin, H., Han, X., & Sun, L. (2023). *Benchmarking large language models in retrieval-augmented generation* [Prepublicación]. arXiv. [https://doi.org/10.48550/arXiv.2309.01431](https://doi.org/10.48550/arXiv.2309.01431)

Duoc UC. (2025). *Evaluación Final Transversal — ISY0101* [Instrucciones y pauta de evaluación]. Subdirección de Diseño Instruccional.

Duoc UC. (s.f.). *Uso de inteligencia artificial*. Bibliotecas Duoc UC. [https://bibliotecas.duoc.cl/ia](https://bibliotecas.duoc.cl/ia)

LangChain. (s.f.). *LangChain documentation* [Software]. [https://python.langchain.com](https://python.langchain.com)

LangChain Community. (s.f.). *FAISS vector store* (documentación v0.3) [Documentación de software]. [https://python.langchain.com/v0.3/docs/integrations/vectorstores/faiss/](https://python.langchain.com/v0.3/docs/integrations/vectorstores/faiss/)

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W.-T., Rocktäschel, T., Riedel, S., & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems, 33*, 9459–9474. [Actas de NeurIPS](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html)

McAdoo, T. (2023, 7 de abril). *How to cite ChatGPT*. APA Style. [https://apastyle.apa.org/blog/how-to-cite-chatgpt](https://apastyle.apa.org/blog/how-to-cite-chatgpt)

Mistral AI. (s.f.). *Models overview*. [https://docs.mistral.ai/getting-started/models/models_overview/](https://docs.mistral.ai/getting-started/models/models_overview/)

Ollama. (s.f.). *Ollama: Run Llama, Mistral, and other models locally*. [https://ollama.com](https://ollama.com)

OpenTelemetry Authors. (s.f.). *Documentation*. OpenTelemetry. [https://opentelemetry.io/docs/](https://opentelemetry.io/docs/)

Pydantic. (s.f.). *Pydantic documentation* [Software]. [https://docs.pydantic.dev](https://docs.pydantic.dev)

SQLite. (s.f.). *SQLite documentation* [Software]. [https://www.sqlite.org/docs.html](https://www.sqlite.org/docs.html)

Streamlit. (s.f.). *Streamlit documentation*. [https://docs.streamlit.io/](https://docs.streamlit.io/)
