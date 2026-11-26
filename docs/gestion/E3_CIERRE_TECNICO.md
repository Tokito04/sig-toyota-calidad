# E3 — checklist de cierre técnico (26/11/2026)
Estado: PR #3 borrador; no fusionar. Base PR1; E2 y E4 conservan sus responsabilidades.
## Evidencia
- GitHub Actions #274, commit 935e5e930676f44cfc8487eb7fcb6ad32c838758: success confirmado mediante API. No equivale a ejecutar todos los volúmenes de benchmark ni a validar datos reales.
- Operador: BD sig_toyota, migraciones 001–007, 3197 quejas, 56 asociaciones recall, 25 campañas, 827 segmentos EWR, 1050 snapshots, 338 supervivencia, 72 tasas condicionales, 4456 enlaces queja, 56 enlaces recall, 8 pendientes, 300 escenarios financieros. P3 dio visto bueno ADR0011 según operador.
- Gold ampliado: 16 CSV, 5176 filas según auditoría registrada; aceptación E4 pendiente.
## Revisión
- [x] PR abierto, sin fusionar, mergeable al momento de consultar.
- [x] Excluir Gold ampliado, ZIP, auditoría local y taxonomía provisional de Git.
- [x] Incluir referencias de pruebas en contexto Docker.
- [x] Marcar guía histórica y advertir contra fixtures sobre BD analítica.
- [x] Empaquetado ZIP portable con comprobación CRC/hash y prueba.
- [ ] Verificar CI del nuevo HEAD y Docker local.
- [ ] Regresión completa local (incluye benchmarks grandes; usar exclusivamente sig_toyota_test).
- [ ] Confirmar que no existen datos generados ya versionados; ignorar no elimina historial.
- [ ] Confirmar aceptación E4 y revisión P1; conservar C1/C2/C3 congelados.
- [ ] Validar integración E1/Prefect, no afirmar automatización integral.
- [ ] Reconciliar catálogo de componentes y documentos de reparación pendientes, sin asignar datos no observados.
## Comandos
python -m pytest -v tests --junitxml=test-results/e3-full-regression.xml
python -m scripts.export_gold_extended --verify-only
python -m scripts.package_gold_extended
El ZIP nuevo no altera CSV ni manifiesto. No ejecutar cargas ni --init para esta revisión. Las pruebas requieren E3_TEST_POSTGRES_DSN aislado; no usar POSTGRES_DSN analítico para pruebas.
