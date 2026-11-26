# E2→E3 — Evidencia de exportación real a staging

**Fecha:** 2026-11-25  
**Operador:** responsable de E2 (ejecución local); documentación asistida.  
**Contrato propuesto:** `docs/contratos/E2_E3_staging_v0_1.md`.  
**Estado:** exportación real realizada con datos saneados; **aceptación E3 pendiente**.

## Comando y salida proporcionados por el operador

```bash
python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json
```

```text
{"output": "data/interim/e2/handoff_e3", "counts": {"complaints": 200, "recalls": 38}, "conflicting_natural_keys": 8, "pdf_campaigns": 2, "pdf_vehicle_entries": 9, "ready_for_direct_c1_load": false}
Aviso: revisar stg_conflictos_c1.csv antes de cargar a C1
Entrega de staging lista para revisión de E3; C1 no se ha modificado.
```

## Interpretación verificable

- **238 registros reales de NHTSA** (200 quejas, 38 recalls) se exportaron a la interfaz de staging, sin que la aplicación reportara excepción.
- **2 campañas PDF** y **9 entradas de vehículos** se exportaron como contexto separado. Los totales de unidades del PDF pertenecen a la campaña completa, no a cada vehículo.
- **8 claves naturales distintas en conflicto**: cantidad de grupos `(record_type, external_id)` para los cuales existen al menos dos registros E2 en el lote. **No** se conoce todavía su desglose entre `complaints`/ `recalls`, ni cuántas filas hay involucradas. No son necesariamente 8 documentos duplicados, ni se deben borrar automáticamente.
- `ready_for_direct_c1_load=false` es un **valor deliberadamente fijo** del exportador v0.1 para evitar confundir staging con datos aptos para C1; **no representa falla de exportación**.
- No se cargaron datos en PostgreSQL ni se cambió C1. El diseño C1 en PR #1 exige `fact_queja.odi_number UNIQUE` y `fact_recall.campaign_number UNIQUE`, por lo que **el conflicto requiere decisión del equipo E3**.
- No se recibieron `conflicts_per_type`, `null_counts`, hashes del manifiesto ni contenido completo de `stg_conflictos_c1.csv`. No inventar esos valores ni publicar datos personales.

## Siguiente verificación sin identificadores

La siguiente etapa es leer solo estadísticas del manifiesto `manifest_e2_e3.json` y del CSV de conflictos, **sin compartir `natural_key` ni registros completos**. Ejecutar localmente:

```bash
python - <<'PY'
import csv, json
from pathlib import Path

base = Path("data/interim/e2/handoff_e3")
manifest = json.loads((base / "manifest_e2_e3.json").read_text(encoding="utf-8"))
for field in ("counts", "conflicting_natural_keys", "conflicts_per_type",
              "null_counts", "pdf_campaigns", "pdf_vehicle_entries"):
    print(f"{field}: {manifest[field]}")
with (base / "stg_conflictos_c1.csv").open(encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))
for i, row in enumerate(rows, start=1):
    print(f"Conflicto {i}: tipo={row['record_type']}; filas={row['record_count']}; "
          f"vehiculos_distintos={row['distinct_vehicles']}; "
          f"componentes_distintos={row['distinct_components']}")
PY
```

**Pendientes:** confirmar desglose de conflictos y nulos, auditoría muestral sin datos personales y entrega/aceptación del contrato por E3. **No** seleccionar arbitrariamente filas de recall ni sumar `units_affected_source` por vehículo.

La prueba automatizada del contrato ya había finalizado correctamente en GitHub Actions run `45707995477` (**28 passed in 0.51s**), pero ese éxito no demuestra la resolución de los ocho conflictos reales.
