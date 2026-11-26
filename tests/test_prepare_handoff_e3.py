"""Pruebas offline del cierre de paquete: IDs, totales, salidas versionadas."""
import csv
import json

import pytest

from scripts.prepare_handoff_e3 import prepare
from src.clean.nhtsa_clean import clean_record
from src.extract.nhtsa_api import Vehicle
from src.extract.recall_campaign_units import COLUMNS, STATUSES


def fixture(base):
    vehicle = Vehicle("Toyota", "Camry", 2025)
    complaint = clean_record("complaints", {
        "odiNumber": "12345678", "components": "ENGINE",
        "dateComplaintFiled": "02/06/2025",
        "dateOfIncident": "12/31/1969",
    }, vehicle)
    recalls = [
        clean_record("recalls", {"NHTSACampaignNumber": "25V059000",
                    "ReportReceivedDate": "06/02/2025"}, Vehicle("Toyota", model, 2025))
        for model in ("Camry", "RAV4")
    ]
    updated = [{**row, "component": "SEAT BELTS"} for row in recalls]
    updated[0]["report_received_date"] = "2025-03-01"  # not copied
    (base / "recalls_refresh_v2").mkdir(parents=True)
    (base / "handoff_e3").mkdir()
    def write(path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    write(base / "nhtsa_clean.jsonl", [complaint, *recalls])
    write(base / "recalls_refresh_v2" / "nhtsa_clean.jsonl", updated)
    (base / "pdf_campaigns.json").write_text("[]", encoding="utf-8")
    units = base / "handoff_e3" / "recall_campaign_units_review.csv"
    with units.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(COLUMNS)
        writer.writerow(["25V059000", "100", "present", "NHTSA_CAMPAIGN_NUMBER"])
    units.with_name("recall_campaign_units_summary.json").write_text(json.dumps({
        "source": "NHTSA_CAMPAIGN_NUMBER",
        "campaigns_queried": 1,
        "status_counts": {status: int(status == "present") for status in STATUSES},
        "checked_utc": "2026-11-25T21:00:00+00:00",
        "not_loaded_to_c1": True,
    }), encoding="utf-8")
    return complaint, recalls, units


def test_prepare_preserves_original_and_separates_units(tmp_path):
    base = tmp_path / "e2"
    complaint, recalls, units = fixture(base)
    out = base / "handoff_review"
    original = (base / "nhtsa_clean.jsonl").read_bytes()
    report = prepare(base, out)
    assert report["counts"] == {"complaints": 1, "recalls": 2}
    assert report["recall_campaigns"] == report["campaign_units_present"] == 1
    assert report["recall_ids_preserved"] == 2
    assert report["incident_dates_1969_12_31_pending_review"] == 1
    assert report["ready_for_direct_c1_load"] is False
    assert report["atlas_write_performed"] is False
    rows = [json.loads(x) for x in (out / "nhtsa_clean_v2.jsonl").read_text().splitlines()]
    assert rows[0] == complaint
    assert rows[1:] == [{**row, "component": "SEAT BELTS"} for row in recalls]
    assert (out / units.name).read_bytes() == units.read_bytes()
    assert (base / "nhtsa_clean.jsonl").read_bytes() == original
    with pytest.raises(ValueError, match="existe"):
        prepare(base, out)


def test_mismatched_or_duplicate_campaign_units_refused(tmp_path):
    base = tmp_path / "e2"
    _, _, units = fixture(base)
    original = units.read_text()
    units.write_text(original.replace("25V059000", "24V911000"), encoding="utf-8")
    out = base / "handoff_review"
    with pytest.raises(ValueError, match="no coinciden"):
        prepare(base, out)
    assert not out.exists()
    units.write_text(original + original.splitlines()[1] + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicada"):
        prepare(base, out)
    assert not out.exists()


def test_changed_recall_identity_and_unreviewable_component_refused(tmp_path):
    base = tmp_path / "e2"
    fixture(base)
    refreshed = base / "recalls_refresh_v2" / "nhtsa_clean.jsonl"
    rows = [json.loads(line) for line in refreshed.read_text().splitlines()]
    out = base / "handoff_review"
    refreshed.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="exactamente"):
        prepare(base, out)
    rows[0]["component"] = "contact test@example.com"
    refreshed.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="posible dato personal"):
        prepare(base, out)
    assert not out.exists()


def test_dq_fecha_01_preserves_original_and_derives_null(tmp_path):
    import hashlib
    base = tmp_path / "e2"
    _, recalls, _ = fixture(base)
    complaint = clean_record("complaints", {
        "odiNumber": "12345678", "components": "ENGINE",
        "dateComplaintFiled": "01/27/2026", "dateOfIncident": "12/31/1969",
    }, Vehicle("Toyota", "Camry", 2023))
    original = base / "nhtsa_clean.jsonl"
    original.write_text("".join(json.dumps(row) + "\n" for row in [complaint, *recalls]),
                        encoding="utf-8")
    before = original.read_bytes()
    out = base / "analytical"
    report = prepare(base, out, apply_dq_fecha_01=True)
    assert report["counts"] == {"complaints": 1, "recalls": 2}
    assert report["dq_fecha_01_analytical_nulls_applied"] == 1
    assert report["dq_fecha_01_approval"] == "PROPOSED_PENDING_E3"
    assert report["analytical_incident_date_nulls"] == 1
    assert report["incident_dates_1969_12_31_pending_review"] == 0
    assert report["ready_for_direct_c1_load"] is False
    assert original.read_bytes() == before
    preserved = json.loads((out / "nhtsa_clean_v2.jsonl").read_text().splitlines()[0])
    analytical = json.loads((out / "nhtsa_analytical_v3.jsonl").read_text().splitlines()[0])
    assert preserved == complaint
    assert analytical == {**complaint, "date_of_incident": None}
    with (out / "stg_quejas_nhtsa.csv").open(newline="", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle))
    assert row["fecha_incidente"] == ""
    assert row["fecha_queja"] == "2026-01-27"
    manifest = json.loads((out / "manifest_e2_e3.json").read_text())
    assert manifest["null_counts"]["complaints"]["fecha_incidente"] == 1
    assert manifest["source_sha256"] == hashlib.sha256(
        (out / "nhtsa_analytical_v3.jsonl").read_bytes()).hexdigest()
    assert manifest["quality_rule_approval"] == "PROPOSED_PENDING_E3"
    changes = json.loads((out / "dq_fecha_01_changes.json").read_text())
    assert changes[0]["source_record_id"] == complaint["record_id"]
    assert changes[0]["original_value"] == "1969-12-31"
    assert changes[0]["analytical_value"] is None


def test_dq_fecha_01_refuses_different_case(tmp_path):
    base = tmp_path / "e2"
    fixture(base)
    out = base / "analytical"
    with pytest.raises(ValueError, match="caso distinto"):
        prepare(base, out, apply_dq_fecha_01=True)
    assert not out.exists()
