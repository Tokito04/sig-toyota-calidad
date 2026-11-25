# E3 — primera implementación (borrador)
Base: PR #1. C1/C2 originales no modificados. No fusionar antes de aprobar el supuesto model_year de P4.
Usar exclusivamente una base PostgreSQL vacía y dedicada al proyecto; la carga sustituye retrabajo sintético por clave y actualiza parque y parámetros.

## Ejecución
1. Instalar: python -m pip install -r requirements-e3.txt
2. Configurar POSTGRES_DSN como variable de entorno local (no publicar credenciales).
3. python src/synthetic/generador_planta.py
4. python -m scripts.run_e3 --init
5. Repetir sin --init para comprobar idempotencia de las claves presentes.
6. python -m pytest -q tests/test_e3_validation.py
7. Entregar data/gold/*.csv y manifest.json a E4 por canal autorizado.

## Alcance y pendientes
Carga P4 y exportación de las cuatro vistas C2. Sin E2 cargado, las vistas de quejas/recalls estarán vacías; no presentar como resultados reales. Las columnas tipo_dato y advertencia son metadatos adicionales propuestos para E4.
Pendiente: validar PostgreSQL, aprobar model_year, integrar CSV E2 con mapeo de taxonomía y claves, resolver campañas multivehículo mediante ADR, política NULL severidad/garantía, generar mock BI y pruebas de integración.
No se han ejecutado pruebas ni conexión PostgreSQL en esta sesión. No incluir exports o secretos en commits. La carga es incremental por claves, no elimina claves ausentes de nuevos archivos.
