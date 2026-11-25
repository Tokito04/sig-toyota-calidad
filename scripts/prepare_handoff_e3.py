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


def prepare(base: Path, output: Path) -> dict:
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
    # Conservar datos originales; señalar el centinela, no reemplazarlo sin aprobación.
    suspicious_dates = sum(row.get("date_of_incident") == "1969-12-31" for row in complaints)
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
        manifest = export_package(folder / "nhtsa_clean_v2.jsonl", folder, pdf)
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
            "incident_dates_1969_12_31_pending_review": suspicious_dates,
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
    args = parser.parse_args()
    report = prepare(args.base, args.out)
    print(json.dumps({k: v for k, v in report.items() if not k.endswith("sha256")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
