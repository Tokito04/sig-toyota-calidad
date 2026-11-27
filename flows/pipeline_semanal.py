"""E1 — flow Prefect semanal: extracción → limpieza → carga (E2) → preflight/carga E3 → alertas.

Ejecución única (modo seguro: Mongo dry-run, E3 preflight sin escrituras)::

    python -m flows.pipeline_semanal

Servir con programación semanal (lunes 06:00 UTC) mientras el proceso esté activo::

    python -m flows.pipeline_semanal --serve

Las escrituras reales requieren banderas explícitas (--mongo-write,
--e3-execute-writes) y las credenciales en variables de entorno de E2/E3.
Contrato y límites: docs/contratos/E1_PIPELINE_SEMANAL.md.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from prefect import flow, get_run_logger, task

from flows import steps
from src.orchestration.interface import PipelineError

WEEKLY_CRON = "0 6 * * 1"
E3_SUMMARY_KEYS = ("status", "interface_version", "configuration_version",
                   "input_quality", "timings_seconds", "schema", "release",
                   "archive", "datasets")


@task(name="e2-extraer-limpiar", retries=2, retry_delay_seconds=[30, 120])
def extract_task(out_dir: str, settings: steps.WeeklySettings) -> dict:
    logger = get_run_logger()
    summary = steps.extract_and_clean(Path(out_dir), settings)
    logger.info("E2 extracción: %s consultas, %s fallidas, %s registros limpios %s",
                summary["queries_attempted"], summary["queries_failed"],
                summary["clean_records"], summary["unique_records_per_kind"])
    if summary["queries_failed"]:
        logger.warning("Consultas NHTSA fallidas: %s (ver manifest.json de la corrida)",
                       summary["queries_failed"])
    return summary


@task(name="e2-mongo", retries=0)
def mongo_task(clean_jsonl: str, write: bool) -> dict:
    result = steps.load_documents(clean_jsonl, write=write)
    get_run_logger().info("E2 MongoDB: %s", result)
    return result


@task(name="e3-pipeline", retries=0)  # contrato e1-e3-1: cada intento crea un esquema nuevo
def e3_task(config_path: str | None, execute_writes: bool, target: str) -> dict:
    logger = get_run_logger()
    try:
        result = steps.process_e3(config_path, execute_writes=execute_writes, target=target)
    except PipelineError as exc:
        logger.error("E3 falló: %s", exc.as_dict())
        raise
    logger.info("E3 estado: %s", result.get("status"))
    return result


@task(name="e1-alertas", retries=0)
def alerts_task(release: str, out_dir: str) -> dict:
    summary = steps.evaluate_alerts(release, out_dir)
    get_run_logger().info("Alertas: %s tickets %s (reglas %s)", summary["tickets"],
                          summary["by_level"], summary["rules_version"])
    return summary


@flow(name="pipeline-semanal", log_prints=False)
def pipeline_semanal(mongo_write: bool = False, e3_execute_writes: bool = False,
                     e3_target: str = "supabase", alerts_release: str | None = None) -> dict:
    """``alerts_release``: release Gold ya verificado a usar si E3 no publica uno nuevo
    (p. ej. en modo preflight). Un release nuevo de E3 siempre tiene prioridad."""
    logger = get_run_logger()
    settings = steps.load_settings()
    started = datetime.now(timezone.utc)
    run_dir = steps.new_run_dir(settings.run_root, started)
    logger.info("Corrida %s; mongo_write=%s, e3_execute_writes=%s",
                run_dir.name, mongo_write, e3_execute_writes)
    report: dict = {
        "run_id": run_dir.name,
        "started_utc": started.isoformat(),
        "authorizations": {"mongo_write": mongo_write, "e3_execute_writes": e3_execute_writes,
                           "e3_target": e3_target},
        "settings": settings.as_dict(),
        "e3_input_note": ("E3 procesa el paquete E2 v4 congelado indicado en su configuración, "
                          "no el lote extraído en esta corrida (requiere revisión de privacidad "
                          "humana y scripts.prepare_e2_v4)."),
        "disclaimer": ("Proyecto académico; no representa datos operativos de Toyota. "
                       "Queja↔recall es un proxy, no causalidad."),
    }
    failure: Exception | None = None
    try:
        report["e2_extract"] = extract_task(str(run_dir / "e2"), settings)
        report["e2_mongo"] = mongo_task(report["e2_extract"]["clean_jsonl"], mongo_write)
        e3 = e3_task(settings.e3_config, e3_execute_writes, e3_target)
        report["e3"] = {k: e3[k] for k in E3_SUMMARY_KEYS if k in e3}
        release = e3.get("release") if e3.get("status") == "success" else alerts_release
        if release:
            report["alerts"] = alerts_task(release, str(run_dir / "alerts"))
        else:
            report["alerts"] = {"skipped": "sin_release_gold"}
        report["status"] = "success"
    except PipelineError as exc:
        report["e3"] = exc.as_dict()
        report["status"] = "failed"
        failure = exc
    except Exception as exc:  # el mensaje puede incluir datos: solo se registra el tipo
        report["error_type"] = type(exc).__name__
        report["status"] = "failed"
        failure = exc
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    path = steps.write_report(run_dir, report)
    logger.info("Reporte de corrida: %s (estado %s)", path, report["status"])
    if failure is not None:
        raise failure
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="E1: pipeline semanal Prefect")
    parser.add_argument("--serve", action="store_true",
                        help=f"Servir con programación cron '{WEEKLY_CRON}' (UTC)")
    parser.add_argument("--mongo-write", action="store_true",
                        help="Escribir en MongoDB Atlas (requiere MONGODB_URI)")
    parser.add_argument("--e3-execute-writes", action="store_true",
                        help="Autoriza carga E3 (requiere DSN E3 en el entorno)")
    parser.add_argument("--e3-target", choices=("supabase", "local"), default="supabase")
    parser.add_argument("--alerts-release",
                        help="Release Gold E3 existente para alertas si E3 no publica uno nuevo")
    args = parser.parse_args()
    params = {"mongo_write": args.mongo_write, "e3_execute_writes": args.e3_execute_writes,
              "e3_target": args.e3_target, "alerts_release": args.alerts_release}
    if args.serve:
        pipeline_semanal.serve(name="semanal", cron=WEEKLY_CRON, parameters=params)
    else:
        report = pipeline_semanal(**params)
        print(json.dumps({"run_id": report["run_id"], "status": report["status"]}))


if __name__ == "__main__":
    main()
