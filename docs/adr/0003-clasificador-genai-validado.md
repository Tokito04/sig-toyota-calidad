# ADR-0003: IA generativa como clasificación asistida, no decisión automática definitiva

- **Estado:** Propuesto; P2 y P6 deben validar el protocolo.
- **Responsable de decisión:** P1.
- **Participantes:** P2 y P6.
- **Contexto:** Las quejas NHTSA incluyen narrativas libres que deben clasificarse sin convertir errores del modelo en decisiones gerenciales concluyentes.
- **Decisión propuesta:** clasificador GenAI con salida JSON estricta, diez categorías cerradas, línea base por palabras clave y validación con 150 quejas etiquetadas; 30 con doble etiquetado.
- **Límites planteados por el borrador:** abstención `OTRO` si la evidencia es insuficiente (confianza ≤ 0.4); revisión humana según umbral 0.6 y para casos críticos.
- **Consecuencias / controles:** definir interpretación de confianza y del umbral con P6, eliminar PII antes de remitir narrativas al modelo, guardar versiones de prompts y comparar con matriz de confusión.
- **Evidencia:** implementación y validación cuantitativa (`GEN-01` a `GEN-04`).
- **No afirmado:** El clasificador no está validado y no debe asumir precisión conocida.
