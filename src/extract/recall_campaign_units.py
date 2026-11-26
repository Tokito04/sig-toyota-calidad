"""Consulta opcional de NHTSA por campaña para diagnosticar unidades afectadas.

La API /recalls/recallsByVehicle puede no aportar este campo; el endpoint
/recalls/campaignNumber sí lo incorpora en el ejemplo oficial como
PotentialNumberofUnitsAffected. Solo guardamos metadatos de campaña (NO texto).
"""
from __future__ import annotations

import csv
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CAMPAIGN_ENDPOINT = "https://api.nhtsa.gov/recalls/campaignNumber"
CAMPAIGN_ID = re.compile(r"\d{2}[A-Z]\d{6}\Z")
COLUMNS = ("campaign_number", "campaign_total_units", "status", "source_endpoint")
STATUSES = ("present", "missing", "no_record", "inconsistent", "unexpected_campaign", "api_error")


def campaign_ids(csv_path: Path) -> list[str]:
    """Devuelve campañas únicas del staging; valida los IDs antes de usar red."""
    ids = set()
    with csv_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if "campaign_number" not in (reader.fieldnames or []):
            raise ValueError("Falta campaign_number en staging E2")
        for row in reader:
            campaign = row["campaign_number"]
            if not isinstance(campaign, str) or not CAMPAIGN_ID.fullmatch(campaign):
                raise ValueError("Identificador de campaña fuera de patrón NHTSA")
            ids.add(campaign)
    return sorted(ids)


def _units(value: object) -> int | None:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    return None


def classify_campaign(body: object, expected_id: str) -> tuple[str, int | None]:
    """Clasifica sin extraer ni persistir Summary, Remedy o datos de contacto."""
    if not isinstance(body, dict) or not isinstance(body.get("results"), list):
        raise ValueError("NHTSA: respuesta con esquema inesperado")
    rows = [x for x in body["results"] if isinstance(x, dict)]
    if not rows:
        return "no_record", None
    same = [x for x in rows if x.get("NHTSACampaignNumber") == expected_id]
    if not same or len(same) != len(rows):
        return "unexpected_campaign", None
    values = {
        val for row in same
        if (val := _units(row.get("PotentialNumberofUnitsAffected"))) is not None
    }
    if len(values) > 1:
        return "inconsistent", None
    if len(values) == 1:
        return "present", next(iter(values))
    return "missing", None


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "UTP-SIG-Toyota-Academic/1.0"})
    retry = Retry(total=3, backoff_factor=0.5,
                  status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def inspect_campaign_units(
    staging_csv: Path, output_dir: Path, *,
    session: requests.Session | None = None,
    max_campaigns: int = 50,
    pause: float = 0.3,
) -> dict:
    """Consulta cada campaña una sola vez; no cambia E2, Mongo ni C1."""
    ids = campaign_ids(staging_csv)
    if not (1 <= max_campaigns <= 100):
        raise ValueError("max_campaigns fuera de rango")
    if len(ids) > max_campaigns:
        raise ValueError("Más campañas que el límite permitido; dividir por lotes")
    if not (0 <= pause <= 10):
        raise ValueError("pause fuera de rango")
    own_session = session is None
    client = session or _session()
    outputs = []
    try:
        for campaign in ids:
            try:
                response = client.get(
                    CAMPAIGN_ENDPOINT, params={"campaignNumber": campaign},
                    timeout=(8, 30), allow_redirects=False,
                )
                if response.status_code != 200:
                    raise requests.HTTPError(f"HTTP {response.status_code}")
                status, total = classify_campaign(response.json(), campaign)
            except (requests.RequestException, ValueError) as exc:
                # Nunca imprimir el contenido de respuesta ni IDs en errores.
                status, total = "api_error", None
            outputs.append({
                "campaign_number": campaign,
                "campaign_total_units": total if total is not None else "",
                "status": status,
                "source_endpoint": "NHTSA_CAMPAIGN_NUMBER",
            })
            if pause:
                time.sleep(pause)
    finally:
        if own_session:
            client.close()

    counts = Counter(x["status"] for x in outputs)
    summary = {
        "source": "NHTSA_CAMPAIGN_NUMBER",
        "source_endpoint": CAMPAIGN_ENDPOINT,
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "campaigns_queried": len(ids),
        "status_counts": {key: counts.get(key, 0) for key in STATUSES},
        "note": "Unidades de campaña total; nunca replicar ni sumar por vehículo.",
        "not_loaded_to_c1": True,
        "contains_free_text": False,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "recall_campaign_units_review.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(outputs)
    (output_dir / "recall_campaign_units_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary
