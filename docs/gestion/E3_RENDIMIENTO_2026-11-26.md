# E3 — auditoría de rendimiento (26/11/2026)
Fuente: siete JSON aportados por operador en E3_Benchmarks.zip, inspeccionados directamente. PostgreSQL 18.6; Windows AMD64 y Python 3.11.9 según informes de volumen. Tres repeticiones por volumen y cargador, equivalencia reportada en los cinco volúmenes. Medianas de wall_seconds incluyen carga/recarga P4 y E2 y exportación Gold histórica, excluyen generación y comparación; mediciones con tracemalloc.
| Registros E2 por tipo | Baseline total s | COPY total s | Aceleración total | Baseline carga E2 s | COPY carga E2 s | Aceleración carga E2 |
|---:|---:|---:|---:|---:|---:|---:|
|200|6.907086|2.161306|3.196|0.391238|0.056773|6.89|
|1000|10.012106|2.700388|3.708|1.927651|0.222208|8.67|
|2000|15.247104|4.002350|3.810|4.206030|0.435182|9.66|
|10000|55.247431|32.431012|1.704|26.941090|2.333935|11.54|
|20000|123.430850|111.708920|1.105|67.466134|4.686192|14.40|
Cada volumen contiene N quejas + N asociaciones recall. Rendimiento de carga COPY: 7046/9001/9192/8569/8536 registros por segundo; baseline 1022/1038/951/742/593. Memoria trazada Python de carga E2 a 40000 registros: 89711986 bytes COPY vs 89711946 baseline (85.56 MiB); no mide RSS, PostgreSQL, subprocess ni asignaciones nativas.
## Hallazgo crítico
Exportación histórica mediana baseline/COPY a N=10000: 0.442859/25.718216 s; N=20000: 0.853916/100.450615 s. COPY N=20000 individual: 101.198730,100.450615,0.861572 s. Baseline N=10000 también registra una repetición de 47.019809 s. No atribuir causalidad a COPY ni extrapolar al Gold ampliado. Hipótesis: estadísticas/planes, orden físico, caché o recursos. Investigar con EXPLAIN (ANALYZE, BUFFERS, SETTINGS), estadísticas antes/después de ANALYZE y comparación repetida en BD de pruebas. No aplicar índices ni cambios de configuración a la base operativa sin evidencia.
## Volumen real E2
Informe real_e2: 3197 quejas, 56 recalls, fixtures P4 330 parque,4575 retrabajo,2 parámetros. Segundos: generación 1.018418; carga P4 3.018478; recarga P4 2.853935; carga E2 4.514913; recarga E2 4.222465; exportación 0.075761. Gold histórico 64535 bytes. Pico Python trazado E2 8813450 bytes. Informe confirma ejecución de etapas; no se recibió JUnit de esta prueba individual, no afirmar aprobación formal adicional. Es prueba histórica aislada con P4 ficticio; no usar Gold resultante para BI. Regresión anterior 144 aprobadas, 1 omitida.
## Decisión propuesta
Preferir COPY en cargas masivas por evidencia de carga, mantener baseline para equivalencia. No cambiar default todavía hasta diagnosticar exportación y verificar pipeline v4 con siete migraciones. Resultados no certifican SLA ni consumo total de RAM. No fusionar ni modificar datos analíticos.
