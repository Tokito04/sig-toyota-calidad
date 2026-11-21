# ADR-0002: Almacenamiento documental en MongoDB y analítico en PostgreSQL

- **Estado:** Propuesto; requiere validación de P5.
- **Responsable de decisión:** P1.
- **Participantes:** P5 y P6.
- **Contexto:** Las fuentes mezclan registros estructurados, JSON/narrativas y operaciones sintéticas. La evaluación solicita AWS o MongoDB.
- **Decisión propuesta:** Emplear **MongoDB Atlas** para documentos aptos para almacenamiento y **PostgreSQL** para hechos, dimensiones y métricas que consume la capa Gold.
- **Alternativas a evaluar:** PostgreSQL con JSONB para ambos dominios; servicios AWS según disponibilidad.
- **Justificación:** Separación entre representación documental y consumo analítico estructurado.
- **Consecuencias / controles:** definir esquema C1, retención, limpieza de PII antes de enviar datos a Atlas, integridad entre capas, coste y límites operativos. El borrador menciona **M0: 512 MB**, límite que deberá verificarse para el servicio utilizado.
- **Evidencia:** `schema.sql` ejecutado, carga a Atlas y PostgreSQL, conteos y trazabilidad (`DAT-01`, `PIP-03/04`).
