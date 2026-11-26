# E3 — checklist de cierre (26/11/2026)
PR #3 borrador, no fusionar. Base PR1.
- [x] E3-01: orquestador, 11 pruebas y reproducción real success.
- [x] E3-02: configuración versionada, validación local.
- [x] E3-03: interfaz Python, 29 pruebas conjuntas aprobadas; aceptación Prefect externa pendiente.
- [x] E3-04: dos reproducciones, 16 hashes iguales; Gold original 14 hashes iguales y 16 datasets equivalentes; ocho pruebas aprobadas según operador.
- [x] CI #340 success para 60deb67; evidencia histórica antes del cambio a Supabase.
- [x] Regresión histórica local 144 aprobadas, una opcional omitida; pruebas nuevas aprobadas según operador.
- [x] Revisar lista de archivos PR sin artefactos Gold/ZIP/BD; no auditoría completa de historial o secretos.
- [x] Manual operativo e informe final, contratos E1/E3 y E3/E4.
- [x] Eliminar Docker de E3 y CI; Supabase único despliegue.
- [x] Reproducción Supabase: success y equivalencia 16/16 reportadas por operador.
- [ ] CI del HEAD definitivo: #382 falló al instalar PostgreSQL 16 en Ubuntu 26.04; corregido runner a Ubuntu 24.04, pendiente nueva comprobación.
- [ ] Acordar esquema estable o conservar esquema validado como release y otorgar permisos mínimos con E1/P1.
- [ ] Aceptación E1 (Prefect y entorno), E4 (Power BI), P1 (revisión PR).
No exigir nuevas fuentes, nuevas migraciones ni benchmarks masivos para cierre. Ocho componentes pendientes y tiempos de reparación parciales documentados; no inventar parque ni COPQ. No fusionar.
