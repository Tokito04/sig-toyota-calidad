# ADR-0006 — E3: identidad y métricas parciales
Estado: ACEPTADO según autorización Pn reportada por el usuario el 25/11/2026.
C1 y C2 originales permanecen intactos. Migración 001 opcional: campaña+vehículo, PK retrabajo y clave componente. Rechazar ODI conflictivo; no resolver arbitrariamente. Las unidades de una campaña pueden repetirse por vehículo: no sumar ni asignar COPQ recall sin distribución verificable.
Severidad propuesta es límite inferior de contribuciones conocidas y reporta quejas incompletas; garantía ausente se mantiene NULL. No inferir cero quejas de muestra limitada. Detección solo quejas anteriores o iguales al recall, no causalidad y no emparejar OTRO. Se conserva el mapeo externo de taxonomía; no se recibió el contenido exacto aprobado por P2; valores no mapeados se etiquetan OTRO, sin afirmar electrificación.
Año-modelo sintético aceptado según ADR-0005. Validar en BD dedicada antes de aceptar. Migración no reversible automáticamente; conservar respaldo.

La vista adicional e3_copq_campana es condicional a la semántica de unidades totales, no sustituye C3. Las garantías sintéticas son optativas y no se atribuyen a Toyota. Véase E3_CIERRE_PN.md.
