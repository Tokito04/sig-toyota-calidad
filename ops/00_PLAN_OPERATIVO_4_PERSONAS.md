# Plan operativo exprés — 4 ejecutores, 6 roles funcionales
**Fecha de replanificación:** 2026-11-25 · **Estado:** propuesta interna para ejecución inmediata.

## Alcance y regla documental
La propuesta académica original mantiene **seis roles funcionales P1–P6**, su distribución y la matriz de entregables. No se modifican esos documentos. Para acortar el desarrollo, **cuatro personas ejecutarán el trabajo**; esta tabla asigna trabajo real sin cambiar quién es el responsable funcional de cada entregable en la matriz original.

**Importante para la defensa:** conservar seis perspectivas/roles de decisión es distinto de afirmar que seis personas distintas ejecutaron tareas. En commits, PR y evidencias registrar las contribuciones reales, sin atribuciones ficticias. Si la composición efectiva del grupo afecta las reglas de evaluación, consultarlo con la profesora.

## Nueva distribución operativa

| Ejecutor real | Área | Entregables que ejecuta | Roles funcionales cubiertos | Artefacto de entrega |
|---|---|---|---|---|
| **E1 — Integración y dirección técnica** (sugerencia: persona que actúa como P1) | Sistema 1/3 | Repositorio y arquitectura; integración de ramas; Prefect mínimo; clasificación GenAI asistida, baseline y alertas; validación end-to-end; pruebas/demo | P1, parte de P5/P6 | `flows/pipeline_semanal.py`, `src/genai/`, `src/automation/`, `tests/`, informe técnico y evidencias |
| **E2 — Ingesta y calidad de datos** | Sistema 2/3 | NHTSA API, muestra de 200, CSV/JSON y tercera fuente/formato justificable, limpieza PII, deduplicación, documentos MongoDB Atlas, catálogo de fuentes | P5, parte de P2 | `src/extract/`, `src/clean/`, `src/load/mongo_loader.py`, muestras saneadas, logs y pruebas |
| **E3 — Base de datos y analítica** | Sistema 3/3 | Integrar generador sintético de P4, confirmar corrección `model_year`, C1 PostgreSQL, cargas, C2 vistas KPI, capa Gold exportable, COPQ con advertencias | P4, parte de P3/P5 | `src/synthetic/`, `src/load/pg_loader.py`, `src/contracts/schema.sql`, `sql/kpis.sql`, `data/gold/` saneado y contrato Gold |
| **E4 — Power BI exclusivamente** | Tablero 1/1 | Mockup inicial; modelo y relaciones; medidas DAX; tres páginas; filtros, segmentadores, drill-through y aviso de datos sintéticos; capturas y demo de tablero | P6 (BI), con criterios gerenciales de P2/P3 | `powerbi/` o `bi/`, archivo PBIX, capturas, instructivo y demo |

**Balance:** E1 asume integración y automatización; E2 se concentra en seguridad/ingesta; E3 en transformaciones SQL/Gold; E4 trabaja en paralelo con el mock de C3, sin esperar a la integración completa. Si E1 resulta sobrecargado, la evaluación de reglas GenAI pasa a E2 (con E1 integrando), nunca al responsable exclusivo de Power BI salvo acuerdo posterior.

## Producto mínimo viable (MVP) que permita mostrar la rúbrica
1. **Tres estructuras y formatos:** CSV de P4, JSON real de NHTSA y fuente documental no estructurada **en formato adicional** (p.ej. PDF oficial con extracción textual/marcado de procedencia); no contar un texto alojado en JSON como formato diferente por sí solo. E2 debe verificar licencias y reproducibilidad de la tercera entrada.
2. **ETL/ELT:** extracción → raw local restringido → saneamiento PII → deduplicación → almacenamiento MongoDB / PostgreSQL → Gold. Registrar conteos, rechazos y fecha.
3. **MongoDB Atlas:** carga pequeña de documentos saneados, evidencia de consulta y trazabilidad. **No subir narrativas originales sin revisión.**
4. **PostgreSQL:** ejecutar C1 y C2 y exponer las cuatro vistas ya declaradas (`vw_tiempo_deteccion`, `vw_quejas_por_10k`, `vw_severidad`, `vw_copq`) o explicar qué métricas quedan incompletas por ausencia de garantías.
5. **IA generativa real:** una ejecución documentada sobre textos saneados, JSON validado, regla `OTRO`/abstención, baseline simple y revisión humana. No declarar una evaluación de 150 quejas si no se realizó.
6. **Orquestación:** un flow Prefect con extracción, limpieza y carga, logging, reintentos y ejecución capturada.
7. **Automatización gerencial:** emitir alerta o ticket verificable cuando un umbral de severidad/quejas lo requiera (con evidencia reproducible; puede ser una tabla de alertas y JSON/CSV para demo).
8. **Power BI:** tablero de 3 páginas con filtros y al menos 4 KPI, distinguiendo real/híbrido/sintético; conectar exclusivamente a Gold saneado.
9. **Pruebas/defensa:** logs y capturas, 1 caso de uso de extremo a extremo, riesgos/limitaciones explícitos y enlaces a evidencia.

**Recorte permitido:** no implementar despliegue en producción, modelos predictivos supervisados, integración con ERP/proveedores, notificaciones externas complejas, ocho KPI perfectos, múltiples DAG o procesamiento completo de todos los años y todas las fuentes opcionales. Documentar cualquier requisito académico reducido, no darlo por cumplido.

## Dependencias y entrega entre ejecutores
- **E1 → todos:** congelar rutas, dependencias Python, convenciones de entrada/salida, credenciales en variables de entorno, ramas/PR y criterios de listo.
- **E3 → E4 al inicio:** contrato C3 provisional **basado en las cuatro vistas reales C2** y CSV de muestra Gold **sintético y saneado** con nombres/tipos exactos para que E4 empiece.
- **E2 → E3:** muestra de quejas/recalls limpia y saneada, diccionario de columnas, claves identificadoras; nunca raw con PII en GitHub.
- **E3 → E1:** SQL ejecutable, Gold, mapeos `model_year`, KPIs con advertencias.
- **E2 + E3 → E1:** funciones invocables, para incluirlas en Prefect, IA/alerta y pruebas integradas.
- **E1 → E4:** contrato C3 aprobado, export Gold final y ruta/fecha de refresco.
- **E4 → E1:** PBIX, capturas y pasos de demo.

## Secuencia corta sugerida (jornadas relativas, ajustar al plazo real)
| Jornada | E1 | E2 | E3 | E4 | Puerta de control |
|---|---|---|---|---|---|
| D1 | Ramas, integración y flow esqueleto | Extractor y saneamiento | C1/C2 y parque/retrabajo, mock Gold | Maqueta 3 páginas | Contrato de intercambio acordado |
| D2 | GenAI JSON + alerta prototipo | MongoDB con muestra saneada + tercera fuente | Cargas PG y vistas KPI | DAX y conexiones a mock | Gold exportable |
| D3 | Prefect conectado + pruebas | Controles PII, logs, calidad | Corregir SQL, validar métricas | Conectar Gold real | Demo end-to-end |
| D4 | Ensayo, riesgos, capturas, documentación | Corregir fallos finales | Congelar exports | Capturas/PBIX y ensayo | Evidencia consolidada |

## Reglas de integración para evitar bloqueos
- Trabajar en ramas `feat/ingesta-calidad`, `feat/sql-gold`, `feat/orquestacion-ia`, `feat/powerbi`; integrar mediante PR sin sobrescribir cambios ajenos.
- No modificar C1 (marcado congelado) sin ADR aprobado.
- Escribir `data/gold` solo con datos saneados, distinguiendo la parte sintética.
- Mantener avisos: datos operativos no representan a Toyota; queja↔recall es proxy; parque sintético y estimaciones COPQ no son cifras reales.
- La división E1–E4 es operativa y **no reemplaza** los seis roles P1–P6 de la propuesta.
