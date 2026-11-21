"""Validación documental: NO ejecuta el pipeline ni prueba el SIG."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    "README.md", "LICENSE.propuesta", ".gitignore",
    "docs/adr/0001-orquestacion-prefect.md",
    "docs/adr/0002-persistencia-mongodb-postgresql.md",
    "docs/adr/0003-clasificador-genai-validado.md",
    "docs/adr/0004-dashboard-capa-gold.md",
    "docs/contratos/C3_capa_gold.md",
    "docs/gobierno/politica_datos.md",
    "docs/gestion/trazabilidad_rubrica.md",
    "contracts/c3_gold_v0_1_propuesto.json",
]
missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
assert not missing, f"Faltan archivos: {missing}"
contract = json.loads((ROOT / "contracts/c3_gold_v0_1_propuesto.json").read_text(encoding="utf-8"))
assert contract["contract_id"] == "DAT-03-C3"
assert contract["status"].startswith("pendiente_")
assert len(contract["datasets"]) >= 1
print("Kit documental P1: estructura y JSON validados.")
print("No implica ejecución ni validación del SIG tecnológico.")
