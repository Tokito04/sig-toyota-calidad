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

## Evidencia de extracción real del usuario — 2026-11-25 19:19:50 UTC
Comando: `python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40`.

Manifiesto **aportado por quien ejecutó el comando** (no replicado desde ChatGPT):
- `queries_attempted=25`; `raw_records_read_in_memory=282`; `clean_records=238`.
- Cinco HTTP 400 de `recalls`: Corolla/2025, Camry/2025, Camry/2026, RAV4/2026, bZ4X/2026.
- No se incluyeron narrativas: `narratives_included_provisionally=false`.
- Los 238 registros **no se desglosan por tipo** en el primer manifiesto. No afirmar aún que haya al menos 200 quejas.
- La diferencia 282→238 NO prueba 44 duplicados: pueden intervenir límite por tipo, deduplicación y descartes sin ID.

### Corrección posterior al primer lote
Se modificó `src/extract/nhtsa_api.py` para reconocer específicamente un HTTP 400 con cuerpo `Count: 0`, `results: []`, `Message: "Results returned successfully"` (y variantes de mayúsculas). Otros HTTP 400 permanecen como errores. **No se inspeccionaron los cuerpos reales de los cinco errores del usuario**, así que sigue siendo una explicación probable, no confirmada individualmente.

`scripts/run_e2.py` ahora registra `queries_per_kind`, `raw_records_per_kind`, `unique_records_per_kind`, `deduplicated_per_kind`, `rejected_missing_id_per_kind`, `excluded_by_limit_per_kind`, `empty_queries_count` y `empty_queries` en el manifiesto.

Se agregaron tres casos de prueba para respuestas 400 vacías/no reconocidas y para el desglose de métricas. **Estas tres pruebas nuevas aún deben ejecutarse localmente**. Las 11 originales fueron la evidencia previa.

### Repetir prueba tras actualizar rama
```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m pytest -q tests/test_e2_pipeline.py
python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40
python -m scripts.load_mongo_e2
```
Confirmar que `manifest.json` distingue **consultas sin resultados** de **errores**, que `unique_records_per_kind["complaints"]` cumple la muestra requerida o documentar cifra real, y verificar `--write` solo después de revisar columnas y datos no personales.

## Resultado real confirmado (segunda ejecución) — 2026-11-25
Se repitió el comando de extracción tras la corrección. `queries_attempted=25` (5 complaints, 20 recalls); `raw_records_read_in_memory=282` (244/38); `clean_records=238` (**200 quejas, 38 recalls**). `deduplicated_per_kind=0`, `rejected_missing_id_per_kind=0`, `excluded_by_limit_per_kind.complaints=44`. Se identificaron **6 consultas vacías**, sin aviso de error, y `narratives_included_provisionally=false`.

El usuario también verificó `python -m scripts.load_mongo_e2` → `{'mode': 'dry-run', 'valid_records': 238}`. **No se escribió en Atlas**. No hay resultado comunicado de pytest actualizado. La muestra de 200 quejas se completó tras 5 consultas, por lo cual está sesgada hacia combinaciones tempranas; no comparar tasas por todos los modelos sin ampliar/corregir muestreo. Véase `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md`.

**Siguiente paso:** `python -m pytest -q tests/test_e2_pipeline.py` y, tras revisar las salidas y configurar secretos localmente, `python -m scripts.load_mongo_e2 --write`; confirmar en Atlas conteos e índice único de `record_id`.

## Carga MongoDB reportada — 2026-11-25
La persona que ejecutó el proyecto informó **que la carga real en MongoDB Atlas funcionó sin problemas**. Aún no entregó la salida de `python -m scripts.load_mongo_e2 --write` ni consulta independiente de la colección; por ello **no se da por comprobada una cifra de documentos escritos**, aunque el dry-run previo validó 238. Para cerrar la verificación de E2, recopilar únicamente `mode`, `submitted`, `matched_by_id`, conteos por tipo, existencia del índice único `record_id` y timestamp, sin credenciales ni narrativas.

## Verificación de cantidad cargada en Atlas — 2026-11-25
Posteriormente, el usuario confirmó mediante revisión de MongoDB Atlas un total de **238 documentos, incluidos 38 recalls**. Se infieren **200 quejas**, en concordancia con el manifiesto `unique_records_per_kind = {"complaints": 200, "recalls": 38}`. Con ello, **la carga inicial de E2 está confirmada operacionalmente**. Aún no se dispone de la salida textual `mode=write` ni del estado del índice único `record_id`; no atribuirlos como verificados. Próximos pasos: pytest actualizado, auditoría PII, tercera fuente documental, y enlace con E3. No reenviar documentos originales ni datos personales al repositorio.

## PDFs oficiales Part 573 — implementación adicional (2026-11-25)

Se añadió `src/extract/pdf_recalls.py` y `scripts/run_pdf_e2.py` para procesar **dos PDF reales seleccionados del sitio oficial de NHTSA**:
- `24V911`: RAV4 2024, campaña también incluye Lexus NX; **70 unidades en campaña total**.
- `25V059`: Camry Hybrid 2025 y varios Lexus; **40.922 unidades en campaña total**.

Consultar `docs/fuentes/E2_fuentes_pdf_nhtsa.md` para enlaces oficiales, revisión de términos de uso y advertencias de granularidad.

```bash
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_pdf_recalls_e2.py
python -m scripts.run_pdf_e2 --download --rights-reviewed
```

Entrada: PDF en `data/raw/pdf/`, sin versionar. Salida: `data/interim/e2/pdf_campaigns.json` y `pdf_campaigns.csv`, con campos permitidos (número de campaña, fechas, fabricante, modelos mencionados, totales de campaña, hash, páginas, pistas de componentes por validar). Nunca exporta cuerpo completo, texto libre ni detalles personales.

**Evidencia real actual:** 5 pruebas offline y ejecución CLI integrada con dos PDF sintéticos **superadas en entorno local del asistente**. La descarga de los dos PDF **originales** no pudo hacerse desde ese entorno por un fallo de resolución de red. `E2-03` sigue **PARCIAL** hasta que el operador ejecute el comando con `--download` y valide los metadatos.

No sumar poblaciones del PDF a las de NHTSA API ni dividir entre vehículos sin conciliar campañas con E3. Después de verificar los PDFs originales, proceder a la revisión final del PR #2, sin fusionarlo automáticamente.

## Ejecución de PDF oficiales completada en equipo del operador (2026-11-25)
Se recibió salida `24V911: provisional_complete, 2 vehículos`, `25V059: provisional_complete, 7 vehículos`, `{"processed":2,"failures":[]}`. Los CSV indican **4 y 7 páginas**, respectivamente, fechas `2024-12-05` y `2025-02-06`, y cantidades `70` y `40922`, ambas `CAMPAIGN_TOTAL_NOT_PER_MODEL`. Se registraron hashes en `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`. **La ejecución real de los dos PDF oficiales sí está demostrada ahora**; las pruebas sintéticas anteriores no se confunden con esta nueva evidencia. El estado `provisional_complete` solo refleja extracción de campos mínimos, no auditoría de cada vehículo ni aprobación humana. La revisión global de PR #2 sigue a esta etapa.

## Revisión del PR #2 y regresión (2026-11-25)
Después de confirmar los PDF oficiales se revisó el PR y se incorporaron correcciones de red y exportaciones obsoletas, dos nuevos tests y CI (`.github/workflows/e2-tests.yml`). En la raíz del repo:
```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py
```
Deben reportarse los resultados reales; **no están confirmados todavía** después de los nuevos commits. Se revisará también el arreglo `vehicles` en `data/interim/e2/pdf_campaigns.json`, sin subir archivos con datos de contacto. Informe `docs/gestion/E2_REVISION_PR2_2026-11-25.md`. **PR no fusionado**.

## Paquete de staging para E3 — contrato propuesto v0.1 (2026-11-25)
Referencia: `docs/contratos/E2_E3_staging_v0_1.md`, elaborado contrastando columnas efectivas E2 con C1/C2 en PR #1. **No equivale a una carga SQL ni modifica contratos congelados.**

```bash
python -m pip install -r requirements-e2.txt
python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py tests/test_e2_e3_contract.py
python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json
```

La salida se crea localmente en `data/interim/e2/handoff_e3/` (ignorada por Git). E2 entrega los CSV de staging y el manifiesto por medio seguro; E3 valida claves ODI/campaña, asigna SK de dimensiones y decide cómo tratar duplicados de campañas/vehículos. Las 70 y 40.922 unidades PDF **son totales por campaña**, se dejan en salida de contexto y NO se suman al fact de recalls. El manifiesto indica `ready_for_direct_c1_load=false` hasta aceptación formal y conciliación. Evitar enviar narrativas personales.

## Verificación del exportador de staging en CI — 2026-11-25
El run `45707995477` de GitHub Actions aprobó 28 pruebas offline de E2, PDF y contrato E2→E3 (`28 passed in 0.51s`). Para verificar el paquete real sobre el equipo del operador:
```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json
```
Esperar, si se usa exactamente el lote previo, 200 complaints, 38 recalls, 2 campañas PDF y 9 entradas de vehículos PDF. **Los conflictos de IDs naturales no se conocen hasta ejecutar** y no deben inventarse. Revisar `data/interim/e2/handoff_e3/manifest_e2_e3.json` y `stg_conflictos_c1.csv`; envío seguro a E3 solo después de auditoría muestral.

## Diagnosticar la ausencia de unidades en recalls sin tocar Mongo ni PostgreSQL (2026-11-25)

Luego de exportar el paquete E2→E3 real, ejecutar:

```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py tests/test_e2_e3_contract.py tests/test_recall_campaign_units_e2.py
python -m scripts.probe_recall_units_e2
```

El segundo comando consulta el endpoint público NHTSA `/recalls/campaignNumber` **una vez por campaña** a partir de `data/interim/e2/handoff_e3/stg_recalls_nhtsa.csv` (16 campañas distintas según resumen), sin exportar textos libres. Emite `campaigns_queried` y `status_counts` sin identificadores; archivos de diagnóstico `recall_campaign_units_review.csv` y `recall_campaign_units_summary.json` quedan locales y fuera de Git. **No modifica el lote original, MongoDB Atlas, las tablas finales ni C1/C2.** Compartir solamente resultado agregado, no narrativas, archivos raw o credenciales.

## Corregir componentes de recalls sin alterar el lote original (2026-11-25)

Los 38 registros recall de los CSV proporcionados estaban sin `component`: la API NHTSA usa clave `Component` (PascalCase), omitida por `nhtsa_clean.py`. Se corrigió el mapeo y se añadió prueba de regresión, pero hay que **reextraer solo recalls** en carpeta distinta para comparar antes de actualizar datos históricos.

```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py tests/test_e2_e3_contract.py tests/test_recall_campaign_units_e2.py
python -m scripts.run_e2 --kind recalls --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40 --out data/interim/e2/recalls_refresh
python - <<'PY'
import csv
from pathlib import Path
with (Path('data/interim/e2/recalls_refresh') / 'recalls_clean.csv').open(newline='', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))
print({'recalls': len(rows), 'missing_component': sum(not r['component'] for r in rows),
       'campaigns': len({r['external_id'] for r in rows})})
PY
```

No sobrescribe `data/interim/e2/nhtsa_clean.jsonl` inicial ni la colección Atlas. Verificar conteos, `record_id`, campañas y componente antes de fusionar el lote para E3; si NHTSA cambió los resultados, documentar diferencias. **En `complaints_clean.csv` aparece un incidente de fecha `1969-12-31` para Camry 2023**: comprobar origen y excluir del KPI temporal o tratarlo como `NULL` después de aprobación, no convertir automáticamente.

## Diagnosticar salida `component` vacía tras nueva extracción (2026-11-25)
El operador repitió el lote de recalls y obtuvo de nuevo **38 registros, 16 campañas, 38 componentes vacíos**. El parche anterior (manejar `Component`) **no puede considerarse verificado con datos reales**. El ejemplo oficial NHTSA `recallsByVehicle` sí contiene la clave `Component`.

Ejecutar desde raíz del repositorio:
```bash
git switch feat/e2-ingesta-calidad
git pull origin feat/e2-ingesta-calidad
python -m scripts.diagnose_recall_component_e2
```

La salida no incluye `Summary`, `Remedy`, identificadores de campañas ni textos libres. Informa `source_module`, `local_code_recognizes_Component`, `component_field_names_in_raw`, `raw_nonempty_recognized_component` y `clean_nonempty_component`.
- `local_code_recognizes_Component=false`: la ejecución importó una versión anterior del limpiador; verificar checkout/archivo local.
- Origen con valores y salida `clean` vacía: investigar parser/selección de campos.
- Origen sin valores: inspeccionar el contrato concreto de respuesta, consultar alternativamente `campaignNumber` por campaña y normalizar sin textos libres.
- Origen y salida con valores: revisar generación/ubicación del CSV y reproducibilidad; no borrar el lote previo.

**No volver a escribir Mongo ni modificar C1 hasta resolver y comparar registros.**
