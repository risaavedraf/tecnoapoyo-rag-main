# Material del curso, notebooks e indicadores

Documentación de apoyo académico. El resumen del sistema está en el [README](../README.md).

## Notebooks Colab (EFT)

- [notebooks/EP1_pipeline_rag.ipynb](../notebooks/EP1_pipeline_rag.ipynb): corpus sintético, índice FAISS, recuperación con score y prompts del motor.
- [notebooks/EP2_agente_funcional.ipynb](../notebooks/EP2_agente_funcional.ipynb): herramientas, memoria y planificación del agente.
- [notebooks/EP3_observabilidad_seguridad.ipynb](../notebooks/EP3_observabilidad_seguridad.ipynb): métricas, análisis de trazas y escenarios de variabilidad.

Local: `jupyter nbconvert --execute --inplace notebooks/<notebook>.ipynb` desde la raíz del proyecto. Jupyter no está en `requirements.txt`, `requirements-dev.txt` ni `requirements-dashboard.txt`: instálalo aparte si ejecutas los notebooks en local. En Colab: abrir el notebook desde GitHub y crear el secreto `LLM_API_KEY` en el panel de secretos antes de ejecutarlo.

## Informes

- [`informe/informe_tecnico.md`](../informe/informe_tecnico.md): Evaluación Parcial 1, asistente RAG.
- [`informe/informe_tecnico_ep2.md`](../informe/informe_tecnico_ep2.md): Evaluación Parcial 2, agente, memoria y planificación.
- [`informe/informe_tecnico_ep3.md`](../informe/informe_tecnico_ep3.md): Evaluación Parcial 3, observabilidad.
- [`informe/informe_tecnico_eft.md`](../informe/informe_tecnico_eft.md): evaluación final transversal.
- [`informe/hallazgos_trazabilidad.md`](../informe/hallazgos_trazabilidad.md): hallazgos medidos de las trazas.
- [`informe/evidencia_pruebas.md`](../informe/evidencia_pruebas.md): evidencia de la suite.

## Mapa IL2.1-IL2.4

| IL | Qué exige | Evidencia en código | Prueba |
|---|---|---|---|
| IL2.1 | Agente con herramientas de consulta, escritura y razonamiento, con confirmación y tope de iteraciones | `src/herramientas.py` (nueve tools base —consulta, escritura, razonamiento y `pedir_datos`—, más `identificar_cliente` en alcance de sesión y `recordar` cuando hay memoria: once posibles en total; contrato `ResultadoHerramienta`, `Confirmador`), `src/agente.py` (`bind_tools`, tope, `ToolMessage`, guard de abstención), `src/casos.py` (persistencia y allowlists) | `tests/test_herramientas.py::test_el_modelo_no_puede_autoconfirmarse_una_escritura`, `tests/test_herramientas.py::test_crear_caso_sin_confirmador_no_escribe`, `tests/test_agente.py::test_tope_de_pasos_detiene_el_bucle`, `tests/test_agente.py::test_guard_fuerza_la_abstencion_si_no_hay_evidencia`, `tests/test_casos.py` |
| IL2.2 | Memoria de corto y largo plazo con continuidad entre reinicios | `src/memoria.py` (buffer, ventana, resumen con resumidor LLM y respaldo local, hechos y sesiones), integración en `src/agente.py`, comandos en `src/app.py` | `tests/test_memoria.py::test_un_hecho_sobrevive_al_reinicio`, `tests/test_memoria.py::test_resumen_conserva_los_hechos_del_turno_olvidado`, `tests/test_memoria.py::test_memoria_recarga_una_sesion_en_el_corto_plazo`, `tests/test_agente_memoria.py::test_recordar_sobrevive_al_reinicio` |
| IL2.3 | Planificación explícita, dependencias y re-plan con tope; dos modos comparables | `src/planificador.py` (contrato del plan, validación, ejecución topológica, presupuesto y re-plan), `src/agente.py` (despacho por modo y síntesis), `scripts/comparar_modos.py` | `tests/test_planificador.py::test_rechaza_placeholder_que_referencia_un_paso_no_declarado`, `tests/test_planificador.py::test_un_fallo_tecnico_dispara_el_replan_y_completa`, `tests/test_planificador.py::test_un_ok_false_de_negocio_no_consume_replan_y_responde_con_lo_ejecutado`, `tests/test_planificador.py::test_presupuesto_global_agotado_por_pasos_ejecutados`, `tests/test_agente_planificado.py::test_modo_planificado_encadena_placeholder` |
| IL2.4 | Documentación técnica, orquestación y observabilidad del turno | El `README.md` y los documentos de `docs/`, `whitebox.md`, `informe/analisis_flujo_organizacional.md`; `src/observabilidad.py` (traza JSONL, saneado y agregados); `src/app.py` muestra pasos, fuentes, modo, re-planes, tokens y latencia por turno | `tests/test_observabilidad.py::test_saneado_descarta_api_key_y_password`, `tests/test_observabilidad.py::test_resumen_stats_agrega_consultas_pasos_y_modos`, `tests/test_observabilidad_agente.py::test_traza_de_turno_serializa_el_plan`, `tests/test_observabilidad_agente.py::test_la_traza_armada_se_escribe_y_se_relee` |
