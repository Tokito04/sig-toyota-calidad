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
El primer comando es offline; el segundo usa Supabase por defecto y crea esquema nuevo. --target local conserva reproducción histórica aislada. Resultado success: report.json, gold/LATEST, directorio run con 16 CSV y manifest, ZIP portable; todos bajo data/e3_runs/complete-UUID. Usar ruta archive del resultado. No modificar el Gold de E4. No mezclar versiones. En caso de interrupción, revisar esquemas huérfanos antes de eliminación autorizada. Nunca eliminar una BD como parte de limpieza.
## Aceptación de Gold
```powershell
New-Item -ItemType Directory -Force test-results | Out-Null
python -m scripts.compare_gold_releases --reference Gold_E3_Extension_1.zip --candidate RUTA_ZIP_NUEVO --output test-results/e3-gold-equivalence-nueva.json
```
Exit 0 equivalente; 1 diferente; 2 inválido/error. No sobrescribir informe existente. Verifica hashes y contrato/procedencia, compara valores tipados y claves naturales de componentes. No prueba autenticidad de fuente, exactitud causal ni validez externa. No usar componente_sk como ID permanente entre releases.
## Integración E1
Contrato docs/contratos/E1_E3_PIPELINE.md. run_pipeline(config_path, execute_writes=True); retorna dict o PipelineError. Prefect retries=0, sin credenciales en parámetros/logs. Supabase es destino predeterminado; el esquema operativo estable requiere acuerdo E1/P1. E4 consume ZIP/manifest tras éxito, según docs/contratos/E3_E4_GOLD_EXTENSION_1.md.
## Diagnóstico
Consultar error_code/stage; reparar insumo o entorno sin saltar gates. No reintentar automáticamente. E3-CONFIG-001 falta DSN, 002 destino no autorizado, 003 config; E3-INPUT-001 archivo, 002 hash, 003 procedencia, 004 preflight; E3-DB-001 conexión, 002 carga; E3-QUALITY-001 bloqueo; E3-GOLD-001 exportación; E3-RUN-001 no clasificado. Mensajes redactados; diagnóstico local puede requerir revisar configuración y logs protegidos.
## Supabase y CI
Supabase es único destino de despliegue; no se requiere Docker. Usar proyecto dedicado autorizado, conexión directa o Session pooler (5432), TLS verify-full y CA descargada de Database Settings. Activar SSL enforcement en proyecto nuevo; en proyecto existente coordinar antes, pues desconecta clientes sin TLS. No exponer esquemas e3_repro_* en Data API.
```powershell
$env:E3_SUPABASE_PROJECT_REF = "REFERENCIA_DE_20_CARACTERES"
$env:E3_SUPABASE_DSN = "host=HOST_DEL_PANEL port=5432 dbname=postgres user=USUARIO_DEL_PANEL password=CONTRASENA sslmode=verify-full sslrootcert='C:/ruta/ca.crt'"
python -m scripts.run_e3_complete --config config/e3_pipeline.json
python -m scripts.run_e3_complete --config config/e3_pipeline.json --target supabase --loader optimized --execute
```
No compartir DSN ni guardar en Git. Utilizar rol dedicado autorizado con permiso CREATE en postgres, no roles anon/authenticated/service_role. Cada ejecución crea esquema aislado, revoca permisos públicos y roles API. No cambia public ni esquemas Supabase administrados. Conservar esquema para auditoría; definir con E1/P1 publicación persistente antes de crear un esquema estable. Comparar ZIP con referencia local. COPY reduce viajes de red en E2; latencia total no medida. CI usa PostgreSQL nativo desechable en runner, sin Docker ni credenciales Supabase; no equivale a validar nube.
## Límites
Sin parque activo ni garantía/retrabajo/COPQ internos observados. EWR acumulado no es parque; supervivencia y exposición son escenarios condicionales. No sumar trimestres, tasas, alternativas o categorías multicomponente. 400 quejas OTRO, 29 detecciones sin pareja, 123 tasas legacy sin denominador; ocho pendientes multicomponente según evidencia anterior. No imputar datos para completar indicadores.
