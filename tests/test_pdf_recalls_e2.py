"""Pruebas offline: PDF generado de prueba con la estructura del informe Part 573.
La fuente oficial real se debe procesar separadamente con --download.
"""
import json
from pathlib import Path
import pytest
from reportlab.pdfgen import canvas

from src.extract.pdf_recalls import SOURCES, parse_part573, validated_source
from scripts.run_pdf_e2 import write_report


def sample_pdf(path: Path, campaign: str, count: str, date: str, vehicles: list[str]):
    pdf = canvas.Canvas(str(path))
    pdf.setFont("Helvetica", 9)
    lines = ["Part 573 Safety Recall Report", "Manufacturer Name: Toyota Motor Engineering & Manufacturing",
             f"Submission Date: {date}", f"NHTSA Recall No.: {campaign}",
             f"Number of potentially involved: {count}",
             "Address: 6565 Headquarters Drive", "Phone: 1-800-331-4331"]
    lines.extend(vehicles)
    lines.extend(["Vehicle Type:", "Description of the Safety Risk: Brake may be loose.",
                  "Component Description: Brake Caliper Mounting Bracket Bolt"])
    y = 750
    for line in lines:
        pdf.drawString(54, y, line)
        y -= 23
    pdf.save()


def test_parse_rav4_and_no_contact_leak(tmp_path):
    source = tmp_path / "rav4.pdf"
    sample_pdf(source, "24V-911", "70", "DEC 05, 2024", [
        "Vehicle 1 : 2024-2024 Toyota RAV4",
        "Vehicle Type:",
        "Vehicle 2 : 2025-2025 Lexus NX",
    ])
    data = parse_part573(source, "24V911", rights_reviewed=True)
    assert data["campaign_number"] == "24V911"
    assert data["submission_date"] == "2024-12-05"
    assert data["potentially_affected_campaign_total"] == 70
    assert data["vehicle_entries_found"] == 2
    assert {v["make"] for v in data["vehicles"]} == {"TOYOTA", "LEXUS"}
    assert data["affected_count_scope"] == "CAMPAIGN_TOTAL_NOT_PER_MODEL"
    assert "6565" not in json.dumps(data)
    assert "1-800-331-4331" not in json.dumps(data)
    assert "Brake may be loose" not in json.dumps(data)
    assert data["manual_review_required"] is True


def test_parse_camry(tmp_path):
    path = tmp_path / "camry.pdf"
    sample_pdf(path, "25V-059", "40,922", "FEB 06, 2025", [
        "Vehicle 1 : 2025-2025 Toyota Camry Hybrid", "Vehicle Type:"])
    data = parse_part573(path, "25V059", rights_reviewed=True)
    assert data["potentially_affected_campaign_total"] == 40922
    assert data["vehicles"][0]["model_as_reported"] == "Camry Hybrid"
    assert data["extraction_status"] == "provisional_complete"


def test_mismatched_campaign_rejected(tmp_path):
    pdf = tmp_path / "other.pdf"
    sample_pdf(pdf, "25V-059", "40,922", "FEB 06, 2025", ["Vehicle 1: 2025-2025 Toyota Camry Hybrid", "Vehicle Type:"])
    with pytest.raises(ValueError, match="diferente"):
        parse_part573(pdf, "24V911", rights_reviewed=True)


def test_rights_and_source_restricted(tmp_path):
    assert validated_source("24V-911") == SOURCES["24V911"]
    with pytest.raises(ValueError, match="no autorizada"):
        validated_source("25V999")
    with pytest.raises(ValueError, match="condiciones"):
        parse_part573(tmp_path / "missing.pdf", "24V911", rights_reviewed=False)


def test_report_exports_allowlist(tmp_path):
    out = tmp_path / "interim"
    item = {"campaign_number": "24V911", "submission_date": "2024-12-05",
            "potentially_affected_campaign_total": 70, "vehicle_entries_found": 2,
            "pdf_pages": 4, "extraction_status": "provisional_complete", "source_url": SOURCES["24V911"],
            "sha256": "abc", "affected_count_scope": "CAMPAIGN_TOTAL_NOT_PER_MODEL",
            "manufacturer": "Toyota Motor Engineering & Manufacturing", "private_fulltext": "PRIVATE"}
    write_report([item], out)
    text = (out / "pdf_campaigns.csv").read_text()
    assert "PRIVATE" not in text
    assert "PRIVATE" not in (out / "pdf_campaigns.json").read_text()
    assert "24V911" in text
