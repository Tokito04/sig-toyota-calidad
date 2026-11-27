# Contrato E1 — alertas/tickets por umbral, versión e1-alerts-1

Estado: implementado en `feat/orquestacion-ia`, probado offline sobre Gold **sintético** y **evaluado sobre el Gold real** del esquema Supabase validado (snapshot de solo lectura; 26 tickets con reglas 0.2). Ver `ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md`. Pendiente: calibrar umbrales (P2/P3) y asignar responsables.

## Entrada
Un release Gold ampliado E3 concreto (`e3-gold-extension-1.0`): la ruta `release` del reporte E3 con `status = success`, o `--alerts-release` en el flow. Nunca se busca "el último" directorio. Antes de leer, se ejecuta `verify_run` de E3 (hashes SHA-256, columnas, claves, archivos esperados); un release alterado se rechaza. Solo se leen agregados Gold, nunca registros ni narrativas.

## Reglas (`config/alert_rules.json`, versión `e1-alert-rules-0.2-provisional`)
| ID | Dataset | Métrica | Umbral | Grupo | Nivel |
|---|---|---|---|---|---|
| ALR-SEV-01 | `vw_severidad` | `indice_severidad` | ≥ 20 | modelo, año, categoría (excluye OTRO y MULTISISTEMA) | ALTA |
| ALR-TASA-01 | `gold_quejas_produccion` | `reports_per_10k_produced_proxy` | ≥ 5 | modelo, año, año calendario | MEDIA |
| ALR-VOL-01 | `gold_quejas_componentes` | `quejas_asociadas` | ≥ 100 | categoría, componente (excluye OTRO y MULTISISTEMA) | MEDIA |

**Decisión P2 (2026-11-26, comunicada por E1):** `MULTISISTEMA` se trata como `OTRO` y queda excluida de las reglas por categoría. En el Gold de E3 la categoría se mantiene sin cambios. **Los umbrales son de demostración, no están calibrados.** Requieren validación de P2 (severidad/taxonomía) y P3 (riesgo de decisión). Una métrica vacía (NULL) no se evalúa ni se trata como cero; se cuenta en `null_metric`. Si una regla no coincide con las columnas del manifiesto Gold, la evaluación falla en lugar de omitirla en silencio.

## Salidas (carpeta nueva por evaluación; en el flow, `data/e1_runs/<run>/alerts/`)
- `alerts.json`: versión de reglas y de Gold, release, estadísticas por regla y tickets.
- `alerts.csv`: una fila por ticket, para demo o importación.
- `tickets/<ticket_id>.md`: ticket legible con estado `ABIERTO`, responsable pendiente, condición, procedencia (release, dataset, hash) y advertencias.
El `ticket_id` es determinista (versión de reglas + regla + grupo + hash del dataset): re-evaluar el mismo release da los mismos IDs, y un cambio de datos o reglas da IDs nuevos.

## Ejecución
```bash
python -m scripts.run_alerts_e1 --release <ruta release E3> --out data/e1_alerts/<id>
python -m flows.pipeline_semanal --alerts-release <ruta release E3>   # en modo preflight
```
Sin notificaciones externas (correo, chat). Si se piden, deben añadirse como un paso separado con credenciales en el entorno.

## Avisos
Alerta de priorización para investigación, no conclusión técnica ni causal. Proyecto académico: no representa datos operativos de Toyota; queja↔recall es un proxy; el denominador de producción es un proxy, no parque activo.
