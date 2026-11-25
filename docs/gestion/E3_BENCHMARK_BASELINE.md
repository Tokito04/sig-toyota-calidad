# Línea base E3 — 2026-11-25
Tiempos totales reportados por el usuario para la suite de volumen original. No se recibió JSON, XML, hardware, versión, repeticiones ni confirmación explícita de aserciones. No son tiempos exclusivos de inserción.
| Escenario | Quejas | Registros recall-vehículo | P4 | Total | Segundos |
|---|---:|---:|---:|---:|---:|
| Normal | 200 | 200 | 4907 | 5307 | 9.49 |
| Moderada | 1000 | 1000 | 4907 | 6907 | 14.62 |
| Alta | 2000 | 2000 | 4907 | 8907 | 21.02 |
| Intensiva | 10000 | 10000 | 4907 | 24907 | 108.95 |
| Máxima | 20000 | 20000 | 4907 | 44907 | 159.13 |

Los cargadores originales permanecen disponibles. La variante optimizada requiere migración 001 y utiliza caché de dimensiones, staging temporal COPY y UPSERT. Comparar con mismos datos y equipo; repetir al menos tres veces, alternando orden, reportar mediana. No se afirma aceleración hasta medir. La comparación nueva mide por separado carga y recarga; no mezclar sus tiempos con los totales históricos.
