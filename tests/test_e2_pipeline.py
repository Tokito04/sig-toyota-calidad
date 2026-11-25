"""Tests offline, sin NHTSA ni MongoDB reales."""
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from src.extract.nhtsa_api import NHTSAClient, NHTSAQueryError, Vehicle
from src.clean.nhtsa_clean import clean_record, deduplicate, parse_date, redact
from src.load.mongo_loader import load_mongo, validate_document
from src.extract.pdf_context import inspect_pdf, save_metadata
from scripts.run_e2 import collect, write_outputs

COMPLAINT = {
    "odiNumber": "123456", "components": "ENGINE", "dateComplaintFiled": "06/27/2026",
    "dateOfIncident": "06/21/2026", "crash": False, "fire": True,
    "numberOfInjuries": 0, "numberOfDeaths": 0,
    "summary": "jane@example.com (212) 555-0100 1HGCM82633A004352",
}
RECALL = {
    "NHTSACampaignNumber": "26V100000", "component": "AIR BAGS",
    "reportReceivedDate": "27/06/2026", "potentialNumberOfUnitsAffected": 1200,
}
VEHICLE = Vehicle("Toyota", "Corolla", 2026)

def test_endpoint_response():
    response = Mock(status_code=200)
    response.json.return_value = {"Count": 1, "results": [COMPLAINT]}
    client = NHTSAClient(session=Mock(), pause=0)
    client.session.get.return_value = response
    assert len(client.fetch("complaints", VEHICLE)) == 1
    assert client.session.get.call_args.kwargs["params"]["modelYear"] == 2026

def test_invalid_response():
    response = Mock(status_code=200)
    response.json.return_value = {"Results": [COMPLAINT]}
    client = NHTSAClient(session=Mock(), pause=0)
    client.session.get.return_value = response
    with pytest.raises(NHTSAQueryError):
        client.fetch("complaints", VEHICLE)

def test_dates():
    assert parse_date("06/27/2026", "complaints") == "2026-06-27"
    assert parse_date("27/06/2026", "recalls") == "2026-06-27"
    assert parse_date("31/31/2026", "recalls") is None

def test_pii_and_allowlist():
    record = clean_record("complaints", COMPLAINT, VEHICLE)
    assert "summary" not in record
    assert record["fire"] is True
    assert "jane@example.com" not in json.dumps(record)
    provisional = clean_record("complaints", COMPLAINT, VEHICLE, include_narrative=True)
    assert "jane@example.com" not in provisional["summary_sanitized_provisional"]
    assert "1HGCM82633A004352" not in provisional["summary_sanitized_provisional"]
    with pytest.raises(ValueError):
        validate_document(provisional)

def test_recall_key_is_model_scoped():
    a = clean_record("recalls", RECALL, VEHICLE)
    b = clean_record("recalls", RECALL, Vehicle("Toyota", "Camry", 2026))
    assert a["record_id"] != b["record_id"]
    assert a["report_received_date"] == "2026-06-27"

def test_dedupe_and_missing_id():
    assert clean_record("complaints", {}, VEHICLE) is None
    c = clean_record("complaints", COMPLAINT, VEHICLE)
    assert len(deduplicate([c, c])) == 1

def test_collect_exports_and_mongo_dry_run(tmp_path: Path):
    client = Mock()
    client.fetch.side_effect = lambda kind, _: [COMPLAINT, COMPLAINT] if kind == "complaints" else [RECALL]
    rows, manifest = collect(client, ["complaints", "recalls"], ["Corolla"], [2026], 200, 10)
    assert len(rows) == 2 and manifest["raw_records_read_in_memory"] == 3
    write_outputs(rows, manifest, tmp_path)
    assert (tmp_path / "complaints_clean.csv").exists()
    assert (tmp_path / "recalls_clean.csv").exists()
    assert load_mongo(tmp_path / "nhtsa_clean.jsonl") == {"mode": "dry-run", "valid_records": 2}

def test_reject_unknown_mongo_field():
    record = clean_record("complaints", COMPLAINT, VEHICLE)
    validate_document(record)
    with pytest.raises(ValueError):
        validate_document({**record, "home_address": "secret"})
    with pytest.raises(ValueError):
        validate_document({**record, "pii_screened": False})

def test_redaction_is_best_effort():
    value = redact("a@b.com 212-555-0100 1HGCM82633A004352")
    for raw in ("a@b.com", "212-555-0100", "1HGCM82633A004352"):
        assert raw not in value

def test_pdf_is_metadata_only(tmp_path: Path):
    from pypdf import PdfWriter
    pdf = tmp_path / "context.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    with pdf.open("wb") as stream:
        writer.write(stream)
    with pytest.raises(ValueError):
        inspect_pdf(pdf, "https://www.nhtsa.gov/source.pdf", False)
    metadata = inspect_pdf(pdf, "https://www.nhtsa.gov/source.pdf", True)
    assert metadata["format"] == "PDF" and metadata["pages"] == 1
    assert metadata["keyword_counts"]["recall"] == 0
    save_metadata(metadata, tmp_path / "meta.json")
    assert json.loads((tmp_path / "meta.json").read_text())["structure"] == "unstructured"

def test_query_budget_reaches_both_kinds():
    client = Mock()
    client.fetch.side_effect = lambda kind, _: [COMPLAINT] if kind == "complaints" else [RECALL]
    rows, manifest = collect(client, ["complaints", "recalls"], ["Corolla"], [2026], 200, 2)
    assert len(rows) == 2 and manifest["queries_attempted"] == 2

def test_http_400_with_confirmed_empty_results():
    """NHTSA returns HTTP 400 for some valid, empty recalls/complaints queries."""
    response = Mock(status_code=400)
    response.json.return_value = {
        "Count": 0, "Message": "Results returned successfully", "results": []
    }
    client = NHTSAClient(session=Mock(), pause=0)
    client.session.get.return_value = response
    assert client.fetch("recalls", VEHICLE) == []
    response.json.return_value = {
        "count": 0, "message": "Results returned successfully", "Results": []
    }
    assert client.fetch("complaints", VEHICLE) == []

def test_http_400_other_error_still_raises():
    response = Mock(status_code=400)
    response.json.return_value = {"message": "Bad query", "results": []}
    client = NHTSAClient(session=Mock(), pause=0)
    client.session.get.return_value = response
    with pytest.raises(NHTSAQueryError, match="HTTP 400"):
        client.fetch("recalls", VEHICLE)

def test_manifest_diagnostics_with_duplicate_and_empty_result():
    client = Mock()
    client.fetch.side_effect = lambda kind, vehicle: (
        [COMPLAINT, COMPLAINT] if kind == "complaints" else []
    )
    rows, manifest = collect(
        client, ["complaints", "recalls"], ["Corolla"], [2026],
        limit=200, max_queries=2
    )
    assert len(rows) == 1
    assert manifest["unique_records_per_kind"] == {"complaints": 1, "recalls": 0}
    assert manifest["raw_records_per_kind"] == {"complaints": 2, "recalls": 0}
    assert manifest["deduplicated_per_kind"]["complaints"] == 1
    assert manifest["empty_queries_count"] == 1
    assert manifest["errors"] == []

def test_network_timeout_does_not_crash_collect():
    import requests
    client = NHTSAClient(session=Mock(), pause=0)
    client.session.get.side_effect = requests.Timeout("connection timed out")
    with pytest.raises(NHTSAQueryError, match="fallo de conexión"):
        client.fetch("complaints", VEHICLE)
    rows, manifest = collect(
        client, ["complaints"], ["Corolla"], [2026], limit=20, max_queries=1
    )
    assert rows == []
    assert len(manifest["errors"]) == 1
    assert manifest["queries_attempted"] == 1


def test_rerun_removes_old_csv_not_in_current_lot(tmp_path):
    complaint = clean_record("complaints", COMPLAINT, VEHICLE)
    recall = clean_record("recalls", RECALL, VEHICLE)
    write_outputs([complaint, recall], {"test": True}, tmp_path)
    assert (tmp_path / "complaints_clean.csv").exists()
    assert (tmp_path / "recalls_clean.csv").exists()
    write_outputs([complaint], {"test": True}, tmp_path)
    assert (tmp_path / "complaints_clean.csv").exists()
    assert not (tmp_path / "recalls_clean.csv").exists()


def test_official_nhtsa_component_pascalcase():
    """Los recalls oficiales usan Component (mayúscula), no component."""
    official_recall = {
        "NHTSACampaignNumber": "25V059000",
        "Component": "SEAT BELTS",
        "ReportReceivedDate": "06/02/2025",
    }
    row = clean_record("recalls", official_recall, Vehicle("Toyota", "Camry", 2025))
    assert row is not None
    assert row["component"] == "SEAT BELTS"
    assert row["report_received_date"] == "2025-02-06"
    assert "Summary" not in row
