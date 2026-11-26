# E3 — diagnóstico SQL de Gold histórico
Hipótesis: la subconsulta LATERAL de e3_tiempo_deteccion puede repetir búsquedas según estimaciones y uso de Memoize. No se confirma causa sin planes reales. No se cambian vistas, índices, C1/C2/C3 ni BD operativa.
## Ejecutar
PowerShell, raíz del repo y venv activo; E3_TEST_POSTGRES_DSN debe apuntar exclusivamente a sig_toyota_test local.
```powershell
$env:E3_SQL_DIAGNOSTICS = "1"
$env:E3_SQL_PLAN_REPEATS = "2"
$env:E3_SQL_PLAN_TIMEOUT = "150"
python -m pytest -v -s 'tests/test_e3_sql_diagnostics.py::test_sql_plans[10000]'
```
Repetir con 20000. Salidas test-results/e3-sql-plans-10000.json y 20000.json. Desactivar Remove-Item Env:E3_SQL_DIAGNOSTICS.
Los casos son opt-in y se omiten antes de crear fixture en regresión normal. Usan datos ficticios y esquema aislado. No ejecutar contra sig_toyota. ANALYZE solo en tablas temporales del esquema de prueba. El límite es por sentencia EXPLAIN, no por suite.
## Interpretación
Comparar Execution Time, Planning Time, nodos, Actual Loops/Rows, Plan Rows, Memoize hits/misses, shared/local buffers, estadísticas y costo de ANALYZE. TIMING OFF reduce instrumentación por nodo; tiempo total sigue disponible. EXPLAIN no mide transferencia CSV ni serialización. Antes/después no controla perfectamente caché, orden ni autovacuum; alternar cargadores y repetir, no atribuir causalidad a COPY. Una consulta cancelada aporta límite inferior temporal, no duración exacta. Si no se reproduce, aumentar repeticiones y revisar diferencias de ambiente. No activar configuración global ni nuevos índices sin evidencia. Gold ampliado requiere benchmark separado.
