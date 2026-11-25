"""Diagnóstico puntual de columnas de un recall NHTSA sin exponer datos crudos.

Uso:
  python -m scripts.diagnose_recall_component_e2
  python -m scripts.diagnose_recall_component_e2 --model RAV4 --year 2024
"""
from __future__ import annotations

import argparse
import inspect
import json

from src.clean.nhtsa_clean import clean_record
from src.extract.nhtsa_api import NHTSAClient, Vehicle


def diagnose(client: NHTSAClient, vehicle: Vehicle) -> dict:
    """Consulta una sola combinación; solo devuelve estadísticas y nombres de campos."""
    raw = client.fetch("recalls", vehicle)
    component_keys = sorted({
        key for item in raw for key in item if "compon" in key.casefold()
    })
    recognized = ("components", "component", "Component")
    cleaned = [clean_record("recalls", item, vehicle) for item in raw]
    source = inspect.getsource(clean_record)
    return {
        "model": vehicle.model,
        "model_year": vehicle.model_year,
        "source_module": inspect.getfile(clean_record),
        "local_code_recognizes_Component": 'source.get("Component")' in source,
        "raw_count": len(raw),
        "component_field_names_in_raw": component_keys,
        "raw_nonempty_recognized_component": sum(
            bool(next((str(item[key]).strip() for key in recognized
                       if item.get(key) is not None and str(item[key]).strip()), ""))
            for item in raw
        ),
        "clean_nonempty_component": sum(
            bool(item and str(item.get("component", "")).strip())
            for item in cleaned
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Distingue código local desactualizado y campos Component de NHTSA"
    )
    parser.add_argument("--model", default="RAV4")
    parser.add_argument("--year", type=int, default=2024)
    args = parser.parse_args()
    if args.year < 1990 or args.year > 2030:
        parser.error("Año fuera del rango de diagnóstico")
    result = diagnose(
        NHTSAClient(pause=0),
        Vehicle(make="Toyota", model=args.model, model_year=args.year),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["local_code_recognizes_Component"]:
        print("ATENCIÓN: el código Python importado no contiene el parche para Component")
    elif result["raw_nonempty_recognized_component"] and not result["clean_nonempty_component"]:
        print("ATENCIÓN: la API trae componentes, pero el limpiador no los conserva")
    elif result["raw_count"] and not result["raw_nonempty_recognized_component"]:
        print("ATENCIÓN: la respuesta real no trae componentes reconocibles")
    else:
        print("Componente extraído en la consulta de muestra; revisar lote/archivo de salida")


if __name__ == "__main__":
    main()
