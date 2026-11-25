# E2 — Auditoría de los CSV estructurados aportados (2026-11-25)

**Origen:** el operador compartió `complaints_clean.csv` y `recalls_clean.csv` como archivos de conversación. Los archivos se inspeccionaron localmente con el lector `csv.DictReader` de Python y controles de estructura/regex/consistencia sin publicar filas originales. **Esta revisión cubre estos dos CSV, no la colección remota MongoDB ni el CSV auxiliar de unidades por campaña.**

## Identificación reproducible

| CSV | Registros | Bytes | SHA-256 del CSV recibido |
|---|---:|---:|---|
| `complaints_clean.csv` | 200 | 36.627 | `b868cd583da92198aae89cd8593678e4e699c56836c50ddc1eb1e1165137ab61` |
| `recalls_clean.csv` | 38 | 5.103 | `706d40096a87aadf682fb87186cd7e523b082a8472550335e0a7dd236a4328a0` |

## Auditoría estructural y privacidad

- Ambos CSV tienen exactamente las columnas esperadas del limpiador E2 (`complaints`: 17; `recalls`: 15), sin narrativas ni columnas inesperadas.
- **238/238 `record_id` son únicos y coinciden con el hash derivado de tipo/identificador externo/marca/modelo/año** definido en `src/clean/nhtsa_clean.py`.
- **200** identificadores `odi_number` (vía `external_id`) distintos para 200 quejas; **16** identificadores naturales de campaña para 38 filas de recall, en 8 grupos repetidos y 8 sencillos. Los 8 repetidos conservan 30 relaciones vehículo–campaña.
- Todos los registros contienen `source=NHTSA_API`, `schema_version=e2-v1`, `pii_screened=True`; `make=Toyota`. Fechas textuales ISO válidas y sin fechas posteriores al 25/11/2026. Los campos booleanos, años e identificadores técnicos tienen formato conforme; sin prefijos peligrosos de fórmulas CSV.
- **Sin hallazgos en búsqueda automática de correos, teléfonos, VIN ni patrones típicos de dirección**, según expresiones `EMAIL`, `PHONE`, `VIN`, `ADDRESS` del limpiador; no se encontraron campos narrativos. **Esto no prueba anonimización absoluta**, por lo que la aceptación de privacidad puede complementarse con revisión humana.
- El archivo de quejas contiene **80 valores distintos de componente no vacíos**; el CSV de recalls tiene **38/38 `component` vacíos**.
- El CSV de recalls tiene **38/38 `units_affected` vacíos**; el auxiliar `recall_campaign_units_review.csv` es la fuente separada para **16/16 campañas** y no fue proporcionado en este turno.
- Fechas de quejas y recalls sin blancos en estos CSV; **una fecha de incidente es semánticamente anómala:** `date_of_incident=1969-12-31` en registro **Camry 2023** con `date_complaint_filed=2026-01-27`. Se considera **candidato a fecha centinela/valor por defecto**, no hecho verificado ni fecha fiable; E3 debería excluirla de cálculos temporales o transformarla a `NULL` después de revisar fuente y registrar decisión de calidad. El formato ISO válido no implica semántica correcta.
- Sesgo del lote de 200 quejas: **Corolla 2023=75, Corolla 2024=66, Corolla 2025=34, Camry 2023=25**; no aparecen otros modelos/años en las 200 quejas. No presentar como muestra equilibrada ni calcular comparaciones de tasas por todos los modelos Toyota.

## Diagnóstico de la causa de componentes faltantes

En la fuente oficial NHTSA, tanto `/recalls/recallsByVehicle` como `/recalls/campaignNumber` devuelven `Component` **con C mayúscula**. El código anterior de E2 solo consultaba las claves `components` y `component`. Esto **explica el campo vacío de los 38 recalls del CSV recibido**.

Se corrigió `src/clean/nhtsa_clean.py` para aceptar `Component` además de `components`/`component`, añadiendo prueba `test_official_nhtsa_component_pascalcase`. **Esta corrección solo se aplica a nuevas ejecuciones; los dos CSV aportados y los documentos existentes de MongoDB no cambian automáticamente.**

Referencias de fuente pública oficiales:
- https://api.nhtsa.gov/recalls/recallsByVehicle?make=acura&model=rdx&modelYear=2012
- https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=12V176000

## Implicaciones para contrato E2→E3

1. El staging de quejas es técnicamente coherente, sujeto a tratar **una fecha centinela 1969** y la revisión final humana de privacidad.
2. El staging de recalls tiene asociaciones correctas por ID, pero no puede alimentar `dim_componente` como estaba: **todos los componentes están vacíos**. Actualizar el lote saneado por rerun seguro o enriquecer por campaña con componente revisado; comparar filas por `record_id`/campaña sin perder las 38 asociaciones. No asignar categoría `OTRO` sin decisión de taxonomía de E3/P2.
3. La disponibilidad de unidades para 16 campañas ya fue confirmada por operador en `campaignNumber`, pero **debe mantenerse una fila por campaña** en el CSV auxiliar; no copiar sus totales por las 38 asociaciones ni sobreescribir `units_affected` del staging sin una política aprobada.
4. Tras obtener componentes y resolver/etiquetar fecha de 1969, ejecutar nuevamente exportador E2→E3 y sus pruebas; registrar nueva versión y hashes/contadores antes de la recepción formal de E3.

**No se han subido los CSV reales a GitHub ni se ha alterado MongoDB Atlas, PostgreSQL, C1/C2 o la rama `main`.** PR #2 continúa en borrador hasta revisión.

## Validación automatizada del arreglo

El cambio de código de lectura `Component` y su prueba se comprobaron con GitHub Actions run `45711502736` en el commit `7a426a9f35f547d80c5cefdfad4dc9991a38062b`: **`35 passed in 0.79s`**, sin acceso a NHTSA real. Las salidas CSV recibidas reflejan la versión anterior; el resultado de GitHub Actions **no demuestra que los 38 componentes se hayan recuperado ya**. Se requiere reextracción segura y conciliación.
