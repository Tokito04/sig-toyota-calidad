"""Comprobar unidades de campañas NHTSA (sin textos crudos ni escrituras SQL).

Uso: python -m scripts.probe_recall_units_e2
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.extract.recall_campaign_units import inspect_campaign_units


def main() -> None:
    p = argparse.ArgumentParser(description="Diagnóstico seguro de unidades por campaña NHTSA")
    p.add_argument("--source", type=Path, default=Path("data/interim/e2/handoff_e3/stg_recalls_nhtsa.csv"))
    p.add_argument("--out", type=Path, default=Path("data/interim/e2/handoff_e3"))
    p.add_argument("--max-campaigns", type=int, default=50)
    args = p.parse_args()
    if not args.source.is_file():
        p.error("No está disponible el staging de recalls; ejecutar export_e2_e3")
    summary = inspect_campaign_units(args.source, args.out, max_campaigns=args.max_campaigns)
    # Solo estadísticas, sin mostrar campañas ni texto de respuesta NHTSA.
    print(json.dumps({
        "campaigns_queried": summary["campaigns_queried"],
        "status_counts": summary["status_counts"],
        "not_loaded_to_c1": summary["not_loaded_to_c1"],
    }, ensure_ascii=False))
    print("Revisar recall_campaign_units_summary.json y CSV local sin subirlos a GitHub")


if __name__ == "__main__":
    main()
