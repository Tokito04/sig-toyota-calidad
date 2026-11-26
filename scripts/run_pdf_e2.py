"""python -m scripts.run_pdf_e2 --download --rights-reviewed"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

from src.extract.pdf_recalls import SOURCES, download_official_pdf, parse_part573


# Exportar únicamente atributos expresamente permitidos, incluso si en el futuro
# otra función añadiera accidentalmente campos narrativos o privados.
PDF_ALLOWED_FIELDS = {
    "source_format", "source_structure", "source_agency", "report_type",
    "source_url", "campaign_number", "submission_date", "manufacturer",
    "potentially_affected_campaign_total", "affected_count_scope",
    "vehicles", "vehicle_entries_found", "component_keyword_clues_unvalidated",
    "pdf_pages", "pages_with_extractable_text", "sha256",
    "manual_review_required", "rights_reviewed_by_operator", "extraction_status",
}
VEHICLE_ALLOWED_FIELDS = {"make", "model_as_reported", "model_year_start", "model_year_end"}


def write_report(records: list[dict], dest: Path) -> None:
    safe_records = []
    for item in records:
        clean = {key: value for key, value in item.items() if key in PDF_ALLOWED_FIELDS}
        clean["vehicles"] = [
            {key: value for key, value in vehicle.items() if key in VEHICLE_ALLOWED_FIELDS}
            for vehicle in item.get("vehicles", [])
        ]
        safe_records.append(clean)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "pdf_campaigns.json").write_text(
        json.dumps(safe_records, ensure_ascii=False, indent=2), encoding="utf-8")
    cols = ["campaign_number", "submission_date", "manufacturer",
            "potentially_affected_campaign_total", "affected_count_scope",
            "vehicle_entries_found", "pdf_pages", "extraction_status", "source_url", "sha256"]
    with (dest / "pdf_campaigns.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=cols)
        writer.writeheader()
        for item in safe_records:
            writer.writerow({k: item.get(k) for k in cols})


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF oficiales NHTSA → metadatos controlados E2")
    parser.add_argument("--campaigns", default=",".join(SOURCES),
                        help="Campañas autorizadas, separadas por coma")
    parser.add_argument("--download", action="store_true", help="Descarga desde static.nhtsa.gov")
    parser.add_argument("--rights-reviewed", action="store_true",
                        help="Declara revisadas las condiciones de uso NHTSA")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/pdf"))
    parser.add_argument("--out", type=Path, default=Path("data/interim/e2"))
    args = parser.parse_args()
    if not args.rights_reviewed:
        parser.error("Confirme revisión de condiciones de uso con --rights-reviewed")
    campaigns = list(dict.fromkeys(v.strip().upper().replace("-", "")
                               for v in args.campaigns.split(",") if v.strip()))
    if not campaigns:
        parser.error("Seleccione al menos una campaña")
    records = []
    errors = []
    for campaign in campaigns:
        try:
            path = args.raw_dir / f"RCLRPT_{campaign}.pdf"
            if args.download:
                download_official_pdf(campaign, path, rights_reviewed=True)
            record = parse_part573(path, campaign, rights_reviewed=True)
            records.append(record)
            print(f"{campaign}: {record['extraction_status']}, {record['vehicle_entries_found']} vehículos")
        except Exception as exc:
            # No incluir texto del PDF ni secretos en el mensaje de error.
            print(f"{campaign}: error procesando documento ({type(exc).__name__})")
            errors.append({"campaign": campaign, "error_type": type(exc).__name__})
    if records:
        write_report(records, args.out)
    print(json.dumps({"processed": len(records), "failures": errors,
                      "outputs": ["pdf_campaigns.json", "pdf_campaigns.csv"] if records else []},
                     ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
