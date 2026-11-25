# ADR-0006 — E3: identidad y métricas parciales
Estado: PROPUESTO; requiere P1/P2/P3/P4/P5/P6 según responsabilidad.
C1 y C2 originales permanecen intactos. Migración 001 opcional: campaña+vehículo, PK retrabajo y clave componente. Rechazar ODI conflictivo; no resolver arbitrariamente. Las unidades de una campaña pueden repetirse por vehículo: no sumar ni asignar COPQ recall sin distribución verificable.
Severidad propuesta es límite inferior de contribuciones conocidas y reporta quejas incompletas; garantía ausente se mantiene NULL. No inferir cero quejas de muestra limitada. Detección solo quejas anteriores o iguales al recall, no causalidad y no emparejar OTRO. Taxonomía debe ser aportada y aprobada por P2; valores no mapeados se etiquetan OTRO, sin afirmar electrificación.
P4 debe confirmar año-modelo sintético. Validar en BD dedicada antes de aceptar. Migración no reversible automáticamente; conservar respaldo.
