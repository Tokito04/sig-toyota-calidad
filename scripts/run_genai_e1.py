"""E1-02/E1-03 — CLI del clasificador asistido.

Solo baseline (sin red):
    python -m scripts.run_genai_e1 classify --input LOTE.jsonl --out data/e1_genai/<id>

Firmar revisión humana del lote (después de leerlo; declara si encontró PII):
    python -m scripts.run_genai_e1 sign-review --input LOTE.jsonl --reviewer-role E1 --no-pii-found

GenAI (requiere manifiesto, bandera y proveedor ``modulo:fabrica`` que el equipo aporte):
    python -m scripts.run_genai_e1 classify --input LOTE.jsonl --out ... \\
        --review-manifest LOTE.review.json --allow-external --provider paquete.modulo:crear

Comprobar que las categorías coinciden con la taxonomía de un release Gold E3:
    python -m scripts.run_genai_e1 check-taxonomy --release <release Gold E3>

Evaluar contra etiquetas humanas (columna categoria_humana):
    python -m scripts.run_genai_e1 evaluate --classifications .../classifications.jsonl \\
        --labels .../review_queue.csv
"""
from __future__ import annotations

import argparse
import csv
import importlib
import json
from pathlib import Path

from src.genai.classifier import classify_file, review_manifest_for
from src.genai.evaluation import evaluate, read_labels
from src.genai.schema import DEFAULT_CATEGORIES, load_categories, taxonomy_alignment
from src.transform.gold_extended import verify_run

TAXONOMY_DATASETS = ("vw_severidad", "gold_quejas_componentes", "gold_recalls_componentes")


def gold_categories(release: Path) -> set[str]:
    verify_run(release)  # integridad del release antes de leerlo
    seen = set()
    for name in TAXONOMY_DATASETS:
        with (release / (name + ".csv")).open(encoding="utf-8", newline="") as f:
            seen |= {row["categoria_taxonomia"] for row in csv.DictReader(f)}
    return seen


def load_provider(spec: str | None):
    if not spec:
        return None
    module, _, factory = spec.partition(":")
    if not module or not factory:
        raise SystemExit("--provider debe tener la forma modulo:fabrica")
    return getattr(importlib.import_module(module), factory)()


def main() -> None:
    parser = argparse.ArgumentParser(description="E1: clasificación asistida de quejas")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("classify")
    c.add_argument("--input", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--categories", type=Path, default=DEFAULT_CATEGORIES)
    c.add_argument("--review-manifest", type=Path)
    c.add_argument("--allow-external", action="store_true")
    c.add_argument("--provider")
    s = sub.add_parser("sign-review")
    s.add_argument("--input", type=Path, required=True)
    s.add_argument("--reviewer-role", required=True)
    pii = s.add_mutually_exclusive_group(required=True)
    pii.add_argument("--no-pii-found", action="store_true")
    pii.add_argument("--pii-found", action="store_true")
    s.add_argument("--notes", default="")
    k = sub.add_parser("check-taxonomy")
    k.add_argument("--release", type=Path, required=True)
    k.add_argument("--categories", type=Path, default=DEFAULT_CATEGORIES)
    e = sub.add_parser("evaluate")
    e.add_argument("--classifications", type=Path, required=True)
    e.add_argument("--labels", type=Path, required=True)
    e.add_argument("--categories", type=Path, default=DEFAULT_CATEGORIES)
    args = parser.parse_args()

    if args.command == "classify":
        summary = classify_file(args.input, args.out, load_categories(args.categories),
                                provider=load_provider(args.provider),
                                allow_external=args.allow_external,
                                review_manifest=args.review_manifest)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    elif args.command == "sign-review":
        manifest = review_manifest_for(args.input, reviewer_role=args.reviewer_role,
                                       pii_found=args.pii_found, notes=args.notes)
        target = args.input.with_suffix(".review.json")
        target.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
        print(f"Manifiesto de revisión: {target}")
    elif args.command == "check-taxonomy":
        result = taxonomy_alignment(load_categories(args.categories), gold_categories(args.release))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        raise SystemExit(0 if result["aligned"] else 1)
    else:
        cats = load_categories(args.categories)
        labels = read_labels(args.labels, cats.allowed, aliases=cats.aliases,
                             abstain=cats.abstain)
        print(json.dumps(evaluate(args.classifications, labels, cats.abstain),
                         indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
