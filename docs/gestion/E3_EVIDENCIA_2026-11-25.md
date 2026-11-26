# Evidencia E3 — 25/11/2026
Fuente: salida pytest compartida por el usuario tras ejecución en su PostgreSQL local. No se recibió XML, duración, versión PostgreSQL ni commit exacto ejecutado; no constituye reproducción independiente.
Resultado reportado: 14 PASSED, 0 fallos observados.
| Suite | Casos | Resultado |
|---|---:|---|
| test_e3_validation.py | 5 | PASSED |
| test_e3_proposed.py | 2 | PASSED |
| test_e3_postgres_local.py | 7 | PASSED |

Casos: quantities; invalid_amount[-1, NaN, Infinity] (3 casos); negative_quantity; reject_narrative; mock_contract; schema_and_migration; synthetic_idempotent; synthetic_rollback; recall_multi_vehicle_and_kpis; e2_conflict_rollback; foreign_key_and_unique; unmapped_and_late_complaint.
## Estado
E3-01: supuesto model_year pendiente de aprobación P4.
E3-02: esquema y migración validados con fixtures.
E3-03: carga sintética validada con fixtures; volumen completo pendiente.
E3-04: carga E2 validada con fixtures; datos reales saneados pendientes.
E3-05: cuatro KPI validados con fixtures.
E3-06: tratamiento técnico de NULL validado; aprobación P2/P3 pendiente.
E3-07: exportación y contrato comprobados con fixtures; aceptación E4 pendiente.
No implica aprobación de ADR, pruebas con API real, rendimiento ni funcionamiento Power BI. Mantener PR #3 en borrador.

## Segunda ejecución local — 25/11/2026
Fuente: salida pytest compartida por el usuario a las 16:36 (Panamá). 20 casos PASSED, ningún fallo observado. Se mantienen los 14 casos anteriores y se añaden 6: quality_preflight, run_error_no_secret, migration_repeat, database_quality, e2_manifest, delivery. Suite validation 5/5, proposed 2/2, postgres_local 7/7, hardening 4/4, handoff 2/2. No se recibió XML, duración ni commit exacto. No constituye reproducción independiente. Confirma regresión y nuevos controles en fixtures, no ejecución del pipeline completo, Docker, CI, benchmark optimizado, datos reales E2 ni aprobación de contratos.

## Benchmark comparativo — 25/11/2026
Resultado reportado por el usuario: 6 passed in 2413.37s (0:40:13), incluyendo los cinco escenarios parametrizados de test_e3_compare.py y test_fast_rollback. Equivalencia funcional y rollback comprobados en los escenarios de la suite según la ejecución reportada. No se recibieron JSON comparativos, número efectivo de repeticiones, versión ni commit exacto; no se puede cuantificar speedup ni afirmar mejora de rendimiento. Duración corresponde a la suite completa, no a un cargador individual. Pendientes: analizar e3-compare-{200,1000,2000,10000,20000}.json, validar Docker/CI, pipeline completo, datos reales y aprobaciones.

## Validación financiera — 25/11/2026
El usuario reportó test_campaign_cost PASSED y test_synthetic_warranty PASSED en PostgreSQL local. Se acumulan 28 casos distintos aprobados en las suites reportadas (20 regresión + 6 comparación + 2 finanzas). No se recibió XML, duración ni SHA exacto; no constituye ejecución independiente ni cobertura total. Las estimaciones de campaña siguen condicionadas a semántica de unidades E2 y las garantías son ficticias. Pendientes: pipeline integral, CI/Docker, métricas individuales y aceptación operativa E2/E4.

## Validación del paquete E2 v3 — 25/11/2026 (Panamá)
El usuario comunicó cinco casos PASSED: test_v3_verify, test_v3_hash_tamper, test_v3_wrong_units, test_v3_database[baseline] y test_v3_database[optimized]. Acumulado histórico: 33 casos distintos superados en ejecuciones reportadas, no una única ejecución ni certificación independiente. No se recibió el paquete real ni XML/duración/SHA exacto. El usuario exige además que los datos sintéticos estén respaldados por evidencia NHTSA y no sean aleatorios sin fundamento. La revisión estática de generador_planta.py y garantias_e3.py confirma que ambos usan distribuciones independientes de NHTSA; no cumplen ese nuevo criterio metodológico. Mantener como fixtures de prueba, no utilizar para conclusiones analíticas hasta sustituirlos por escenarios deterministas documentados con fuentes independientes donde se requieran denominadores, costos o producción. No inferir garantías, retrabajos, parque ni causalidad a partir de quejas o totales de campaña.

## Coherencia sintética — 26/11/2026 (Panamá)
El usuario reportó seis pruebas offline PASSED y, tras configurar E3_TEST_POSTGRES_DSN, test_calibrated_database PASSED. Acumulado histórico: 40 casos distintos aprobados según las ejecuciones reportadas. No se recibió XML ni SHA exacto; no certifica la ejecución integral ni la validez empírica de nuevos parámetros. El usuario todavía no dispone del paquete real E2; se recomienda reproducir la extracción desde su rama sin mezclar datos de prueba. Una nueva extracción puede diferir del lote original y la regla DQ-FECHA-01 está limitada al caso documentado.

## Validación operativa v4 y escenarios externos — 26/11/2026 (Panamá)
El operador reportó 35 cohortes consultadas, 3197 quejas, 56 asociaciones de recall, 3253 registros consolidados, cero duplicados y ocho fechas marcadas por incident_far_before_model_year. El generador calibrado produjo 28 cohortes observadas, 25 campañas, 50 escenarios originales, cero registros de parque, producción y garantías y cero severidad incompleta. La taxonomía provisional fue autorizada por P2 según comunicación del usuario; su hash reportado en scenarios.json es d791bcc4a2bdb7bc613d1c4abebc2abdbd4a4161ebfe3384a0758ab9d0188197. No se dispone de acta independiente. La suite test_e3_evidence.py obtuvo ocho casos aprobados según el operador; ejecución real reportada: recall_scenarios=150, rework_unit_scenarios=9, actual_copq=null. Acumulado confirmado explícitamente: 48 casos distintos en ejecuciones históricas; diez casos v4 aún sin salida individual explícita. No se ha verificado XML, SHA de ejecución ni los importes individuales. No se acredita COPQ real ni carga PostgreSQL. Pendiente obtener producción EWR, evidencia de parque, revisar referencias numéricas y cerrar integración E4. Las sensibilidades no son costos observados.

## EWR — 26/11/2026
Operador confirmó diez casos v4 y 18 EWR (14 anteriores + 4 nuevos; salida 18 passed in 0.12s), acumulado histórico reportado 76 casos distintos. Extracción real 30 períodos 2019-Q1 a 2026-Q2, 827 segmentos, 0 duplicados; auditoría dimensional reportó {"segments":827,"snapshots":1050,"latest":{"controlled_sum":18,"reported":13,"missing":4},"all":{"controlled_sum":328,"missing":551,"reported":171}}. No equivale a validación PostgreSQL ni regresión del nuevo commit. Nuevas suites dimensionales agregadas a CI y Compose; ejecución pendiente. No se fusionaron ramas ni cargaron datos reales desde el asistente.

## Validación operativa PostgreSQL EWR — 26/11/2026
El operador reportó todas las nuevas pruebas aprobadas (22 casos previstos; 98 casos acumulados históricos, sin XML ni SHA exacto de ejecución). Se detectó inicialmente ausencia de POSTGRES_DSN y posteriormente un esquema C1 previo con fixtures P4 (330 parque, 4575 retrabajos, 2 parámetros); se indicó separar la base analítica de las bases de prueba. La carga EWR reportó segments=827, snapshots=1050, activated=true, reused=true (hash parcialmente oculto). Las consultas SQL posteriores reportaron: fact_queja=3197, fact_recall=56, fact_recall_campana=25, e3_produccion_configuracion=827, e3_produccion_acumulada=1050, dim_configuracion_vehiculo=49, fact_parque=0, fact_retrabajo=0, fact_garantia=0, param_costos=0, e3_migrations=4. Vista e3_quejas_por_10k_producidos: 123 combinaciones, 98 denominadores y 98 indicadores disponibles, 3197 quejas, 0 tasas de parque activo. Cobertura del proxy 98/123 (79.67%). Evidencia aportada por operador, no reproducción independiente ni certificación de equivalencia poblacional. Integración EWR operativamente validada según resultados reportados; ADR 0009 pendiente de aprobación formal P1, CI y regresión reproducible pendientes de evidencia. No fusionar ramas. Próxima etapa: investigar supervivencia, registros y alcance poblacional para estimar parque sin confundir producción con circulación.

## Supervivencia condicional — 26/11/2026
E3 reportó todas las ocho nuevas pruebas aprobadas (106 casos históricos acumulados), aprobó la metodología y comunicó conformidad de P1 por correo. No se inspeccionó el correo ni se recibió XML o SHA exacto. Se contrastaron los coeficientes con el texto de EPA y DOE, se documentaron límites de clasificación y temporalidad, se reforzó el CLI y se agregaron suites a CI y Compose. Regresión posterior a cambios y despliegue 005 pendientes. Sin evidencia de parque efectivo; mantener NULL y fact_parque vacía. ADR 0010 documentado, sin fusionar ramas.

## Validación operativa de supervivencia — 26/11/2026
El operador confirmó que las pruebas posteriores al endurecimiento pasan correctamente y reportó la consulta consolidada de PostgreSQL: migraciones=5, parámetros activos=56, snapshots=1050, escenarios inferiores=338, centrales=338, superiores=338, parque activo verificable=0, indicadores condicionales centrales=72, quejas=3197, violaciones matemáticas=0, fact_parque=0. Cobertura condicional: 338/1050 snapshots (32.19%); 72/123 combinaciones de quejas (58.54%); 72/98 respecto al proxy de producción (73.47%). Los 1014 valores de escenarios corresponden a 338 combinaciones, no a vehículos ni observaciones independientes. Validación operativa reportada, no certificación científica ni reproducción independiente; sin XML, SHA de ejecución o evidencia CI aportados. Mantener parque activo NULL y escenarios separados de datos observados. No fusionar ramas. Próxima etapa: normalización multicomponente, preservar grano de queja y campaña y contratos existentes.

## Finanzas y componentes — 26/11/2026
Operador reportó 11 pruebas financieras aprobadas tras corregir límites esperados a 57700.27 y 64909.73; 117 casos históricos reportados, no ejecución independiente. E2 confirmó conservación de cadenas y riesgo potencial de deduplicación previa. Auditoría inicial component_audit.json: 3253 registros, 3244 resueltos, 9 desconocidos, 4455 enlaces queja, 56 recall. Catálogo ajustado condicionalmente a taxonomía; nueva cobertura pendiente. 13 pruebas multicomponente escritas; CI/Compose actualizados, ejecución y despliegue pendientes. No fusionar.

## Validación operativa 006 — 26/11/2026
Consulta consolidada reportada por operador: 6 migraciones, 3197 quejas, 56 asociaciones recall, 25 campañas, 3253 registros auditados activos, 4456 enlaces queja-componente, 56 enlaces recall-componente, 8 pendientes. Cobertura inferida 3245/3253 (99.75% redondeado); 4512 enlaces totales. Respecto a auditoría inicial, un registro adicional resuelto y un enlace adicional. Conservación de conteos de hechos confirmada; no implica validación semántica de cada etiqueta ni prueba de conservación de todas las medidas. No se recibió salida de las 13 pruebas nuevas ni reporte CI; no contabilizarlas como aprobadas independientemente. 007 todavía no aplicada según conteo esperado. No fusionar.

## Aprobación metodológica 007 — 26/11/2026
El operador E3 comunicó explícitamente que P3 dio el visto bueno al ADR 0011. Se registra aprobación reportada, sin inspección de comunicación original de P3. Activación y verificación PostgreSQL pendientes; investigación documental aún parcial, no sustituye supuestos por tiempos de boletines. No fusionar.

## Validación operativa 007 — 26/11/2026
Operador reportó 7 migraciones, 25 campañas, 12 escenarios activos, 300 filas financieras, 300 calculables, 12 agregados, 0 costos reales no nulos, 0 violaciones, 3197 quejas, 56 asociaciones recall. Resultados USD reportados (cobertura | horas | inferior | central | superior):

| Cobertura | Horas | Inferior | Central | Superior |
|---|---:|---:|---:|---:|
|0.25|1|55691504.57|59170744.35|62649984.07|
|0.25|2|111383009.10|118341488.68|125299968.15|
|0.50|1|111383009.10|118341488.68|125299968.15|
|0.50|2|222766018.17|236682977.25|250599936.33|
|0.52|1|115838329.44|123075148.17|130311966.90|
|0.52|2|231676658.95|246150296.34|260623933.73|
|0.61|1|135887271.10|144376616.16|152865961.17|
|0.61|2|271774542.18|288753232.30|305731922.31|
|0.69|1|153708552.54|163311254.34|172913956.05|
|0.69|2|307417105.11|326622508.66|345827912.10|
|1.00|1|222766018.17|236682977.25|250599936.33|
|1.00|2|445532036.38|473365954.50|501199872.62|

Validación operativa reportada; falta reconciliación independiente por campaña con campaign_units.json y control explícito de duplicados. Suma implícita de unidades potenciales por campaña = 4710109, no vehículos únicos. Diferencias de centavos por redondeo individual. No sumar escenarios ni interpretar como COPQ real. P3 aprobó ADR según operador. No fusionar.

## Auditoría independiente Gold ampliado — 26/11/2026
ZIP aportado Gold_E3_Extension_1.zip, release run-ddd4c9c522f4490c9f04b1adf895f7b6. Inspección directa: 16 CSV, 5176 filas, todos los hashes SHA256, columnas y conteos coinciden con manifiesto; 12 datasets nuevos sin claves duplicadas. 827 configuraciones con combustible y frenos vacíos legítimos. 3197 quejas por cada proxy, 98 tasas producción, 72 tasas supervivencia, 338 escenarios centrales, 4456 enlaces queja y 56 recall, 8 desconocidos. Recalculados 900 importes individuales y 36 agregados con Decimal y redondeo por campaña sin diferencias. 25 campañas suman 4710109 unidades potenciales (no vehículos únicos). ID previamente no identificado: 22V444000, 661 unidades según Gold; duración pendiente. Sin valores de parque activo ni costos reales en las vistas nuevas comprobadas. Huellas EWR y componentes corresponden al mismo paquete v4. ZIP usa separadores Windows en rutas internas; considerar empaquetado portable para E4. Auditoría de archivos no certifica fuente NHTSA original, ejecución de CI ni aceptación E4. Base operativa reportada sig_toyota. No fusionar.

## Regresión local completa — 26/11/2026
JUnit XML aportado e3-full-regression.xml, inspeccionado directamente: 145 casos, 144 aprobados, 0 fallos, 0 errores, 1 omitido (test_full_real_e2_volume: requiere E3_REAL_E2_JSONL y E3_REAL_TAXONOMY_JSON). Duración 1243.964 s. Comparativas 200/1000/2000/10000/20000: 28.984/41.431/63.746/383.244/705.748 s; suite comparativa incluyendo rollback 1223.386 s. Estos tiempos no distinguen baseline de COPY. 11 pruebas Gold aprobadas incluida ZIP portable. No prueba integración Prefect ni ejecución Docker; no incluye benchmark real opcional. No se registra hostname ni ruta personal. No fusionar.

## E3-01 reproducción integral — 26/11/2026
Operador reporta 11/11 pruebas de protección/preflight aprobadas y ejecución success en sig_toyota_repro, esquema nuevo, baseline. 7 migraciones, 3253 entradas aceptadas, 3197 quejas, 56 asociaciones recall, 25 campañas, 827 segmentos, 1050 snapshots, 56 parámetros supervivencia, 4456 enlaces queja y 56 recall, 12 escenarios, 16 CSV/5176 filas. Suma etapas instrumentadas 6.616108 s (no tiempo de pared total). Bloqueos DQ cero. 400 quejas categoría OTRO (12.51%) pese a cero claves taxonómicas ausentes; 123 tasas legacy sin denominador observado; 29 detecciones sin coincidencia. Comparación directa del manifiesto del ZIP original con hashes de consola de reproducción: procedencia idéntica, 16/16 conteos iguales, 14/16 SHA256 iguales. Diferencias en gold_quejas_componentes y gold_recalls_componentes, posible componente_sk sustituto; equivalencia semántica pendiente hasta recibir nuevo ZIP. No afirmar identidad de archivos reproducidos sin inspección. Optimización adicional SQL aplazada para ejecución única; diagnóstico conservado. No fusionar.

## E3-02/E3-03 — validación local 26/11/2026
Registro de consola aportado por operador: 29/29 pruebas aprobadas en 0.42 s (11 orquestador, 18 configuración/interfaz). Preflight con config local success en 0.342442 s, 3253 aceptados, cero rechazados/conflictos/duplicados. Ejecución --config --execute success en nuevo esquema sig_toyota_repro, interfaz e1-e3-1 y configuración e3-pipeline-1, 7 migraciones, 3197 quejas, 56 asociaciones recall, 25 campañas, 827 segmentos, 1050 snapshots, 4456/56 enlaces, 12 escenarios, cero bloqueos. Comparación de los hashes reportados en consola: 16/16 iguales respecto a primera reproducción E3-01, procedencia y conteos iguales. No equivale a inspección independiente del ZIP ni resuelve los dos CSV multicomponente distintos del Gold original. Aceptación E1/Prefect y E4 pendientes. No fusionar.

## E3-04 — equivalencia Gold, 26/11/2026
El operador ejecutó scripts.compare_gold_releases sobre Gold_E3_Extension_1.zip y el ZIP portable de la segunda reproducción. Reportó status equivalent, provenance_equal true, contract_equal true, 14/16 hashes idénticos y 16/16 datasets equivalentes, todos con schema_equal y values_equal true. Las dos diferencias de serialización o claves sustitutas corresponden a gold_quejas_componentes (32 filas) y gold_recalls_componentes (15 filas); no se afirma que el cambio sea exclusivamente de ID. No es necesario reemplazar el Gold entregado a E4. Evidencia local test-results/e3-gold-equivalence.json. Comparación reportada por operador, no inspección independiente de los ZIP por asistente. Pruebas unitarias del comparador aún pendientes de evidencia. No fusionar.

## E3-05 — Supabase 26/11/2026
Operador reportó success, target supabase, esquema e3_repro_81adf28c67e24f4394e69bb142840392. Comparador offline reportó 16/16 datasets equivalentes, 14 hashes idénticos, contrato y procedencia iguales; dos archivos multicomponente equivalentes por clave natural/serialización. Evidencia local test-results/e3-supabase-equivalence.json. Etapas instrumentadas 715.16 s: E2 261.19, EWR 434.64, componentes COPY 6.63; resto 19.33. No es tiempo de pared total. Se conserva Gold original E4. Resultados reportados, sin inspección independiente del servidor/ZIP. CI #382 falló antes de pytest por paquete postgresql-16 ausente en Ubuntu 26.04; runner corregido a 24.04. CI final y aceptación E1/E4/P1 pendientes. No fusionar.
