# SIG para la priorización temprana de defectos de calidad — Caso Toyota

> **Proyecto académico** de la Universidad Tecnológica de Panamá (Sistemas de Información Gerencial). No es un sistema oficial de Toyota ni utiliza datos operativos privados de la empresa.
>
> **Estado de este repositorio:** estructura inicial creada para revisión; el pipeline, las consultas SQL y el dashboard **no se incluyen ni se consideran probados** en este kit.

## Problema y decisión gerencial

La consolidación tardía de señales de posibles defectos puede retrasar la decisión sobre qué componente, modelo o lote investigar primero. El SIG propuesto busca integrar quejas y recalls públicos con datos operativos **sintéticos**, clasificar narrativas, calcular indicadores y presentar evidencia en Power BI. La relación entre una queja y un recall se trata como **proxy**, nunca como prueba de causalidad.

## Stack previsto en el borrador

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

## Cómo iniciar en GitHub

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

Reemplazar `USUARIO/REPOSITORIO` por la ruta real. **Estos comandos no se han ejecutado ni se ha creado un repositorio remoto.**

## Seguridad mínima

Nunca confirmar al repositorio secretos, `.env`, dumps, narrativas originales con datos personales ni datasets sin condiciones de uso verificadas. Guardar evidencia de toda ejecución de pipeline, KPI y demo. Consulte `docs/gobierno/politica_datos.md`.

## Validación documental

Ejecute `python scripts/verificar_kit.py` para validar que este kit contiene documentos y archivos JSON bien formados. **No prueba extracción, bases de datos, orquestación ni Power BI.**

## Estado

Los archivos de este kit son **borradores/propuestas de P1**, no evidencia de que los entregables GOB-01, GOB-02, GOB-03 o DAT-03 estén concluidos. Véase `docs/gestion/seguimiento_p1.md` para aprobaciones y dependencias.
