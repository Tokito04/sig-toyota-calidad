"""Preparación local, versionada y sin escrituras en bases de datos del handoff E2."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from src.extract.recall_campaign_units import CAMPAIGN_ID, COLUMNS, STATUSES
from src.load.mongo_loader import read_docs
from src.transform.e2_e3 import export_package, text_field


def unique_records(rows):
    indexed = {}
    for row in rows:
        key = row["record_id"]
        expected = hashlib.sha256(
            "|".join(str(row[k]) for k in (
                "record_type", "external_id", "make", "model", "model_year"
            )).encode()
        ).hexdigest()[:32]
        if key != expected or key in indexed:
            raise ValueError("Identidad de registro incorrecta o duplicada")
        indexed[key] = row
    return indexed


def validate_units(path, summary_path, campaigns):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Columnas inesperadas en CSV de unidades")
        seen = set()
        for row in reader:
            cid = row["campaign_number"]
            if (None in row or not CAMPAIGN_ID.fullmatch(cid) or cid in seen
                    or row["status"] != "present"
                    or row["source_endpoint"] != "NHTSA_CAMPAIGN_NUMBER"
                    or not re.fullmatch(r"[0-9]+", row["campaign_total_units"] or "")):
                raise ValueError("Campaña duplicada, cantidad inválida o cobertura incompleta")
            seen.add(cid)
    if seen != campaigns:
        raise ValueError("Las campañas del CSV no coinciden con los recalls corregidos")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    expected_counts = {status: len(seen) if status == "present" else 0 for status in STATUSES}
    if (summary.get("campaigns_queried") != len(seen)
            or summary.get("status_counts") != expected_counts
            or summary.get("source") != "NHTSA_CAMPAIGN_NUMBER"
            or summary.get("not_loaded_to_c1") is not True):
        raise ValueError("Resumen de consulta por campaña no coincide con CSV")
    # No copiar texto arbitrario desde el resumen; solo campos requeridos.
    return {
        "campaigns_queried": len(seen), "status_counts": expected_counts,
        "source": "NHTSA_CAMPAIGN_NUMBER", "not_loaded_to_c1": True,
        "checked_utc": text_field(summary.get("checked_utc"), "checked_utc"),
    }


def prepare(base: Path, output: Path, *, apply_dq_fecha_01: bool = False) -> dict:
    if output.exists():
        raise ValueError("La carpeta de entrega existe; elegir otra para preservar la evidencia")
    original = base / "nhtsa_clean.jsonl"
    refreshed = base / "recalls_refresh_v2" / "nhtsa_clean.jsonl"
    pdf = base / "pdf_campaigns.json"
    units = base / "handoff_e3" / "recall_campaign_units_review.csv"
    summary_path = units.with_name("recall_campaign_units_summary.json")
    old = unique_records(read_docs(original))
    new = unique_records(read_docs(refreshed))
    recalls = {key: row for key, row in old.items() if row["record_type"] == "recalls"}
    complaints = [row for row in old.values() if row["record_type"] == "complaints"]
    if not recalls or not complaints or recalls.keys() != new.keys():
        raise ValueError("El lote corregido no conserva exactamente los IDs originales de recalls")
    corrected = []
    for key, row in recalls.items():
        if new[key]["record_type"] != "recalls":
            raise ValueError("El lote corregido contiene un tipo no esperado")
        component = text_field(new[key].get("component"), "component", limit=600)
        corrected.append({**row, "component": component})
    campaigns = {row["external_id"] for row in corrected}
    summary = validate_units(units, summary_path, campaigns)
    merged = complaints + corrected
    # El ajuste es optativo y solo cubre el caso concreto comprobado en origen.
    suspicious = [row for row in complaints if row.get("date_of_incident") == "1969-12-31"]
    changes = []
    if apply_dq_fecha_01:
        if len(suspicious) != 1:
            raise ValueError("DQ-FECHA-01 requiere exactamente el caso revisado")
        row = suspicious[0]
        if (row.get("make"), row.get("model"), row.get("model_year"),
                row.get("date_complaint_filed")) != ("Toyota", "Camry", 2023, "2026-01-27"):
            raise ValueError("DQ-FECHA-01: caso distinto del verificado")
        changes.append({
            "rule_id": "DQ-FECHA-01",
            "source_record_id": row["record_id"],
            "field": "date_of_incident",
            "original_value": "1969-12-31",
            "analytical_value": None,
            "reason": "Fecha incompatible con año-modelo; fuente NHTSA confirmada por operador",
            "source_date_as_reported": "12/31/1969",
            "approval_status": "PROPOSED_PENDING_E3",
        })
    changed_ids = {change["source_record_id"] for change in changes}
    analytical = [
        {**row, "date_of_incident": None} if row["record_id"] in changed_ids else row
        for row in merged
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp) / "package"
        folder.mkdir()
        def jsonl(path, rows):
            with path.open("w", encoding="utf-8") as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        jsonl(folder / "nhtsa_clean_v2.jsonl", merged)
        jsonl(folder / "recalls_clean_v2.jsonl", corrected)
        stage_source = folder / "nhtsa_clean_v2.jsonl"
        if changes:
            stage_source = folder / "nhtsa_analytical_v3.jsonl"
            jsonl(stage_source, analytical)
            (folder / "dq_fecha_01_changes.json").write_text(
                json.dumps(changes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        manifest = export_package(stage_source, folder, pdf)
        if changes:
            manifest["analytical_source_file"] = stage_source.name
            manifest["original_source_sha256"] = hashlib.sha256(
                (folder / "nhtsa_clean_v2.jsonl").read_bytes()
            ).hexdigest()
            manifest["quality_rule"] = "DQ-FECHA-01"
            manifest["quality_rule_approval"] = "PROPOSED_PENDING_E3"
            (folder / "manifest_e2_e3.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        shutil.copyfile(units, folder / units.name)
        (folder / summary_path.name).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        # Solo el manifiesto agregado se imprime; los archivos reales permanecen locales.
        report = {
            "counts": manifest["counts"],
            "recall_campaigns": len(campaigns),
            "recall_components_missing": 0,
            "distinct_recall_components": len({r["component"] for r in corrected}),
            "recall_ids_preserved": len(corrected),
            "campaign_units_present": len(campaigns),
            "conflicts_per_type": manifest["conflicts_per_type"],
            "pdf_campaigns": manifest["pdf_campaigns"],
            "pdf_vehicle_entries": manifest["pdf_vehicle_entries"],
            "incident_dates_1969_12_31_pending_review": len(suspicious) - len(changes),
            "dq_fecha_01_analytical_nulls_applied": len(changes),
            "dq_fecha_01_approval": "PROPOSED_PENDING_E3" if changes else "NOT_APPLIED",
            "analytical_incident_date_nulls": manifest["null_counts"]["complaints"]["fecha_incidente"],
            "privacy_manual_review_required": True,
            "ready_for_direct_c1_load": False,
            "atlas_write_performed": False,
            "input_sha256": {
                label: hashlib.sha256(p.read_bytes()).hexdigest()
                for label, p in (("original", original), ("refreshed_recalls", refreshed),
                                 ("pdf_metadata", pdf), ("campaign_units", units),
                                 ("campaign_units_summary", summary_path))
            },
            "file_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(folder.iterdir()) if p.is_file()
            },
        }
        (folder / "handoff_validation.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        folder.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=Path("data/interim/e2"))
    parser.add_argument("--out", type=Path, default=Path("data/interim/e2/handoff_e3_review"))
    parser.add_argument(
        "--apply-dq-fecha-01", action="store_true",
        help="Proponer NULL analítico solo para el caso verificado; conserva el original",
    )
    args = parser.parse_args()
    report = prepare(args.base, args.out, apply_dq_fecha_01=args.apply_dq_fecha_01)
    print(json.dumps({k: v for k, v in report.items() if not k.endswith("sha256")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
