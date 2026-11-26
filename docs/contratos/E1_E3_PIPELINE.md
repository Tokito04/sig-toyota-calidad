# Contrato E1 → E3, versión e1-e3-1
Estado: interfaz implementada en PR3; aceptación E1 y validación conjunta pendientes. No fusionar.
## Invocación
```python
from src.orchestration.interface import run_pipeline, PipelineError
result = run_pipeline("config/e3_pipeline.json", execute_writes=True)
```
La función es síncrona; no depende de Prefect. E1 puede envolverla en @task, dejando propagar PipelineError para marcar fallo. No activar retries automáticos: cada intento crea esquema y release nuevos; no es un upsert sobre una misma base. Usar retries=0 inicialmente.
## Configuración
Copiar config/e3_pipeline.example.json a config/e3_pipeline.json (ignorado). Version e3-pipeline-1. Rutas relativas a raíz del repositorio; overrides explícitos > JSON > defaults. No admite secretos ni flags de ejecución. Configurar E3_SUPABASE_DSN y E3_SUPABASE_PROJECT_REF fuera del JSON. Por defecto execute_writes=False y preflight offline. True autoriza Supabase con proyecto explícito, puerto 5432 directo/session y TLS verify-full, esquema nuevo privado. --target local / target="local" conserva reproducción local histórica. No usar public ni exponer esquemas en Data API. Actualización incremental o esquema operativo estable requieren acuerdo E1/P1.
## Entradas
Paquete E2 v4 completo, taxonomía exacta, EWR ligado al manifiesto, referencias fleet/finance, catálogo opcional. E1 entrega rutas locales y conserva artefactos congelados; E3 no descarga. No enviar narrativas o secretos. El preflight copia entradas y valida hashes antes de conectar.
## Salidas
Diccionario JSON-serializable: status preflight_ok/success, interface_version, configuration_version, input_hashes, input_quality, expected_provenance, timings_seconds. En success: database, schema, migrations, e2, ewr, fleet, components, finance, database_quality, provenance, datasets (rows y sha256), release y archive. report.json está junto al ZIP. E4 solo consume release/manifest y CSV tras success. No buscar último directorio por fecha. El ZIP y report se publican juntos mediante rename. El esquema exitoso queda para auditoría; fallos intentan limpiar su esquema, interrupciones pueden dejar huérfanos.
## Fallos
PipelineError.code, stage, retryable, as_dict(). No imprimir DSN, registros o excepciones DB originales. CLI devuelve 1 en fallo. Códigos: E3-CONFIG-001 DSN ausente; 002 destino no autorizado; 003 configuración inválida; E3-INPUT-001 entrada ausente/symlink; 002 hash E2 inválido; 003 procedencia incompatible; 004 preflight genérico; E3-DB-001 conexión; 002 etapa de carga/esquema; E3-QUALITY-001 bloqueo; E3-GOLD-001 snapshot/export/verificación/ZIP; E3-RUN-001 fallo no clasificado. Todos no reintentables automáticamente en v1. Diagnóstico local adicional puede ser necesario.
## Ejemplo Prefect (propuesta, no ejecutado en E1)
```python
from prefect import task
from src.orchestration.interface import run_pipeline

@task(retries=0)
def process_e3(config_path: str):
    return run_pipeline(config_path, execute_writes=True)
```
E1 verifica aceptación del contrato, coordina rutas/secretos y consume result["archive"]. No se modifica su rama. No implica automatización periódica; aceptación remota y esquema operativo estable pendientes. C1/C2/C3 y Gold ampliado conservados.
