"""E1 — pasos invocables del pipeline semanal, sin dependencia de Prefect.

Cada función envuelve una interfaz ya entregada por E2 o E3; no reimplementa
extracción, limpieza, MongoDB, PostgreSQL ni Gold. ``flows/pipeline_semanal.py``
las decora como tareas Prefect. Mantenerlas puras permite probarlas sin Prefect,
sin red y sin credenciales.

Reglas de seguridad aplicadas aquí:
- Las narrativas nunca se solicitan (``include_narratives=False`` fijo).
- MongoDB y E3 corren en modo sin escritura salvo autorización booleana explícita.
- El reporte de corrida solo contiene conteos, códigos y rutas locales; nunca
  registros, DSN ni mensajes de excepción de base de datos.
"""
from __future__ import annotations

import json
import os
import secrets
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from scripts.run_e2 import collect, write_outputs
from src.extract.nhtsa_api import NHTSAClient
from src.automation.alerts import evaluate_release, load_rules, write_alerts
from src.load.mongo_loader import load_mongo
from src.orchestration.interface import run_pipeline

ROOT = Path(__file__).resolve().parents[1]
REPORT_VERSION = "e1-weekly-1"
DEFAULT_E3_CONFIG = "config/e3_pipeline.json"

# Punto de inyección para pruebas (cliente NHTSA falso); no es configuración.
make_client = NHTSAClient


class SettingsError(ValueError):
    """Configuración E1 inválida; el mensaje no incluye valores sensibles."""


class ExtractionError(RuntimeError):
    """Todas las consultas NHTSA fallaron: la tarea debe fallar y reintentarse."""


@dataclass(frozen=True)
class WeeklySettings:
    models: tuple[str, ...]
    years: tuple[int, ...]
    limit: int
    max_queries: int
    run_root: str
    e3_config: str | None

    def as_dict(self) -> dict:
        return asdict(self)


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def load_settings(env: dict | None = None, *, root: Path = ROOT) -> WeeklySettings:
    """Lee E1_* del entorno. Las autorizaciones de escritura NO se leen de aquí."""
    env = os.environ if env is None else env
    try:
        models = tuple(_split(env.get("E1_NHTSA_MODELS", "Corolla,Camry,RAV4,Prius,bZ4X")))
        years = tuple(int(y) for y in _split(env.get("E1_NHTSA_YEARS", "2023,2024,2025,2026")))
        limit = int(env.get("E1_NHTSA_LIMIT", "200"))
        max_queries = int(env.get("E1_NHTSA_MAX_QUERIES", "30"))
    except ValueError:
        raise SettingsError("E1_NHTSA_* debe contener enteros válidos") from None
    # Mismos límites que scripts/run_e2.py (E2).
    if not models or not years:
        raise SettingsError("Se requiere al menos un modelo y un año")
    if any(y < 1990 or y > 2027 for y in years):
        raise SettingsError("Año fuera de alcance")
    if not 1 <= limit <= 2000 or not 1 <= max_queries <= 250:
        raise SettingsError("Límites fuera de rango")
    run_root = env.get("E1_RUN_ROOT", "data/e1_runs")
    if "://" in run_root:
        raise SettingsError("E1_RUN_ROOT debe ser una ruta local")
    run_root_path = Path(run_root)
    if not run_root_path.is_absolute():
        run_root_path = root / run_root_path
    e3_config = env.get("E1_E3_CONFIG") or None
    if e3_config is None and (root / DEFAULT_E3_CONFIG).is_file():
        e3_config = DEFAULT_E3_CONFIG
    return WeeklySettings(models, years, limit, max_queries, str(run_root_path), e3_config)


def new_run_dir(run_root: str | Path, now: datetime | None = None) -> Path:
    """Carpeta única por corrida; nunca reutiliza ni busca 'la última'."""
    now = now or datetime.now(timezone.utc)
    run_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)
    path = Path(run_root) / run_id
    path.mkdir(parents=True, exist_ok=False, mode=0o700)
    return path


def extract_and_clean(out_dir: Path, settings: WeeklySettings) -> dict:
    """E2: extracción NHTSA + limpieza/PII/deduplicación (código E2 sin cambios)."""
    out_dir = Path(out_dir)
    records, manifest = collect(
        make_client(), ["complaints", "recalls"], list(settings.models),
        list(settings.years), settings.limit, settings.max_queries,
        include_narratives=False,
    )
    attempted = manifest["queries_attempted"]
    failed = len(manifest["errors"])
    if attempted and failed == attempted:
        raise ExtractionError(f"Las {attempted} consultas NHTSA fallaron")
    write_outputs(records, manifest, out_dir)
    return {
        "output_dir": str(out_dir),
        "clean_jsonl": str(out_dir / "nhtsa_clean.jsonl"),
        "queries_attempted": attempted,
        "queries_failed": failed,
        "empty_queries": manifest["empty_queries_count"],
        "clean_records": manifest["clean_records"],
        "unique_records_per_kind": manifest["unique_records_per_kind"],
        "deduplicated_per_kind": manifest["deduplicated_per_kind"],
        "rejected_missing_id_per_kind": manifest["rejected_missing_id_per_kind"],
    }


def load_documents(clean_jsonl: str | Path, *, write: bool = False) -> dict:
    """E2: validación de lista blanca y carga MongoDB (dry-run por defecto)."""
    if type(write) is not bool:
        raise SettingsError("Autorización de escritura MongoDB debe ser booleana")
    return load_mongo(Path(clean_jsonl), write=write)


def process_e3(config_path: str | None, *, execute_writes: bool = False,
               target: str = "supabase") -> dict:
    """E3: contrato e1-e3-1. Deja propagar PipelineError (no reintentable)."""
    return run_pipeline(config_path, execute_writes=execute_writes, target=target)


def evaluate_alerts(release: str | Path, out_dir: str | Path) -> dict:
    """E1-04: reglas de umbral sobre un release Gold verificado (sin notificación externa)."""
    result = evaluate_release(release, load_rules())
    summary = write_alerts(result, out_dir)
    return {**summary, "rules_version": result["rules_version"],
            "release": result["release"], "rule_stats": result["rule_stats"]}


def write_report(run_dir: Path, report: dict) -> Path:
    path = Path(run_dir) / "run_report.json"
    path.write_text(json.dumps({"report_version": REPORT_VERSION, **report},
                               indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path
