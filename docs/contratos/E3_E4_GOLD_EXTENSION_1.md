# E3 → E4: Gold extension 1.0
Complemento independiente, no sustituye C3 ni su LATEST. 16 CSV UTF-8, manifest.json con nombres, filas, columnas, tipos, claves, naturaleza, advertencias, hashes SHA256, migraciones y huellas activas EWR/fleet/componentes/finanzas. Cuatro CSV heredados conservan columnas de Gold v0.3 propuesta incluidas tipo_dato y advertencia. No confundir con aceptación formal C3.

**Estado al 01/12/2026:** código E3 integrado en main mediante PR #3. E3 informa que el Gold extendido se reprodujo en Supabase con equivalencia 16/16 datasets; esta reproducción fue reportada por el operador y no constituye inspección independiente desde esta sesión. **Aceptación operativa E4 sigue pendiente:** el contrato describe cómo consumir Gold, pero no demuestra que exista PBIX, refresh, medidas DAX ni dashboard validado.
## Generación
Desde raíz y con POSTGRES_DSN de sig_toyota (base operativa del equipo) o sig_toyota_analitica:
python -m scripts.export_gold_extended
python -m scripts.export_gold_extended --verify-only
Entregar carpeta run-... íntegra con manifest; no combinar archivos de distintos runs. LATEST se publica tras verificación. No incluir DSN, PII, narrativas ni cadenas desconocidas de revisión. Hashes verifican integridad, no autentican autor.
## Power BI
Importar CSV UTF-8 con coma, punto decimal (locale en-US), convertir campos según manifest; conservar identificadores como texto, enteros y decimales explícitos. Campos vacíos numéricos = BLANK, no cero. Texto vacío también posible. En gold_configuracion_ewr, plataforma_ewr, propulsion_ewr, combustible y frenos admiten cadena vacía como parte de la clave natural; no convertir a cero ni descartar estas filas. El resto de las claves debe estar completo. SQL NULL en claves sigue prohibido antes de exportar. Para dinero usar decimal fijo si rango lo permite.
- Producción/supervivencia: dimensiones modelo y año-modelo y período de reporte (año/trimestre). Usar snapshot seleccionado, no sumar trimestres. La producción EWR no es parque circulante; tasas condicionales no son incidencia poblacional.
- Quejas por producción/supervivencia: dimensión modelo-año-modelo y año calendario; relacionar año calendario de queja con rol temporal separado. No sumar tasas; recomputar solo con denominadores compatibles y completos. Q4 requerido.
- Componentes: agregados por componente; no sumar quejas o campañas entre categorías. No permiten segmentación por modelo ni deduplicación entre categorías. Para esas funciones solicitar posterior extensión de puente a nivel de identificador técnico revisado. No unir hechos por componente y sumar costos.
- Finanzas: dimensión escenario (coverage,hours,reference_sha256), selección única; campaña como dimensión separada. No unir directamente portafolio y detalle ni sumar escenarios. No atribuir unidades a modelos. USD junio 2026; costos laborales condicionales, no COPQ real.
- Cobertura y revisiones: tablas de calidad independientes. Delta acumulado puede ser negativo, no es flujo trimestral.
- Mantener relaciones unidireccionales 1:N desde dimensiones con claves únicas; evitar M:N entre hechos. Las vistas agregadas son independientes y no soportan todos los filtros cruzados.
## Controles esperados lote actual
1050 snapshots producción y supervivencia, 827 configuraciones, 123 combinaciones de quejas por cada proxy, 300 filas financieras, 12 agregados financieros. 3253 registros en cobertura componentes, 3197 quejas en cada proxy; 0 parque activo y costos reales observados. Conteos restantes según manifiesto.
## Estado
Implementación integrada en main mediante PR #3. Gold extendido generado y reproducido según evidencia del operador E3. Aceptación E4/Power BI pendiente de PBIX, instrucciones, capturas, refresh, medidas y demostración con un único release íntegro. No mezclar archivos de distintos runs ni presentar datos sintéticos/proxies como datos operativos reales.
