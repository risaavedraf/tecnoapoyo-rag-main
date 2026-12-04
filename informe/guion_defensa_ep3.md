# Guion de defensa EP3 — observabilidad del agente TecnoApoyo

**Curso:** ISY1010, Ingeniería de Soluciones con IA · **Integrantes:** Ricardo Saavedra y Agustín Fernández
**Formato:** 20 minutos totales — **10 de exposición + 10 de preguntas** (evaluado en equipo, IE6–IE9).
**Material que se presenta:** `informe/Presentacion_TecnoApoyo_EP3_Ricardo_Saavedra_Agustin_Fernandez.html`
(14 diapositivas autocontenidas: sin red, sin CDN, con las 6 figuras incrustadas; se abre con doble clic).
**Material de apoyo en vivo:** dashboard local (`streamlit run dashboard/app.py`) sobre el corpus completo de 91 trazas.
**Fuente de toda cifra:** `informe/hallazgos_trazabilidad.md` (fuente de verdad) y, para el conteo de pruebas,
`informe/evidencia_pruebas.md`. Ninguna cifra de este guion se escribe «de memoria»: si no está en esos archivos, no se dice.

---

## 1. Reglas de escena

- **Alternancia estricta por bloques de una o dos diapositivas**, sin interrupciones cruzadas: quien habla es dueño del
  turno. El otro asiente, controla el tiempo y toma nota de la pregunta que quedó abierta.
- **Reparto:** Ricardo 315 s (52.5 %) y Agustín 285 s (47.5 %). Cada uno abre con dos bloques propios y cierra el mapa en
  conjunto. La participación es equitativa y verificable en el cronograma.
- **Cifras:** se dicen con unidad y con su condición (`p50`, `sin el 429`, `modo reactivo`) y siempre con la fuente en la
  diapositiva. No se redondea al alza ni se omite el `n`.
- **Regla de oro en preguntas:** si el dato no está medido, se dice «no lo medimos, y por esto no lo podemos afirmar».
  Inventar una cifra en la defensa invalida el trabajo entero; declarar un límite, no.
- **Quién responde qué:** IE6 e IE7 los abre quien expuso la materia (Agustín); IE8 lo abren ambos (privacidad Ricardo,
  normativa Agustín); IE9 lo sostiene Ricardo con el dashboard abierto. Si la pregunta es de una cifra del otro bloque, la
  responde el dueño del bloque y el compañero aporta el contexto de método.

---

## 2. Cronograma minuto a minuto (10:00 exactos)

| Inicio | Fin | Slide | Orador | Tema | Datos que no se pueden omitir |
|---:|---:|:---:|---|---|---|
| 00:00 | 00:40 | 1 | **[Ricardo]** | Portada y titular | 91 trazas · 42 escenarios · 9 de 21 sin herramienta |
| 00:40 | 01:20 | 2 | **[Agustín]** | Encargo, mapa IE6–IE9 y unidad de medida | traza de un turno · `trace_id` · `documentos_recuperados` |
| 01:20 | 02:00 | 3 | **[Ricardo]** | Método: 6 bases × 7 ejes, cohorte y definiciones | 45 con `escenario_id` / 46 sin · 45 intentos · 3 `429` |
| 02:00 | 02:45 | 4 | **[Ricardo]** | Precisión de abstención | 42 evaluables · 8/4/6/24 · 76.19 % · 66.67 % · 57.14 % |
| 02:45 | 03:35 | 5 | **[Agustín]** | IE6: el hallazgo que la exactitud esconde | 10 de 21 · 9 sin herramienta · 11 de 21 · 42.86 % |
| 03:35 | 04:20 | 6 | **[Agustín]** | IE6: ejes, guard de dominio y consistencia | 100 % vs 16.67 % · V04 50 % · 5 variantes |
| 04:20 | 05:05 | 7 | **[Ricardo]** | IE9: latencia con contexto de medición | p50 20.580 s · planificado 59.888 s · reactivo 2.400 s |
| 05:05 | 05:55 | 8 | **[Ricardo]** | IE9: errores, herramientas y recursos | 20/91 (21.98 %) · 8/4/3 · 78.734 s (95.26 %) · 369 054 tok |
| 05:55 | 06:40 | 9 | **[Agustín]** | IE7: recomendaciones 1–3 | R1·R2·R3 con su métrica de verificación |
| 06:40 | 07:25 | 10 | **[Agustín]** | IE7: recomendaciones 4–6 y sostenibilidad | 6.01× · 5 re-planes · 195 059 tok / 45 turnos / tope 60 |
| 07:25 | 08:10 | 11 | **[Ricardo]** | Dashboard y reproducibilidad | una definición por métrica · vista previa vacía · 1158 tests |
| 08:10 | 08:50 | 12 | **[Ricardo]** | IE8: privacidad y datos | `data/output/` fuera de Git · `[correo]` · `[credencial]` · best-effort |
| 08:50 | 09:35 | 13 | **[Agustín]** | IE8: normativa y uso de IA | RGPD 5.1.c/25/32 · AI Act art. 50 · Ley 21.719 · Duoc/APA |
| 09:35 | 10:00 | 14 | **[Ricardo] 10 s + [Agustín] 15 s** | Mapa IE6–IE9 y preguntas | slides 5–6, 9–10, 12–13, 4/7/8/11 |

**Chequeo de tiempos:** 40 + 40 + 40 + 45 + 50 + 45 + 45 + 50 + 45 + 45 + 45 + 40 + 45 + 25 = **600 s = 10:00**.
El guion está calibrado a **~150–160 palabras por minuto** (1 528 palabras habladas, 153 ppm de promedio): 40 s ≈
100 palabras. Si en el ensayo una diapositiva se pasa en 5 s, se recorta la última viñeta, nunca la cifra.

---

## 3. Guion palabra por palabra

### Slide 1 · Portada — [Ricardo] · 00:00–00:40

> Buenas tardes. Somos Ricardo Saavedra y Agustín Fernández y en los próximos diez minutos defendemos la EP3:
> observabilidad del agente TecnoApoyo. La pregunta que nos hicimos no fue «¿el agente funciona?», sino «¿cómo lo
> sabemos?». Instrumentamos el turno, ejecutamos 42 escenarios con variabilidad de datos y analizamos 91 trazas. El
> titular es incómodo: la exactitud de 76.19 % parece aceptable hasta que se mira qué se recuperó — **9 de 21
> variantes respondibles respondieron sin llamar a ninguna herramienta**. Eso es lo que venimos a explicar.

Datos obligatorios: 91 trazas · 42 escenarios · 6 bases × 7 ejes · 30 hallazgos · 5 métricas.
No decir: «el agente acierta el 76 % de las respuestas» (es exactitud de abstención, no del texto).

### Slide 2 · Encargo y unidad de medida — [Agustín] · 00:40–01:20

> La pauta pide cuatro cosas: analizar los registros y justificar las correcciones —IE6—, proponer mejoras
> sostenibles —IE7—, defender criterios éticos —IE8— y comunicar con lenguaje técnico usando el dashboard —IE9—. Ese
> es el mapa, en ese orden. Lo primero no fue medir: fue decidir la unidad de medida. La EP3 no reescribió el
> agente; le agregó identidad al turno: `trace_id` copiado a cada paso, más modo, modelo, plan, pasos con duración,
> tokens, latencia, abstención y error. Y en la corrida agregamos `documentos_recuperados`: sin ese campo, el
> hallazgo principal no habría existido.

Datos obligatorios: `trace_id` uuid4 por turno · campos nuevos · `documentos_recuperados` · 45 con `escenario_id` / 46 sin.
No decir: «medimos todo»; no medimos CPU, memoria ni el texto de la respuesta.

### Slide 3 · Método — [Ricardo] · 01:20–02:00

> Seis casos base etiquetados, replicados en siete ejes: control, errata, ruido conversacional, paráfrasis,
> ambigüedad, fuera de dominio e incompleto. Cuarenta y dos escenarios, cada uno con su etiqueta. La atribución de
> una traza a un escenario es por `escenario_id`, nunca por el texto: una consulta escrita a mano puede coincidir y
> no ser una muestra. Por eso las 46 trazas sin identificador quedan fuera de precisión y consistencia, pero suman a
> latencia, errores y recursos. El costo estuvo acotado: tope de 60 turnos; consumimos 42 y necesitamos 45 intentos
> porque el proveedor rechazó tres con `429`. Y cada métrica se define antes de medirse.

Datos obligatorios: 45 intentos · 3 rechazos · límite 60 turnos · cohorte por `escenario_id`.
No decir: «los 42 escenarios se ejecutaron sin problemas»; tres turnos no cubrieron su escenario.

### Slide 4 · Precisión — [Ricardo] · 02:00–02:45

> Primer resultado: precisión de abstención. Cuarenta y dos consultas evaluables; tres quedaron fuera porque un
> error de turno no es una decisión del agente, y cero por etiqueta ausente. La matriz es 8, 4, 6 y 24: ocho
> abstenciones correctas, cuatro falsas abstenciones, seis respuestas injustificadas y veinticuatro respuestas
> correctas. De ahí salen 76.19 % de exactitud, 66.67 % de precisión —de las doce veces que se abstuvo, acertó ocho—
> y 57.14 % de recall —de las catorce que debía abstenerse, lo hizo ocho—. El acierto de la herramienta esperada fue
> 16 de 28. Guarden la matriz: la diapositiva siguiente explica por qué el 76.19 % puede leerse como aceptable y el
> sistema no.

Datos obligatorios: 42 · 3 · 8/4/6/24 · 76.19 % · 66.67 % · 57.14 % · 16 de 28 (57.14 %).
No decir: que las 6 respuestas injustificadas «son errores menores».

### Slide 5 · IE6: el hallazgo — [Agustín] · 02:45–03:35

> Acá está el hallazgo que la exactitud esconde. En diez de las veintiuna variantes respondibles —V01, V02 y V03— la
> traza no registró ningún documento etiquetado, y en nueve de ellas el turno no llamó a ninguna herramienta. El
> agente respondió sin buscar. V02 es el caso más nítido: solo el control reintentado recuperó documentos; las otras
> seis variantes respondieron con cero recuperaciones y aun así el desenlace «respuesta» contó como acierto de
> abstención. Por eso el acierto de documentos es 11 de 21, un 52.38 %, y la cobertura 42.86 %. El desenlace
> acierta; la fundamentación no. Los hallazgos 1 y 2, con severidad 101 y 93, son el mismo defecto visto dos veces:
> documentos esperados no recuperados y `buscar_documentacion` no usada.

Datos obligatorios: 10 de 21 · 9 · 11 de 21 (52.38 %) · 42.86 % · severidad 101 y 93.
Si preguntan: severidad = 10 × casos afectados + prioridad del tipo; **no es una probabilidad** (banco P8).

### Slide 6 · IE6: dónde se rompe — [Agustín] · 03:35–04:20

> Las erratas y el relleno conversacional no mueven el desenlace: control, errata y ruido aciertan las 18 consultas,
> 100 % cada uno. Lo que se rompe es el contenido: incompleto baja a 3 de 6 —50 %— y fuera de dominio a 1 de 6
> —16.67 %—. La consistencia lo confirma: V04 es la única base con 50 % de acuerdo real; V01 llega a 75 % y a 100 %
> sin contar el `429`. En total, cinco variantes cambian el desenlace de su control. Y el guard falla en los dos
> sentidos: se evade con sinónimos —«teléfonos móviles» se responde aunque la etiqueta es no responde— y se activa
> de más —V03-fuera_de_dominio se abstuvo pese a recuperar sus dos documentos etiquetados—.

Datos obligatorios: 100 % × 3 ejes · 50 % · 16.67 % · V04 50 % · V01 75 % (100 % sin `429`) · 5 variantes.
No decir: que el guard «no funciona»; falla en dos direcciones y cada una pide una corrección distinta.

### Slide 7 · IE9: latencia — [Ricardo] · 04:20–05:05

> Latencia: sobre 91 trazas, p50 de 20.580 s, p95 de 61.041 s y p99 de 89.622 s. Pero un percentil sin contexto no
> se interpreta: la corrida estuvo limitada a dos solicitudes por minuto, así que el modo planificado —67 trazas,
> p50 de 59.888 s— mide el limitador, no al agente. La referencia honesta es el reactivo de consola: p50 de 2.400 s
> y p95 de 40.100 s sobre 24 trazas. Las herramientas son rápidas: `buscar_documentacion` p50 0.452 s y p99 2.933 s
> sobre 40 mediciones. Por eso publicamos los tres grupos y la cuota junto a la cifra.

Datos obligatorios: 91 · 20.580 / 61.041 / 89.622 · planificado 67 y 59.888 · reactivo 24, 2.400 y 40.100 · 0.452 y 2.933.
No decir: «la latencia del agente es 20 segundos».

### Slide 8 · IE9: errores, herramientas y recursos — [Ricardo] · 05:05–05:55

> Errores: 20 de 91 trazas, 21.98 %, y 14 abstenciones, 15.38 %. Los tipos: `RateLimitError` ocho, `plan_invalido`
> cuatro, `replan_agotado` tres. La búsqueda no falló en 40 usos; los fallos están en escritura y casos:
> `crear_caso` 3 de 6, un 50 %. Con la cola hay que ser preciso: el turno más lento con herramienta dominante duró
> 82.650 s en reactivo, y 78.734 s —95.26 %— estuvieron dentro de `crear_caso`, que terminó en «requiere
> confirmación explícita». La traza no separa espera humana de cómputo, así que no lo atribuimos ni al modelo ni a
> la herramienta. El máximo global, 89.622 s, es otro turno y no tiene tiempo de herramienta. Recursos: 369 054
> tokens en 91 trazas, 4 055.54 por turno, máximo 7 594, 0.82 pasos por consulta.

Datos obligatorios: 20/91 (21.98 %) · 14 (15.38 %) · 8/4/3 · 3 de 6 (50 %) · 82.650 s / 78.734 s (95.26 %) · 369 054 / 4 055.54 / 7 594 / 0.82.
No decir: que los 89.622 s son de una herramienta, ni que los 78.734 s son cómputo de `crear_caso`.

### Slide 9 · IE7: recomendaciones 1–3 — [Agustín] · 05:55–06:40

> Cada recomendación nace de un hallazgo y declara con qué se comprueba. Primera: exigir un paso de
> `buscar_documentacion` en consultas documentales y abstenerse sin evidencia; se verifica con el acierto de
> documentos —hoy 11 de 21— y la cobertura —42.86 %— sin bajar la exactitud de 76.19 %. Segunda: reformular el guard
> por la consulta completa y sus sinónimos, y no abstenerse cuando la recuperación ya trajo evidencia; se verifica
> con el acuerdo de V04 —hoy 50 %— y las falsas abstenciones —hoy 4—. Tercera: el dato faltante es una pregunta;
> V05-incompleto consultó el caso y buscó documentación, pero se abstuvo, cuando T16 y T21 esperan `pedir_datos`; se
> verifica bajando los FP sin subir los FN —hoy 6—.

Datos obligatorios: 11 de 21 · 42.86 % · 76.19 % · V04 50 % · FP 4 · FN 6 · hallazgo 27.
No decir: «vamos a mejorar el agente»; cada mejora tiene métrica y umbral declarados.

### Slide 10 · IE7: recomendaciones 4–6 y sostenibilidad — [Agustín] · 06:40–07:25

> Cuarta: medir la confirmación de `crear_caso` con una fase propia en la traza; su p50 es 13.109 s y su p95 78.734
> s, 6.01 veces, con 3 fallos en 6 usos. Quinta: validar el plan y caer a reactivo cuando el JSON no sea válido, en
> vez de gastar el re-plan: 4 `plan_invalido`, 3 `replan_agotado`, 5 re-planes en 5 turnos y 2 consultas con 4 pasos
> frente al umbral 3.00. Sexta: tratar la cuota como condición de operación y repetir cada escenario al menos tres
> veces sin limitador, porque una consulta por eje no estima una tasa. Y la sostenibilidad está medida: 195 059
> tokens en 45 turnos, 4 334.6 por turno, contra un tope de 60. Escalar es aumentar la muestra, no el código.

Datos obligatorios: p50 13.109 / p95 78.734 / 6.01× · 3 de 6 · 4 / 3 / 5 / 2 pasos · 195 059 / 45 / 4 334.6 / tope 60.
No decir: que escalar exige reescribir el agente; exige más muestra y disciplina de cuota.

### Slide 11 · Dashboard y reproducibilidad — [Ricardo] · 07:25–08:10

> El dashboard es Streamlit sobre una capa de datos pura que delega en las mismas funciones del análisis. No calcula
> métricas: compone. Si la app y el informe discreparan, uno de los dos estaría publicado con números
> irreproducibles; por eso hay una sola definición por métrica y una sola grilla para la matriz. Los filtros se
> aplican antes de agregar, un filtro sin coincidencias declara cuántas trazas quedaron fuera en vez de mostrar
> ceros, y las trazas sin `escenario_id` se excluyen informando cuántas son. Y una decisión que defendemos:
> `data/output/` está en `.gitignore`, así que el enlace público abre en vista previa vacía; la defensa se hace en
> local con el corpus completo. Reproducir todo son cuatro comandos y 1158 pruebas en verde.

Datos obligatorios: una definición por métrica · filtros antes de agregar · vista previa vacía · 4 comandos · 1158 passed / 1 skipped.
No decir: que el enlace público muestra las cifras; no las muestra, y está declarado.

### Slide 12 · IE8: privacidad — [Ricardo] · 08:10–08:50

> La privacidad se resuelve con una regla y un límite declarado. Regla: la traza cruda es local; conserva el
> contenido y por eso `data/output/` no se versiona ni se comparte. Todo lo que se publica pasa por redacción al
> ingresar: correos a `[correo]`, credenciales a `[credencial]`, `Bearer`, claves `sk-…` y blobs de 40 o más
> caracteres; los errores salen como clase y estado, `RateLimitError (429)`, nunca con el cuerpo del proveedor. Y el
> límite: la lista es enumerativa y acota lo que conoce; no demuestra que ningún secreto quede fuera. Por eso la
> regla es no versionar trazas crudas. En el repositorio no hay PII: el corpus es sintético.

Datos obligatorios: `.gitignore` · `[correo]` · `[credencial]` · `RateLimitError (429)` · best-effort · sin PII.
No decir: «la redacción elimina todos los datos personales».

### Slide 13 · IE8: normativa y uso de IA — [Agustín] · 08:50–09:35

> Con la normativa, decir qué aplica y qué no. Del RGPD citamos el artículo 5.1.c, minimización, que se cumple no
> publicando el corpus; el 25, protección desde el diseño, porque la redacción es parte del pipeline; y el 32,
> seguridad: acceso local y errores sin cuerpo del proveedor. Del AI Act citamos el artículo 50, transparencia: el
> asistente se presenta como agente de IA y el informe declara qué mide; rige desde el 2 de agosto de 2026. En
> Chile, la Ley 21.719 —vigencia diciembre de 2026— suma el mismo principio. Y el uso de IA está declarado: Gentle
> AI con DeepSeek V4.1 Flash implementó T1 a T3 y apoyó la redacción; el análisis, las recomendaciones y las
> conclusiones son del equipo.

Datos obligatorios: RGPD 5.1.c / 25 / 32 · AI Act art. 50 · Ley 21.719 · `whitebox.md` + §6 · conclusiones sin IA.
No decir: que el sistema está «certificado» o «en cumplimiento pleno»; declaramos criterios y límites, no una auditoría.

### Slide 14 · Mapa IE6–IE9 y cierre — [Ricardo] 10 s + [Agustín] 15 s · 09:35–10:00

> **[Ricardo]** Para cerrar, el mapa: IE6 en las diapositivas 5 y 6, IE7 en la 9 y la 10, IE8 en la 12 y la 13, e
> IE9 en la 4, 7, 8 y 11. Medir cambió la conclusión.
>
> **[Agustín]** Antes de instrumentar, 76.19 % parecía aceptable; con `documentos_recuperados` vimos que 10 de 21
> respuestas no tuvieron evidencia y que 9 no buscaron. Muchas gracias.

---

## 4. Banco de preguntas (10 preguntas probables, 10 minutos)

> Regla: respuesta en tres movimientos —**el dato**, **la condición de la medición**, **la fuente**— y en menos de
> 45 segundos. Quien no expuso el bloque responde solo si el compañero pide apoyo explícito.

### P1. «La latencia de 20.580 s, ¿es la latencia del agente?»

**No.** Es el p50 de las 91 trazas y mezcla dos condiciones. La corrida de escenarios estuvo limitada a
`--solicitudes-por-minuto 2`, así que el modo planificado —67 trazas— tiene p50 de 59.888 s y mide el limitador del
proveedor, no al agente. La referencia honesta es el modo reactivo de consola, sin limitador: 24 trazas, p50 de 2.400 s
y p95 de 40.100 s. Con las herramientas descartadas como causa —`buscar_documentacion`, p50 0.452 s y p99 2.933 s sobre
40 usos—, el turno medio se explica por las llamadas al modelo. La cola es otra cosa: el turno reactivo más lento duró
82.650 s y 78.734 s, el 95.26 %, estuvieron dentro de `crear_caso`, que terminó en «requiere confirmación explícita»; la
traza no separa espera humana de cómputo, así que no lo atribuimos. El máximo global, 89.622 s, es un turno distinto y
registró 0.000 s en herramientas. (Evidencia: `hallazgos_trazabilidad.md` §2.4 y §4.)

**Trampa a evitar:** decir «20 segundos» como si fuera una SLI del agente.

### P2. «¿Por qué Streamlit y no Grafana o Kibana?»

Porque la medición es **análisis offline sobre archivos JSONL**, no series de tiempo que se raspan de un servicio. La
pauta permitía cualquiera de las herramientas; Streamlit es Python nativo, corre en local sin servicio adicional, sin
credenciales y sin índice, y lee los mismos archivos que el análisis. Lo decisivo es que `dashboard/datos.py` delega en
`src/metricas.py` y `scripts/analisis_trazas.py`: una sola definición por métrica para la app, las figuras y el informe,
con pruebas (`tests/test_dashboard_datos.py`) y sin red. Grafana habría exigido un *exporter*, un proceso de agente y un
servidor que este proyecto no tiene, y habría duplicado el cálculo de los percentiles. El costo aceptado: `data/output/`
no se versiona, así que el enlace de Community Cloud abre en **vista previa vacía** y la defensa se hace en local; está
documentado en `dashboard/README.md` §4 y no oculto. (Evidencia: `dashboard/README.md`; informe §4.)

### P3. «¿Cómo midieron la consistencia?»

Con tres decisiones explícitas. Primero, solo entran variantes de **intención equivalente**: control, errata, ruido,
paráfrasis, ambigüedad e incompleto; `fuera_de_dominio` queda fuera porque cambia la intención. Segundo, **acuerdo** es
la proporción de consultas cuyo desenlace coincide con el mayoritario del grupo, con desempate alfabético; **dispersión**
es la desviación poblacional de las latencias, y ambas las calcula `src/metricas.consistencia`, la misma función que usa
`/stats`. Tercero, un error de turno no es una decisión: se informa el acuerdo **con y sin** el `429`. Resultado: V01 75 %
(100 % sin el `429`), V02 85.71 % (100 % sin el `429`), V03 100 %, V04 50 %, V05 83.33 %, V06 83.33 %. La diferencia
entre las dos columnas es la huella del rechazo del proveedor, no del agente. Y una advertencia que está en el informe:
que coincida el desenlace no prueba que la respuesta sea equivalente, porque el análisis no evalúa el texto.
(Evidencia: `hallazgos_trazabilidad.md` §1.3 y §2.3.)

### P4. «¿Las trazas contienen datos personales? ¿Cómo lo garantizan?»

Hay dos niveles y los separamos. La traza **cruda** local conserva pregunta, respuesta y cuerpo del error tal como
llegaron: `src/observabilidad` sanea claves, no valores. Por eso `data/output/` está en `.gitignore` y la regla del equipo
es no versionarla ni compartirla; la app de la nube no ve ese corpus. Todo lo que se **publica** pasa por redacción al
ingresar al análisis: correos a `[correo]`, credenciales a `[credencial]` —en `Authorization` se conserva el esquema y se
redacta el payload—, `Bearer`, claves `sk-…` y blobs de 40 o más caracteres; los errores salen como clase y estado,
nunca con el cuerpo del proveedor. Y el límite, declarado en §4: la lista es **best-effort**, enumerativa; no demuestra
que ningún secreto quede fuera. Por eso la garantía no es el redactor, es la política: no versionar trazas crudas. Si
hiciera falta publicar mediciones, se versionaría un corpus saneado por `RUTA_TRAZAS` —latencia, tokens, modo, desenlace,
herramienta, `trace_id`, `escenario_id`— sin preguntas, respuestas ni cuerpos de error.

### P5. «¿Qué significa exactamente "precisión" acá?»

Precisión de **abstención**, no exactitud del texto de la respuesta. La clase positiva es abstenerse. VP = se abstuvo y
debía: 8. FP = falsa abstención, se abstuvo sin que la etiqueta lo pidiera: 4. FN = respuesta injustificada, respondió
cuando debía abstenerse: 6. VN = respondió y debía: 24. De ahí: exactitud 76.19 %, precisión 66.67 % = 8 de las 12 veces
que se abstuvo, y recall 57.14 % = 8 de las 14 que debía abstenerse. Una traza con error de turno no es una decisión y
queda fuera: por eso son 42 evaluables y no 45. Y lo que el número **no** dice: el análisis es offline sobre desenlaces,
latencia, errores y recursos; no evalúa si el texto es correcto. Una respuesta «respuesta» puede ser errónea. Ese límite
está en §4 del informe de hallazgos y es lo que justifica el hallazgo de las 10 de 21 sin evidencia.
(Evidencia: `hallazgos_trazabilidad.md` §1.3 y §2.1.)

### P6. «¿Cómo escala esto a producción?»

En tres ejes, sin reescribir el agente. **Muestra:** repetir cada escenario al menos tres veces en ventanas sin limitador,
con identificador de corrida, para estimar tasas con intervalo; hoy hay una consulta por eje y se declara como límite.
**Proveedor:** reintento con espera y cola, y la cuota registrada como condición de la medición para que la latencia sea
separable de la inferencia; hoy hubo 8 `RateLimitError` y 3 rechazos que exigieron 45 intentos para 42 escenarios.
**Pipeline:** el runner es reanudable, el análisis es determinista y la app y el informe comparten una sola definición por
métrica; el costo está medido en tokens (195 059 en 45 turnos, 4 334.6 por turno, tope declarado de 60). Si el volumen
creciera, el cambio es de almacenamiento —llevar el JSONL a una base y exponer un *exporter*—, no del agente. Y el orden
de ataque ya está priorizado: los 30 hallazgos tienen severidad reproducible, con el flujo sin recuperación primero.
(Evidencia: `hallazgos_trazabilidad.md` §2.4, §3 y §4; informe §5 R6.)

### P7. «Si tuvieran otra semana, ¿qué cambiarían?»

Tres cosas, en este orden. Primero, **medir la confirmación**: agregar a la traza una fase con marca de tiempo propia para
`crear_caso`, porque hoy el paso de 78.734 s terminó en «requiere confirmación explícita» y no podemos separar espera
humana de cómputo —el 95.26 % del turno de 82.650 s está dentro de la herramienta, pero repartirlo sería adivinar—.
Segundo, **cerrar el flujo sin recuperación**: exigir `buscar_documentacion` o abstenerse; es el hallazgo de mayor
severidad —101— y afecta 9 de 21 variantes respondibles. Tercero, **repetir la corrida**: una consulta por eje no permite
distinguir una variante inestable de un mal turno. Si solo alcanzara para una, elegiría la fase de confirmación, porque
sin ese dato cualquier optimización de `crear_caso` es especulación. (Evidencia: `hallazgos_trazabilidad.md` §3.2 B1,
§3.1 F1 y §4.)

### P8. «¿Cuáles son los límites del análisis?»

Los declaramos uno por uno, y son parte del resultado, no una nota al pie. **Muestra:** 42 escenarios, 6 bases y 7 ejes,
una consulta por eje; alcanza para señalar patrones, no para estimar tasas con intervalo. **Cohorte:** 46 trazas sin
`escenario_id` quedan fuera de precisión y consistencia; son evidencia de latencia y errores, no de acierto contra la
etiqueta. **Latencia:** confundida por la cuota de 2 rpm en el modo planificado; por eso se informa por modo y se toma el
reactivo como referencia. **Calidad del texto:** no evaluada; el análisis es de desenlaces, latencia, errores y recursos.
**Etiquetas:** la etiqueta de cada variante es una hipótesis derivada del dataset base y una variante ambigua admite más de
una respuesta defendible. **Recursos:** tokens y pasos, no CPU ni memoria, porque la traza no las registra. **Redacción:**
best-effort. **Repetición:** una sola corrida, sin varianza entre corridas. **Severidad:** es un orden reproducible
—10 × casos afectados + prioridad del tipo—, no una probabilidad. (Evidencia: `hallazgos_trazabilidad.md` §1.3 y §4.)

### P9. «¿Cuánto costó la corrida?»

Lo que está medido: la corrida consumió **195 059 tokens en 45 turnos** —42 escenarios válidos más los 3 rechazos
reintentados—, 4 334.6 por turno, contra un tope declarado de 60 turnos: el presupuesto no se agotó, y el runner es
reanudable, así que un `429` no obliga a repetir todo.
El corpus completo, 91 trazas, suma 369 054 tokens con promedio de 4 055.54 por turno y máximo de 7 594. Lo que **no**
declaramos es un monto en pesos o dólares: el repositorio no registra tarifa del proveedor y convertir tokens a dinero
sería inventar un supuesto. El resto del costo es cero en red: el análisis, las figuras y el dashboard son offline,
deterministas y no consumen tokens. El costo real de escalar es la cuota del proveedor, no el cómputo propio.
(Evidencia: `hallazgos_trazabilidad.md` §1.1, §2.4–2.5 y §4.)

### P10. «¿Cómo reproduzco todo esto?»

Cuatro comandos y una suite. `python scripts/ejecutar_escenarios.py --verificar-escenarios` valida el archivo de
escenarios sin red ni tokens; `python scripts/ejecutar_escenarios.py --solicitudes-por-minuto 2` ejecuta el agente real
—esto sí requiere credencial y consume tokens—; `python scripts/analisis_trazas.py` publica el análisis y es
**determinista**: dos ejecuciones sobre el mismo directorio producen el mismo Markdown y el mismo JSON;
`python scripts/generar_figuras.py` regenera las seis figuras; `streamlit run dashboard/app.py` levanta el dashboard sin
claves ni índice. La suite completa da **1158 passed, 1 skipped** y los 222 tests enfocados de la EP3 pasan aparte
(`informe/evidencia_pruebas.md`). Aclaración honesta: las trazas crudas no se versionan por privacidad, así que un
evaluador reproduce las cifras desde `hallazgos_trazabilidad.md` y las figuras; para reproducir la corrida completa hay
que ejecutar los 42 escenarios. (Evidencia: `hallazgos_trazabilidad.md` §5; `dashboard/README.md` §2–3.)

---

## 5. Datos de bolsillo (para la mesa, no para leer)

| Concepto | Cifra | Fuente |
|---|---|---|
| Corpus | 91 trazas: 45 con `escenario_id`, 46 sin | hallazgos §1.2 |
| Escenarios | 42 = 6 bases × 7 ejes | hallazgos §1.1 |
| Ejecución | 45 intentos, 3 rechazos `429`, tope 60 turnos | hallazgos §1.1 |
| Precisión | 42 evaluables, matriz 8/4/6/24, exactitud 76.19 %, precisión 66.67 %, recall 57.14 % | hallazgos §2.1 |
| Herramienta esperada | 16 de 28 (57.14 %) | hallazgos §2.1 |
| Documentos | 11 de 21 (52.38 %), cobertura 42.86 % | hallazgos §2.1 |
| Sin evidencia | 10 de 21 sin documento; 9 sin herramienta | hallazgos §2.2 |
| Ejes extremos | fuera de dominio 1/6 (16.67 %); incompleto 3/6 (50 %) | hallazgos §2.1 |
| Latencia | p50 20.580 s · p95 61.041 s · p99 89.622 s (n = 91) | hallazgos §2.4 |
| Planificado | n = 67, p50 59.888 s (cuota 2 rpm) | hallazgos §2.4 |
| Reactivo | n = 24, p50 2.400 s, p95 40.100 s | hallazgos §2.4 |
| Búsqueda | p50 0.452 s, p95 1.555 s, p99 2.933 s, 0 fallos en 40 usos | hallazgos §2.4 |
| Escritura | `crear_caso` p50 13.109 s, p95 78.734 s (6.01×), 3 fallos de 6 | hallazgos §2.4–3.2 |
| Cola dominante | 82.650 s con 78.734 s (95.26 %) dentro de `crear_caso` | hallazgos §2.5 |
| Máximo global | 89.622 s, 0.000 s en herramientas (otro turno) | hallazgos §2.5 |
| Errores | 20 de 91 (21.98 %); 14 abstenciones (15.38 %); 8 / 4 / 3 | hallazgos §2.4–2.5 |
| Recursos | 369 054 tokens; 4 055.54 por turno; máx 7 594; 0.82 pasos | hallazgos §2.5 |
| Costo de la corrida | 195 059 tokens en 45 turnos (4 334.6 por turno) | hallazgos §2.5 |
| Hallazgos | 30; top: 101 y 93 (flujo sin recuperación) | hallazgos §3 |
| Pruebas | 1158 passed, 1 skipped | evidencia_pruebas.md |

---

## 6. Ensayo, riesgos y plan B

**Checklist de ensayo (dos pasadas completas con cronómetro).**

1. Abrir la presentación con doble clic —no necesita red— y recorrer los 14 slides con `[←]` `[→]`.
2. Cronometrar el bloque de cada uno por separado: Ricardo debe cerrar su último turno (slide 12) en 08:50 y Agustín su
   bloque (slide 13) en 09:35. Si alguien se adelanta, no se rellena: se respira y se espera el turno.
3. Ejecutar antes de la defensa: `python scripts/analisis_trazas.py` (determinista) y `streamlit run dashboard/app.py`
   con el corpus completo. Dejar la app abierta en la pestaña de latencia y la tabla de hallazgos.
4. Probar el proyector con la paleta oscura del deck y con el dashboard abierto al lado: las figuras del deck son claras
   (fondo blanco) y están dentro de tarjetas blancas para que se lean.
5. Ensayar P1, P3, P5 y P9 en voz alta: son las que más riesgo tienen de que se confunda una métrica con otra.

**Riesgos y mitigación.**

| Riesgo | Mitigación en escena |
|---|---|
| Preguntan por una cifra que no está en el guion | «No lo medimos; está declarado como límite en §4 de hallazgos». Nunca improvisar un número. |
| Confunden exactitud con calidad de respuesta | Corregir en la respuesta: «es precisión de abstención; el texto no se evalúa» (P5). |
| Piden el enlace con datos | «Abre en vista previa vacía por diseño: `data/output/` no se publica; acá está el dashboard local con el corpus completo». |
| El proyector no abre el HTML | Llevar el PDF del informe impreso (`informe/informe_tecnico_ep3.pdf`) y el deck en un pendrive; el HTML es un archivo único. |
| Se cae el tiempo | Recortar la viñeta 4 de los slides 5 y 8; nunca recortar la matriz ni las cifras de error. |
| Pregunta de IA en la defensa | Responder con la declaración del slide 13: apoyo declarado en `whitebox.md`, análisis y conclusiones del equipo. |

**Reparto final:** Ricardo 315 s (slide 1, 3, 4, 7, 8, 11, 12 y cierre del mapa) · Agustín 285 s (slide 2, 5, 6, 9, 10, 13
y apertura de preguntas). Ambos responden en la Q&A según el bloque que expusieron.
