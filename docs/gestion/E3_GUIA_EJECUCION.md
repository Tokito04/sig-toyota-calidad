# E3 — historial de implementación

**Operación vigente (26/11/2026):** la base analítica del operador es `sig_toyota`, con migraciones 001–007 y paquete real v4. Para exportar usar `python -m scripts.export_gold_extended` y `--verify-only`. Ver `../contratos/E3_E4_GOLD_EXTENSION_1.md`. Las instrucciones siguientes son históricas; no ejecutar generadores de fixtures, `--init` ni cargas antiguas sobre la base analítica activa.

Base: PR #1. C1/C2 originales no modificados. No fusionar antes de aprobar el supuesto model_year de P4.
Usar exclusivamente una base PostgreSQL vacía y dedicada al proyecto; la carga sustituye retrabajo sintético por clave y actualiza parque y parámetros.

## Ejecución
1. Instalar: python -m pip install -r requirements-e3.txt
2. Configurar POSTGRES_DSN como variable de entorno local (no publicar credenciales).
3. python src/synthetic/generador_planta.py
4. python -m scripts.run_e3 --init
5. Repetir sin --init para comprobar idempotencia de las claves presentes.
6. python -m pytest -q tests/test_e3_validation.py
7. Entregar data/gold/*.csv y manifest.json a E4 por canal autorizado.

## Alcance y pendientes
Carga P4 y exportación de las cuatro vistas C2. Sin E2 cargado, las vistas de quejas/recalls estarán vacías; no presentar como resultados reales. Las columnas tipo_dato y advertencia son metadatos adicionales propuestos para E4.
Pendiente: validar PostgreSQL, aprobar model_year, integrar CSV E2 con mapeo de taxonomía y claves, resolver campañas multivehículo mediante ADR, política NULL severidad/garantía, generar mock BI y pruebas de integración.
No se han ejecutado pruebas ni conexión PostgreSQL en esta sesión. No incluir exports o secretos en commits. La carga es incremental por claves, no elimina claves ausentes de nuevos archivos.

## Segunda etapa: modo propuesto
Generar mock sin BD: `python -m scripts.mock_gold_e3`. Entregar a E4 el directorio indicado por LATEST de data/mock_gold. No es dato real.
Tras aprobación ADR-0006 y P4, generar sintéticos y ejecutar en BD vacía dedicada:
```
python -m scripts.run_e3_proposed --approve-proposal --init --e2 data/interim/e2/nhtsa_clean.jsonl --taxonomy taxonomy_aprobada.json
``
Para BD C1 existente respaldada usar --migrate una sola vez en lugar de --init; siguientes ejecuciones sin ambos. La taxonomía es JSON componente NHTSA exacto en mayúsculas a categoría aprobada P2; no se inventan categorías oficiales. Gold v0.3 está en data/gold_v3, con LATEST y manifest. Ejecutar pytest -q tests/test_e3_validation.py tests/test_e3_proposed.py; configurar E3_TEST_POSTGRES_DSN para prueba de integración en BD de pruebas con permiso de crear esquema. Pendiente ejecución real, aprobación y evidencia; no se afirma cierre E3. El modo anterior usa C2 sin correcciones y no debe servir para conclusiones gerenciales.

## Robustez y operación (propuesta)
El runner propuesto ejecuta preflight E2, migraciones versionadas con --init o --migrate, carga P4/E2 dentro de una transacción común, control de calidad posterior y publicación Gold. Los reportes agregados y eventos JSONL se guardan en data/e3_runs/<run_id>. No subir datos ni logs. El cargador baseline sigue por defecto. Los índices 002 requieren --migrate en bases previamente inicializadas. No ejecutar en producción.
Pruebas nuevas: python -m pytest -v tests/test_e3_hardening.py (requiere E3_TEST_POSTGRES_DSN para dos casos). Diagnóstico SQL: python -m scripts.diagnose_e3 --analyze (POSTGRES_DSN). Los planes pueden contener detalles de consultas; mantener locales.
Docker: configurar E3_TEST_PASSWORD con contraseña desechable alfanumérica, luego docker compose -f compose.e3.yml up --build --abort-on-container-exit --exit-code-from tests. Limpiar con docker compose -f compose.e3.yml down. La BD usa tmpfs; no guardar datos importantes. Puerto host 55432 por defecto. GitHub Actions e3-ci.yml utiliza PostgreSQL temporal y publica evidencias de fixtures. No se afirma ejecución exitosa hasta obtener resultados.
Pendientes externos: contrato E2 real, aprobación taxonomía, model_year, COPQ y garantía, E1/Prefect y E4/Power BI. No sustituir estas aprobaciones por código. 

## Entrega controlada E2/E4
La revisión del código E2 (feat/e2-ingesta-calidad) confirma compatibilidad estática de campos estructurados e2-v1, sin narrativas. No es una prueba de datos reales. Añadir --e2-manifest data/interim/e2/manifest.json al runner para validar conteos y ausencia de errores de origen y narrativas. Sin manifiesto se registra una advertencia, no una certificación del origen. Entrega local Gold: python -m scripts.deliver_gold_e3 data/gold_v3 ruta_autorizada; verifica esquema, conteos y hashes y actualiza LATEST en destino. --allow-mock solo para pruebas de E4. No se transmite nada a servicios externos. La carga existente es incremental por clave (upsert), no CDC ni sincronización de eliminaciones. Las evidencias de ejecución permiten seguimiento histórico de duración; no existe todavía un servicio de monitoreo continuo.

## Cierre Pn (25/11/2026)
Aprobación de diseño reportada por el usuario. Ver E3_CIERRE_PN.md. --approve-proposal se conserva por compatibilidad y ya no es obligatorio. Para garantías ficticias opcionales: python -m scripts.generate_garantias_e3 y añadir --warranty data/synthetic/garantias.csv al runner. No mezclar escenarios en una BD sin controlar las cargas incrementales. e3_copq_campana disponible en SQL; no sumar a COPQ por vehículo ni asumir unidades confirmadas. Pruebas: python -m pytest -v tests/test_e3_finance.py. E2/E4 aún pendientes de validación operativa.

## Handoff E2 v3
Recibir por canal autorizado el directorio completo generado por E2 con prepare_handoff_e3 --apply-dq-fecha-01. Guardar en data/interim/e2/handoff_e3_review (ignorado por Git). Conservar todos los archivos originales, incluido handoff_validation.json. No usar --e2-manifest (formato legado) con --e2-package. Usar una BD dedicada nueva para evitar mezclar fixtures o datos previos. Generar P4 y, opcionalmente, garantías antes de ejecutar. Ejemplo:
```powershell
python -m scripts.run_e3_proposed --init --e2-package data/interim/e2/handoff_e3_review --taxonomy taxonomy_aprobada.json --loader baseline
```
En una BD E3 existente respaldada, --migrate en lugar de --init; no mezclar modos legacy/v3. La migración 003 se aplica al seleccionar paquete v3 con --init/--migrate. La vista e3_copq_campana usa cantidades de campaña independientes; C3 mantiene sus cuatro CSV y no agrega la vista nueva al dashboard sin acuerdo E4. DQ-FECHA-01 aceptada para el caso documentado, no regla universal. Los PDF permanecen contextuales. Hashes no autentican al remitente; confirmar transferencia y revisión PII. Taxonomía aprobada P2 sigue necesaria, no se inventa; componentes no mapeados quedan OTRO y se reportan agregados. Pruebas: python -m pytest -v tests/test_e3_package_v3.py. No se ha recibido paquete real ni ejecutado nueva suite.

## Metodología vigente: ADR-0008
Las instrucciones anteriores de generar P4/garantías para el paquete real quedan sustituidas. No usar generadores legacy en análisis. El runner real genera escenarios a partir de E2 v3 y config/synthetic_assumptions.json; usar BD nueva dedicada. Ver docs/adr/0008-synthetic-calibration.md para comandos y evidencia. Los valores desconocidos quedan NULL; los escenarios separados no son hechos observados. Tests nuevos pendientes de ejecución.

## E2 v4 — 35 cohortes 2020–2026
Desde E3: python -m scripts.prepare_e2_v4 --root ../sig-toyota-e2/data/interim/e2_full --diagnose
Tras revisión manual de campos estructurados, privacidad y fechas: python -m scripts.prepare_e2_v4 --root ../sig-toyota-e2/data/interim/e2_full --pdf ../sig-toyota-e2/data/interim/e2/pdf_campaigns.json --privacy-reviewed
El parámetro PDF es opcional; omitir si no existe, pero no se acredita tercer formato sin él. La preparación consulta NHTSA por campaña distinta y publica atómicamente data/interim/e2/handoff_v4. No sobreescribe paquetes. Usar --e2-package data/interim/e2/handoff_v4 en ambos runners actuales, con taxonomía P2 y BD nueva. Pruebas: python -m pytest -v tests/test_e2_package_v4.py. Ver docs/contratos/E2_E3_v4.md.
