# Revisión de integración P1 — 23/11/2026

**Alcance:** revisión de los originales C1.sql, C2.sql, estructura TXT y código recibido de P4/P5. El repositorio principal no contiene aún pipeline, cargas ni validación de base de datos.

## Hallazgos / seguimiento

| ID | Prioridad | Hallazgo | Acción y responsable |
|---|---|---|---|
| INT-01 | Alta | C1 `fact_retrabajo.vehiculo_sk` exige dimensión por modelo y año; P4 generaba retrabajo sin `model_year` | Propuesta de P1: añadir `model_year` suponiendo año de producción = año-modelo; **P4** debe aprobar, **P5** validar mapeo |
| INT-02 | Alta | P5 guarda `summary` sin saneamiento explícito en `data/gold/muestra_quejas_200.csv` | **P5** separar zonas y sanear PII antes de publicar; no incorporar muestra cruda al repositorio |
| INT-03 | Alta | C1 define `fact_garantia`, pero generador P4 no produce garantías | **P3/P4/P5** acordar fuente sintética o señalar COPQ parcial |
| INT-04 | Media | C2 severidad puede verse afectada por lesiones/fallecimientos NULL | **P2/P5** definir política de ausentes y corregir SQL en otra revisión |
| INT-05 | Media | C1 `campaign_number UNIQUE` puede chocar con múltiples modelos por campaña | **P5** contrastar granularidad con datos NHTSA antes de solicitar ADR que cambie C1 |
| INT-06 | Media | KPI de detección permite diferencias negativas o no vinculadas | **P2/P5/P6** marcar y contextualizar proxy |
| INT-07 | Media | La asignación fija de powertrain por modelo es simplificación sintética | **P4/P2/P6** documentar y etiquetar |
| INT-08 | Baja | Rutas propuestas originalmente difieren del kit de GitHub | **P1** decide convención única; cambios de rutas en PR de integración |

## Evidencias locales de P1

Prueba de la **propuesta de P4** en entorno aislado con Python/pandas/numpy (sin conexión a servicios):
- `parque.csv`: 330 filas.
- `retrabajo.csv`: 4575 filas, incluye `model_year`.
- `param_costos.csv`: 2 filas.
- Nulos en retrabajo: 0; duplicados por `fecha_sk,planta,model,model_year`: 0.
- Pares `(model,model_year)` de retrabajo sin correspondencia en parque: 0.
- Se generan hashes de los archivos en el manifest.

**Limitaciones:** no se probaron PostgreSQL, NHTSA, Power BI, Prefect o MongoDB. No se han aceptado los supuestos por P4/P5/P6. C1 y C2 se incorporan como copias sin modificación funcional; el parche P4 es una propuesta revisable.

## Decisiones pendientes

- Mantener **C1 congelado**; modificarlo solo mediante ADR aprobado por P1.
- No escribir datos originales potencialmente sensibles en `data/gold` ni versionarlos.
- Revisar aprobación de P4 y P5 antes de fusionar esta rama a `main`.
- Confirmar definición de `fact_garantia` y tratamiento de `NULL` vs 0 en indicadores.
