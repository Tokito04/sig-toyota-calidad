"""python -m scripts.export_e2_e3 [--source ...] [--pdf ...] [--out ...]."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.transform.e2_e3 import export_package


def main() -> None:
    parser = argparse.ArgumentParser(
        description="E2 → E3: CSV staging de NHTSA saneado + PDF contextual"
    )
    parser.add_argument("--source", type=Path,
                        default=Path("data/interim/e2/nhtsa_clean.jsonl"),
                        help="JSONL saneado por E2 (no registros crudos)")
    parser.add_argument("--pdf", type=Path, default=None,
                        help="JSON de metadatos PDF saneado (opcional)")
    parser.add_argument("--out", type=Path,
                        default=Path("data/interim/e2/handoff_e3"),
                        help="Carpeta local ignorada por Git, sin subir CSV a repositorio")
    args = parser.parse_args()
    if not args.source.is_file():
        parser.error("No se encontró JSONL E2 saneado; ejecutar extracción primero")
    if args.pdf is not None and not args.pdf.is_file():
        parser.error("No se encontró JSON PDF; ejecutar extracción de PDF primero")
    manifest = export_package(args.source, args.out, args.pdf)
    print(json.dumps({
        "output": str(args.out),
        "counts": manifest["counts"],
        "conflicting_natural_keys": manifest["conflicting_natural_keys"],
        "pdf_campaigns": manifest["pdf_campaigns"],
        "pdf_vehicle_entries": manifest["pdf_vehicle_entries"],
        "ready_for_direct_c1_load": manifest["ready_for_direct_c1_load"],
    }, ensure_ascii=False))
    if manifest["conflicting_natural_keys"]:
        print("Aviso: revisar stg_conflictos_c1.csv antes de cargar a C1")
    print("Entrega de staging lista para revisión de E3; C1 no se ha modificado.")


if __name__ == "__main__":
    main()
