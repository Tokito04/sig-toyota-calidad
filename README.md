# SIG para la priorización temprana de defectos de calidad — Caso Toyota

> **Proyecto académico** de la Universidad Tecnológica de Panamá (Sistemas de Información Gerencial). No es un sistema oficial de Toyota ni utiliza datos operativos privados de la empresa.
>
> **Estado:** esta versión incluye el pipeline E2, contratos P1/C1/C2 y la implementación E3 de PostgreSQL/Supabase y Gold. E1/Prefect, GenAI, alertas y aceptación E4 requieren validación conjunta. Consultar PR #1, #2 y #3 para el estado de integración. Los datos reales, paquetes Gold y secretos permanecen fuera de Git.

## Problema y decisión gerencial

La consolidación tardía de señales de posibles defectos puede retrasar la decisión sobre qué componente, modelo o lote investigar primero. El SIG propuesto busca integrar quejas y recalls públicos con datos operativos **sintéticos**, clasificar narrativas, calcular indicadores y presentar evidencia en Power BI. La relación entre una queja y un recall se trata como **proxy**, nunca como prueba de causalidad.

## Stack y arquitectura (alcance académico)

- **Fuentes**: NHTSA Recalls y Complaints; NHTSA Investigations, EPA/fueleconomy.gov y documentos MLIT como fuentes complementarias; datos sintéticos de planta.
- **Extracción y proceso**: Python; orquestación semanal planteada con Prefect.
- **Almacenamiento**: MongoDB Atlas para documentos y PostgreSQL para hechos/dimensiones/KPI.
- **Enriquecimiento**: clasificador de texto con IA generativa, línea base determinista y validación humana.
- **Salida**: capa Gold consumida desde Power BI; alertas y memo ejecutivo.

## Arquitectura general

```mermaid
flowchart TD
    A[NHTSA / EPA / MLIT / datos sintéticos] --> B[Extracción Python + Prefect]
    B --> C[Zona raw bajo controles de acceso]
    C --> D[Limpieza: calidad, duplicados, PII]
    D --> E[Transformación y taxonomía]
    E --> F[Enriquecimiento IA con revisión]
    F --> G[PostgreSQL y MongoDB según contratos]
    G --> H[Capa Gold]
    H --> I[Power BI y alertas]
```

> Diagrama conceptual del documento de propuesta. El orden físico de almacenamiento y los controles de PII deben revisarse antes de implementar la zona raw en la nube.

## Estructura

```text
.
├── docs/
│   ├── adr/                 # decisiones técnicas y sus razones (GOB-02)
│   ├── contratos/           # contrato C3 de Gold (DAT-03)
│   ├── gestion/             # responsables, evidencia y checklist
│   ├── gobierno/            # política de datos, PII y licencias (GOB-03)
│   ├── informe/             # borradores académicos
│   └── presentacion/        # guion preliminar
├── contracts/              # definiciones legibles por máquina de interfaces
├── src/                    # código a integrar desde P5 / P6 / P4
│   ├── contracts/
│   ├── extract/
│   ├── synthetic/
│   ├── clean/
│   ├── transform/
│   └── genai/
├── flows/                  # orquestación Prefect (P5)
├── sql/                    # KPI y vistas (P5)
├── powerbi/                # reportes y modelos (P6)
├── tests/                  # evidencias de pruebas
└── data/                   # SOLO ejemplos sintéticos o anonimizados
```

## Responsabilidades (según documento del proyecto)

- **P1 (líder TI)**: repositorio y gobierno, ADR, contrato de Gold, marco teórico, trazabilidad, presentación y conclusiones.
- **P2**: problema, fuentes primarias, taxonomía y etiquetado.
- **P3**: COPQ, análisis y riesgos de decisión.
- **P4**: generador sintético.
- **P5**: extracción, bases de datos, pipeline y Gold.
- **P6**: clasificador GenAI y dashboard.

## Qué incorporar desde otros miembros

**No reemplazar los archivos existentes de los demás con plantillas vacías.** P5 debe aportar `src/contracts/schema.sql`, `sql/kpis.sql`, extractor NHTSA y flujo Prefect conforme se validen. P4 aporta el generador sintético y manifest. P6 aporta el clasificador y los artefactos de Power BI. La integración se hace por PR con evidencia de ejecución.

## Inicio original del repositorio (referencia histórica)

1. Revisar el contenido y decidir con el equipo una licencia para **código propio** (véase `LICENSE.propuesta`). Las licencias de datos de terceros se documentan por separado.
2. Crear un repositorio vacío de GitHub, preferiblemente **privado** mientras se revisa qué se puede publicar.
3. Desde la carpeta descomprimida, ejecutar:

```bash
git init
git add .
git commit -m "chore: estructura inicial P1 y documentos de arquitectura"
git branch -M main
git remote add origin https://github.com/USUARIO/REPOSITORIO.git
git push -u origin main
```

Reemplazar `USUARIO/REPOSITORIO` por la ruta real. **Referencia histórica:** el repositorio remoto ya existe. No repetir git init ni agregar datos locales; clonar el repositorio existente.

## Seguridad mínima

Nunca confirmar al repositorio secretos, `.env`, dumps, narrativas originales con datos personales ni datasets sin condiciones de uso verificadas. Guardar evidencia de toda ejecución de pipeline, KPI y demo. Consulte `docs/gobierno/politica_datos.md`.

## Validación documental

Ejecute `python scripts/verificar_kit.py` para validar que este kit contiene documentos y archivos JSON bien formados. **No prueba extracción, bases de datos, orquestación ni Power BI.**

## Estado

Los archivos de este kit son **borradores/propuestas de P1**, no evidencia de que los entregables GOB-01, GOB-02, GOB-03 o DAT-03 estén concluidos. Véase `docs/gestion/seguimiento_p1.md` para aprobaciones y dependencias.

## Integración E2/P1/E3 — 26/11/2026
- E2: [guía](docs/gestion/E2_GUIA_EJECUCION.md) y [API](docs/fuentes/E2_fuente_api_nhtsa.md). 200 quejas y 38 asociaciones en el MVP v3; E3 documenta v4 ampliado de 3197 quejas, 56 asociaciones y 25 campañas. Datos no incluidos.
- P1: C1 y C2 congelados en src/contracts/schema.sql y sql/kpis.sql; el generador histórico P4 es fixture sintético, no parque observado.
- E3: [manual operativo](docs/gestion/E3_MANUAL_OPERATIVO.md), [acta](docs/gestion/E3_ACTA_CIERRE.md), [contrato E1/E3](docs/contratos/E1_E3_PIPELINE.md) y [Gold E3/E4](docs/contratos/E3_E4_GOLD_EXTENSION_1.md). Reproducción Supabase con destino autorizado y TLS; preflight sin escrituras por defecto. Gold ampliado de 16 CSV separado de C3. No ejecutar cargas reales como prueba de integración.
- Instalar dependencias conjuntas: `python -m pip install -r requirements-e2.txt -r requirements-e3.txt`; CI usa PostgreSQL desechable, sin credenciales reales. No usar la base analítica para pruebas.
- E1 (rama `feat/orquestacion-ia`): flow Prefect semanal ([contrato](docs/contratos/E1_PIPELINE_SEMANAL.md)), clasificador asistido GenAI/baseline agnóstico al proveedor ([contrato](docs/contratos/E1_GENAI_CLASIFICADOR.md)) y alertas por umbral sobre Gold verificado ([contrato](docs/contratos/E1_ALERTAS.md)). Primera ejecución real en modo seguro: E2 completo, E3 sin entradas locales ([evidencia](ops/evidencias/E1_E2E_2026-11-26.md)). GenAI no ejecutado con un modelo real; umbrales y categorías provisionales. Instalar además `requirements-e1.txt`.
- Revisar el workflow .github/workflows/e3-ci.yml para la suite conjunta. El resultado de CI no demuestra despliegue integral, aprobación de E1/E4, ni verificación independiente de Atlas/Supabase.
