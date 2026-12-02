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
## Estado del proyecto (corte: 2 de diciembre de 2026)

El sistema es un **prototipo académico** de Sistema de Información Gerencial (SIG) para la priorización temprana de señales de calidad en vehículos Toyota (`Corolla`, `Camry`, `RAV4`, `Prius`, `bZ4X`, años-modelo `2023–2026`) utilizando datos públicos de NHTSA y conjuntos operativos sintéticos.

| Módulo | Componente | Estado al 2 de diciembre de 2026 | Notas y alcance |
| :--- | :--- | :--- | :--- |
| **E1** | Orquestación Prefect, alertas y adaptador GenAI | Integrado en `main` (modo seguro) | Corridas seguras documentadas (26 tickets generados sobre Gold congelado: 14 ALTA, 12 MEDIA). Ejecución de proveedor GenAI real, evaluación humana (150 quejas), programación `--serve` y escrituras productivas pendientes. |
| **E2** | Ingesta NHTSA (API + PDFs Part 573) y MongoDB Atlas | Integrado en `main` | Lote inicial de 200 quejas y 38 recalls; 2 campañas PDF (`24V911`, `25V059`, 9 entradas de vehículos); 21 pruebas `pytest` aprobadas; regla `DQ-FECHA-01` aplicada. |
| **E3** | Modelo relacional PostgreSQL/Supabase y capa Gold | Integrado en `main` | Paquete analítico ampliado (3.197 quejas, 56 asociaciones de recall, 25 campañas, estructura multicomponente) y exportación Gold extendida de 16 CSV con manifiesto. |
| **E4** | Tablero gerencial en Power BI (`powerbi/SIG-TOYOTA.pbix`) | **Versionado e inspeccionado por el equipo** | Incorporado en `main` (commit `5600f2b`) y validado funcionalmente por el equipo. Pendiente consolidar capturas de pantalla en anexos del informe final. |

> **Advertencia metodológica:** Los datos de producción, parque activo, supervivencia, garantía, retrabajo y costos son **sintéticos o estimados** y no representan registros internos de Toyota. Las quejas de NHTSA son reportes de consumidores (no defectos confirmados) y las asociaciones con recalls constituyen proxies analíticas.
