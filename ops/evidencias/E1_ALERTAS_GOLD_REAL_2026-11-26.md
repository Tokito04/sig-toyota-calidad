# E1-04/E1-05 — Alertas sobre el Gold real de Supabase (2026-11-26, ≈00:15 UTC del 27/11)

**Ejecutor real:** E1 (desarrollo asistido), equipo E1, rama `feat/orquestacion-ia`. Credenciales Supabase en `.env` local (ignorado por Git), TLS `verify-full` con CA del proyecto. No se registran host, usuario, contraseña ni rutas personales.

## 1. Snapshot Gold de solo lectura
```bash
python -m scripts.snapshot_gold_supabase_e1 --schema e3_repro_81adf28c67e24f4394e69bb142840392 --check-only
python -m scripts.snapshot_gold_supabase_e1 --schema e3_repro_81adf28c67e24f4394e69bb142840392
```
- Esquema: el validado por el operador E3 (contexto de continuidad, sección 4). Lectura con `read_snapshot` de E3 en una transacción `REPEATABLE READ READ ONLY`; **sin escrituras en Supabase**.
- Release local `run-a8017a43a5e54595b06500c2e01f5131` (en `data/e1_gold_snapshots/`, ignorado por Git), publicado y verificado con `publish`/`verify_run` de E3.
- 16 datasets, **5176 filas**. Hechos: `fact_queja=3197`, `fact_recall=56`, `fact_recall_campana=25`. Por dataset: produccion_ewr 1050, configuracion_ewr 827, supervivencia_condicional 1050, quejas_supervivencia 123, quejas_produccion 123, quejas_componentes 32, recalls_componentes 15, cobertura_componentes 3, recall_exposicion_laboral 300, recall_exposicion_portafolio 12, cobertura_ewr 88, revisiones_produccion 1050, vw_tiempo_deteccion 56, vw_quejas_por_10k 123, vw_severidad 293, vw_copq 31. **Coinciden con la tabla Gold del contexto de continuidad E3.**
- Primer intento fallido por configuración local: faltaba el certificado CA y la contraseña no era la vigente. Se corrigió en `.env` sin desactivar TLS.

## 2. Evaluación de alertas
```bash
python -m scripts.run_alerts_e1 --release data/e1_gold_snapshots/run-a8017a43a5e54595b06500c2e01f5131 --out data/e1_alerts/supabase-20261127T001528Z
```
Reglas `e1-alert-rules-0.1-provisional`. **43 tickets: 31 ALTA, 12 MEDIA.** Una re-evaluación del mismo release produjo los mismos 43 IDs (determinismo verificado).

| Regla | Filas | Excluidas (OTRO) | Sin métrica (NULL) | Alertas |
|---|---:|---:|---:|---:|
| ALR-SEV-01 (índice de severidad ≥ 20) | 293 | 24 | 0 | 31 |
| ALR-TASA-01 (quejas por 10k producidos ≥ 5, proxy) | 123 | 0 | 25 | 1 |
| ALR-VOL-01 (quejas asociadas por componente ≥ 100) | 32 | 2 | 0 | 11 |

Alertas que no son de severidad (las de severidad están en `alerts.csv` local):
- ALR-TASA-01: bZ4X MY2024, año calendario 2025: 7,31 por 10 000 producidos (`TK-B65EF7C6AA20`).
- ALR-VOL-01 (no aditivas entre componentes): ENGINE 604, ELECTRICAL SYSTEM 551, AIR BAGS 474, POWER TRAIN 269, FUEL/PROPULSION SYSTEM 220, SERVICE BRAKES 218, STRUCTURE 214, STEERING 200, FORWARD COLLISION AVOIDANCE 178, VISIBILITY/WIPER 135, VEHICLE SPEED CONTROL 117.
- ALR-SEV-01: índice máximo RAV4 MY2021 `SEGURIDAD_PASIVA` = 186 (`TK-C593EEE94947`); 17 de las 31 alertas son `MULTISISTEMA`, 12 `SEGURIDAD_PASIVA`, 1 `CONTROL_VEHICULO` y 1 `SISTEMA_ELECTRICO`.

## 3. Hallazgos (para P2/P3 y E1)
1. **Umbrales poco selectivos:** severidad alerta en 31 de 269 grupos evaluables (11,5 %) y volumen en 11 de 30 componentes. Son umbrales de demostración; la calibración corresponde a P2 (severidad) y P3 (riesgo de decisión). No se ajustaron para "mejorar" el resultado.
2. **`MULTISISTEMA` domina la severidad:** agrupa quejas con varios componentes. **Resuelto:** P2 decidió excluirla como `OTRO` (ver sección 4).
3. **Denominadores ausentes:** 25 de 123 combinaciones sin producción proxy; no se tratan como cero.
4. **Taxonomía distinta:** las categorías reales de E3 (`ASISTENCIA_CONDUCCION`, `COMBUSTIBLE_PROPULSION`, `CONTROL_VEHICULO`, `DIRECCION`, `EQUIPAMIENTO`, `EQUIPAMIENTO_RETENCION_INFANTIL`, `ESTRUCTURA_CARROCERIA`, `FRENOS`, `MOTOR`, `MULTISISTEMA`, `RUEDAS_NEUMATICOS`, `SEGURIDAD_PASIVA`, `SISTEMA_ELECTRICO`, `SUSPENSION`, `TREN_MOTRIZ`, `VISIBILIDAD_ILUMINACION` y `OTRO`) **no coinciden** con `config/genai_categories.json` (provisional E1). Conviene alinear el clasificador GenAI con la taxonomía de E3/P2.

## Qué demuestra y qué no
- **Demuestra:** las alertas E1 funcionan sobre el Gold real, con verificación de integridad, exclusión de `OTRO`, NULL no tratado como cero y tickets deterministas. Lectura de Supabase sin escrituras.
- **No demuestra:** una corrida del flow Prefect con E3 exitoso en la misma ejecución (la etapa E3 sigue sin entradas locales); calibración de umbrales; notificación a responsables. Las alertas son priorización para investigar, no conclusión técnica ni causal. Proyecto académico: no representa datos operativos de Toyota.

## 4. Reevaluación con reglas 0.2 tras la decisión de P2 (≈00:33 UTC del 27/11)
P2 decidió tratar `MULTISISTEMA` como `OTRO` (decisión comunicada por E1 en la sesión; sin acta firmada en el repositorio). Se aplicó solo en `config/alert_rules.json` (`e1-alert-rules-0.2-provisional`). El Gold de E3 no se modificó. Mismo snapshot local `run-a8017a43…`, sin nueva conexión a Supabase.

```bash
python -m scripts.run_alerts_e1 --release data/e1_gold_snapshots/run-a8017a43a5e54595b06500c2e01f5131 --out data/e1_alerts/supabase-20261127T003339Z-r02
```

| Regla | Filas | Excluidas (OTRO + MULTISISTEMA) | Sin métrica | Alertas 0.1 → 0.2 |
|---|---:|---:|---:|---:|
| ALR-SEV-01 | 293 | 50 (24 + 26) | 0 | 31 → **14** |
| ALR-TASA-01 | 123 | 0 | 25 | 1 → **1** |
| ALR-VOL-01 | 32 | 2 | 0 | 11 → **11** |

**Total 26 tickets (14 ALTA, 12 MEDIA).** Severidad: 12 `SEGURIDAD_PASIVA`, 1 `CONTROL_VEHICULO`, 1 `SISTEMA_ELECTRICO`; salen exactamente las 17 alertas `MULTISISTEMA`. Volumen sin cambios: `gold_quejas_componentes` no tiene filas `MULTISISTEMA`. Los IDs cambian con la versión de reglas por diseño, así que los tickets 0.1 quedan **reemplazados**, no reabiertos. Los umbrales siguen sin calibrar (P2/P3).
