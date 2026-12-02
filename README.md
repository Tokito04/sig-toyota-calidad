# SIG para la priorización temprana de defectos de calidad — Caso Toyota

> **Proyecto académico** de la Universidad Tecnológica de Panamá (Sistemas de Información Gerencial). No es un sistema oficial de Toyota ni utiliza datos operativos privados de la empresa.
>
> **Estado al 02/12/2026:** P1, E2, E3 y E1 están integrados en main. El archivo `powerbi/SIG-TOYOTA.pbix` fue incorporado mediante el commit `5600f2b` (2 de diciembre de 2026). La entrega del archivo está confirmada; la aceptación funcional de E4 (páginas, medidas DAX, relaciones, refresh y reconciliación con Gold) requiere revisión del contenido y evidencia. E1 continúa con limitaciones: GenAI real, programación semanal persistente y escrituras autorizadas no están demostrados. Los datos reales, paquetes Gold y secretos permanecen fuera de Git.

## Problema y decisión gerencial

La consolidación tardía de señales de posibles defectos puede retrasar la decisión sobre qué componente, modelo o lote investigar primero. El SIG propuesto busca integrar quejas y recalls públicos con datos operativos **sintéticos**, clasificar narrativas, calcular indicadores y presentar evidencia en Power BI. La relación entre una queja y un recall se trata como **proxy**, nunca como prueba de causalidad.

## Stack y arquitectura (alcance académico)

- **Fuentes**: NHTSA Recalls y Complaints; NHTSA Investigations, EPA/fueleconomy.gov y documentos MLIT como fuentes complementarias; datos sintéticos de planta.
- **Extracción y proceso**: Python; flow Prefect implementado y probado en modo seguro. La programación semanal persistente no está demostrada.
- **Almacenamiento**: MongoDB Atlas para documentos y PostgreSQL para hechos/dimensiones/KPI.
- **Enriquecimiento**: baseline determinista y clasificador asistido GenAI implementados; proveedor/modelo real y evaluación humana pendientes.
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

## Estado de integración

P1, E2, E3 y E1 están integrados en main. E2 y E3 tienen alcance de desarrollo cerrado; E1 está integrado con limitaciones de ejecución documentadas. El PBIX de E4 ya está versionado en `powerbi/SIG-TOYOTA.pbix`. El siguiente paso es revisar y documentar sus páginas, medidas DAX, relaciones, refresh con un único release Gold, capturas e instrucciones; no declarar aceptación funcional hasta completar esas comprobaciones. Consultar `docs/gestion/ESTADO_INTEGRACION_2026-12-01.md` para el estado y los pendientes detallados.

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

## Estado de integración — 02/12/2026

- **main:** 5600f2bfcee2e768c554bce65312dbf1f55d0ae0 (incorporación del PBIX). PR #1 (P1), #2 (E2), #3 (E3) y #5 (E1) fusionados; PR #4 fue una sincronización de ramas.
- **CI del HEAD E1:** E1 run [45921507115](https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507115) y E3 run [45921507058](https://github.com/Tokito04/sig-toyota-calidad/actions/runs/45921507058), ambos jobs completados con éxito. E3 CI incluye las suites E2/P4/E3.
- **E1:** segunda corrida Prefect segura completada: E2 real, Mongo dry-run, preflight E3 y 26 tickets (14 ALTA, 12 MEDIA). No se ejecutó GenAI con proveedor real, programación persistente --serve ni escrituras reales.
- **E3:** desarrollo congelado e integrado; 3.197 quejas, 56 asociaciones recall, 25 campañas y 16 CSV Gold según evidencia del operador. Parque activo y COPQ reales no disponibles.
- **E4:** PBIX incorporado en `powerbi/SIG-TOYOTA.pbix` (commit `5600f2b`, 02/12/2026). La aceptación del dashboard aún requiere revisar el contenido del archivo, páginas, medidas, modelo, refresh Gold y evidencia de navegación.
- **Informe completo:** [Estado de integración y pendientes](docs/gestion/ESTADO_INTEGRACION_2026-12-01.md).
- **Seguridad:** no confirmar secretos, .env, dumps, narrativas ni paquetes Gold con datos reales. El CI utiliza PostgreSQL desechable; no usar la base analítica para pruebas.
