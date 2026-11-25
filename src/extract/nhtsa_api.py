"""Cliente NHTSA: API pública; sin cachear narrativas crudas."""
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://api.nhtsa.gov"
ENDPOINTS = {
    "complaints": "/complaints/complaintsByVehicle",
    "recalls": "/recalls/recallsByVehicle",
}

class NHTSAQueryError(RuntimeError):
    """Error de consulta: no significa ausencia de defectos."""

@dataclass(frozen=True)
class Vehicle:
    make: str
    model: str
    model_year: int

class NHTSAClient:
    def __init__(self, session: requests.Session | None = None, pause: float = 0.5):
        self.pause = pause
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "UTP-SIG-Toyota-Academic/1.0"})
        retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504],
                      allowed_methods=["GET"])
        self.session.mount("https://", HTTPAdapter(max_retries=retry))

    def fetch(self, kind: str, vehicle: Vehicle) -> list[dict[str, Any]]:
        if kind not in ENDPOINTS:
            raise ValueError(f"Tipo no permitido: {kind}")
        params = {"make": vehicle.make, "model": vehicle.model, "modelYear": vehicle.model_year}
        response = self.session.get(BASE_URL + ENDPOINTS[kind], params=params, timeout=(8, 30))
        if response.status_code == 400:
            raise NHTSAQueryError(f"NHTSA HTTP 400: {kind}/{vehicle.model}/{vehicle.model_year}; revisar catálogo")
        try:
            response.raise_for_status()
            body = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise NHTSAQueryError(f"NHTSA respuesta inválida: {kind}/{vehicle.model}/{vehicle.model_year}") from exc
        if not isinstance(body, dict) or not isinstance(body.get("results"), list):
            raise NHTSAQueryError(f"NHTSA formato inesperado: {kind}/{vehicle.model}/{vehicle.model_year}")
        if self.pause:
            time.sleep(self.pause)
        return [item for item in body["results"] if isinstance(item, dict)]
