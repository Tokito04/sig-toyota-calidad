# Pruebas E3 con PostgreSQL local (Windows)
Las pruebas usan únicamente datos ficticios y crean un esquema aleatorio por caso dentro de sig_toyota_test. Eliminan ese esquema al terminar. No requieren NHTSA, MongoDB ni credenciales de producción. No usar una base con datos importantes.
## Preparación
En pgAdmin, conectado como administrador local, abrir Query Tool de la base postgres y ejecutar por separado:
```sql
CREATE ROLE sig_e3_test LOGIN PASSWORD 'CAMBIAR_PASSWORD_LOCAL';
CREATE DATABASE sig_toyota_test OWNER sig_e3_test;
```
Si existen, no recrearlos. Configurar una contraseña local propia. Puerto por defecto 5432.
Desde PowerShell en la raíz del repositorio:
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-e3.txt
$env:E3_TEST_POSTGRES_DSN="host=127.0.0.1 port=5432 dbname=sig_toyota_test user=sig_e3_test password=CAMBIAR_PASSWORD_LOCAL"
.\.venv\Scripts\python.exe -m pytest -v tests/test_e3_validation.py tests/test_e3_proposed.py tests/test_e3_postgres_local.py --junitxml=e3-test-results.xml
```
Si la contraseña contiene espacios, usar comillas simples alrededor de su valor dentro del DSN. No guardar ni subir credenciales. El DSN de pruebas no es POSTGRES_DSN.
## Ejecutar solo pruebas sin PostgreSQL
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_e3_validation.py tests/test_e3_proposed.py
```
## Resultados esperados
7 casos de integración: migración, idempotencia P4, rollback P4, recall multivehículo y cuatro KPI/Gold, rollback E2, claves y restricciones, categorías desconocidas/quejas tardías. Los fixtures esperan severidad 16 (1 incompleta), 2 quejas/10k, 31 días y USD 780 de retrabajo, garantía/recall NULL. No son datos reales.
Si falta DSN, la suite de integración falla explícitamente. Si falla conexión, comprobar servicio, puerto, contraseña y permisos de crear esquemas. Adjuntar salida pytest y XML sin secretos. Un fallo no es evidencia de cumplimiento. La suite no prueba API externa, Power BI ni aprobación de ADR.

## Volumen y rendimiento
Desde PowerShell, con E3_TEST_POSTGRES_DSN ya configurado:
```powershell
.\.venv\Scripts\python.exe -m pytest -v -s tests/test_e3_volume.py --junitxml=test-results/e3-volume.xml
```
Modo sintético por defecto: 330 parque, 4575 retrabajo, 2 parámetros, 200 quejas y 200 registros campaña-vehículo ficticios. Para aumentar carga: $env:E3_VOLUME_RECORDS_PER_TYPE="2000". Para modo real opcional configurar E3_REAL_E2_JSONL y E3_REAL_TAXONOMY_JSON con rutas locales autorizadas. Sin ambas, el caso real se omite. Resultados JSON en test-results/e3-volume-synthetic.json y e3-volume-real_e2.json. Métricas: duración por etapa con perf_counter, pico de asignaciones Python trazadas (no RAM total), conteos, tamaño Gold, versiones. La generación P4 en subproceso solo mide tiempo de pared; la memoria del hijo no se mide. No hay umbrales arbitrarios de rendimiento; comparar en el mismo equipo. Los archivos de evidencia generados se ignoran en Git. No publicar entradas E2 ni exportaciones de prueba como datos reales.

## Comparación baseline vs optimized
Los cargadores originales siguen intactos. Con E3_TEST_POSTGRES_DSN configurado, ejecutar:
```powershell
$env:E3_BENCHMARK_REPEATS="1"
.\.venv\Scripts\python.exe -m pytest -v -s tests/test_e3_compare.py --junitxml=test-results/e3-compare.xml
```
Para tres repeticiones cambiar E3_BENCHMARK_REPEATS a 3. Para un escenario específico añadir -k 200 (usar selector de nodo exacto test_e3_compare.py::test_compare_loaders[200] para evitar coincidencias adicionales). Se alterna el orden entre repeticiones, se reinician tablas solo en el esquema temporal y se comparan filas y KPI. Informes test-results/e3-compare-{n}.json. Medianas de carga, recarga y exportación con trazado Python; no equivalen a tiempos totales históricos de pytest. No se han ejecutado estas pruebas todavía. Para ejecución del pipeline propuesto elegir --loader optimized; requiere migración 001 y aprobaciones. Por defecto --loader baseline.
