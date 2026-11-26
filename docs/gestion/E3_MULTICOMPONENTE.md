# Operación migración 006
Desde rama feat/e3-sql-gold, ejecutar python -m pytest -v tests/test_component_normalization.py tests/test_component_pg.py con E3_TEST_POSTGRES_DSN de pruebas.
Auditoría sin BD: python -m scripts.load_components_e3 --e2-package data/interim/e2/handoff_v4 --taxonomy taxonomy_provisional.json --audit-only
Opcional --catalog archivo JSON de etiquetas atómicas revisadas y presentes en taxonomía. No añadir compuestos arbitrarios. Revisar cambios de cobertura y conservar desconocidos si no hay evidencia.
Tras pruebas, respaldo y comprobación de POSTGRES_DSN analítica: repetir comando sin --audit-only y con --approve-components; después repetir con --activate. No usar --init. 007 puede existir o aplicarse después. Mantener paquete y taxonomía originales.
```sql
SELECT kind,status,records FROM e3_cobertura_componentes ORDER BY kind,status;
SELECT (SELECT count(*) FROM fact_queja) quejas,
(SELECT count(*) FROM fact_recall) recalls,
(SELECT count(*) FROM fact_recall_campana) campanas,
(SELECT count(*) FROM component_source_record s JOIN component_active_run a USING(run_sha256)) registros,
(SELECT count(*) FROM bridge_queja_componente b JOIN component_active_run a USING(run_sha256)) enlaces_queja,
(SELECT count(*) FROM bridge_recall_componente b JOIN component_active_run a USING(run_sha256)) enlaces_recall,
(SELECT count(*) FROM component_review_queue) pendientes;
```
Esperar 3197 quejas, 56 asociaciones recall, 25 campañas, 3253 registros auditados. Enlaces y pendientes según nueva auditoría. Repetición debe devolver reused=true. No sumar conteos de componentes como total de hechos. No exportar cadenas pendientes fuera del entorno revisado.
