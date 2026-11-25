"""Paquete staging E2→E3 (propuesto): sin conexión ni escrituras a PostgreSQL.

La granularidad original de E2 se preserva; ningún conflicto de campaña
u ODI se resuelve por selección arbitraria o suma de unidades.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse
import csv
import json
import re

from src.clean.nhtsa_clean import ADDRESS, EMAIL, PHONE, VIN
from src.load.mongo_loader import read_docs

VERSION = "e2-e3-v0.1"

QUEJA_COLS = (
    "source_record_id", "odi_number", "make", "model", "model_year",
    "nhtsa_component_raw", "fecha_queja", "fecha_incidente",
    "crash", "fire", "number_of_injuries", "number_of_deaths",
)
RECALL_COLS = (
    "source_record_id", "campaign_number", "make", "model", "model_year",
    "nhtsa_component_raw", "fecha_reporte", "units_affected_source",
    "park_it", "park_outside",
)
CONFLICT_COLS = (
    "record_type", "natural_key", "record_count",
    "distinct_vehicles", "distinct_components", "reason",
)
PDF_CAMPAIGN_COLS = (
    "campaign_number", "submission_date", "manufacturer",
    "potentially_affected_campaign_total", "affected_count_scope",
    "vehicle_entries_found", "source_url", "sha256", "extraction_status",
)
PDF_VEHICLE_COLS = (
    "campaign_number", "make", "model_as_reported",
    "model_year_start", "model_year_end", "source_url",
)
SAFE_PDF_FIELDS = {
    "source_format", "source_structure", "source_agency", "report_type",
    "source_url", "campaign_number", "submission_date", "manufacturer",
    "potentially_affected_campaign_total", "affected_count_scope",
    "vehicles", "vehicle_entries_found", "component_keyword_clues_unvalidated",
    "pdf_pages", "pages_with_extractable_text", "sha256",
    "manual_review_required", "rights_reviewed_by_operator", "extraction_status",
}
SAFE_VEHICLE_FIELDS = {
    "make", "model_as_reported", "model_year_start", "model_year_end",
}
HEX32 = re.compile(r"[a-f0-9]{32}\Z")
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
CAMPAIGN_SHORT = re.compile(r"\d{2}V\d{3}\Z")


def text_field(value: object, label: str, *, optional: bool = False, limit: int = 200) -> str:
    if value is None and optional:
        return ""
    if not isinstance(value, str) or not value.strip():
        if optional and value == "":
            return ""
        raise ValueError(f"{label}: texto obligatorio inválido")
    if len(value) > limit or any(ord(ch) < 32 for ch in value):
        raise ValueError(f"{label}: longitud o controles inválidos")
    if value.lstrip()[0] in ("=", "+", "-", "@"):
        raise ValueError(f"{label}: texto incompatible con exportación CSV segura")
    if any(pattern.search(value) for pattern in (EMAIL, PHONE, VIN, ADDRESS)):
        raise ValueError(f"{label}: posible dato personal en campo permitido")
    return value


def iso_or_blank(value: object, label: str) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{label}: fecha no textual")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{label}: fecha ISO inválida") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{label}: fecha debe ser YYYY-MM-DD")
    return value


def int_or_blank(value: object, label: str) -> int | str:
    if value is None:
        return ""
    if type(value) is not int or value < 0:
        raise ValueError(f"{label}: entero no negativo o null requerido")
    return value


def bool_or_blank(value: object, label: str) -> str:
    if value is None:
        return ""
    if type(value) is not bool:
        raise ValueError(f"{label}: booleano o null requerido")
    return "true" if value else "false"


def _vehicle(row: dict) -> dict:
    make = text_field(row.get("make"), "make", limit=60)
    model = text_field(row.get("model"), "model", limit=100)
    year = row.get("model_year")
    if type(year) is not int or not 1990 <= year <= 2030:
        raise ValueError("model_year: año inválido")
    return {"make": make, "model": model, "model_year": year}


def _stage_record(item: dict) -> tuple[str, dict, str]:
    if item.get("source") != "NHTSA_API" or item.get("schema_version") != "e2-v1":
        raise ValueError("Registro sin origen o versión E2 permitidos")
    if item.get("pii_screened") is not True:
        raise ValueError("Registro no saneado automáticamente")
    rid = text_field(item.get("record_id"), "record_id")
    if not HEX32.fullmatch(rid):
        raise ValueError("record_id debe ser SHA256 truncado a 32 hex")
    ext = text_field(item.get("external_id"), "external_id", limit=80)
    vehicle = _vehicle(item)
    component = text_field(
        item.get("component"), "component", optional=True, limit=600
    )
    base = {
        "source_record_id": rid, **vehicle,
        "nhtsa_component_raw": component,
    }
    kind = item.get("record_type")
    if kind == "complaints":
        staged = {
            **base,
            "odi_number": ext,
            "fecha_queja": iso_or_blank(item.get("date_complaint_filed"), "date_complaint_filed"),
            "fecha_incidente": iso_or_blank(item.get("date_of_incident"), "date_of_incident"),
            "crash": bool_or_blank(item.get("crash"), "crash"),
            "fire": bool_or_blank(item.get("fire"), "fire"),
            "number_of_injuries": int_or_blank(item.get("number_of_injuries"), "number_of_injuries"),
            "number_of_deaths": int_or_blank(item.get("number_of_deaths"), "number_of_deaths"),
        }
        return kind, staged, ext
    if kind == "recalls":
        staged = {
            **base,
            "campaign_number": ext,
            "fecha_reporte": iso_or_blank(item.get("report_received_date"), "report_received_date"),
            "units_affected_source": int_or_blank(item.get("units_affected"), "units_affected"),
            "park_it": bool_or_blank(item.get("park_it"), "park_it"),
            "park_outside": bool_or_blank(item.get("park_outside"), "park_outside"),
        }
        return kind, staged, ext
    raise ValueError("Tipo de registro distinto de complaints/recalls")


def _read_pdf_context(path: Path) -> tuple[list[dict], list[dict]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("PDF: se requiere lista de informes")
    campaigns, vehicles = [], []
    seen_campaigns: set[str] = set()
    for item in raw:
        if not isinstance(item, dict) or set(item) - SAFE_PDF_FIELDS:
            raise ValueError("PDF: campos fuera de contrato")
        if item.get("source_format") != "PDF" or item.get("source_agency") != "NHTSA":
            raise ValueError("PDF: origen no válido")
        key = text_field(item.get("campaign_number"), "pdf.campaign")
        if not CAMPAIGN_SHORT.fullmatch(key) or key in seen_campaigns:
            raise ValueError("PDF: campaña inválida o repetida")
        seen_campaigns.add(key)
        url = text_field(item.get("source_url"), "pdf.url", limit=400)
        parts = urlparse(url)
        if parts.scheme != "https" or parts.hostname != "static.nhtsa.gov":
            raise ValueError("PDF: URL de origen no autorizada")
        digest = text_field(item.get("sha256"), "pdf.sha256", limit=64)
        if not HEX64.fullmatch(digest):
            raise ValueError("PDF: SHA-256 inválido")
        scope = item.get("affected_count_scope")
        if scope != "CAMPAIGN_TOTAL_NOT_PER_MODEL":
            raise ValueError("PDF: total de campaña sin granularidad declarada")
        count = int_or_blank(item.get("potentially_affected_campaign_total"), "pdf.units")
        if count == "":
            raise ValueError("PDF: cifra total de campaña ausente")
        group = item.get("vehicles")
        if not isinstance(group, list) or not group:
            raise ValueError("PDF: faltan vehículos")
        reported_count = item.get("vehicle_entries_found")
        if type(reported_count) is not int or reported_count != len(group):
            raise ValueError("PDF: cantidad de vehículos inconsistente")
        campaigns.append({
            "campaign_number": key,
            "submission_date": iso_or_blank(item.get("submission_date"), "pdf.submission_date"),
            "manufacturer": text_field(item.get("manufacturer"), "pdf.manufacturer"),
            "potentially_affected_campaign_total": count,
            "affected_count_scope": scope,
            "vehicle_entries_found": len(group),
            "source_url": url,
            "sha256": digest,
            "extraction_status": text_field(item.get("extraction_status"), "pdf.status"),
        })
        for row in group:
            if not isinstance(row, dict) or set(row) - SAFE_VEHICLE_FIELDS:
                raise ValueError("PDF: vehículo fuera de lista blanca")
            first, last = row.get("model_year_start"), row.get("model_year_end")
            if type(first) is not int or type(last) is not int or not 1990 <= first <= last <= 2030:
                raise ValueError("PDF: rango de años inválido")
            vehicles.append({
                "campaign_number": key,
                "make": text_field(row.get("make"), "pdf.vehicle.make"),
                "model_as_reported": text_field(row.get("model_as_reported"), "pdf.vehicle.model"),
                "model_year_start": first,
                "model_year_end": last,
                "source_url": url,
            })
    return campaigns, vehicles


def _write_csv(path: Path, fields: tuple[str, ...], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def export_package(source: Path, destination: Path, pdf: Path | None = None) -> dict:
    """Crea entrega de staging; no escribe MongoDB ni PostgreSQL."""
    docs = read_docs(source)
    staged: dict[str, list[dict]] = {"complaints": [], "recalls": []}
    natural: dict[tuple[str, str], list[dict]] = defaultdict(list)
    record_ids = set()
    for item in docs:
        kind, row, ext = _stage_record(item)
        rid = row["source_record_id"]
        if rid in record_ids:
            raise ValueError("Lote con record_id duplicado; regenerar E2")
        record_ids.add(rid)
        staged[kind].append(row)
        natural[(kind, ext)].append(row)

    conflicts = []
    for (kind, natural_key), rows in sorted(natural.items()):
        if len(rows) <= 1:
            continue
        conflicts.append({
            "record_type": kind,
            "natural_key": natural_key,
            "record_count": len(rows),
            "distinct_vehicles": len({
                (r["make"], r["model"], r["model_year"]) for r in rows
            }),
            "distinct_components": len({r["nhtsa_component_raw"] for r in rows}),
            "reason": "C1_UNIQUE_NATURAL_KEY_REQUIRES_E3_DECISION",
        })
    for rows in staged.values():
        rows.sort(key=lambda item: item["source_record_id"])

    pdf_campaigns, pdf_vehicles = ([], [])
    if pdf is not None:
        pdf_campaigns, pdf_vehicles = _read_pdf_context(pdf)
        pdf_campaigns.sort(key=lambda item: item["campaign_number"])
        pdf_vehicles.sort(key=lambda item: (
            item["campaign_number"], item["make"],
            item["model_as_reported"], item["model_year_start"],
        ))
    null_counts = {
        kind: {field: sum(row[field] == "" for row in rows)
               for field in (("fecha_queja", "fecha_incidente", "number_of_injuries",
                              "number_of_deaths") if kind == "complaints"
                             else ("fecha_reporte", "units_affected_source"))}
        for kind, rows in staged.items()
    }
    manifest = {
        "contract_version": VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": sha256(source.read_bytes()).hexdigest(),
        "pdf_sha256": sha256(pdf.read_bytes()).hexdigest() if pdf is not None else None,
        "counts": {key: len(value) for key, value in staged.items()},
        "conflicting_natural_keys": len(conflicts),
        "conflicts_per_type": {
            kind: sum(c["record_type"] == kind for c in conflicts)
            for kind in staged
        },
        "pdf_campaigns": len(pdf_campaigns), "pdf_vehicle_entries": len(pdf_vehicles),
        "null_counts": null_counts,
        "staging_only": True,
        "ready_for_direct_c1_load": False,
        "requires_e3_approval": True,
        "privacy_note": "Lista blanca, sin narrativas; revisión manual de la muestra requerida",
        "data_caveat": "Muestra parcial no representativa; recalls y quejas no prueban causalidad",
    }
    destination.mkdir(parents=True, exist_ok=True)
    _write_csv(destination / "stg_quejas_nhtsa.csv", QUEJA_COLS, staged["complaints"])
    _write_csv(destination / "stg_recalls_nhtsa.csv", RECALL_COLS, staged["recalls"])
    _write_csv(destination / "stg_conflictos_c1.csv", CONFLICT_COLS, conflicts)
    if pdf is not None:
        _write_csv(destination / "stg_pdf_campanas_contexto.csv", PDF_CAMPAIGN_COLS, pdf_campaigns)
        _write_csv(destination / "stg_pdf_vehiculos_contexto.csv", PDF_VEHICLE_COLS, pdf_vehicles)
    else:
        for stale in ("stg_pdf_campanas_contexto.csv", "stg_pdf_vehiculos_contexto.csv"):
            path = destination / stale
            if path.is_file():
                path.unlink()
    (destination / "manifest_e2_e3.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest
