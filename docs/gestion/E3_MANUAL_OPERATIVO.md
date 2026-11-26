# Manual operativo E3
## Alcance
Procesamiento analítico offline de paquete E2 v4 y referencias congeladas. No ingesta de red, no GenAI ni visualización. E1 coordina las etapas; E4 consume Gold; P1 autoriza integración. PR3 permanece borrador.
## Instalación
Desde raíz del repositorio, Python 3.11 o 3.12 y PostgreSQL 16 recomendado (CI usa 16).
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-e3.txt
python -m pip check
Copy-Item config/e3_pipeline.example.json config/e3_pipeline.json
```
Las dependencias tienen rangos, no lock exacto; registrar python --version y python -m pip freeze como evidencia local. No publicar secretos ni datos.
## Entradas y destinos
Config e3-pipeline-1: paquete v4 completo, taxonomía exacta, artefacto EWR vinculado a manifiesto E2, referencias fleet y finance, catálogo opcional. Rutas relativas a raíz o absolutas. Conservar los insumos originales para repetir hashes; no regenerarlos ni descargar datos nuevos para una reproducción.
POSTGRES_DSN: sig_toyota operativa; E3_TEST_POSTGRES_DSN: sig_toyota_test; E3_REPRO_POSTGRES_DSN: sig_toyota_repro local. No intercambiar. Crear BD de reproducción y otorgar permiso de crear esquemas al usuario autorizado; introducir DSN en entorno de sesión, no JSON, Git o logs. No usar --init de scripts históricos en datos reales.
## Operación
```powershell
python -m scripts.run_e3_complete --config config/e3_pipeline.json
python -m scripts.run_e3_complete --config config/e3_pipeline.json --execute
```
El primer comando es offline; el segundo escribe solo en sig_toyota_repro y crea esquema nuevo. Resultado success: report.json, gold/LATEST, directorio run con 16 CSV y manifest, ZIP portable; todos bajo data/e3_runs/complete-UUID. Usar ruta archive del resultado. No modificar el Gold de E4. No mezclar versiones. En caso de interrupción, revisar esquemas huérfanos antes de eliminación autorizada. Nunca eliminar una BD como parte de limpieza.
## Aceptación de Gold
```powershell
New-Item -ItemType Directory -Force test-results | Out-Null
python -m scripts.compare_gold_releases --reference Gold_E3_Extension_1.zip --candidate RUTA_ZIP_NUEVO --output test-results/e3-gold-equivalence-nueva.json
```
Exit 0 equivalente; 1 diferente; 2 inválido/error. No sobrescribir informe existente. Verifica hashes y contrato/procedencia, compara valores tipados y claves naturales de componentes. No prueba autenticidad de fuente, exactitud causal ni validez externa. No usar componente_sk como ID permanente entre releases.
## Integración E1
Contrato docs/contratos/E1_E3_PIPELINE.md. run_pipeline(config_path, execute_writes=True); retorna dict o PipelineError. Prefect retries=0, sin credenciales en parámetros/logs. Entorno remoto o destino operativo requieren acuerdo explícito; la interfaz actual rechaza ambos. E4 consume ZIP/manifest tras éxito, según docs/contratos/E3_E4_GOLD_EXTENSION_1.md.
## Diagnóstico
Consultar error_code/stage; reparar insumo o entorno sin saltar gates. No reintentar automáticamente. E3-CONFIG-001 falta DSN, 002 destino no autorizado, 003 config; E3-INPUT-001 archivo, 002 hash, 003 procedencia, 004 preflight; E3-DB-001 conexión, 002 carga; E3-QUALITY-001 bloqueo; E3-GOLD-001 exportación; E3-RUN-001 no clasificado. Mensajes redactados; diagnóstico local puede requerir revisar configuración y logs protegidos.
## Docker y CI
Docker Desktop Linux containers; usar proyecto aislado e3-close y puerto 55432 por defecto. Elegir contraseña exclusivamente desechable, simple alfanumérica; no reutilizar credenciales reales.
```powershell
$env:E3_TEST_PASSWORD = [guid]::NewGuid().ToString("N")
docker compose -p e3-close -f compose.e3.yml config --quiet
docker compose -p e3-close -f compose.e3.yml up --build --abort-on-container-exit --exit-code-from tests
$testExit = $LASTEXITCODE
New-Item -ItemType Directory -Force test-results | Out-Null
docker compose -p e3-close -f compose.e3.yml cp tests:/app/test-results/. test-results/
docker compose -p e3-close -f compose.e3.yml down
Remove-Item Env:E3_TEST_PASSWORD
$testExit
```
Esperar exit 0 y examinar JUnit e3-docker.xml; conservar evidencia antes de down. PostgreSQL desechable tmpfs, no montar datos analíticos. CI y Docker seleccionan regresión funcional, rollback COPY, benchmark 200, volumen sintético; benchmarks grandes y diagnóstico SQL quedan opcionales y no bloquean cierre.
## Límites
Sin parque activo ni garantía/retrabajo/COPQ internos observados. EWR acumulado no es parque; supervivencia y exposición son escenarios condicionales. No sumar trimestres, tasas, alternativas o categorías multicomponente. 400 quejas OTRO, 29 detecciones sin pareja, 123 tasas legacy sin denominador; ocho pendientes multicomponente según evidencia anterior. No imputar datos para completar indicadores.
