"""E1-04 — alertas/tickets por umbral sobre un release Gold verificado de E3.

Flujo: ``verify_run`` de E3 (hashes, columnas, claves) → reglas versionadas de
``config/alert_rules.json`` → tickets locales (JSON, CSV y Markdown). Sin
notificaciones externas. Lee solo agregados Gold; nunca registros ni narrativas.

El ID de ticket es determinista (versión de reglas + regla + claves + hash del
dataset), así que evaluar dos veces el mismo release produce los mismos IDs y un
cambio de datos o de reglas produce IDs nuevos.
"""
from __future__ import annotations

import csv
import hashlib
import json
import operator
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.transform.gold_extended import verify_run

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RULES = ROOT / "config" / "alert_rules.json"
OPERATORS = {">=": operator.ge, ">": operator.gt}
RULE_KEYS = {"id", "dataset", "metric", "operator", "threshold", "keys", "exclude",
             "level", "description", "warning"}
LEVELS = {"ALTA", "MEDIA", "BAJA"}
TICKET_COLUMNS = ["ticket_id", "rule_id", "level", "dataset", "group", "metric", "value",
                  "operator", "threshold", "status", "owner", "warning"]
DISCLAIMER = ("Alerta de priorización para investigación, no conclusión técnica. Proyecto "
              "académico: no representa datos operativos de Toyota; queja↔recall es un proxy.")


class RulesError(ValueError):
    pass


def load_rules(path: str | Path = DEFAULT_RULES) -> dict:
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
        rules = obj["rules"]
        version = obj["version"]
    except (OSError, ValueError, KeyError, TypeError):
        raise RulesError("Archivo de reglas inválido") from None
    ids = set()
    for rule in rules if isinstance(rules, list) else [None]:
        if (not isinstance(rule, dict) or set(rule) != RULE_KEYS or rule["id"] in ids
                or rule["operator"] not in OPERATORS or rule["level"] not in LEVELS
                or isinstance(rule["threshold"], bool)
                or not isinstance(rule["threshold"], (int, float))
                or not rule["keys"] or not isinstance(rule["exclude"], dict)):
            raise RulesError("Regla inválida")
        ids.add(rule["id"])
    if not ids or not isinstance(version, str):
        raise RulesError("Archivo de reglas inválido")
    return obj


def _number(text: str) -> Decimal | None:
    if text is None or text.strip() == "":
        return None  # vacío = NULL en Gold; nunca se trata como cero
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError("Valor numérico inválido en Gold") from None
    return value if value.is_finite() else None


def _ticket_id(version: str, rule_id: str, group: dict, dataset_sha: str) -> str:
    raw = json.dumps([version, rule_id, group, dataset_sha], sort_keys=True, ensure_ascii=False)
    return "TK-" + hashlib.sha256(raw.encode()).hexdigest()[:12].upper()


def evaluate_release(release: str | Path, rules: dict) -> dict:
    release = Path(release)
    manifest = verify_run(release)  # falla si el release fue alterado o no es Gold E3
    tickets, rule_stats = [], []
    for rule in rules["rules"]:
        meta = manifest["datasets"].get(rule["dataset"])
        if meta is None or rule["metric"] not in meta["columns"] or any(
                k not in meta["columns"] for k in [*rule["keys"], *rule["exclude"]]):
            raise RulesError(f"Regla {rule['id']} no coincide con el contrato Gold")
        compare = OPERATORS[rule["operator"]]
        threshold = Decimal(str(rule["threshold"]))
        stats = {"rule_id": rule["id"], "rows": 0, "excluded": 0, "null_metric": 0, "alerts": 0}
        with (release / (rule["dataset"] + ".csv")).open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                stats["rows"] += 1
                if any(row[col] in values for col, values in rule["exclude"].items()):
                    stats["excluded"] += 1
                    continue
                value = _number(row[rule["metric"]])
                if value is None:
                    stats["null_metric"] += 1
                    continue
                if compare(value, threshold):
                    group = {k: row[k] for k in rule["keys"]}
                    tickets.append({
                        "ticket_id": _ticket_id(rules["version"], rule["id"], group,
                                                meta["sha256"]),
                        "rule_id": rule["id"], "level": rule["level"],
                        "dataset": rule["dataset"], "group": group,
                        "metric": rule["metric"], "value": str(value),
                        "operator": rule["operator"], "threshold": rule["threshold"],
                        "status": "ABIERTO", "owner": "pendiente de asignación",
                        "description": rule["description"], "warning": rule["warning"],
                        "dataset_sha256": meta["sha256"],
                    })
                    stats["alerts"] += 1
        rule_stats.append(stats)
    order = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}
    tickets.sort(key=lambda t: (order[t["level"]], t["rule_id"], t["ticket_id"]))
    return {"rules_version": rules["version"], "release": release.name,
            "gold_version": manifest["version"], "rule_stats": rule_stats, "tickets": tickets}


def write_alerts(result: dict, out_dir: str | Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    generated = datetime.now(timezone.utc).isoformat()
    payload = {"generated_utc": generated, "disclaimer": DISCLAIMER, **result}
    (out_dir / "alerts.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False)
                                        + "\n", encoding="utf-8")
    with (out_dir / "alerts.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TICKET_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for t in result["tickets"]:
            writer.writerow({**t, "group": json.dumps(t["group"], ensure_ascii=False)})
    tickets_dir = out_dir / "tickets"
    tickets_dir.mkdir()
    for t in result["tickets"]:
        group = ", ".join(f"{k}={v}" for k, v in t["group"].items())
        (tickets_dir / f"{t['ticket_id']}.md").write_text(
            f"# {t['ticket_id']} — {t['rule_id']} ({t['level']})\n\n"
            f"- **Estado:** {t['status']}\n- **Responsable:** {t['owner']}\n"
            f"- **Grupo:** {group}\n"
            f"- **Condición:** {t['metric']} = {t['value']} {t['operator']} {t['threshold']}\n"
            f"- **Fuente:** release `{result['release']}`, `{t['dataset']}` "
            f"(sha256 {t['dataset_sha256'][:12]}…), reglas `{result['rules_version']}`\n"
            f"- **Generado (UTC):** {generated}\n\n{t['description']}\n\n"
            f"> {t['warning']}\n>\n> {DISCLAIMER}\n", encoding="utf-8")
    return {"out_dir": str(out_dir), "tickets": len(result["tickets"]),
            "by_level": {lvl: sum(t["level"] == lvl for t in result["tickets"])
                         for lvl in ("ALTA", "MEDIA", "BAJA")}}
