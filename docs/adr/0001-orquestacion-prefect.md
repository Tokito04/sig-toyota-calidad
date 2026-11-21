# ADR-0001: Orquestación de extracción y transformación con Prefect

- **Estado:** Propuesto; requiere validación técnica de P5.
- **Responsable de decisión:** P1.
- **Participante:** P5.
- **Contexto:** El SIG necesita ejecutar periódicamente extracción, limpieza, transformación y carga, con trazabilidad de fallos.
- **Decisión propuesta:** Utilizar **Prefect** con flujo semanal, reintentos y registros de ejecución, conforme a la arquitectura del borrador.
- **Alternativas a evaluar:** scripts programados con cron; otra plataforma de orquestación.
- **Justificación:** Separación de etapas, seguimiento de fallos e idempotencia documentable, útil para la rúbrica de orquestación.
- **Consecuencias / controles:** P5 definirá política de reintentos, control de duplicados, tasa de solicitudes, recuperación de fallos y ubicación segura de credenciales.
- **Evidencia para aceptar:** DAG/flow ejecutado y logs guardados (`PIP-05`).
- **No afirmado:** La propuesta no demuestra que Prefect esté instalado ni funcionando.
