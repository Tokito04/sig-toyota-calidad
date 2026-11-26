"""E1-04 — evaluar alertas sobre un release Gold E3 concreto.

    python -m scripts.run_alerts_e1 --release data/e3_runs/complete-<id>/gold/run-<id> \\
        --out data/e1_alerts/<id>

Usar la ruta ``release`` del reporte E3 (no buscar "el último" directorio).
"""
import argparse
import json
from pathlib import Path

from src.automation.alerts import DEFAULT_RULES, evaluate_release, load_rules, write_alerts


def main() -> None:
    parser = argparse.ArgumentParser(description="E1: alertas por umbral sobre Gold E3")
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    args = parser.parse_args()
    result = evaluate_release(args.release, load_rules(args.rules))
    summary = write_alerts(result, args.out)
    print(json.dumps({**summary, "rule_stats": result["rule_stats"]}, indent=2,
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
