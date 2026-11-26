"""Contrato E2 → E3: pruebas offline y sin PostgreSQL/MongoDB reales."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from src.transform.e2_e3 import export_package


def complaint(rid="1" * 32, odi="00000001", model="Corolla"):
    return {
        "record_id": rid, "record_type": "complaints", "external_id": odi,
        "make": "Toyota", "model": model, "model_year": 2025,
        "component": "SERVICE BRAKES",
        "source": "NHTSA_API", "schema_version": "e2-v1", "pii_screened": True,
        "date_complaint_filed": "2025-02-06", "date_of_incident": None,
        "crash": False, "fire": None, "number_of_injuries": None,
        "number_of_deaths": 0,
    }


def recall(rid="2" * 32, campaign="25V059000", model="Camry"):
    return {
        "record_id": rid, "record_type": "recalls", "external_id": campaign,
        "make": "Toyota", "model": model, "model_year": 2025,
        "component": "SEAT BELTS", "source": "NHTSA_API",
        "schema_version": "e2-v1", "pii_screened": True,
        "report_received_date": "2025-02-06", "units_affected": 40922,
        "park_it": None, "park_outside": False,
    }


def source(tmp_path: Path, rows: list[dict]) -> Path:
    path = tmp_path / "nhtsa_clean.jsonl"
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    return path


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def pdf_fixture(tmp_path: Path) -> Path:
    path = tmp_path / "pdf_campaigns.json"
    data = [{
        "source_format": "PDF",
        "source_structure": "unstructured_official_document",
        "source_agency": "NHTSA",
        "report_type": "Part 573 Safety Recall Report",
        "source_url": "https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF",
        "campaign_number": "25V059", "submission_date": "2025-02-06",
        "manufacturer": "Toyota Motor Engineering & Manufacturing",
        "potentially_affected_campaign_total": 40922,
        "affected_count_scope": "CAMPAIGN_TOTAL_NOT_PER_MODEL",
        "vehicles": [
            {"make": "TOYOTA", "model_as_reported": "Camry Hybrid",
             "model_year_start": 2025, "model_year_end": 2025},
            {"make": "LEXUS", "model_as_reported": "NX350h",
             "model_year_start": 2025, "model_year_end": 2025},
        ],
        "vehicle_entries_found": 2,
        "component_keyword_clues_unvalidated": ["seat_belts"],
        "pdf_pages": 7, "pages_with_extractable_text": 7,
        "sha256": "a" * 64, "manual_review_required": True,
        "rights_reviewed_by_operator": True,
        "extraction_status": "provisional_complete",
    }]
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_staging_preserves_keys_nulls_and_source_trace(tmp_path):
    out = tmp_path / "staging"
    manifest = export_package(
        source(tmp_path, [complaint(), recall()]), out,
    )
    assert manifest["counts"] == {"complaints": 1, "recalls": 1}
    assert manifest["conflicting_natural_keys"] == 0
    assert manifest["ready_for_direct_c1_load"] is False
    rows = read_csv(out / "stg_quejas_nhtsa.csv")
    assert rows[0]["odi_number"] == "00000001"
    assert rows[0]["source_record_id"] == "1" * 32
    assert rows[0]["number_of_injuries"] == ""
    assert rows[0]["number_of_deaths"] == "0"
    assert rows[0]["crash"] == "false" and rows[0]["fire"] == ""
    assert rows[0]["fecha_incidente"] == ""
    recalls = read_csv(out / "stg_recalls_nhtsa.csv")
    assert recalls[0]["campaign_number"] == "25V059000"
    assert recalls[0]["units_affected_source"] == "40922"
    assert recalls[0]["park_it"] == "" and recalls[0]["park_outside"] == "false"
    assert manifest["null_counts"]["complaints"]["number_of_injuries"] == 1


def test_duplicate_odi_is_reported_not_silently_removed(tmp_path):
    first = complaint()
    other = complaint(rid="3" * 32, model="Camry")
    out = tmp_path / "staging"
    manifest = export_package(source(tmp_path, [first, other]), out)
    assert manifest["counts"]["complaints"] == 2
    assert manifest["conflicts_per_type"]["complaints"] == 1
    report = read_csv(out / "stg_conflictos_c1.csv")
    assert report[0]["natural_key"] == "00000001"
    assert report[0]["record_count"] == "2"
    assert report[0]["distinct_vehicles"] == "2"


def test_duplicate_campaign_keeps_all_vehicle_rows_and_no_sum(tmp_path):
    first = recall()
    other = recall(rid="4" * 32, model="RAV4")
    manifest = export_package(source(tmp_path, [first, other]), tmp_path / "out")
    assert manifest["conflicts_per_type"]["recalls"] == 1
    rows = read_csv(tmp_path / "out" / "stg_recalls_nhtsa.csv")
    assert len(rows) == 2
    assert all(row["units_affected_source"] == "40922" for row in rows)
    assert manifest["ready_for_direct_c1_load"] is False


def test_pdf_staging_keeps_campaign_total_separate_from_vehicles(tmp_path):
    out = tmp_path / "out"
    manifest = export_package(
        source(tmp_path, [complaint()]), out, pdf_fixture(tmp_path)
    )
    assert manifest["pdf_campaigns"] == 1
    assert manifest["pdf_vehicle_entries"] == 2
    rows = read_csv(out / "stg_pdf_campanas_contexto.csv")
    assert len(rows) == 1
    assert rows[0]["potentially_affected_campaign_total"] == "40922"
    assert rows[0]["affected_count_scope"] == "CAMPAIGN_TOTAL_NOT_PER_MODEL"
    vehicles = read_csv(out / "stg_pdf_vehiculos_contexto.csv")
    assert len(vehicles) == 2
    assert {row["make"] for row in vehicles} == {"LEXUS", "TOYOTA"}
    assert "potentially_affected_campaign_total" not in vehicles[0]


def test_unexpected_fields_and_pii_are_blocked(tmp_path):
    data = complaint()
    data["summary"] = "Unreviewed narration"
    with pytest.raises(ValueError):
        export_package(source(tmp_path, [data]), tmp_path / "out")
    del data["summary"]
    data["component"] = "Please call jane@example.com"
    with pytest.raises(ValueError, match="posible dato personal"):
        export_package(source(tmp_path, [data]), tmp_path / "out")
    assert not (tmp_path / "out" / "manifest_e2_e3.json").exists()


def test_invalid_date_or_csv_formula_is_rejected_before_write(tmp_path):
    data = complaint()
    data["date_complaint_filed"] = "2025-99-99"
    with pytest.raises(ValueError, match="fecha ISO inválida"):
        export_package(source(tmp_path, [data]), tmp_path / "out")
    data["date_complaint_filed"] = "2025-02-06"
    data["model"] = "=HYPERLINK(1)"
    with pytest.raises(ValueError, match="CSV segura"):
        export_package(source(tmp_path, [data]), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_no_pdf_option_does_not_leave_stale_pdf_files(tmp_path):
    input_path = source(tmp_path, [complaint()])
    pdf_path = pdf_fixture(tmp_path)
    out = tmp_path / "out"
    export_package(input_path, out, pdf_path)
    assert (out / "stg_pdf_campanas_contexto.csv").exists()
    export_package(input_path, out, None)
    assert not (out / "stg_pdf_campanas_contexto.csv").exists()
    assert not (out / "stg_pdf_vehiculos_contexto.csv").exists()
