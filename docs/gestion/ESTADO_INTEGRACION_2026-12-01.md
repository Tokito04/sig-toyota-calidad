# Estado de integración y pendientes — SIG Toyota
**Corte de revisión:** 2 de diciembre de 2026  
**Repositorio:** https://github.com/Tokito04/sig-toyota-calidad  
**HEAD de main revisado:** 5600f2bfcee2e768c554bce65312dbf1f55d0ae0

## 1. Resumen ejecutivo

P1, E2, E3 y E1 están integrados en main. La etapa actual es integración funcional y aceptación del dashboard. El PBIX de E4 ya está incorporado en `main`; queda pendiente verificar su contenido y aceptación funcional.

| Bloque | Estado al corte | Evidencia / limitación |
|---|---|---|
| P1 — C1/C2 y propuesta P4 | Integrado | PR #1; C1/C2 preservados. El supuesto P4 sigue siendo sintético. El merge no equivale a aprobación metodológica de todos los ADR. |
| E2 — NHTSA, PDF, limpieza y Mongo | Integrado y cerrado para el MVP | PR #2; 200 quejas + 38 asociaciones en el lote inicial, dos PDF oficiales y revisión de 14 componentes. Actualización Atlas comunicada por el operador; no hubo auditoría remota independiente. |
| E3 — PostgreSQL/Supabase y Gold | Integrado; desarrollo congelado | PR #3; siete migraciones, 3.197 quejas, 56 asociaciones recall, 25 campañas y 16 CSV Gold según evidencia del operador. Reproducción Supabase reportada equivalente 16/16 datasets. |
| E1 — Prefect, clasificación y alertas | Integrado; validación funcional parcial | PR #5. Flow seguro ejecutado con éxito, preflight E3 y 26 tickets. GenAI real no ejecutado; umbrales provisionales; --serve no ejecutado. |
| E4 — Power BI | PBIX entregado; aceptación funcional pendiente | `powerbi/SIG-TOYOTA.pbix` incorporado por el commit `5600f2b` del 02/12/2026. La existencia del archivo no demuestra por sí sola páginas, medidas DAX, relaciones, refresh ni conciliación con Gold. |

PR #4 fue una sincronización de main hacia la rama E1; PR #5 integró el trabajo de E1 en main. Los PR #1, #2, #3 y #5 constan cerrados y fusionados. PR #4 también consta cerrado y fusionado como sincronización.

## 2. Integración y CI comprobados

| Pull request | Resultado | Commit de merge |
|---|---|---|
| [#1 — P1](https://github.com/Tokito04/sig-toyota-calidad/pull/1) | Fusionado | feb118bea95ae244997b547923d7fdf825febeff |
| [#2 — E2](https://github.com/Tokito04/sig-toyota-calidad/pull/2) | Fusionado | 0b3e66044de5708fbafb3fa10a5e0ac3d8e5e9b8 |
| [#3 — E3](https://github.com/Tokito04/sig-toyota-calidad/pull/3) | Fusionado | 46137686a870d65a035595f33287fbfb07a7ad4c |
| [#4 — sincronización E1/main](https://github.com/Tokito04/sig-toyota-calidad/pull/4) | Fusionado | 84c54160b15d86caa85e152cf36a9fee8ada444e |
| [#5 — E1](https://github.com/Tokito04/sig-toyota-calidad/pull/5) | Fusionado | cc989bc1a0fa017145aa631f7aa744bc532af473 |

En el HEAD integrado de E1 se comprobaron dos workflows:
- [E1 CI, run 45921507115](https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507115): job tests completed/success.
- [E3 CI, run 45921507058](https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507058): job tests completed/success; incluye las suites conjuntas E2/P4/E3.

La cifra de 238 pruebas del CI conjunto E2/P4/E3 pertenece a un HEAD anterior a la integración de E1. No se debe presentarla como conteo total de la suite actual ni sumarla a los tests de E1. Los dos workflows del HEAD de E1 finalizaron correctamente, pero sus conteos de pruebas no se consignan aquí porque la consulta de jobs solo confirmó el resultado del job.

## 3. Estado real de E1

| Requisito | Estado | Pendiente |
|---|---|---|
| E1-01 — Flow Prefect | Implementado y ejecutado en modo seguro | No se ha dejado el servicio --serve corriendo ni demostrado una programación semanal persistente. |
| E1-02 — GenAI | Implementado con proveedor desacoplado, salida JSON estricta y puerta de revisión | No se ha invocado un proveedor/modelo real sobre un lote aprobado. |
| E1-03 — Baseline y evaluación | Baseline y herramienta de evaluación implementados | Falta muestra etiquetada por humanos y evaluación real; la evaluación de 150 quejas no se realizó. |
| E1-04 — Alertas | 26 tickets evaluados sobre Gold real (14 ALTA, 12 MEDIA) | Umbrales de demostración sin calibrar con P2/P3; no hay notificaciones externas. |
| E1-05 — End-to-end | Una corrida Prefect segura completó E2 real → Mongo dry-run → preflight E3 → alertas | No hubo escrituras reales a Atlas/Supabase; E3 consumió el paquete v4 congelado, no el lote recién extraído. |
| E1-06 — Documentación | Contratos y evidencia presentes; este estado actualiza README/checklists | Mantener evidencias y limitaciones al realizar pruebas futuras. |

Evidencia principal: ops/evidencias/E1_E2E_2026-11-26.md y ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md. La primera corrida falló por ausencia de entradas locales E3; la segunda completó correctamente con las entradas v4 congeladas verificadas. No ocultar la primera corrida: demuestra el manejo del error de preflight.

## 4. Estado real de E3 y límites de datos

E3 está integrado y su desarrollo se declaró congelado. La evidencia del operador registra 3.197 quejas, 56 asociaciones de recall, 25 campañas, siete migraciones y 16 datasets Gold. La reproducción Supabase y equivalencia de los 16 datasets se reportan por el operador; no se inspeccionó directamente el proyecto Supabase desde esta revisión.

Limitaciones que deben permanecer visibles en el informe y en Power BI:
- No existe parque activo observado ni datos internos reales de garantía, retrabajo o COPQ.
- Producción EWR y escenarios financieros son proxies/supuestos, no incidencia poblacional ni costos reales de Toyota.
- 400 quejas clasificadas como OTRO, 29 detecciones sin pareja, 123 tasas legacy sin denominador y ocho casos multicomponente pendientes según acta E3.
- No duplicar unidades de campaña ni indicadores de severidad al unir hechos con puentes multicomponente.
- Mantener separadas las métricas agregadas y las quejas públicas no verificadas; relación queja–recall no demuestra causalidad.

## 5. E4 — estado de entrega y aceptación

El archivo PBIX ya fue entregado y está versionado en `powerbi/SIG-TOYOTA.pbix` ([commit de incorporación](https://github.com/Tokito04/sig-toyota-calidad/commit/5600f2bfcee2e768c554bce65312dbf1f55d0ae0)). Por ahora se confirma la presencia del artefacto, no su aceptación funcional. Para cerrar E4 se debe inspeccionar y demostrar:
1. Inspección del PBIX entregado y documentación de sus páginas, modelo y configuración; incluir instrucciones de actualización.
2. Tres páginas previstas: visión ejecutiva; quejas/severidad/componentes; COPQ/retrabajo/priorización con advertencias.
3. Medidas DAX, segmentadores, navegación/drill-through si el modelo lo permite y comportamiento ante BLANK/NULL.
4. Conexión/importación del release Gold íntegro de una sola corrida, validando el manifest y sin mezclar CSV de releases.
5. Capturas o grabación de navegación, evidencia de refresh y aceptación del contrato Gold.
6. Reconciliación de las medidas no aditivas y limitaciones del Gold con P2/P3/E3.

El contrato docs/contratos/E3_E4_GOLD_EXTENSION_1.md es una especificación de consumo, no evidencia de que estos puntos estén implementados.

## 6. Pendientes transversales prioritarios

1. E4: revisar el PBIX ya incorporado y documentar evidencia de las páginas, medidas DAX, modelo, refresh, reconciliación Gold y aceptación.
2. P2/P3: cerrar o documentar explícitamente la aprobación de taxonomía, los ocho casos multicomponente, severidad incompleta y calibración de alertas.
3. E1: decidir si se requiere GenAI real para la sustentación; si se ejecuta, obtener revisión humana/PII del lote, proveedor autorizado, presupuesto y evidencia reproducible. No enviar narrativas a terceros sin autorización.
4. E1/P1/E3: definir quién opera Prefect, el entorno persistente, el esquema Supabase autorizado y los permisos mínimos. La prueba actual es modo seguro y no constituye despliegue semanal productivo.
5. Presentación y documento académico: capturar un recorrido reproducible de punta a punta, distinguir datos públicos/sintéticos/proxies y explicar qué acciones están en modo preflight frente a escrituras reales.

## 7. Fuente de verdad y operación

- La rama main es la fuente de verdad para el código integrado. Las ramas feat/e2-ingesta-calidad, feat/e3-sql-gold y feat/orquestacion-ia quedaron detrás de main y no tienen commits exclusivos por integrar en la comparación revisada; no continuar trabajando sobre ellas sin sincronizarlas.
- Los paquetes E2 v3/v4, Gold ZIP/CSV, narrativas, credenciales y resultados locales de bases de datos permanecen fuera de Git. Transferir por canal privado y verificar manifiestos/hashes.
- No ejecutar escrituras de prueba en Atlas/Supabase. Usar fixtures y PostgreSQL desechable para CI.
- Un PR fusionado acredita integración de código, no aceptación metodológica, despliegue productivo ni validación de Power BI.

**Conclusión (02/12/2026):** P1, E2, E3 y E1 están integrados en main y el archivo PBIX de E4 está incorporado. El siguiente hito es la revisión funcional y aceptación documentada del tablero, junto con la aceptación conjunta del sistema. El desarrollo E2/E3 no necesita ampliarse salvo incidencia reproducible.