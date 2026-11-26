# Informe final E3 — 26/11/2026
## Resumen ejecutivo
E3 implementó la carga PostgreSQL, controles, siete migraciones, indicadores propuestos y extensión Gold de 16 CSV. Se preservan los contratos congelados y los cargadores históricos. El sistema reproduce el resultado desde esquemas independientes usando insumos locales congelados. No representa acceso a datos internos de Toyota.
## Entregables
- Paquete E2 v4 validado: 3197 quejas, 56 asociaciones recall, 25 campañas.
- EWR: 827 segmentos, 1050 snapshots. Supervivencia: 56 parámetros.
- Multicomponente: 3253 registros, 4456 enlaces de quejas, 56 enlaces recall.
- Finanzas: 12 escenarios por campaña, 300 filas; no costos observados.
- Gold ampliado, manifest, ZIP portable, orquestador, config e3-pipeline-1, interfaz e1-e3-1, comparador offline.
## Evidencia
Operador reportó regresión histórica 145 casos: 144 aprobados y uno opcional omitido; después 29/29 pruebas del orquestador/config/interfaz y 8/8 del comparador aprobadas (confirmación verbal, sin JUnit nuevo). Dos reproducciones reales success, siete migraciones y cero bloqueos, 16/16 hashes reportados iguales entre reproducciones. Comparación local contra Gold original: 14 hashes iguales, 16 datasets equivalentes, contrato/procedencia iguales; dos archivos multicomponente equivalentes por clave natural/serialización. No afirmar identidad binaria total ni autenticidad de fuentes.
CI #340 (45831027241) success confirmado por API para commit 60deb67118c00e3d856d69ef3a914aee3dc43a48. Docker descartado por decisión del operador; Supabase es único destino de despliegue. Validación remota success según operador; Gold 16/16 equivalente al original, 14 hashes idénticos. CI #382 falló en instalación de PostgreSQL, antes de pytest; runner fijado a Ubuntu 24.04, pendiente nueva comprobación. PR3 abierto, borrador, no fusionado; mergeable en consulta previa. Lista de archivos modificados revisada sin Gold/ZIP/BD generados; no es auditoría del historial ni secretos.
## Limitaciones y deuda
400 quejas OTRO (12.51%), 29 detecciones sin pareja, 123 tasas legacy sin denominador; ocho pendientes multicomponente previamente reportados. EWR producción acumulada, no parque observado. Supervivencia condicional, no intervalo estadístico poblacional. Exposición laboral hipotética, no COPQ real, campañas pueden solaparse. Cobertura documental de tiempos de reparación parcial. En Supabase, etapas instrumentadas suman 715.16 s; E2 261.19 s, EWR 434.64 s, componentes COPY 6.63 s. Optimización restante E2/EWR opcional, aplazada salvo requisito de latencia. Diagnóstico opt-in conservado. Dependencias acotadas por rangos; no reproducibilidad binaria absoluta.
## Transferencia
E1: contrato E1_E3_PIPELINE, código, config, resultado estructurado y comparador. Integración Prefect real y destino operativo requieren aceptación E1/P1. E4: conservar ZIP original, contrato E3_E4_GOLD_EXTENSION_1, manifiesto y advertencias. P1: revisar PR3, CI final y compatibilidad de contratos. No fusionar hasta autorización. E3 no debe añadir fuentes ni indicadores para resolver limitaciones estructurales.
## Criterios de cierre
Implementación E3-01 a E3-04 validada por operador. E3-05: reproducción Supabase aprobada según operador; CI final y acuerdo de esquema/permisos pendientes. E3-06: documentación consolidada, evidencia y aceptación externa pendientes. No declarar aceptación E1/E4/P1 sin confirmación explícita.
