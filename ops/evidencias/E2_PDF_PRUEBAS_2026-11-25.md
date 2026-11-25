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
