"""Admisión de PDF oficial (tercer formato) y estadísticas textuales agregadas."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

def inspect_pdf(pdf: Path, source_url: str, rights_verified: bool) -> dict:
    if not rights_verified or not source_url.startswith("https://"):
        raise ValueError("Se requiere URL HTTPS oficial y verificar condiciones de uso")
    if not pdf.exists() or pdf.suffix.lower() != ".pdf":
        raise ValueError("Se necesita PDF local")
    from pypdf import PdfReader
    reader = PdfReader(str(pdf))
    page_texts = [page.extract_text() or "" for page in reader.pages]
    vocabulary = ("recall", "complaint", "defect", "safety")
    return {
        "format": "PDF", "structure": "unstructured", "source_url": source_url,
        "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
        "pages": len(reader.pages),
        "pages_with_extractable_text": sum(bool(t.strip()) for t in page_texts),
        "text_characters": sum(len(t) for t in page_texts),
        "keyword_counts": {word: sum(t.lower().count(word) for t in page_texts) for word in vocabulary},
        "conditions_reviewed_by_operator": True,
        "note": "No se exporta contenido de terceros; agregados son contexto, no evidencia de defecto.",
    }

def save_metadata(metadata: dict, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
