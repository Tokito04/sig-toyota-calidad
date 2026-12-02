# Informe de entrega del proyecto
## Sistema de Información Gerencial para la priorización temprana de defectos de calidad — Caso Toyota

**Universidad:** Universidad Tecnológica de Panamá  
**Facultad:** [Completar]  
**Carrera:** [Completar]  
**Asignatura:** Sistemas de Información Gerencial  
**Docente:** [Completar]  
**Integrantes:** [Nombres completos según registro académico]  
**Fecha de entrega:** [Completar]  
**Versión del documento:** Borrador 0.2 — 2 de diciembre de 2026

> **Estado del documento.** Este es el primer borrador de trabajo. Los campos entre corchetes requieren confirmación del equipo. El archivo PBIX de E4 ya está incorporado al repositorio. La descripción funcional detallada (páginas, medidas, relaciones, refresh y capturas) queda sujeta a inspección y validación del tablero. No se presentan como terminados componentes que aún están en desarrollo.

---

## Resumen ejecutivo

El proyecto desarrolla un Sistema de Información Gerencial (SIG) académico orientado a apoyar la priorización temprana de investigaciones sobre posibles defectos de calidad en vehículos Toyota comercializados en Estados Unidos. La propuesta integra fuentes públicas de seguridad vehicular, datos operativos sintéticos, procesos de extracción y transformación, almacenamiento documental y relacional, indicadores analíticos, automatización y una capa de visualización prevista en Power BI.

El sistema utiliza información pública de quejas y campañas de retiro (*recalls*) de la National Highway Traffic Safety Administration (NHTSA). Estos registros se complementan con documentos oficiales de campañas y conjuntos sintéticos que permiten ilustrar dimensiones operativas que no están disponibles públicamente, como producción, retrabajo y escenarios de costos. Los datos sintéticos se identifican como tales y no representan registros internos de Toyota.

La solución implementa un flujo de ingesta y saneamiento con Python, almacenamiento documental en MongoDB Atlas, un modelo relacional en PostgreSQL/Supabase, vistas e indicadores SQL, una capa de datos Gold y un flujo de orquestación con Prefect. Se incorporaron mecanismos de control de calidad, revisión de privacidad, trazabilidad y advertencias para evitar interpretaciones causales o financieras que los datos no permiten sostener.

Al corte de este borrador, los componentes P1, E2, E3 y E1 están integrados en la rama principal del repositorio. La ejecución de E1 se comprobó en modo seguro y produjo 26 tickets de alerta sobre un release Gold existente: 14 de prioridad alta y 12 de prioridad media. El uso de un proveedor GenAI real, la programación persistente del flujo y las escrituras operativas autorizadas no se han demostrado. El archivo `powerbi/SIG-TOYOTA.pbix` fue incorporado a `main` mediante el commit `5600f2b` del 2 de diciembre de 2026. La entrega del artefacto está confirmada; la aceptación funcional requiere comprobar páginas, medidas DAX, relaciones, refresh y consistencia con el contrato Gold.

**Palabras clave:** sistema de información gerencial, calidad automotriz, NHTSA, integración de datos, ETL, PostgreSQL, MongoDB Atlas, Prefect, Power BI, análisis de quejas y recalls.

## 1. Introducción

La gestión de calidad en la industria automotriz requiere consolidar información procedente de distintas etapas y fuentes para identificar señales que ameriten análisis. Las quejas de consumidores, las campañas de retiro y los indicadores operativos pueden describir aspectos diferentes de un problema; sin embargo, su análisis separado dificulta construir una visión integrada para la toma de decisiones.

Este proyecto propone un SIG académico que organiza y transforma información pública y datos sintéticos para apoyar la priorización de posibles investigaciones de calidad en vehículos Toyota del mercado estadounidense. El sistema no determina de manera automática que un vehículo tenga un defecto, no reemplaza una investigación de ingeniería y no constituye una herramienta oficial de Toyota. Su propósito es demostrar cómo una arquitectura de datos, controles de calidad y mecanismos analíticos pueden ayudar a ordenar señales y comunicar sus limitaciones.

El desarrollo se organiza en componentes de ingesta, transformación, almacenamiento, analítica, automatización y visualización. La documentación distingue entre resultados comprobados, resultados comunicados por los responsables de cada componente, supuestos y funcionalidades pendientes.

## 2. Planteamiento del problema

La información pública relacionada con quejas y campañas de retiro se publica en estructuras y formatos distintos. Además, los datos operativos que permitirían contextualizar la magnitud de un problema —por ejemplo, producción, parque activo, reclamaciones de garantía o costos de retrabajo— no están disponibles en este proyecto como registros internos verificables de Toyota.

Esta separación genera un reto de gestión: un responsable necesita consultar información heterogénea, evaluar su calidad, reconocer patrones y priorizar qué modelo, año o componente merece una revisión adicional, sin confundir una señal pública con una confirmación técnica de defecto.

El proyecto aborda el problema desde la integración y presentación de información. No pretende demostrar causalidad entre una queja y un recall ni estimar la incidencia real de defectos en toda la población de vehículos.

### 2.1 Pregunta orientadora

¿Cómo puede un Sistema de Información Gerencial integrar información pública de seguridad vehicular y datos operativos sintéticos para apoyar la priorización temprana y trazable de posibles problemas de calidad en vehículos Toyota?

### 2.2 Justificación

La solución permite demostrar el valor de integrar fuentes heterogéneas, aplicar controles de calidad y privacidad, almacenar datos en tecnologías complementarias y generar indicadores para apoyar decisiones. También permite hacer explícita la diferencia entre evidencia pública, datos sintéticos y estimaciones, condición necesaria para evitar conclusiones engañosas.

La selección del mercado estadounidense responde a la disponibilidad de información pública de la NHTSA con alcance y documentación definidos. El caso no se generaliza automáticamente a la operación de Toyota en Panamá ni a las plantas de la empresa.

## 3. Objetivos

### 3.1 Objetivo general

Diseñar e implementar un Sistema de Información Gerencial académico que integre datos públicos de seguridad vehicular y datos operativos sintéticos, los procese mediante un flujo trazable y genere indicadores y alertas que apoyen la priorización temprana de posibles problemas de calidad en vehículos Toyota del mercado estadounidense.

### 3.2 Objetivos específicos

1. Identificar y documentar fuentes de información pública y conjuntos sintéticos pertinentes para el análisis de calidad automotriz.
2. Desarrollar procesos de extracción, limpieza, normalización y control de calidad para datos estructurados y documentales.
3. Almacenar la información mediante tecnologías documental y relacional, conservando identificadores y procedencia.
4. Construir un modelo analítico y vistas SQL que permitan consultar quejas, recalls, componentes y métricas complementarias.
5. Implementar un flujo de orquestación y mecanismos de alerta con controles de ejecución y revisión.
6. Preparar una capa de datos Gold para su consumo por una herramienta de inteligencia de negocios.
7. Evaluar los resultados y documentar las limitaciones, supuestos y riesgos de interpretación.

> **Nota de validación:** confirmar estos objetivos con la propuesta académica aprobada para asegurar que la redacción no altere los objetivos originalmente entregados.

## 4. Alcance y delimitaciones

### 4.1 Alcance funcional

El alcance implementado comprende:

- Consulta de quejas y recalls públicos de NHTSA para modelos Toyota seleccionados y años-modelo 2023–2026.
- Procesamiento de datos JSON provenientes de API, archivos CSV y documentos PDF oficiales.
- Limpieza, deduplicación, validación de campos y revisión de privacidad.
- Persistencia documental en MongoDB Atlas y modelado analítico relacional en PostgreSQL/Supabase.
- Construcción de vistas e indicadores SQL y exportación de datasets Gold.
- Orquestación con Prefect, ejecución segura de etapas y generación de tickets de alerta.
- Archivo PBIX de Power BI incorporado al repositorio; validación funcional y documentación de detalle pendientes.

### 4.2 Delimitaciones

- El caso se limita al estudio académico de vehículos Toyota en Estados Unidos.
- Las quejas de NHTSA son reportes públicos de consumidores; no constituyen por sí solas defectos confirmados.
- La coincidencia entre quejas y recalls por modelo, año o categoría es una aproximación analítica (*proxy*), no una relación causal.
- Los datos de producción, supervivencia, parque, garantía, retrabajo y escenarios financieros son sintéticos o estimados cuando así lo indica su contrato. No son registros internos de Toyota.
- El lote inicial E2 y los datasets analíticos ampliados de E3 tienen alcances distintos; sus conteos no deben sumarse ni compararse como si fueran la misma extracción.
- El proyecto no contempla un despliegue productivo en Toyota, integración con sistemas internos empresariales ni notificaciones externas complejas.
- El archivo PBIX está versionado en el repositorio; la validación funcional y la evidencia de uso siguen pendientes.

## 5. Marco conceptual

### 5.1 Sistemas de Información Gerencial

Un SIG integra personas, procesos, datos y tecnologías para convertir información operativa en elementos útiles para la planificación, el control y la toma de decisiones. En este proyecto, la función gerencial consiste en organizar señales de calidad y facilitar la priorización de investigaciones, no en sustituir el criterio técnico.

### 5.2 Integración y calidad de datos

La integración de datos requiere normalizar estructuras, validar tipos, preservar identificadores y registrar la procedencia. La calidad se aborda mediante controles de completitud, consistencia, duplicados, validez de fechas y trazabilidad. Los valores desconocidos deben conservarse como desconocidos cuando no exista evidencia para imputarlos.

### 5.3 ETL/ELT y almacenamiento

El proceso contempla extracción desde fuentes, saneamiento y transformación, almacenamiento documental y relacional, y generación de datasets preparados para análisis. MongoDB Atlas se utiliza para documentos; PostgreSQL/Supabase aloja el modelo relacional y la capa analítica.

### 5.4 Indicadores y apoyo a decisiones

Los indicadores resumen dimensiones relevantes, pero su interpretación depende de la calidad y naturaleza de sus numeradores, denominadores y supuestos. Por ello, el sistema identifica métricas reales, híbridas y sintéticas, y evita sumar medidas no aditivas o duplicar campañas al relacionar hechos con múltiples componentes.

### 5.5 Automatización e inteligencia artificial

Prefect permite organizar tareas, registrar ejecuciones y manejar fallos. El repositorio incluye un baseline determinista y una integración desacoplada para clasificación asistida por GenAI. La existencia del código no equivale a una evaluación de un proveedor real: esa ejecución y la evaluación humana de sus resultados siguen pendientes.

### 5.6 Inteligencia de negocios

Power BI es la capa de visualización prevista para explorar indicadores, filtrar resultados y comunicar advertencias. El archivo `powerbi/SIG-TOYOTA.pbix` ya está incorporado a `main` (commit `5600f2b`, 02/12/2026). La descripción definitiva de páginas, relaciones, medidas DAX y controles debe completarse tras inspeccionar el archivo y validar su conexión/refresh con un único release Gold.

> **Pendiente bibliográfico:** incorporar citas académicas y documentación oficial verificadas para los conceptos de SIG, ETL, calidad de datos, BI y automatización. No completar esta sección con referencias no consultadas.

## 6. Fuentes de datos

### 6.1 NHTSA — quejas y recalls

La fuente principal es la NHTSA, organismo del Departamento de Transporte de Estados Unidos. Se consultan endpoints públicos para quejas por vehículo y recalls por vehículo, además de consultas puntuales de campañas cuando se requieren cantidades potenciales afectadas.

El alcance de la extracción E2 incluyó Toyota Corolla, Camry, RAV4, Prius y bZ4X, para años-modelo 2023 a 2026. El límite configurado por tipo y el presupuesto de consultas hacen que el lote sea una muestra operativa del proyecto, no un censo exhaustivo de todos los registros disponibles.

### 6.2 Documentos PDF de campañas

Se procesaron dos documentos oficiales de campañas bajo el formato de reportes de defectos de NHTSA (Part 573). La evidencia E2 registra nueve entradas de vehículos asociadas a esos documentos. Los totales de unidades potencialmente afectadas corresponden al alcance de campaña y no deben atribuirse individualmente a cada modelo cuando el documento agrupa varios vehículos.

### 6.3 Datos sintéticos

Los datos sintéticos permiten ilustrar variables que no se obtienen de las fuentes públicas, como producción, segmentos operativos, supervivencia y escenarios financieros. Deben identificarse en tablas, visualizaciones y conclusiones. No se pueden presentar como observaciones reales de Toyota.

### 6.4 Resumen de naturaleza de datos

| Conjunto | Naturaleza | Uso |
|---|---|---|
| Quejas NHTSA | Público, reportado por consumidores | Señales de problemas comunicados |
| Recalls NHTSA | Público, campañas oficiales | Contexto de acciones de retiro |
| PDF de campañas | Documental oficial | Contraste de campañas y vehículos |
| Producción / EWR | Sintético o proxy | Contexto operativo ilustrativo |
| Parque / supervivencia | Sintético o estimado | Denominadores y escenarios condicionados |
| Garantía / retrabajo / finanzas | Sintético o escenario | Ejercicios de costo y priorización |

## 7. Metodología de desarrollo

El trabajo se organizó en componentes operativos:

1. **Definición de alcance y contratos:** delimitación de fuentes, modelos, años y formatos; definición de interfaces entre ingesta, base de datos, analítica y visualización.
2. **Extracción:** consultas a la API pública de NHTSA y procesamiento de archivos documentales.
3. **Limpieza y control:** validación de campos, normalización de fechas, deduplicación, revisión de privacidad y conservación de valores originales relevantes.
4. **Almacenamiento:** persistencia de documentos saneados en MongoDB Atlas y construcción del modelo relacional en PostgreSQL/Supabase.
5. **Transformación analítica:** migraciones, dimensiones, hechos, asociaciones de componentes, vistas KPI y datasets Gold.
6. **Orquestación y alertas:** coordinación de etapas con Prefect, preflight de dependencias y generación de tickets de alerta.
7. **Visualización:** incorporación del archivo PBIX por E4; pendiente la revisión funcional, evidencia de refresh y aceptación final.
8. **Pruebas y documentación:** pruebas automatizadas, revisión de contratos, evidencia de ejecución y registro de limitaciones.

## 8. Arquitectura de la solución

La arquitectura combina componentes especializados:

| Capa | Tecnología / componente | Responsabilidad |
|---|---|---|
| Fuentes | NHTSA API, PDF oficiales, CSV sintéticos | Proveer datos heterogéneos |
| Extracción y limpieza | Python | Consultar, validar, sanear y exportar |
| Orquestación | Prefect | Coordinar tareas y registrar ejecuciones |
| Almacenamiento documental | MongoDB Atlas | Persistir documentos saneados |
| Almacenamiento analítico | PostgreSQL / Supabase | Mantener dimensiones, hechos, asociaciones y vistas |
| Capa de consumo | Gold CSV + manifest | Entregar datasets tipados, trazables y verificables |
| Automatización | Módulo de alertas | Crear tickets según reglas configuradas |
| Visualización | Power BI (`powerbi/SIG-TOYOTA.pbix`) | Explorar indicadores y apoyar la interpretación; aceptación funcional pendiente |

### 8.1 Modelo de datos

El modelo relacional contempla dimensiones de vehículo, componente, fecha y planta, junto con hechos de quejas, recalls, retrabajo, garantía y parque, además de parámetros de costos. Las tablas de retrabajo, garantía, parque y costos se identifican como sintéticas o supuestos cuando corresponde.

La asociación de múltiples componentes requiere tablas puente o estructuras equivalentes para no duplicar quejas, campañas, unidades potenciales ni indicadores de severidad. El diseño conserva la información original y separa las claves técnicas de las categorías normalizadas.

### 8.2 Flujo de procesamiento

La secuencia general es:

**Fuentes → extracción → saneamiento y controles → almacenamiento → transformación SQL → Gold → alertas y Power BI.**

El flujo Prefect implementado opera por defecto en modo seguro. La corrida documentada utilizó Mongo en modo *dry-run* y un preflight de E3 sobre un paquete v4 congelado. No se debe describir esa ejecución como una carga semanal productiva de extremo a extremo.

## 9. Implementación y resultados

### 9.1 Ingesta E2

La evidencia del lote inicial registra 200 quejas y 38 asociaciones de recall. Se procesaron dos documentos PDF oficiales y se identificaron nueve entradas de vehículos. Se revisaron 14 valores distintos de componentes de recall recuperados. El alcance está limitado por los parámetros de consulta y no constituye una muestra estadísticamente representativa.

La carga/actualización de MongoDB Atlas fue confirmada por el operador del proyecto. La documentación final deberá adjuntar una evidencia saneada de consulta o conteo, sin publicar credenciales, URI ni narrativas personales.

### 9.2 Procesamiento E3 y capa Gold

El informe técnico de E3 registra un paquete ampliado de 3.197 quejas, 56 asociaciones de recall y 25 campañas. También documenta 827 segmentos EWR, 1.050 snapshots, 56 parámetros de supervivencia, 3.253 registros multicomponente, 4.456 enlaces de quejas y 56 enlaces de recall. La extensión financiera contiene 300 filas distribuidas en escenarios; son escenarios, no costos reales observados.

E3 implementó siete migraciones y una exportación Gold extendida de 16 CSV con manifiesto. La reproducción de los 16 datasets en Supabase fue reportada como equivalente por el operador E3; esta afirmación debe citarse como evidencia del equipo y no como auditoría independiente realizada para este informe.

### 9.3 Indicadores analíticos

El repositorio define, entre otras, las siguientes vistas:

- **Tiempo de detección:** diferencia temporal entre la primera queja coincidente y la fecha de reporte del recall. La coincidencia por modelo, año y categoría es una proxy y no demuestra causalidad.
- **Quejas por 10.000 unidades:** combina un numerador de quejas públicas con un denominador sintético; no debe presentarse como tasa poblacional observada.
- **Índice de severidad:** aplica ponderaciones declaradas a variables como incendio, choque, lesiones y fallecimientos. Las ponderaciones deben explicarse como una regla de priorización, no como escala oficial de NHTSA.
- **Costo de mala calidad (COPQ):** integra escenarios y costos sintéticos/estimados. No equivale al COPQ real de Toyota.

Las relaciones multicomponente pueden producir duplicaciones si se agregan directamente medidas de hechos. Las campañas con varios modelos o componentes requieren respetar el nivel de agregación y no repartir arbitrariamente las unidades afectadas.

### 9.4 Orquestación y alertas E1

El flow Prefect fue integrado en main y se documentó una corrida segura. Sobre un release Gold existente se generaron 26 tickets: 14 de prioridad ALTA y 12 de prioridad MEDIA. Los umbrales utilizados son provisionales y requieren calibración con los responsables metodológicos. No se ejecutó un proveedor GenAI real ni se completó la evaluación humana prevista de una muestra de 150 quejas.

### 9.5 Tablero Power BI — sección pendiente de E4

**Estado al 1 de diciembre de 2026: en desarrollo; archivo PBIX aún no incorporado al repositorio.**

La planificación contempla tres áreas de análisis:

1. Visión ejecutiva de señales e indicadores disponibles.
2. Análisis de quejas, severidad, modelos y componentes.
3. Análisis de costos, retrabajo y priorización, con advertencias sobre datos sintéticos y escenarios.

Para completar esta sección se debe inspeccionar el PBIX, documentar las páginas efectivamente implementadas (sin asumir que coinciden con la planificación), revisar el modelo de relaciones y las medidas DAX, comprobar el refresh de un único release Gold y obtener capturas o evidencia de navegación. Hasta completar estas pruebas no se declara el tablero funcionalmente aceptado.

## 10. Pruebas y validación

La rama principal del repositorio integra P1, E2, E3 y E1. Los workflows E1 CI y E3 CI asociados al HEAD integrado finalizaron con éxito según los registros de GitHub Actions:

- E1 CI: https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507115
- E3 CI: https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507058

El workflow E3 incluye las suites conjuntas E2/P4/E3. No se asigna aquí un conteo global de pruebas al HEAD actual porque los registros consultados confirman el resultado de los jobs, pero no se ha consolidado el conteo exacto de pruebas para ambos workflows en esta versión del informe.

La validación debe separarse en cuatro niveles: pruebas automatizadas de código; ejecución local de componentes; validación de infraestructura/servicios externos por el operador; y aceptación funcional del usuario final. Un resultado exitoso de CI no demuestra por sí solo que Power BI esté terminado ni que el sistema esté desplegado en producción.

## 11. Seguridad, privacidad y gobierno de datos

El proyecto aplica el principio de no publicar secretos ni datos personales. No deben incorporarse al repositorio archivos .env, cadenas de conexión, dumps, narrativas originales no saneadas ni paquetes Gold que contengan datos que no deban hacerse públicos.

Las narrativas de quejas pueden contener información personal o sensible. El flujo de E2 excluye narrativas por defecto y la ejecución GenAI real requiere una puerta de revisión de privacidad y autorización del proveedor. Los archivos de datos operativos se transfieren mediante canales privados y se verifican con sus manifiestos y hashes.

La existencia de un hash permite comprobar integridad del archivo, pero no certifica por sí sola la autenticidad de la fuente ni la exactitud semántica del contenido.

## 12. Limitaciones y riesgos

1. **Representatividad:** el lote NHTSA está limitado por modelos, años y presupuesto de consultas; no representa todos los vehículos ni todas las quejas.
2. **Naturaleza de las quejas:** un reporte de consumidor no confirma un defecto.
3. **Causalidad:** la coincidencia entre quejas y recalls es una proxy.
4. **Datos sintéticos:** producción, parque, garantía, retrabajo y costos no son datos internos observados de Toyota.
5. **Denominadores:** las tasas que utilizan denominadores sintéticos o incompletos deben etiquetarse y no interpretarse como incidencia poblacional.
6. **Datos faltantes y clasificación:** E3 documenta quejas clasificadas como OTRO, detecciones sin pareja, tasas legacy sin denominador y casos multicomponente que requieren tratamiento o explicación.
7. **IA:** la implementación de integración GenAI no equivale a un modelo real evaluado; faltan ejecución autorizada, muestra etiquetada y evaluación humana.
8. **Automatización:** la corrida Prefect documentada fue segura; no demuestra operación semanal persistente ni escrituras productivas.
9. **Visualización:** el PBIX fue incorporado al repositorio, pero su contenido y funcionamiento aún deben verificarse; la aceptación está pendiente.

## 13. Conclusiones preliminares

El proyecto demuestra la viabilidad técnica de integrar información pública de seguridad vehicular y datos sintéticos en un flujo de procesamiento con almacenamiento documental y relacional, transformación analítica, capa Gold y automatización básica de alertas.

La separación explícita entre datos reales, sintéticos y proxies es un elemento central del diseño. Esta distinción evita interpretar quejas como defectos confirmados, coincidencias como relaciones causales o escenarios financieros como costos reales de Toyota.

Los componentes P1, E2, E3 y E1 se encuentran integrados en la rama principal y el archivo PBIX de E4 ya está versionado. No obstante, la validación funcional del tablero, la calibración de alertas, la evaluación de GenAI real y la demostración conjunta siguen siendo actividades necesarias para completar la aceptación del sistema.

## 14. Recomendaciones

- Inspeccionar y validar el PBIX incorporado, utilizando un único release Gold íntegro y su manifiesto; documentar páginas, medidas, refresh y capturas.
- Revisar las medidas DAX para evitar dobles conteos y conservar los valores desconocidos como BLANK cuando corresponda.
- Documentar la calibración de alertas y, si se utiliza GenAI real, evaluar sus resultados contra etiquetas humanas.
- Mantener los controles de privacidad y no exponer narrativas o credenciales.
- Presentar los indicadores sintéticos y las proxies con advertencias visibles.
- Realizar una demostración de extremo a extremo y conservar evidencias reproducibles de cada etapa.

## 15. Referencias

> Lista inicial de fuentes. Completar formato bibliográfico institucional y fecha de consulta antes de la entrega.

1. National Highway Traffic Safety Administration (NHTSA). *NHTSA Datasets and APIs*. https://www.nhtsa.gov/nhtsa-datasets-and-apis
2. National Highway Traffic Safety Administration (NHTSA). *Recalls and Complaints — API*. https://api.nhtsa.gov/
3. National Highway Traffic Safety Administration (NHTSA). *Part 573 Safety Recall Report* (documentos oficiales de campañas procesados por el proyecto). https://www.nhtsa.gov/recalls
4. Universidad Tecnológica de Panamá. [Guía, rúbrica o instrucciones de la asignatura: completar].
5. [Agregar fuentes académicas verificadas sobre Sistemas de Información Gerencial, calidad de datos, ETL/ELT, inteligencia de negocios y automatización].

## 16. Anexos pendientes

- **Anexo A:** arquitectura final y diagrama de despliegue.
- **Anexo B:** diccionario de datos y contratos de intercambio.
- **Anexo C:** evidencia saneada de ingesta y almacenamiento MongoDB Atlas.
- **Anexo D:** modelo relacional, migraciones y vistas KPI.
- **Anexo E:** manifiesto y diccionario del release Gold seleccionado.
- **Anexo F:** resultados de pruebas y evidencias de ejecución.
- **Anexo G:** tablero Power BI (`powerbi/SIG-TOYOTA.pbix` ya incorporado), capturas, medidas DAX e instructivo de actualización (validación/documentación pendiente).
- **Anexo H:** matriz de riesgos, limitaciones y decisiones metodológicas.
- **Anexo I:** guion de demostración y presentación final.

---

## Control editorial antes de entregar

- [ ] Confirmar portada: facultad, carrera, docente, integrantes, fecha y formato institucional.
- [ ] Contrastar objetivos y alcance con la propuesta académica aprobada.
- [ ] Incorporar citas dentro del texto y referencias académicas verificadas.
- [ ] Revisar los conteos contra manifiestos/evidencias finales y no mezclar el lote inicial E2 con el paquete ampliado E3.
- [ ] Revisar el PBIX ya incorporado y añadir capturas, medidas DAX, evidencia de refresh e instructivo de actualización.
- [ ] Validar con P2/P3 las definiciones, ponderaciones, supuestos y limitaciones de los indicadores.
- [ ] Añadir capturas y anexos saneados, sin credenciales ni información personal.
- [ ] Revisar ortografía, formato, numeración, índice y normas de citación solicitadas por la docente.
