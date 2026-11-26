"""python -m scripts.run_e2 --models Corolla --years 2026 --limit 200"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path

from src.clean.nhtsa_clean import clean_record, deduplicate
from src.extract.nhtsa_api import NHTSAClient, NHTSAQueryError, Vehicle

def collect(client, kinds: list[str], models: list[str], years: list[int],
            limit: int, max_queries: int, include_narratives: bool = False):
    errors = []
    seen_queries = 0
    received = 0
    empty_queries = []
    rejected_without_id = {kind: 0 for kind in kinds}
    truncated_by_limit = {kind: 0 for kind in kinds}
    queries_per_kind = {kind: 0 for kind in kinds}
    received_per_kind = {kind: 0 for kind in kinds}
    by_kind = {kind: [] for kind in kinds}
    for model in models:
        for year in years:
            for kind in kinds:
                if seen_queries >= max_queries:
                    break
                if len(by_kind[kind]) >= limit:
                    continue
                vehicle = Vehicle("Toyota", model, year)
                seen_queries += 1
                queries_per_kind[kind] += 1
                try:
                    raw = client.fetch(kind, vehicle)
                except NHTSAQueryError as exc:
                    errors.append(str(exc))
                    continue
                received += len(raw)
                received_per_kind[kind] += len(raw)
                if not raw:
                    empty_queries.append({"kind": kind, "model": model, "model_year": year})
                for index, record in enumerate(raw):
                    safe = clean_record(kind, record, vehicle, include_narrative=include_narratives)
                    if safe:
                        by_kind[kind].append(safe)
                    else:
                        rejected_without_id[kind] += 1
                    if len(by_kind[kind]) >= limit:
                        truncated_by_limit[kind] += len(raw) - index - 1
                        break
            if seen_queries >= max_queries:
                break
        if seen_queries >= max_queries or all(len(by_kind[k]) >= limit for k in kinds):
            break
    unique_by_kind = {kind: deduplicate(by_kind[kind]) for kind in kinds}
    results = [row for kind in kinds for row in unique_by_kind[kind]]
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "api_source": "https://www.nhtsa.gov/nhtsa-datasets-and-apis",
        "queries_attempted": seen_queries, "raw_records_read_in_memory": received,
        "clean_records": len(results), "errors": errors, "limit_per_type": limit,
        "queries_per_kind": queries_per_kind,
        "raw_records_per_kind": received_per_kind,
        "unique_records_per_kind": {k: len(unique_by_kind[k]) for k in kinds},
        "deduplicated_per_kind": {k: len(by_kind[k]) - len(unique_by_kind[k]) for k in kinds},
        "rejected_missing_id_per_kind": rejected_without_id,
        "excluded_by_limit_per_kind": truncated_by_limit,
        "empty_queries": empty_queries, "empty_queries_count": len(empty_queries),
        "narratives_included_provisionally": include_narratives,
        "description": "Complaints son reportes públicos no verificados; queja-recall no implica causalidad.",
    }
    return results, manifest

def write_outputs(records: list[dict], manifest: dict, outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (outdir / "nhtsa_clean.jsonl").open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    for kind in ("complaints", "recalls"):
        sub = [row for row in records if row["record_type"] == kind]
        csv_path = outdir / f"{kind}_clean.csv"
        if sub:
            with csv_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(sub[0]))
                writer.writeheader()
                writer.writerows(sub)
        elif csv_path.exists():
            # Un lote parcial nunca debe dejar un CSV obsoleto de otra corrida.
            csv_path.unlink()
    (outdir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

def main():
    parser = argparse.ArgumentParser(description="E2: NHTSA → datos estructurados depurados")
    parser.add_argument("--models", default="Corolla,Camry,RAV4,Prius,bZ4X")
    parser.add_argument("--years", default="2023,2024,2025,2026")
    parser.add_argument("--kind", choices=("both", "complaints", "recalls"), default="both")
    parser.add_argument("--limit", type=int, default=200, help="Máximo por tipo")
    parser.add_argument("--max-queries", type=int, default=30)
    parser.add_argument("--out", type=Path, default=Path("data/interim/e2"))
    parser.add_argument("--include-narratives", action="store_true", help="Solo revisión humana local; bloqueado en Mongo")
    args = parser.parse_args()
    if not 1 <= args.limit <= 2000 or not 1 <= args.max_queries <= 250:
        parser.error("Límites fuera de rango")
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    years = [int(y) for y in args.years.split(",")]
    if any(y < 1990 or y > 2027 for y in years):
        parser.error("Año fuera de alcance")
    kinds = ["complaints", "recalls"] if args.kind == "both" else [args.kind]
    rows, manifest = collect(NHTSAClient(), kinds, models, years, args.limit,
                             args.max_queries, args.include_narratives)
    write_outputs(rows, manifest, args.out)
    print(json.dumps({k: v for k, v in manifest.items() if k != "errors"}, ensure_ascii=False))
    print("Por tipo:", json.dumps(manifest["unique_records_per_kind"], ensure_ascii=False))
    if manifest["empty_queries_count"]:
        print(f"Consultas sin registros: {manifest['empty_queries_count']}")
    if manifest["errors"]:
        print(f"Aviso: {len(manifest['errors'])} consultas fallidas; revisar manifest.json")

if __name__ == "__main__":
    main()
