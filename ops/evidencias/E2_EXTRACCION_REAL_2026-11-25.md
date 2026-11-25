# Evidencia E2 — Extracción NHTSA y validación previa a MongoDB

**Fecha de ejecución:** 2026-11-25, 19:44:54 UTC (según manifiesto).  
**Origen de evidencia:** salida de terminal y contenido del manifiesto comunicados por la persona que ejecutó el comando. No se adjuntan datos brutos ni narrativas.  
**Rama de ejecución comunicada:** `feat/e2-ingesta-calidad`.  
**Estado:** verificación real de extracción y validación local de documentos; **sin carga confirmada a MongoDB Atlas**.

## Comando ejecutado

```bash
python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40
```

## Resumen exacto del manifiesto comunicado

| Indicador | Valor |
|---|---:|
| `queries_attempted` | 25 |
| `queries_per_kind.complaints` | 5 |
| `queries_per_kind.recalls` | 20 |
| `raw_records_read_in_memory` | 282 |
| `raw_records_per_kind.complaints` | 244 |
| `raw_records_per_kind.recalls` | 38 |
| `clean_records` | 238 |
| `unique_records_per_kind.complaints` | 200 |
| `unique_records_per_kind.recalls` | 38 |
| `deduplicated_per_kind` | 0 en ambos tipos |
| `rejected_missing_id_per_kind` | 0 en ambos tipos |
| `excluded_by_limit_per_kind.complaints` | 44 |
| `excluded_by_limit_per_kind.recalls` | 0 |
| `empty_queries_count` | 6 |
| `narratives_included_provisionally` | `false` |
| `errors` | `[]` (la terminal no mostró aviso de errores) |

**Consultas sin registros:** `recalls` Corolla/2025, Camry/2025, Camry/2026, RAV4/2026 y bZ4X/2026; `complaints` Corolla/2026.

La segunda corrida no mostró fallos y permitió clasificar consultas vacías. **No interpreta una consulta vacía como ausencia definitiva de defectos ni de campañas**.

## Validación antes de Atlas

Comando comunicado:

```bash
python -m scripts.load_mongo_e2
```

Salida obtenida:

```text
{'mode': 'dry-run', 'valid_records': 238}
```

Esto confirma validación estructural de los 238 documentos según la lista blanca del cargador, **no una conexión ni escritura a Atlas**.

## Calidad, alcance y reservas

- Se cumple el objetivo cuantitativo de obtener **200 registros de quejas**. También hay 38 registros de recalls.
- Se obtuvieron 244 quejas en memoria; 44 quedaron excluidas por el límite de 200, sin que se reportaran duplicados o registros sin ID en el lote retenido.
- La muestra usa un algoritmo que completa primero las primeras combinaciones modelo/año. Como solo se hicieron **5 consultas de quejas** frente a 20 de recalls, la muestra **no es representativa** de la totalidad de los modelos y años pedidos. Para comparar modelos, se deberá definir muestreo equilibrado o cargar más registros y documentar el sesgo.
- El campo `narratives_included_provisionally=false` confirma que la exportación por defecto excluyó el texto narrativo; no equivale a auditoría completa de PII de todos los campos permitidos.
- No hay evidencia comunicada de ejecución de las **14 pruebas locales** tras incorporar tres tests nuevos. Solicitar el resultado si se quiere cerrar el test suite.
- La API pública puede cambiar con el tiempo; guardar parámetros, fecha y conteos, sin versionar fuentes sensibles.
- No se ha probado carga a PostgreSQL, terceros PDF ni integración con Power BI.

## Próximos pasos

1. Verificar `python -m pytest -q tests/test_e2_pipeline.py`.
2. Configurar `MONGODB_URI` como variable local segura, probar conexión y cargar con `python -m scripts.load_mongo_e2 --write` solo tras inspeccionar documentos saneados.
3. Confirmar en Atlas nombre de base `sig_toyota`, colección `nhtsa_clean`, conteo de documentos por tipo y ausencia de campos prohibidos.
4. Compartir con E3 **solo** muestras estructuradas saneadas y contrato de columnas; resolver mapeo a C1.
5. Fuente PDF oficial, licencias y controles de PII restantes siguen pendientes.

**Enlace de trabajo:** PR #2 — https://github.com/Tokito04/sig-toyota-calidad/pull/2

## Actualización: persistencia MongoDB confirmada por operador — 2026-11-25
La persona que ejecutó el proceso confirmó haber consultado MongoDB Atlas: **238 documentos almacenados, 38 recalls y 200 complaints por diferencia**. Estos valores concuerdan con el manifiesto (`clean_records=238`, `unique_records_per_kind.complaints=200`, `unique_records_per_kind.recalls=38`).

Esta confirmación sustituye el estado previo de «pendiente de verificación del conteo» **para el total y reparto por tipo**. La evidencia es una observación comunicada por el operador, **no una consulta directa de Atlas por el asistente**; todavía no se han recibido registros `submitted/matched_by_id`, ni se verificó documentalmente el índice único.

**Estado E2-05:** carga inicial confirmada; quedan controles técnicos y de seguridad. Mantener abiertos pytest, auditoría PII, tercera fuente PDF y aceptación E3.

## Controles de base de datos verificados por operador (2026-11-25)
El usuario comunica expresamente: (a) cuenta de MongoDB con **únicamente los permisos necesarios**; (b) campo `record_id` **único**. En conjunto con 238 documentos existentes y 38 recalls confirmados, se considera verificado el cierre operativo de carga E2-05. **Evidencia:** declaración directa del operador; no se publican datos de cuentas, credenciales ni nombres de roles y no se ha consultado Atlas independientemente desde esta sesión. Para una ficha más completa puede anotarse tamaño de colección e instante del recuento, sin divulgar documentos completos.
