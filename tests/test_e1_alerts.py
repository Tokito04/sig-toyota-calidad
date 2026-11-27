"""E1-04: alertas por umbral. Release Gold SINTÉTICO construido con el publish de E3."""
import csv
import importlib.util
import json
from decimal import Decimal

import pytest

from src.automation.alerts import (DISCLAIMER, RulesError, evaluate_release, load_rules,
                                   write_alerts)
from src.transform.gold_extended import SCHEMAS, SPECS, publish

RULES = load_rules()
TXT, INT, DEC, BOOL = 25, 20, 1700, 16


def synthetic_release(root, extra_severidad=()):
    data = {}
    for n, (_, key, w, nature) in SPECS.items():
        cols = key.split() + ["revision"]
        data["gold_" + n] = (cols, [TXT] * len(key.split()) + [DEC],
                             [tuple(["x"] * len(key.split()) + [Decimal("1")])], key, w, nature)
    for n, cols in SCHEMAS.items():
        data[n] = ([*cols, "tipo_dato", "advertencia"], [TXT] * (len(cols) + 2), [], "",
                   "legacy", "legacy")
    sev_cols = [*SCHEMAS["vw_severidad"], "tipo_dato", "advertencia"]
    data["vw_severidad"] = (sev_cols, [TXT, INT, TXT, BOOL, INT, INT, INT, TXT, TXT], [
        ("COROLLA", 2024, "FRENOS", False, 10, 25, 0, "real_proxy", "fixture"),
        ("CAMRY", 2024, "OTRO", False, 40, 90, 0, "real_proxy", "fixture"),
        ("RAV4", 2025, "MOTOR_TRANSMISION", False, 3, 5, 1, "real_proxy", "fixture"),
        *extra_severidad,
    ], "", "legacy", "legacy")
    key = SPECS["quejas_produccion"][1]
    data["gold_quejas_produccion"] = (
        ["model", "model_year", "complaint_calendar_year", "complaints", "production_proxy",
         "reports_per_10k_produced_proxy"], [TXT, INT, INT, INT, INT, DEC], [
            ("COROLLA", 2024, 2025, 30, 10000, Decimal("30.00")),
            ("PRIUS", 2024, 2025, 3, None, None),
            ("CAMRY", 2024, 2025, 2, 100000, Decimal("0.20")),
        ], key, "proxy", "reported_proxy")
    key = SPECS["quejas_componentes"][1]
    data["gold_quejas_componentes"] = (
        ["run_sha256", "componente_sk", "nhtsa_component_raw", "categoria_taxonomia",
         "quejas_asociadas"], [TXT, INT, TXT, TXT, INT], [
            ("a" * 64, 1, "SERVICE BRAKES", "FRENOS", 150),
            ("a" * 64, 2, "UNKNOWN", "OTRO", 500),
        ], key, "nonadditive", "reported_proxy")
    return publish(root, data, {})


@pytest.fixture
def release(tmp_path):
    return synthetic_release(tmp_path / "gold")


def test_default_rules_are_valid_and_provisional():
    assert {r["id"] for r in RULES["rules"]} == {"ALR-SEV-01", "ALR-TASA-01", "ALR-VOL-01"}
    assert "provisional" in RULES["version"]


@pytest.mark.parametrize("change", [
    {"operator": "=="}, {"level": "CRITICA"}, {"threshold": True}, {"keys": []},
    {"secret": "x"},
])
def test_invalid_rules(tmp_path, change):
    obj = json.loads(json.dumps(RULES))
    obj["rules"][0].update(change)
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(obj))
    with pytest.raises(RulesError):
        load_rules(p)


def test_evaluate_release(release):
    result = evaluate_release(release, RULES)
    tickets = result["tickets"]
    assert [(t["rule_id"], t["level"]) for t in tickets] == [
        ("ALR-SEV-01", "ALTA"), ("ALR-TASA-01", "MEDIA"), ("ALR-VOL-01", "MEDIA")]
    assert tickets[0]["group"] == {"model": "COROLLA", "model_year": "2024",
                                   "categoria_taxonomia": "FRENOS"}
    stats = {s["rule_id"]: s for s in result["rule_stats"]}
    assert stats["ALR-SEV-01"]["excluded"] == 1  # OTRO no genera alerta
    assert stats["ALR-TASA-01"]["null_metric"] == 1  # sin denominador ≠ cero
    assert stats["ALR-VOL-01"]["excluded"] == 1


def test_multisistema_excluded_as_otro(tmp_path):
    """Decisión P2 (2026-11-26): MULTISISTEMA se trata como OTRO en reglas por categoría."""
    assert all("MULTISISTEMA" in r["exclude"].get("categoria_taxonomia", [])
               for r in RULES["rules"] if "categoria_taxonomia" in r["keys"])
    extra = [("RAV4", 2021, "MULTISISTEMA", False, 30, 82, 0, "real_proxy", "fixture")]
    result = evaluate_release(synthetic_release(tmp_path / "gold", extra), RULES)
    assert all(t["group"].get("categoria_taxonomia") != "MULTISISTEMA" for t in result["tickets"])
    assert {s["rule_id"]: s["excluded"] for s in result["rule_stats"]}["ALR-SEV-01"] == 2


def test_ticket_ids_are_deterministic(release):
    a = [t["ticket_id"] for t in evaluate_release(release, RULES)["tickets"]]
    assert a == [t["ticket_id"] for t in evaluate_release(release, RULES)["tickets"]]
    other = {**RULES, "version": "otra"}
    assert set(a).isdisjoint(t["ticket_id"] for t in evaluate_release(release, other)["tickets"])


def test_tampered_release_rejected(release):
    with (release / "vw_severidad.csv").open("a", encoding="utf-8") as f:
        f.write("RAV4,2026,FRENOS,false,1,999,0,real_proxy,x\n")
    with pytest.raises(ValueError, match="Hash"):
        evaluate_release(release, RULES)


def test_rule_must_match_gold_contract(release):
    obj = json.loads(json.dumps(RULES))
    obj["rules"][0]["metric"] = "columna_inexistente"
    with pytest.raises(RulesError):
        evaluate_release(release, obj)


def test_write_alerts(release, tmp_path):
    out = tmp_path / "alerts"
    summary = write_alerts(evaluate_release(release, RULES), out)
    assert summary["tickets"] == 3 and summary["by_level"] == {"ALTA": 1, "MEDIA": 2, "BAJA": 0}
    saved = json.loads((out / "alerts.json").read_text(encoding="utf-8"))
    assert saved["disclaimer"] == DISCLAIMER and len(saved["tickets"]) == 3
    rows = list(csv.DictReader((out / "alerts.csv").open(encoding="utf-8")))
    assert {r["status"] for r in rows} == {"ABIERTO"}
    md = sorted((out / "tickets").iterdir())
    assert len(md) == 3 and "proxy" in md[0].read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        write_alerts(evaluate_release(release, RULES), out)


@pytest.mark.skipif(importlib.util.find_spec("prefect") is None,
                    reason="Prefect no instalado (requirements-e1.txt)")
def test_flow_uses_alerts_release_in_preflight(tmp_path, monkeypatch):
    from prefect.testing.utilities import prefect_test_harness
    from flows import pipeline_semanal as module, steps
    from tests.test_e1_pipeline_semanal import ENV, FakeClient
    rel = synthetic_release(tmp_path / "gold")
    for k, v in {**ENV, "E1_RUN_ROOT": str(tmp_path / "runs")}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("E1_E3_CONFIG", raising=False)
    monkeypatch.setattr(steps, "make_client", FakeClient)
    monkeypatch.setattr(steps, "process_e3", lambda cfg, **kw: {"status": "preflight_ok"})
    with prefect_test_harness():
        report = module.pipeline_semanal(alerts_release=str(rel))
    assert report["alerts"]["tickets"] == 3
    [run] = list((tmp_path / "runs").iterdir())
    assert (run / "alerts" / "alerts.json").is_file()
