"""Extraer metadatos controlados de los informes PDF Part 573 de NHTSA.

No exporta texto libre, direcciones, teléfonos, nombres de personas, VIN ni partes.
El total afectado siempre corresponde a la *campaña*, no a un modelo.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from pypdf import PdfReader

# Dos muestras oficiales verificadas, relevantes al caso de Toyota.
# Estos enlaces se conservan para reproducibilidad; los PDF no van en Git.
SOURCES = {
    "24V911": "https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V911-4801.PDF",
    "25V059": "https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V059-6496.PDF",
}

MAX_PDF_BYTES = 12 * 1024 * 1024
CAMPAIGN_RE = re.compile(r"\b\d{2}V[- ]?\d{3}\b", re.IGNORECASE)
VEHICLE_RE = re.compile(
    r"Vehicle\s+\d+\s*:\s*(\d{4})\s*[-–]\s*(\d{4})\s+"
    r"(Toyota|Lexus)\s+(.+?)(?=\s+(?:Vehicle Type|Body Style|Power Train|"
    r"Descriptive Information|Production Dates|Vehicle\s+\d+\s*:)|$)",
    re.IGNORECASE,
)


def validated_source(campaign: str) -> str:
    name = re.sub(r"[^0-9A-Z]", "", campaign.upper())
    if name not in SOURCES:
        raise ValueError(f"Campaña no autorizada: {campaign}; use {', '.join(SOURCES)}")
    return SOURCES[name]


def _match_value(fulltext: str, pattern: str, max_chars: int = 200) -> str | None:
    hit = re.search(pattern, fulltext, flags=re.I | re.M)
    if hit:
        value = " ".join(hit.group(1).strip().split())[:max_chars]
        return value or None
    return None


def _parse_submission_date(fulltext: str) -> str | None:
    raw = _match_value(fulltext, r"Submission\s+Date\s*:\s*([A-Za-z]{3}\s+\d{1,2},?\s+\d{4})", 32)
    if raw:
        for fmt in ("%b %d, %Y", "%b %d %Y"):
            try:
                return datetime.strptime(raw.title(), fmt).date().isoformat()
            except ValueError:
                pass
    return None


def _read_vehicles(fulltext: str) -> list[dict]:
    vehicles = []
    dedupe = set()
    # No agregar párrafos narrativos: delimitar cada vehículo por el siguiente encabezado.
    normalized = re.sub(r"\s+", " ", fulltext)
    for match in VEHICLE_RE.finditer(normalized):
        first, last = int(match.group(1)), int(match.group(2))
        make = match.group(3).upper()
        model = " ".join(match.group(4).strip(" .:;").split())
        if not (1990 <= first <= last <= 2030 and 1 <= len(model) <= 45):
            continue
        # Protección adicional frente a texto arrastrado entre bloques.
        if any(token in model.lower() for token in ("address", "phone", "descriptive", "production", "report")):
            continue
        key = (first, last, make, model.casefold())
        if key not in dedupe:
            dedupe.add(key)
            vehicles.append({
                "make": make, "model_as_reported": model,
                "model_year_start": first, "model_year_end": last,
            })
    return vehicles


def parse_part573(pdf_path: Path, campaign: str, *, rights_reviewed: bool) -> dict:
    """Devuelve solo una lista blanca de metadatos, sin relato del PDF."""
    source_url = validated_source(campaign)
    if not rights_reviewed:
        raise ValueError("Verifique condiciones de uso de NHTSA antes de procesar el PDF")
    if not pdf_path.is_file() or pdf_path.suffix.lower() != ".pdf":
        raise ValueError("PDF local no encontrado")
    if pdf_path.stat().st_size > MAX_PDF_BYTES:
        raise ValueError("PDF mayor que el límite de seguridad")
    with pdf_path.open("rb") as file:
        header = file.read(5)
    if header != b"%PDF-":
        raise ValueError("El archivo no tiene cabecera PDF válida")
    # PDF potencialmente con datos de contacto: el texto se mantiene solo en memoria.
    reader = PdfReader(str(pdf_path), strict=True)
    if reader.is_encrypted:
        raise ValueError("No se procesan documentos PDF cifrados")
    if len(reader.pages) > 60:
        raise ValueError("Informe demasiado largo para el flujo E2")
    per_page = [(page.extract_text() or "") for page in reader.pages]
    fulltext = "\n".join(per_page)
    observed = _match_value(fulltext, r"NHTSA\s+Recall\s+No\.?\s*:\s*(\d{2}V[- ]?\d{3})", 20)
    if not observed:
        raise ValueError("No se pudo extraer la identificación NHTSA del documento")
    observed_norm = re.sub(r"[^0-9A-Z]", "", observed.upper())
    expected = re.sub(r"[^0-9A-Z]", "", campaign.upper())
    if observed_norm != expected:
        raise ValueError(f"Campaña del PDF ({observed_norm}) diferente a la solicitada ({expected})")
    manufacturer = _match_value(fulltext, r"Manufacturer\s+Name\s*:\s*([^\n\r]+)")
    # Solo fabricante conocido; no extraer nombres de firmantes/empresas ajenas.
    manufacturer = "Toyota Motor Engineering & Manufacturing" if manufacturer and "Toyota" in manufacturer else None
    affected = _match_value(fulltext, r"(?:Number\s+of\s+potentially\s+involved|Total\s+number\s+of\s+potentially\s+involved)\s*:\s*([0-9,]+)", 24)
    potential = int(affected.replace(",", "")) if affected else None
    vehicles = _read_vehicles(fulltext)
    # Categorías aproximadas, no clasificación validada; solo para revisión.
    terms = {
        "brakes": r"\bbrake(s|\s+caliper)?\b",
        "seat_belts": r"\bseat\s*belts?\b|\bseatbelt\b",
        "steering": r"\bsteering\b",
        "electrical": r"\belectrical\b|\binstrument\s+(?:cluster|panel)\b",
    }
    clues = [name for name, regex in terms.items() if re.search(regex, fulltext, re.I)]
    out = {
        "source_format": "PDF", "source_structure": "unstructured_official_document",
        "source_agency": "NHTSA", "report_type": "Part 573 Safety Recall Report",
        "source_url": source_url, "campaign_number": observed_norm,
        "submission_date": _parse_submission_date(fulltext),
        "manufacturer": manufacturer,
        "potentially_affected_campaign_total": potential,
        "affected_count_scope": "CAMPAIGN_TOTAL_NOT_PER_MODEL",
        "vehicles": vehicles,
        "vehicle_entries_found": len(vehicles),
        "component_keyword_clues_unvalidated": clues,
        "pdf_pages": len(reader.pages),
        "pages_with_extractable_text": sum(bool(page.strip()) for page in per_page),
        "sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        "manual_review_required": True,
        "rights_reviewed_by_operator": True,
    }
    out["extraction_status"] = (
        "provisional_complete" if manufacturer and potential is not None and vehicles
        and out["submission_date"] else "incomplete_requires_review"
    )
    return out


def download_official_pdf(campaign: str, destination: Path, *, rights_reviewed: bool) -> Path:
    """Descarga limitada de dominio/origen preseleccionado con validación de PDF."""
    if not rights_reviewed:
        raise ValueError("Es obligatorio --rights-reviewed")
    url = validated_source(campaign)
    import requests
    response = requests.get(url, stream=True, timeout=(10, 40), allow_redirects=False,
                            headers={"User-Agent": "UTP-SIG-Toyota-Academic/1.0"})
    try:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError(f"Redirección o estado inesperado: HTTP {response.status_code}")
        if urlparse(response.url).hostname != "static.nhtsa.gov":
            raise ValueError("Origen de descarga no autorizado")
        total = 0
        chunks = []
        for chunk in response.iter_content(chunk_size=65536):
            total += len(chunk)
            if total > MAX_PDF_BYTES:
                raise ValueError("PDF excede tamaño máximo")
            chunks.append(chunk)
        data = b"".join(chunks)
        if not data.startswith(b"%PDF-"):
            raise ValueError("La respuesta no contiene PDF")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        return destination
    finally:
        response.close()
