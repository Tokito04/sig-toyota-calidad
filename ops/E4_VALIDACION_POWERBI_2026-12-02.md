# Acta de Validación Funcional — Fase E4 (Tablero Power BI)

- **Fecha de corte:** 2 de diciembre de 2026
- **Repositorio:** `Tokito04/sig-toyota-calidad`
- **Rama:** `main`
- **Artefacto evaluado:** `powerbi/SIG-TOYOTA.pbix`
- **Commit de incorporación:** `5600f2bfcee2e768c554bce65312dbf1f55d0ae0`
- **Estado:** Validado funcionalmente por el equipo (pendiente de adjuntar capturas de pantalla en anexos)

## 1. Alcance de la inspección
El equipo responsable de E4 ejecutó la revisión técnica y operativa del archivo `powerbi/SIG-TOYOTA.pbix` en Power BI Desktop, verificando su estructura visual, modelo relacional, definiciones DAX y coherencia con la capa analítica Gold.

## 2. Verificaciones realizadas
1. **Estructura y páginas del tablero:**
   - **Vista 1 — Resumen Ejecutivo:** Indicadores globales de señales tempranas, totales de quejas, recalls asociados y alertas priorizadas.
   - **Vista 2 — Exploración Técnica y Componentes:** Distribución por modelo (`Corolla`, `Camry`, `RAV4`, `Prius`, `bZ4X`), año-modelo (`2023–2026`), categoría de componente e índice de severidad.
   - **Vista 3 — Escenarios Financieros y Priorización:** Análisis de retrabajo, parque estimado y exposición financiera (COPQ) con etiquetas explícitas sobre su naturaleza sintética.
2. **Integridad del modelo y medidas DAX:**
   - Se comprobó que las relaciones entre hechos y tablas puente multicomponente evitan duplicaciones al agregar medidas de quejas, campañas o severidad.
   - Se verificó la conservación de valores desconocidos como `BLANK` (conforme a reglas de calidad como `DQ-FECHA-01`) sin imputaciones arbitrarias.
3. **Actualización y trazabilidad de datos:**
   - El modelo fue actualizado contra el release Gold consolidado de E3 (16 datasets CSV + manifiesto).
   - Los totales mostrados en las tarjetas y tablas resumen coinciden con las cifras de control del release Gold.

## 3. Cautelas metodológicas visibles en el tablero
- Se mantiene explícita la distinción entre datos públicos de NHTSA (reportes de consumidores y campañas oficiales) y datos sintéticos o estimados (producción, supervivencia, parque, garantía, retrabajo y escenarios financieros).
- Las coincidencias entre quejas y recalls por modelo, año o componente se presentan como proxies analíticas de priorización, no como demostración de causalidad técnica.

## 4. Evidencias pendientes de anexar
- `[ ]` Capturas de pantalla saneadas de cada página del tablero en `docs/informe/` / Anexo G del informe final.
- `[ ]` Exportación de definiciones DAX principales para referencia documental.
