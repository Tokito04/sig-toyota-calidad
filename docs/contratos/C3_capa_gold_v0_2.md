# DAT-03 — Contrato C3 de capa Gold (v0.2)

**Estado:** PROPUESTO — revisión documental de P1; pendiente de pruebas PostgreSQL y aprobación de P5/P6.  
**Origen:** C1 y C2 entregados por el equipo el 21/11/2026; incorporados sin cambios funcionales en esta rama.

El contrato v0.1 proponía `gold.kpis_resumen` y `gold.quejas_detalle`; **C1/C2 no crean esos objetos**. Para la primera integración, la interfaz real especificada por C2 son las cuatro vistas siguientes (sin prefijo de esquema explícito).

| Vista | Grano de consulta | Columnas devueltas | Naturaleza |
|---|---|---|---|
| `vw_tiempo_deteccion` | Registro de recall, con primera queja aproximada por fabricante/modelo/año/categoría | `campaign_number`, `model`, `model_year`, `categoria_taxonomia`, `fecha_primera_queja`, `fecha_recall`, `dias_hasta_recall` | Real, relación **proxy** |
| `vw_quejas_por_10k` | Modelo/año-modelo/powertrain/año calendario de queja/denominador | `model`, `model_year`, `powertrain`, `anio`, `quejas`, `unidades_en_circulacion`, `quejas_por_10k` | Híbrido; denominador **sintético** |
| `vw_severidad` | Modelo/año-modelo/categoría/electrificado | `model`, `model_year`, `categoria_taxonomia`, `es_electrificado`, `quejas`, `indice_severidad` | Real; ponderaciones sujetas a validación P2 |
| `vw_copq` | Vehículo dimensional (fabricante/modelo/año), pero no expone fabricante | `model`, `model_year`, `costo_recall`, `costo_garantia`, `costo_retrabajo` | Híbrido, parámetros y datos operativos sintéticos |

Los tipos SQL y nulabilidad **no se han confirmado en PostgreSQL**. De acuerdo con C1/C2 se esperan `TEXT` para identificadores y categorías, `INT` para año y diferencia de fechas, `DATE` para fechas, `BIGINT` en `COUNT/SUM` y `NUMERIC` en razones y costos; revisar tipos efectivos con consultas a `information_schema.columns`.

## Condiciones funcionales y advertencias

1. `vw_tiempo_deteccion`: no afirmar que una queja causó el recall; fechas ausentes o diferencias negativas requieren señalización/análisis.
2. `vw_quejas_por_10k`: nunca presentar el parque sintético como ventas o parque real; denom. ausente o cero provoca resultado NULL.
3. `vw_severidad`: C2 actual suma lesiones/fallecimientos potencialmente NULL, lo cual puede omitir contribuciones. P2 debe decidir si ausencia equivale a 0 antes de corregir el SQL.
4. `vw_copq`: P4 no genera todavía garantías y C2 sustituye ausencia por 0, por lo que **0 no significa costo real nulo**. P3 debe definir cómo representar indicador parcial.
5. No exponer texto narrativo sin saneamiento previo de PII en Power BI.
6. `fact_retrabajo` necesita `vehiculo_sk`. El parche de P4 propone `model_year = año calendario de producción` como supuesto académico, no hecho verificado de Toyota.

## Criterios de aprobación

- [ ] P4 acepta o sustituye el supuesto de año-modelo; P5 acredita la conversión a `vehiculo_sk`.
- [ ] P5 ejecuta C1/C2 en PostgreSQL y adjunta columnas/tipos reales, conteos, checks de integridad.
- [ ] P2 valida severidad y taxonomía; P3 tratamiento de garantía/COPQ.
- [ ] P5 implementa saneamiento de PII antes de escribir datasets de intercambio o cargar a MongoDB/IA.
- [ ] P6 verifica que cuatro vistas bastan para dashboard o solicita vistas adicionales versionadas.
- [ ] P1, P5 y P6 aprueban esta interfaz.

**No se modifica C1 (congelado) ni C2 (pendiente de cambios propuestos y revisados por sus responsables).**
