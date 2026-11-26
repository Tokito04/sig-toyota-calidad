# E2 — Tercera estructura/formato: documentos oficiales NHTSA en PDF

**Fecha:** 2026-11-25. **Estado:** prototipo de extracción probado con PDF simulados; ejecución con los PDF oficiales pendiente del operador.

## Documentos seleccionados

| Campaña | Tipo / contexto | Fuente oficial | Dato de población |
|---|---|---|---|
| **24V-911** | Part 573 Safety Recall Report, entregado 2024-12-05; incluye Toyota RAV4 2024 y Lexus NX 2025; problema de pernos en frenos/cubo | https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V911-4801.PDF | **70** unidades potencialmente afectadas en **la campaña completa**, no 70 RAV4 |
| **25V-059** | Part 573 Safety Recall Report, entregado 2025-02-06; incluye Toyota Camry Hybrid 2025 y vehículos Lexus; defecto potencial de cinturón de seguridad | https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF | **40,922** en **la campaña completa**, no 40,922 Camry |

Se verificaron las páginas y los campos relevantes mediante el visor del portal público, pero **no se pudieron descargar sus binarios en el entorno del asistente**; el siguiente paso es ejecutarlos en el equipo con Internet.

**Condiciones de uso:** https://www.nhtsa.gov/about-nhtsa/terms-use — indica que la información del sitio es pública y puede copiarse/distribuirse, pero NHTSA advierte que no garantiza los derechos de terceros ni la precisión. El operador debe verificar el uso previsto; `--rights-reviewed` es su aceptación de haber revisado la fuente y las condiciones, no una licencia emitida por NHTSA ni una garantía legal.

## Comandos para ejecutar desde la raíz (rama `feat/e2-ingesta-calidad`)

```bash
git pull origin feat/e2-ingesta-calidad
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_pdf_recalls_e2.py

# Descargar los dos PDFs oficiales y procesarlos sin persistir su texto completo.
python -m scripts.run_pdf_e2 --download --rights-reviewed

# Opcional: un documento específico
python -m scripts.run_pdf_e2 --campaigns 24V911 --download --rights-reviewed
```

La carpeta de PDF originales será `data/raw/pdf/`, ignorada por Git. El programa produce dos archivos locales ignorados por Git:
- `data/interim/e2/pdf_campaigns.json`: metadatos de campañas, modelos publicados en el informe y pistas de componentes **sin validar**.
- `data/interim/e2/pdf_campaigns.csv`: resumen por campaña con identificador, fecha, fabricante, población **total de la campaña**, número de vehículos referenciados, número de páginas, hash de origen y estado de extracción.

Si se desea usar archivos descargados manualmente, ponerlos como `data/raw/pdf/RCLRPT_24V911.pdf` y `data/raw/pdf/RCLRPT_25V059.pdf`, luego ejecutar:

```bash
python -m scripts.run_pdf_e2 --rights-reviewed
```

No poner el archivo PDF oficial en `docs/` ni anexarlo al repositorio. Tampoco compartir en chats los fragmentos sin limpiar que contengan nombres de contactos, direcciones o teléfonos.

## Reglas de diseño y seguridad

- **Tercera estructura/formato de entrada:** documento PDF no estructurado, distinto del JSON recuperado por API y CSV de datos de planta sintéticos.
- El parser conserva solo campos autorizados; no almacena texto íntegro, narrativas, VIN, direcciones, teléfonos ni nombres de personas. Incluye hash SHA-256 de procedencia.
- El informe original se procesa en memoria. Las pistas por palabras clave `component_keyword_clues_unvalidated` **no sustituyen la taxonomía de P2**.
- `extraction_status=provisional_complete` indica campos mínimos presentes, **no validación humana del significado ni de integridad**.
- Si se extrae una cantidad `potentially_affected_campaign_total`, su grano es **campaña total**. Una sola campaña puede mencionar múltiples modelos o marcas; **NO repartir ni duplicar ese total por vehículo**.
- `model_as_reported` puede ser `Camry Hybrid` mientras `dim_vehiculo.model` en C1 puede contener `Camry`; E3 debe decidir correspondencias.
- `campaign_number` está normalizado, p. ej. `24V911`. El identificador de API puede tener un formato diferente; emparejar después de comprobar ambos.
- Las fechas `submission_date` del PDF **no son automáticamente iguales** a las fechas de `reportReceivedDate` de la API.
- **No sumar estas unidades a `fact_recall` ni contar campañas adicionales** antes de validar claves y evitar duplicados. No modificar C1 congelado sin ADR.
- `--download` está limitado a dos URL concretas bajo `static.nhtsa.gov`; tamaño máximo 12 MiB, sin redirecciones y exige cabecera PDF válida.

## Validación y evidencia necesaria

1. `python -m pytest -q tests/test_pdf_recalls_e2.py`: suite PDF aislada.
2. `python -m scripts.run_pdf_e2 --download --rights-reviewed`: esperar `processed: 2, failures: []`, con ambos documentos `provisional_complete` si el parser coincide con la versión publicada.
3. Abrir `data/interim/e2/pdf_campaigns.json`: verificar campañas, fechas, totales y al menos RAV4/Camry Hybrid; comprobar que las cantidades siguen etiquetadas como total por campaña.
4. Revisar que **no** aparezcan direcciones, teléfonos o textos narrativos; no publicar archivos raw.
5. Registrar número de páginas, hashes y estado real en `ops/evidencias/` (solo metadata sin PII).
6. **Pendiente:** revisar con E3 si el PDF aporta información que no estaba en las vistas C2 sin tratarlo como una campaña extra.

**Estado de pruebas del asistente:** 5 tests de PDF con fixtures elaborados para imitar etiquetas de Part 573, más ejecución completa de la CLI con esos dos PDF sintéticos. **No representa prueba de extracción de los PDF oficiales**. La descarga real desde `static.nhtsa.gov` debe comprobarla el operador.
