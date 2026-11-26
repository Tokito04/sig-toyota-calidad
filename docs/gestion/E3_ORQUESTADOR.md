# E3-01 — reproducción integral local
El nuevo CLI no realiza descargas ni genera fixtures. Por defecto solo valida una copia temporal de los insumos. Las escrituras requieren --execute y, por defecto, E3_SUPABASE_DSN + E3_SUPABASE_PROJECT_REF, conexión directa/session puerto 5432 y verify-full. --target local conserva E3_REPRO_POSTGRES_DSN para reproducción histórica. No se utiliza POSTGRES_DSN ni E3_TEST_POSTGRES_DSN. Cada ejecución crea un esquema independiente e3_repro_<uuid>, retenido al terminar correctamente para inspección. Las migraciones y cargas se agrupan en una transacción; la lectura Gold usa una transacción posterior de solo lectura. Si falla después del commit, se intenta eliminar únicamente el esquema creado por esa ejecución. Una interrupción abrupta o una pérdida de conexión puede dejar un esquema huérfano; revisar antes de borrar. No se borra ninguna base de datos.
## Entradas
Paquete v4 completo, taxonomía utilizada en la entrega, artefacto EWR vinculado al mismo manifiesto E2, referencias de supervivencia y finanzas y catálogo opcional si se utilizó. Usar exactamente los archivos de la entrega previa. No descargar otra versión para reproducir.
## Preflight
python -m scripts.run_e3_complete
Los defaults corresponden a las rutas de los scripts actuales. --help describe alternativas. No necesita DSN. Devuelve hashes y conteos agregados.
## Reproducción
Crear proyecto Supabase dedicado y configurar las variables y CA según E3_MANUAL_OPERATIVO.md. No publicar credenciales; no exponer esquemas E3 en Data API.
python -m scripts.run_e3_complete --execute
Salida: data/e3_runs/complete-<uuid>/gold, ZIP portable y report.json. La publicación usa un directorio de staging y rename en el mismo volumen. No modifica el LATEST de la entrega existente. No se persisten copias temporales de entradas. No se afirma equivalencia con la entrega anterior hasta comparar los CSV; IDs sustitutos pueden variar con el orden de carga. Baseline por defecto por decisión conservadora; --loader optimized opcional.
## Validación
python -m pytest -v tests/test_e3_pipeline.py
Pruebas de protección y preflight aprobadas; dos ejecuciones reales success. E3-02 y E3-03 validados localmente, aceptación Prefect externa pendiente. Comparación Gold original: 16/16 equivalentes. Consultar E3_MANUAL_OPERATIVO.md para comandos actuales. Optimización SQL adicional aplazada para ejecución única; se conserva diagnóstico opt-in. No fusionar.
