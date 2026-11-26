"""Pruebas offline del endpoint adicional de campañas sin narrativas ni secretos."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from src.extract.recall_campaign_units import (
    CAMPAIGN_ENDPOINT,
    campaign_ids,
    classify_campaign,
    inspect_campaign_units,
)


def stage(tmp_path: Path, ids: list[str]) -> Path:
    path = tmp_path / "stg_recalls_nhtsa.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("campaign_number", "model"))
        writer.writeheader()
        for i, cid in enumerate(ids):
            writer.writerow({"campaign_number": cid, "model": f"MODEL{i}"})
    return path


def api_row(campaign="25V059000", affected=40922) -> dict:
    return {
        "NHTSACampaignNumber": campaign,
        "PotentialNumberofUnitsAffected": affected,
        "Summary": "Do not export any raw narrative!",
        "Remedy": "Please call 555-555-5555",
        "Notes": "PII must not leave the process",
    }


def test_campaign_ids_deduplicate_and_reject_malformed(tmp_path):
    src = stage(tmp_path, ["25V059000", "24V911000", "25V059000"])
    assert campaign_ids(src) == ["24V911000", "25V059000"]
    with pytest.raises(ValueError, match="patrón"):
        campaign_ids(stage(tmp_path, ["=CSVFORMULA"]))


def test_official_case_sensitive_field_extracted_at_campaign_level():
    assert classify_campaign({"results": [api_row()]}, "25V059000") == ("present", 40922)
    assert classify_campaign({"results": [api_row(affected=0)]}, "25V059000") == ("present", 0)
    assert classify_campaign({
        "results": [{"NHTSACampaignNumber": "25V059000", "potentialNumberOfUnitsAffected": 40922}]
    }, "25V059000") == ("missing", None)


def test_inconsistent_or_wrong_campaign_never_assigned():
    assert classify_campaign({
        "results": [api_row(affected=100), api_row(affected=200)]
    }, "25V059000") == ("inconsistent", None)
    assert classify_campaign({
        "results": [api_row(campaign="24V911000")]
    }, "25V059000") == ("unexpected_campaign", None)
    assert classify_campaign({"results": []}, "25V059000") == ("no_record", None)


def test_probe_queries_unique_campaigns_and_exports_no_free_text(tmp_path):
    src = stage(tmp_path, ["25V059000", "25V059000", "24V911000"])
    fake = Mock()
    first = Mock(status_code=200)
    first.json.return_value = {"Count": 1, "results": [api_row("24V911000", 70)]}
    second = Mock(status_code=200)
    second.json.return_value = {"Count": 1, "results": [api_row("25V059000", 40922)]}
    fake.get.side_effect = [first, second]
    summary = inspect_campaign_units(src, tmp_path / "out", session=fake, pause=0)
    assert summary["campaigns_queried"] == 2
    assert summary["status_counts"]["present"] == 2
    assert summary["not_loaded_to_c1"] is True
    assert fake.get.call_count == 2
    for c in fake.get.call_args_list:
        assert c.args[0] == CAMPAIGN_ENDPOINT
        assert c.kwargs["allow_redirects"] is False
    csv_text = (tmp_path / "out" / "recall_campaign_units_review.csv").read_text()
    assert "24V911000" in csv_text
    assert "40922" in csv_text
    assert "Do not export" not in csv_text
    assert "555-555" not in csv_text
    text = (tmp_path / "out" / "recall_campaign_units_summary.json").read_text()
    assert "Do not export" not in text
    assert json.loads(text)["status_counts"]["missing"] == 0


def test_failure_only_marks_campaign_no_data_leak(tmp_path):
    src = stage(tmp_path, ["25V059000"])
    fake = Mock()
    fake.get.side_effect = requests.Timeout("private contact hidden")
    summary = inspect_campaign_units(src, tmp_path / "out", session=fake, pause=0)
    assert summary["status_counts"]["api_error"] == 1
    contents = (tmp_path / "out" / "recall_campaign_units_review.csv").read_text()
    assert "private contact hidden" not in contents
    assert "25V059000" in contents
    assert "api_error" in contents


def test_refuses_excess_campaigns_before_network(tmp_path):
    src = stage(tmp_path, ["25V059000", "24V911000"])
    fake = Mock()
    with pytest.raises(ValueError, match="límite"):
        inspect_campaign_units(src, tmp_path / "out", max_campaigns=1, session=fake)
    fake.get.assert_not_called()
