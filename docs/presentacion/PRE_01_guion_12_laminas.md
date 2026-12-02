# Guion de Presentación — SIG Toyota Calidad (12 Láminas)

- **Proyecto:** Sistema de Información Gerencial para la Priorización Temprana de Defectos de Calidad en la Industria Automotriz (Caso de estudio: Toyota Motor Corporation)
- **Docente:** Gema Castillo — Universidad Tecnológica de Panamá (FISC)
- **Repositorio:** `Tokito04/sig-toyota-calidad` (`main`)
- **Duración total sugerida:** 12–15 minutos (~1 minuto por lámina + demo en vivo)
- **Distribución del equipo (6 integrantes — 2 láminas por expositor):**
  - **P1 — Carlos Echevers (Director de Tecnología — LÍDER | TI):** Láminas 1 y 2
  - **P2 — Joseph Guerrero(Directora de Calidad e Ing. de Producto | Negocio):** Láminas 3 y 4
  - **P3 — Analía Solís (Directora Financiera | Negocio):** Láminas 5 y 6
  - **P4 — Axel Karim Sáenz Juárez (Gerente de Planta / Producción | Negocio):** Láminas 7 y 8
  - **P5 — Patrick Villarroel (Ingeniero de Datos e IA | TI):** Láminas 9 y 10
  - **P6 — Ericka Atencio (Analista de BI | Negocio):** Láminas 11 y 12

---

## Lámina 1: Portada Institucional (P1 — Carlos Echevers)
- **En pantalla:** Universidad Tecnológica de Panamá, Facultad de Ingeniería de Sistemas Computacionales, *Sistemas de Información Gerencial*, título del proyecto, tabla de los 6 integrantes (`P1`–`P6`) con sus roles y áreas (`TI` / `Negocio`), profesora **Gema Castillo** y fecha **2 de diciembre de 2026**.
- **Guion (Carlos Echevers):** *"Buenos días/tardes, profesora Gema Castillo y compañeros. Nuestro equipo directivo y técnico presenta el Sistema de Información Gerencial para la priorización temprana de defectos de calidad en la industria automotriz, aplicado al caso Toyota. El objetivo es transformar registros públicos dispersos y parámetros operativos calibrados en decisiones gerenciales oportunas, trazables y gobernadas."*

## Lámina 2: Estructura de Decisión, Problema y Alcance (P1 — Carlos Echevers)
- **En pantalla:**
  - Organización equilibrada: Dirección de Tecnología (`P1`) e Ingeniería de Datos e IA (`P5`) en el área de **TI**, articulados con Calidad (`P2`), Finanzas (`P3`), Planta (`P4`) y Analítica de BI (`P6`) en el área de **Negocio**.
  - Problema: Detección tardía de desviaciones de calidad frente a señales públicas granulares inexplotadas.
  - Alcance: 5 modelos Toyota (`RAV4`, `Corolla`, `Camry`, `Prius`, `bZ4X`), años-modelo `2023–2026` (NHTSA EE. UU.).
  - Sello visible: **Prototipo académico — No es un sistema desplegado en Toyota**.
- **Guion (Carlos Echevers):** *"Cada integrante asume un rol real dentro de TI o Negocio. Partimos de una pregunta gerencial concreta: cómo priorizar qué modelo, año y componente investigar primero antes de que un problema escale. Acotamos el estudio a cinco modelos Toyota entre 2023 y 2026 usando fuentes públicas de NHTSA, dejando explícito que es un prototipo académico."*

## Lámina 3: Metodología, Fuentes de Datos y Gobierno PII (P2 — Joseph Guerrero)
- **En pantalla:**
  - Enfoque CRISP-DM y **4 tipos de fuentes distintas**: API JSON de quejas NHTSA, registros tabulares de recalls, reportes documentales oficiales **PDF Part 573** (`24V911` y `25V059`) y archivos CSV operativos.
  - Reglas de calidad y privacidad: Exclusión de narrativas con posible información personal (PII), preservación íntegra de nombres oficiales de componentes sin dividir por comas (`SERVICE BRAKES, HYDRAULIC`) y regla `DQ-FECHA-01` (fechas anómalas `1969-12-31` convertidas en `NULL` analítico).
- **Guion (Joseph Guerrero):** *"Desde la Dirección de Calidad definimos la taxonomía y las reglas de limpieza. Integramos cuatro formatos distintos —JSON, tabular, PDF Part 573 y CSV— aplicando filtros estrictos para eliminar datos personales y corregir anomalías de fecha como el registro Unix epoch 1969-12-31, preservando cada caso como nulo analítico sin perder información."*

## Lámina 4: Hallazgos de Calidad y Severidad por Modelo y Componente (P2 — Joseph Guerrero)
- **En pantalla:**
  - Muestra consolidada en el tablero: **`847` quejas**, **`16` campañas únicas**, **`38` asociaciones vehículo-campaña** y **`5` modelos**.
  - Concentración por modelo: `RAV4` lidera con **448 quejas (52,9 %)**, seguido de `Corolla` (**175**), `Camry` (**122**), `Prius` (**65**) y `bZ4X` (**37**).
  - Índice de severidad clínica/técnica (choques, incendios, lesiones y fallecimientos) y preservación de celdas `BLANK` (ej. `Camry 2025`).
- **Guion (Joseph Guerrero):** *"Al analizar la muestra consolidada de 847 quejas, observamos que RAV4 concentra más de la mitad de los reportes, seguido por Corolla. Nuestro índice de severidad pondera eventos críticos como incendio o choque para priorizar qué subsistema escala primero al comité de calidad, evitando imputar ceros falsos donde no hay registros, como ocurre en Camry 2025."*

## Lámina 5: Modelado de Exposición Económica y COPQ (P3 — Analía Solís)
- **En pantalla:**
  - Indicador **Costo de Mala Calidad (COPQ)**: Estimación de garantía, retrabajo y exposición financiera por campaña.
  - **300 escenarios financieros calibrados** en la capa Gold y visualizados en la **Página 06 (`06 | Exposición económica`)**.
  - Advertencia explícita: **Datos sintéticos / estimados — No representan estados financieros reales de Toyota**.
- **Guion (Analía Solís):** *"Desde la Dirección Financiera traducimos las alertas técnicas en impacto económico mediante el Costo de Mala Calidad o COPQ. Como los costos internos de Toyota son confidenciales, calibramos 300 escenarios sintéticos que permiten comparar el costo de investigar tempranamente frente al costo de una campaña tardía, declarando siempre su carácter simulado."*

## Lámina 6: Matriz de Riesgos y Cautelas de Interpretación (P3 — Analía Solís)
- **En pantalla:**
  - Los 4 riesgos clave mitigados:
    1. Confundir quejas de consumidores con defectos confirmados.
    2. Inflar métricas en fallas multicomponente (mitigado con tablas puente).
    3. Interpretar escenarios COPQ sintéticos como pasivos contables reales.
    4. Asumir causalidad directa entre quejas previas y recalls (el tiempo de detección es una *proxy* analítica).
- **Guion (Analía Solís):** *"Toda decisión gerencial basada en datos conlleva riesgos de interpretación. Por eso incorporamos advertencias explícitas en el informe y en el tablero: las quejas públicas son señales tempranas, no dictámenes técnicos; el vínculo con recalls es una proxy de priorización; y los escenarios financieros sirven para asignar presupuestos de investigación preventiva."*

## Lámina 7: Cortes de Datos y Métricas Operativas de Planta (P4 — Axel Sáenz)
- **En pantalla:**
  - Separación rigurosa de los **3 cortes de datos** (nunca se suman entre sí):
    - Lote inicial de ingesta API: `200` quejas y `38` recalls (`21/21` pruebas aprobadas).
    - Muestra consolidada en Power BI: **`847` quejas**, **`16` campañas únicas** y **`38` asociaciones**.
    - Paquete analítico ampliado en Supabase: `3.197` quejas, `25` campañas, `827` segmentos de producción EWR y `1.050` snapshots.
  - Distribución por año-modelo en la muestra: `2023` (**345**), `2024` (**349**) y `2025` (**153**).
- **Guion:** *"Desde Producción y Planta contextualizamos las señales frente a ventanas de manufactura y volumen de exposición. Es fundamental distinguir nuestros tres cortes de datos: 200 registros en el lote inicial de ingesta, 847 quejas consolidadas en el tablero ejecutivo y 3.197 registros en la base ampliada, concentrándose la mayor actividad en los años-modelo 2023 y 2024."*

## Lámina 8: Tasas Normalizadas, Supervivencia y Tiempo de Detección (P4 — Axel Sáenz)
- **En pantalla:**
  - **Quejas por 10.000 unidades (KPI híbrido):** Numerador real NHTSA dividido entre parque activo estimado con curvas de supervivencia (`Página 05`).
  - **Tiempo de detección (Proxy):** Días transcurridos entre la primera queja coincidente y el reporte oficial de retiro (`Página 03`).
- **Guion:** *"Para comparar modelos con distintos volúmenes de producción sin sesgo de tamaño, normalizamos las quejas por cada diez mil unidades estimadas de parque activo y medimos los días de anticipación entre la primera señal y el recall oficial, apoyando la focalización de auditorías en línea."*
## Lámina 9: Arquitectura Híbrida y Capa Analítica Gold (P5 — Patrick Villarroel)
- **En pantalla:**
  - Flujo técnico: `Python (Extracción/DQ-FECHA-01)` → `MongoDB Atlas (238 docs / 38 recalls sincronizados)` → `PostgreSQL/Supabase (7 migraciones SQL + tablas puente)` → `Capa Gold (16 CSV + SHA-256)`.
  - Solución al *fan-out*: Tablas puente muchos-a-muchos (3.253 enlaces multicomponente) que evitan duplicar conteos entre **16 campañas únicas** y **38 asociaciones**.
- **Guion (Patrick Villarroel):** *"Desde Ingeniería de Datos e IA implementamos una persistencia políglota: MongoDB Atlas conserva los documentos limpios de NHTSA y PostgreSQL en Supabase aloja el modelo dimensional con siete migraciones SQL. Mediante tablas puente resolvemos las fallas multicomponente sin inflar conteos y exportamos 16 archivos Gold verificados con hashes SHA-256."*

## Lámina 10: Orquestación con Prefect, Clasificador IA y Alertas (P5 — Patrick Villarroel)
- **En pantalla:**
  - Orquestación declarativa en `flows/pipeline_semanal.py` con preflight automático de contratos y validación CI/CD (`21/21` pruebas unitarias en `pytest`).
  - Módulo de clasificación asistida (`src/genai/`): Baseline determinista auditado, regla de abstención (`OTRO`) y adaptador desacoplado listo para proveedor GenAI.
  - Ejecución controlada sobre Gold congelado: **26 tickets de alerta generados** (**14 prioridad ALTA**, **12 prioridad MEDIA**).
- **Guion (Patrick Villarroel):** *"Además de la tubería de datos, desarrollamos el módulo de clasificación asistida con baseline determinista auditado y adaptador desacoplado para GenAI, orquestado en Prefect. En nuestra corrida sobre el release Gold congelado, el motor de reglas emitió 26 tickets priorizados —14 de prioridad alta y 12 media— respaldados por integración continua en GitHub Actions."*

## Lámina 11: Tablero Gerencial Power BI (7 Páginas) y Demo en Vivo (P6 — Ericka Atencio)
- **En pantalla:** *(Captura de `01 | Resumen ejecutivo` y transición en vivo a `powerbi/SIG-TOYOTA.pbix`)*
  - Arquitectura de **7 páginas**:
    1. `01 | Resumen ejecutivo` (847 quejas, 16 campañas, 38 asociaciones, 5 modelos)
    2. `02 | Quejas y componentes`
    3. `03 | Recalls y detección`
    4. `04 | Producción EWR`
    5. `05 | Tasas y supervivencia`
    6. `06 | Exposición económica`
    7. `07 | Calidad y cobertura`
  - Secuencia de demo (2 min): Filtrar `RAV4` en Página 01 → revisar componentes críticos en Página 02 → mostrar escenarios COPQ y advertencias en Página 06.
- **Guion (Ericka Atencio):** *"Desde Analítica de BI en el área de Negocio consolidamos toda la información en el archivo SIG-TOYOTA.pbix, estructurado en siete páginas especializadas y reconciliado contra la capa Gold. En la demostración en vivo vemos cómo al filtrar por modelo o año-modelo se actualizan dinámicamente los KPIs sin duplicar campañas, conectando el análisis técnico con la exposición económica."*

## Lámina 12: Limitaciones, Conclusiones y Cierre (P6 — Ericka Atencio)
- **En pantalla:**
  - **Limitaciones declaradas:** Muestra acotada a 5 modelos (2023–2026); quejas no son defectos confirmados; variables operativas sintéticas; clasificador en baseline determinista (API GenAI externa y daemon `--serve` continuo proyectados a futuro).
  - **Conclusión:** Solución SIG completa, auditable y validada al 100 % (`P1`–`P6`) que demuestra cómo priorizar investigaciones de calidad automotriz con rigor técnico y claridad ejecutiva.
- **Guion (Ericka Atencio):** *"Finalmente, declaramos con transparencia las limitaciones del alcance académico: muestra acotada de NHTSA, parámetros sintéticos calibrados y clasificación determinista reproducible. En conclusión, entregamos un SIG funcional, gobernable y visualmente claro que respalda la toma de decisiones gerenciales en calidad automotriz. Muchas gracias; quedamos atentos a sus preguntas."*
