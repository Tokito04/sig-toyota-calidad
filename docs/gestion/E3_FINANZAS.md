# Activación y verificación 007
Estado: 11 pruebas aprobadas reportadas por operador. Visto bueno P3 comunicado por E3 el 2026-11-26; ejecución en BD analítica pendiente. La investigación de duración no es exhaustiva ni se usa automáticamente.
1. Obtener lista exacta: SELECT campaign_number,campaign_total_units,source_endpoint FROM fact_recall_campana ORDER BY campaign_number; o compartir campaign_units.json (sin PII). Conciliar con config/recall_campaign_research.json.
2. Visto bueno ADR 0011 de P3 registrado según comunicación del operador. Respaldar base, verificar POSTGRES_DSN apunta a sig_toyota_analitica. No usar --init.
3. python -m pytest -v tests/test_recall_finance.py tests/test_recall_finance_pg.py
4. python -m scripts.load_recall_finance_e3 --audit-only
5. python -m scripts.load_recall_finance_e3 --approve-finance
6. python -m scripts.load_recall_finance_e3 --approve-finance --activate
7. Ejecutar sql/verify_e3_finance.sql (primera consulta única fila; segunda por escenario). Esperar 7 migraciones, 25 campañas, 12 escenarios, 300 filas, 12 agregados; 300 calculables si todas las unidades verificadas; 0 costos reales no nulos, violaciones o duplicados. Totales USD dependen de U real.
No sumar alternativas ni atribuir totales a modelos. Ninguna cifra es COPQ observado.
