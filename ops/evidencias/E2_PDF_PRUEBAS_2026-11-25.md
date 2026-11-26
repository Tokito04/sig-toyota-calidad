# E2 — Evidencia de prueba del procesamiento PDF

**Fecha:** 2026-11-25  
**Alcance probado:** código Python local, sin consultar servicios ni descargar PDF oficiales.

## Fuentes identificadas
- NHTSA Part 573 `24V-911`, RAV4 2024 / Lexus NX 2025: https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V911-4801.PDF
- NHTSA Part 573 `25V-059`, Camry Hybrid 2025 y Lexus: https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF
- Condiciones de uso revisadas: https://www.nhtsa.gov/about-nhtsa/terms-use

**Revisión de contenido:** consultados mediante visor oficial; confirma campaña, fecha, vehículos y cifras para *total de campaña*. La cantidad de unidades no puede asignarse automáticamente al modelo Toyota específico.

## Pruebas efectuadas

Módulos:
- `src/extract/pdf_recalls.py` — lectura de PDF Part 573, lista blanca, comprobación de campaña, seguridad de descarga y metadatos.
- `scripts/run_pdf_e2.py` — descarga (no probada en red), parseo y exportación JSON/CSV.
- `tests/test_pdf_recalls_e2.py` — fixtures PDF generados con reportlab; solo contienen texto simulado para pruebas.

Resultado local del asistente:
```text
$ python -m pytest -q tests/test_pdf_recalls_e2.py
..... [100%]
5 passed in 0.14s
```

Ejecución integrada usando dos **PDF sintéticos de prueba**, colocados en `data/raw/pdf/`:
```text
$ python -m scripts.run_pdf_e2 --rights-reviewed
24V911: provisional_complete, 2 vehículos
25V059: provisional_complete, 1 vehículos
{"processed": 2, "failures": [], "outputs": ["pdf_campaigns.json", "pdf_campaigns.csv"]}
```

Se validó también `compileall` sin errores. Las cifras de la ejecución sintética se basan en **etiquetas preparadas para la prueba**, aunque las campañas y poblaciones usadas se corresponden con los documentos oficiales consultados.

**Resultado de seguridad:** tests confirman que campos de contacto o `private_fulltext` añadidos a los datos de entrada no aparecen en los exports JSON/CSV. Este es un control técnico, **no una auditoría de PII de todos los PDF reales**.

## No probado todavía

- No se pudo descargar el PDF original en el entorno de ejecución local por error de resolución de red. La lectura con pypdf de los **dos PDF originales** requiere ejecutarse en el equipo del usuario.
- No se confirmó que `Vehicle 1` y demás bloques sean capturados por el parser exactamente en los documentos originales, ni se comprobó OCR (no se ofrece OCR en este MVP).
- No se probó incorporación a MongoDB o PostgreSQL ni unión de campañas API↔PDF.
- No dar por completada E2-03 hasta ejecutar `python -m scripts.run_pdf_e2 --download --rights-reviewed` y revisar el resultado de los PDF **reales**.

## Próximo paso para el operador

```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_pdf_recalls_e2.py
python -m scripts.run_pdf_e2 --download --rights-reviewed
```

Guardar en este registro los resultados finales (conteos, hashes y estado) después de la prueba real, sin publicar documentos de terceros.

## Validación con los PDF oficiales ejecutada por el operador — 2026-11-25

Tras la implementación y las pruebas sintéticas anteriores, el usuario ejecutó:
```bash
python -m scripts.run_pdf_e2 --download --rights-reviewed
```
Resultado de terminal **aportado por el usuario**:
```text
24V911: provisional_complete, 2 vehículos
25V059: provisional_complete, 7 vehículos
{"processed": 2, "failures": [], "outputs": ["pdf_campaigns.json", "pdf_campaigns.csv"]}
```

Campos publicados en el `pdf_campaigns.csv` comunicado:

| Campo | 24V911 | 25V059 |
|---|---|---|
| `submission_date` | 2024-12-05 | 2025-02-06 |
| `manufacturer` | Toyota Motor Engineering & Manufacturing | Toyota Motor Engineering & Manufacturing |
| `potentially_affected_campaign_total` | **70** | **40922** |
| `affected_count_scope` | `CAMPAIGN_TOTAL_NOT_PER_MODEL` | `CAMPAIGN_TOTAL_NOT_PER_MODEL` |
| `vehicle_entries_found` | 2 | 7 |
| `pdf_pages` | 4 | 7 |
| `extraction_status` | `provisional_complete` | `provisional_complete` |
| `sha256` | `3520d84e3ce0db53d1e540a854e577c23b48a7ee9a773c080bdc2f74bcc3ed1f` | `11cbfe90a178559f421c1974ad5886efe7bb5a38a95e944f4fe80574bb838851` |

**Interpretación:** lectura real de ambos PDF **completada operativamente**, sin errores, y se confirma que el parser extrae metadatos delimitados de tercera fuente. Las 2 y 7 entradas reflejan líneas de vehículos reportadas en cada informe, no campañas distintas. Los totales afectados **corresponden a cada campaña completa** y no deben sumarse a cada modelo.

**Controles que aún no se han realizado en esta sesión:** no se recibió el `pdf_campaigns.json` con el listado de modelos, por lo que no se corroboró visualmente cada modelo/año extraído ni ausencia absoluta de PII en todos los metadatos; el asistente no descargó ni abrió el PDF binario del usuario. `provisional_complete` no significa revisión humana aprobada. La verificación de los 14 tests previos de E2 y 5 tests PDF actualizados no fue comunicada después de la extracción. No incluir binarios de terceros ni archivos que contengan narrativa sin revisar en GitHub.

**Estado E2-03:** demostración de procesamiento real de dos fuentes PDF completada; falta validación manual del contenido estructurado y conciliación con E3. Proceder a revisión de PR #2 según acuerdo.

## Confirmación manual de privacidad por operador — 2026-11-25
Tras procesar los PDF oficiales, **la persona que examinó la salida confirma que no contiene datos personales**. Se registra como **verificación manual declarada por el operador** sobre la salida PDF de E2; el asistente no tuvo acceso directo al contenido completo de `pdf_campaigns.json` ni auditó cada campo de los archivos.

**Control de privacidad de salida PDF:** confirmado por operador. **Separado de este control** queda pendiente corroborar la correspondencia semántica de las 2 y 7 entradas de vehículos/modelos/años extraídas y la conciliación con la API/C1 para evitar dobles conteos. No publicar PDF originales o texto sin revisar.

## Validación definitiva de correspondencia modelo/año — 2026-11-25
El operador compartió `pdf_campaigns.json` completo para los dos informes. Se cotejaron los **9 vehículos** contra las páginas de los PDF oficiales NHTSA: **2/2** de 24V911 y **7/7** de 25V059 coinciden exactamente en marca, modelo y año/rango; fechas, cifras totales de campaña y páginas también son concordantes. No hay datos personales en el JSON compartido. **Evidencia pormenorizada:** `ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`. E2-03 (formato PDF y correspondencia de vehículos) validado. La reconciliación de campañas con E3 sigue pendiente.
