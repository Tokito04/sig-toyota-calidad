# E2 — Guía de ejecución y entrega
**Fecha:** 2026-11-25 · Estado: código propuesto, pruebas offline superadas; servicio NHTSA/MongoDB aún NO verificados desde este entorno.

## Instalación
Desde la raíz del repositorio, con Python 3.11 o superior:

```bash
python -m venv .venv
# En Windows PowerShell: .venv\Scripts\Activate.ps1
# En Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_e2_pipeline.py
```

## Extracción acotada (quejas y recalls)
```bash
python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40
```
- Realiza solicitudes públicas a `api.nhtsa.gov` usando `make`, `model`, `modelYear`, HTTP retry y pausa.
- `--limit` aplica por tipo, `--max-queries` global. NO afirma que se alcanzaron 200 quejas si la API entrega menos.
- Escribe `data/interim/e2/nhtsa_clean.jsonl`, `complaints_clean.csv`, `recalls_clean.csv` y `manifest.json`; `data/interim/` está fuera de Git.
- La memoria de la ejecución contiene respuestas originales de NHTSA; no registrar narrativas crudas en logs, commits o cloud.
- Los archivos exportados se basan en **lista blanca**; se omiten narrativas libres por defecto. La bandera opcional `--include-narratives` genera texto provisional local, **no anonimización garantizada**, requiere revisión humana y está bloqueada por el cargador MongoDB.
- Compruebe formato/atributos contra respuesta real antes de conectar PostgreSQL; fechas admitidas: quejas MM/DD/YYYY, recalls DD/MM/YYYY e ISO.
- El archivo de ejemplo quejas original de P5 escribía a `data/gold/` sin saneamiento: **no usar esa ruta**.

## MongoDB Atlas
1. Crear cluster/cuenta y usuario de base de datos con permisos mínimos. Configurar conectividad de IP.
2. Colocar `MONGODB_URI` y opcional `MONGODB_DATABASE` en variables de entorno; no subir el archivo `.env`.
3. Validar sin escribir: `python -m scripts.load_mongo_e2`.
4. Solo si la revisión y el acceso son correctos: `python -m scripts.load_mongo_e2 --write`.
5. Colección `sig_toyota.nhtsa_clean`, índice único por `record_id`, escrituras idempotentes `upsert`.
6. Evidenciar ping, conteo, muestra **solo de campos no personales** y timestamp. No se ejecutó escritura Atlas desde ChatGPT.

## Tercera estructura/formato: PDF
```bash
python -m scripts.inspect_pdf_e2 docs_locales/fuente_oficial.pdf --source-url https://URL-OFICIAL --rights-reviewed
```
Este flujo **no obtiene** el PDF: el operador debe elegir uno verificable, descargarlo conforme a sus condiciones y confirmar su URL/licencia. El script extrae conteo de páginas, páginas con texto, hash SHA-256 y frecuencias agregadas de palabras clave; no conserva su narrativa. Su mera ejecución no prueba un análisis gerencial profundo de PDF, que debe documentarse por separado. Los documentos de Toyota aportados para la entrega académica no se cuentan automáticamente como una tercera fuente de seguridad vehicular.

## Contrato de salida hacia E3
- Tipos `complaints` y `recalls`, `record_id` interno estable SHA-256 derivado de tipo, ID público y vehículo.
- `external_id`, `make`, `model`, `model_year`, `component` (requiere normalización de taxonomía por E3/P2).
- Queja: `date_complaint_filed`, `date_of_incident`, `crash`, `fire`, `number_of_injuries`, `number_of_deaths`.
- Recall: `report_received_date`, `units_affected`, `park_it`, `park_outside`.
- `pii_screened` representa revisión automática de campos permitidos; **no certifica anonimización completa**.
- C1 espera `odi_number`, `campaign_number`, `vehiculo_sk`, `componente_sk`, `fecha_sk`; **E3 debe construir el mapeo dimensional antes de SQL**.
- C1 define `campaign_number` UNIQUE aunque campaña puede aparecer para varios modelos. No corregir unilateralmente sin ADR.
- El mismo `external_id` de queja/campaña puede aparecer con distintos vehículos: E3 necesita estrategia de deduplicación e integridad.
- No subir a GitHub datos personales ni registros raw, incluso de fuente pública.

## Evidencias y pendientes
- **Verificado localmente:** 11 tests offline mediante `pytest`, y `compileall` de src/scripts.
- **NO verificado:** llamadas efectivas a NHTSA, 200 quejas reales, disponibilidad de PDF oficial/licencia, conexión Atlas, integración PostgreSQL.
- Para cerrar E2 se requieren logs reales sin PII, manifest de conteos, muestra saneada revisada, captura de Mongo y aceptación E3.
