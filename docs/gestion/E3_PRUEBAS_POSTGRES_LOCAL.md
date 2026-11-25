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
