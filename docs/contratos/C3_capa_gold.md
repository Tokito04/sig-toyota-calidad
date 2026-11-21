# DAT-03 · Contrato C3 de la capa Gold (versión de trabajo 0.1)

- **Dueño del contrato:** P1.
- **Productor:** P5 (pipeline / PostgreSQL).
- **Consumidor:** P6 (Power BI).
- **Estado:** Borrador **no aprobado**; no fue entregado el esquema C1, el SQL C2 ni el mock sintético al preparar este kit.
- **Objetivo:** fijar una interfaz versionada para que P6 cree y conecte el dashboard sin depender de las tablas raw o de transformaciones intermedias.

## Base documental ya acordada

La propuesta declara que existen `src/contracts/schema.sql` (4 dimensiones, 5 hechos y parámetros de costo), `sql/kpis.sql` (4 vistas) y un mock sintético. **Se mencionan en el documento, pero no forman parte de los archivos recibidos:** por eso no se inventan aquí su SQL ni sus columnas.

Vistas SQL que deben reconciliarse con el contrato C2 real:

| Vista declarada por el borrador | KPI | Naturaleza declarada |
|---|---|---|
| `vw_tiempo_deteccion` | Días entre primera queja y apertura de recall | Real, proxy sin causalidad |
| `vw_quejas_por_10k` | Quejas por 10 000 unidades | Híbrida: denominador sintético |
| `vw_severidad` | Índice de severidad | Real, definición por confirmar |
| `vw_copq` | Costo de mala calidad | Híbrida, parámetros P3 |

Otros KPI solicitados: porcentaje de campañas de componentes electrificados y reincidencia (P2), horas de retrabajo por unidad (P4), precisión del clasificador (P6). P5 tiene asignadas las métricas restantes (`ANA-01`).

## Interfaz de intercambio **propuesta** (sujeta a compatibilidad con C1/C2/mock)

Para discusión con P5 y P6 se propone un **dataset resumen de indicadores** y un **dataset de detalle de quejas**. El archivo `contracts/c3_gold_v0_1_propuesto.json` registra sus columnas tentativas. No equivale a un esquema de base de datos ni reemplaza `sql/kpis.sql`.

### `gold.kpis_resumen` (nombre sugerido)

- **Grano tentativo:** un KPI, por intervalo de fechas y combinación de dimensiones informadas.
- **Campos sugeridos:** código del KPI, inicio/fin del período, fabricante, modelo, año del modelo, componente, valor numérico, unidad, tipo de origen de datos, fecha de actualización y advertencia metodológica.
- **Control especial:** los indicadores híbridos/sintéticos siempre llevan advertencia visible en Power BI.

### `gold.quejas_detalle` (nombre sugerido)

- **Grano tentativo:** una queja pública identificable, tras depuración y saneamiento.
- **Campos sugeridos:** ID público de queja, fecha, fabricante, modelo, año, componente, categoría validada, severidad, confianza, narrativa saneada y fuente.
- **Control especial:** conservar trazabilidad al identificador público, no a datos personales ni a vínculos causales inferidos.

## Requisitos no negociables antes de aprobar

1. **Compatibilidad:** comparar todos los nombres/tipos de columna contra `schema.sql`, `kpis.sql` y el mock de P4/P6 antes de adoptar este contrato.
2. **Frescura:** registrar la fecha/hora del último cálculo o carga.
3. **Calidad:** control de nulos obligatorios, duplicados, claves y rangos de fechas.
4. **Privacidad:** el dashboard y el texto que ve P6 solo contienen narrativas saneadas.
5. **Interpretación:** métricas sintéticas/híbridas marcadas; vínculo queja-recall como proxy.
6. **Versionado:** toda ruptura de interfaz exige actualizar versión C3, comunicarla a P6 y actualizar tests.
7. **Aprobación:** P1, P5 y P6 confirman por escrito el esquema final.

## Preguntas pendientes (para desbloquear)

- **P5:** ¿Cuáles son exactamente las columnas, tipos, claves y granos de C1/C2? ¿Qué dataset Gold puede producir PIP-06?
- **P4:** ¿Cuál es el esquema del mock sintético y qué dimensiones de planta estarán disponibles?
- **P6:** ¿Qué campos mínimos y medidas necesita el mockup de Power BI (`BI-01`)?
- **P2/P3:** ¿Cuál es la definición validada de severidad, electrificación y COPQ?

**Criterio de cierre de DAT-03:** esquema reconciliado y aprobado, ejemplo de filas sintéticas saneadas, prueba de lectura por Power BI y evidencia en el repositorio. **Todavía no cumple este criterio.**
