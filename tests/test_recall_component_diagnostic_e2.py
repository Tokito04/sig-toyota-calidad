"""Diagnóstico del componente NHTSA sin red ni narrativas en la salida."""
from unittest.mock import Mock

from scripts.diagnose_recall_component_e2 import diagnose
from src.extract.nhtsa_api import Vehicle


VEHICLE = Vehicle("Toyota", "RAV4", 2024)


def test_diagnostic_detects_component_in_raw_and_clean_without_exposing_text():
    client = Mock()
    client.fetch.return_value = [{
        "NHTSACampaignNumber": "24V911000",
        "Component": "SERVICE BRAKES",
        "ReportReceivedDate": "05/12/2024",
        "Summary": "SENSITIVE TEXT - SHOULD NOT BE EXPORTED",
    }]
    output = diagnose(client, VEHICLE)
    assert output["local_code_recognizes_Component"]
    assert output["component_field_names_in_raw"] == ["Component"]
    assert output["raw_nonempty_recognized_component"] == 1
    assert output["clean_nonempty_component"] == 1
    assert "SENSITIVE" not in str(output)
    assert "24V911000" not in str(output)


def test_diagnostic_reports_missing_component_with_no_guess():
    client = Mock()
    client.fetch.return_value = [{
        "NHTSACampaignNumber": "24V911000",
        "ReportReceivedDate": "05/12/2024",
    }]
    output = diagnose(client, VEHICLE)
    assert output["raw_count"] == 1
    assert output["component_field_names_in_raw"] == []
    assert output["raw_nonempty_recognized_component"] == 0
    assert output["clean_nonempty_component"] == 0
