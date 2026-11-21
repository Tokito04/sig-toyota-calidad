# ADR-0004: Exponer una capa Gold estable para Power BI

- **Estado:** Propuesto; aprobación pendiente de P5/P6.
- **Responsable de decisión:** P1.
- **Participantes:** P5 (productor) y P6 (consumidor).
- **Contexto:** El dashboard no debe depender de detalles inestables de extracción o tablas raw.
- **Decisión propuesta:** publicar vistas/tablas analíticas en PostgreSQL con contratos documentados (`DAT-03`), actualizadas por el flujo de P5 y consumidas por P6 en Power BI.
- **Alternativas:** consultas directas a tablas operacionales; archivos CSV exportados manualmente.
- **Consecuencias:** definir columnas, tipos, grano, claves y actualización; distinguir métricas reales, híbridas y sintéticas; exponer solo narrativa saneada; controlar compatibilidad del mock con el esquema real.
- **Evidencia:** contrato C3 aprobado, esquema real y mock coincidentes, actualización de la capa Gold y dashboard con datos verificables (`PIP-06`, `BI-03`).
