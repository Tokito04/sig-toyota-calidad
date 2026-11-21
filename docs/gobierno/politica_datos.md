# GOB-03 · Política inicial de gobierno, privacidad y licencias

**Responsable:** P1 · **Versión:** 0.1, borrador · **Aprobación:** pendiente con el equipo.

## 1. Clasificación y procedencia

- **Reales públicos:** NHTSA Recalls, Complaints e Investigations y fuentes EPA. Identificar URL/origen, fecha de extracción, formato, identificador público y condiciones de uso verificadas.
- **Documentos externos:** MLIT Japón / comunicados. La propuesta los reserva para **citas/contexto**, no para entrenar o poblar bases automáticamente sin verificar derechos.
- **Sintéticos:** datos operativos de planta generados para fines académicos por P4. Documentar semilla, parámetros y `manifest.json`. Nunca presentarlos como cifras internas reales de Toyota.
- **Derivados:** KPI y etiquetas GenAI. Guardar fecha de cálculo, versión de reglas y dependencias.

## 2. Privacidad y seguridad

1. **No publicar datos personales:** narrativas de quejas pueden contener PII. Antes de cargar a MongoDB Atlas, compartir con servicios de IA o publicar un extracto, aplicar saneamiento y comprobarlo. Evitar subir raw a GitHub.
2. **Acceso mínimo:** credenciales fuera del código (`.env` local/no versionado), permisos por necesidad, sin claves en logs o diapositivas.
3. **Zona raw:** si hay material no saneado, mantenerlo aislado, con acceso limitado y retención definida antes de guardarlo. El borrador describe raw inmutable, pero esto **no autoriza** publicar ni almacenar libremente PII.
4. **Revisión humana:** no convertir predicciones del clasificador en decisiones automáticas para casos críticos; etiquetar incertidumbre.
5. **Trazabilidad:** log de origen, versión de transformación, fechas, recuentos y errores; conservar evidencia reproducible sin exponer PII.

## 3. Calidad de datos

- **Completitud:** registrar porcentaje de nulos por columna clave.
- **Unicidad:** deduplicar por identificador estable cuando exista; documentar reglas de negocio.
- **Validez:** validar fechas, tipos, rangos, categoría y severidad.
- **Integridad:** verificar claves entre hechos y dimensiones tras carga.
- **Consistencia:** comparar conteos raw → clean → Gold y explicar descartes.
- **Limitaciones:** el emparejamiento queja-recall es proxy por modelo/año/categoría; no demuestra causalidad.

## 4. Uso de IA generativa

No remitir relatos con PII. Mantener prompt versionado, registros sin datos personales, baseline, validación y revisión humana. Referencia del borrador: 150 quejas etiquetadas; 30 doble etiquetado; `OTRO` con confianza ≤ 0.4 cuando falta evidencia; regla de revisión 0.6 por concretar con P2/P6.

## 5. Licencias y publicación

**No suponer que dominio público equivale a permiso universal para todos los usos de todo el contenido.** El borrador califica NHTSA/EPA como dominio público, pero se verificará en portales oficiales por fuente/archivo. Para cada dataset, documentar: proveedor, URL oficial, licencia/condiciones, atribución si aplica, fecha de comprobación, límites de uso y decisión de publicar o solo enlazar.

El código original puede publicarse con licencia aprobada por sus autores; `LICENSE.propuesta` es una sugerencia, **no una licencia vigente**. Marcas, logotipos y contenido de terceros quedan fuera.

## 6. Riesgos y responsables

| Riesgo | Control | Responsable de ejecución / revisión |
|---|---|---|
| PII en relatos | Saneamiento previo y revisión de muestra | P5 / P1 |
| Datos sintéticos confundidos con reales | Bandera de origen y notas en KPIs | P4, P3, P6 / P1 |
| GenAI alucina o clasifica mal | Validación, baseline, abstención y revisión | P6, P2 / P1 |
| Duplicados y joins equivocados | Pruebas y linaje | P5 / P1 |
| Fuentes o licencias dudosas | Verificación de condiciones antes de publicar | P1 |

## 7. Aprobaciones pendientes

- P5: cómo implementará saneamiento, raw, logs y control de calidad.
- P2/P6: taxonomía, gestión de incertidumbre, revisión humana.
- P4/P3: distinción entre valores sintéticos y costos híbridos.
- P1: licencia de código y registro de condiciones de uso verificadas.
