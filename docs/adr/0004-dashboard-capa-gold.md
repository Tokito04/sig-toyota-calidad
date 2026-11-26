# ADR-0004: Exponer una capa Gold estable para Power BI

- **Estado:** Aceptado en diseño según autorización Pn reportada el 25/11/2026; aceptación operativa E4 pendiente.
- **Responsable de decisión:** P1.
- **Participantes:** P5 (productor) y P6 (consumidor).
- **Contexto:** El dashboard no debe depender de detalles inestables de extracción o tablas raw.
- **Decisión propuesta:** publicar vistas/tablas analíticas en PostgreSQL con contratos documentados (`DAT-03`), actualizadas por el flujo de P5 y consumidas por P6 en Power BI.
- **Alternativas:** consultas directas a tablas operacionales; archivos CSV exportados manualmente.
- **Consecuencias:** definir columnas, tipos, grano, claves y actualización; distinguir métricas reales, híbridas y sintéticas; exponer solo narrativa saneada; controlar compatibilidad del mock con el esquema real.
- **Evidencia:** contrato C3 aprobado, esquema real y mock coincidentes, actualización de la capa Gold y dashboard con datos verificables (`PIP-06`, `BI-03`).


## Nota de revisión P1 — 23/11/2026

Los contratos originales **C1 y C2** ya están disponibles en `src/contracts/schema.sql` y `sql/kpis.sql` en la rama de revisión. C2 define cuatro vistas (`vw_tiempo_deteccion`, `vw_quejas_por_10k`, `vw_severidad`, `vw_copq`). Las interfaces `gold.kpis_resumen` y `gold.quejas_detalle` siguen siendo propuestas sin implementación. Véase `docs/contratos/C3_capa_gold_v0_2.md`; P5 y P6 deben validar esquema real y necesidades del dashboard antes de aceptar este ADR. C1 no se modifica.

## Cierre de diseño
C3 v0.3 es la interfaz de E3; las cuatro vistas e3_* y CSV son el contrato operativo del productor. No se afirma que E4 haya consumido o aceptado la entrega.
