"""Normalización por campos permitidos. Texto libre NO se exporta por defecto."""
from __future__ import annotations
from datetime import datetime
import hashlib
import re
from typing import Any
from src.extract.nhtsa_api import Vehicle

EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
PHONE = re.compile(r"(?<!\w)(?:\+?1[\s.\-]?)?\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}(?!\w)")
VIN = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b", re.I)
ADDRESS = re.compile(r"\b\d{1,6}\s+[A-Za-z][A-Za-z .'-]{2,45}\s(?:Street|St\.?|Ave\.?|Avenue|Road|Rd\.?|Blvd\.?|Drive|Dr\.?)\b", re.I)

def redact(text: Any) -> str:
    value = str(text or "")
    for regex, replacement in ((EMAIL, "[EMAIL]"), (PHONE, "[TELEFONO]"),
                               (VIN, "[VIN]"), (ADDRESS, "[DIRECCION]")):
        value = regex.sub(replacement, value)
    return value[:4000]

def parse_date(value: Any, kind: str) -> str | None:
    """NHTSA quejas MM/DD/YYYY; recalls DD/MM/YYYY; validar contra fuente."""
    if not value:
        return None
    formats = ["%Y-%m-%d", "%Y%m%d", "%m/%d/%Y" if kind == "complaints" else "%d/%m/%Y"]
    for fmt in formats:
        try:
            return datetime.strptime(str(value).strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None

def flag(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if value in (1, "1", "Y", "y", "true", "True"):
        return True
    if value in (0, "0", "N", "n", "false", "False"):
        return False
    return None

def nonnegative_int(value: Any) -> int | None:
    try:
        number = int(value)
        return number if number >= 0 else None
    except (ValueError, TypeError):
        return None

def identifier(value: Any) -> str | None:
    result = str(value).strip() if value is not None else ""
    return result or None

def clean_record(kind: str, source: dict[str, Any], vehicle: Vehicle,
                 include_narrative: bool = False) -> dict[str, Any] | None:
    if kind not in ("complaints", "recalls"):
        raise ValueError(kind)
    external_id = identifier(
        source.get("odiNumber") if kind == "complaints"
        else source.get("NHTSACampaignNumber") or source.get("campaignNumber")
    )
    if not external_id:
        return None
    record_id = hashlib.sha256(
        f"{kind}|{external_id}|{vehicle.make}|{vehicle.model}|{vehicle.model_year}".encode()
    ).hexdigest()[:32]
    fields: dict[str, Any] = {
        "record_id": record_id, "record_type": kind, "external_id": external_id,
        "make": vehicle.make, "model": vehicle.model, "model_year": vehicle.model_year,
        "component": redact(source.get("components") or source.get("component") or source.get("Component") or ""),
        "source": "NHTSA_API",
        "data_nature": "public_report_unverified" if kind == "complaints" else "public_recall",
        "schema_version": "e2-v1", "pii_screened": True,
    }
    if kind == "complaints":
        fields.update({
            "date_complaint_filed": parse_date(source.get("dateComplaintFiled"), kind),
            "date_of_incident": parse_date(source.get("dateOfIncident"), kind),
            "crash": flag(source.get("crash")), "fire": flag(source.get("fire")),
            "number_of_injuries": nonnegative_int(source.get("numberOfInjuries")),
            "number_of_deaths": nonnegative_int(source.get("numberOfDeaths")),
        })
    else:
        outside = source.get("parkOutside")
        fields.update({
            "report_received_date": parse_date(source.get("reportReceivedDate") or source.get("ReportReceivedDate"), kind),
            "units_affected": nonnegative_int(source.get("potentialNumberOfUnitsAffected")),
            "park_it": flag(source.get("parkIt")),
            "park_outside": flag(outside if outside is not None else source.get("parkOutSide")),
        })
    if include_narrative:
        fields["summary_sanitized_provisional"] = redact(source.get("summary"))
        fields["manual_text_review_required"] = True
    return fields

def deduplicate(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for record in records:
        unique[record["record_id"]] = record
    return list(unique.values())
