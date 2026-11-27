"""E1-02 — categorías cerradas y validación estricta de la salida JSON del modelo.

La salida del modelo nunca se usa tal cual: se valida contra un esquema cerrado
y se aplican las reglas de la ADR-0003 (abstención OTRO con confianza ≤ 0,4;
revisión humana con confianza < 0,6, abstención o caso crítico).
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CATEGORIES = ROOT / "config" / "genai_categories.json"
OUTPUT_KEYS = {"categoria", "confianza", "evidencia"}
MAX_EVIDENCE_CHARS = 200


class CategoriesError(ValueError):
    pass


@dataclass(frozen=True)
class Categories:
    version: str
    abstain: str
    abstain_max_confidence: float
    review_below_confidence: float
    labels: dict[str, dict]
    aliases: frozenset[str] = frozenset()  # categorías de taxonomía tratadas como abstención

    @property
    def allowed(self) -> set[str]:
        return set(self.labels) | {self.abstain} | set(self.aliases)


def load_categories(path: str | Path = DEFAULT_CATEGORIES) -> Categories:
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
        labels = obj["categories"]
        aliases = obj.get("abstain_aliases", [])
        result = Categories(str(obj["version"]), str(obj["abstain_category"]),
                            float(obj["abstain_max_confidence"]),
                            float(obj["review_below_confidence"]), labels,
                            frozenset(aliases))
    except (OSError, ValueError, KeyError, TypeError):
        raise CategoriesError("Archivo de categorías inválido") from None
    if (not isinstance(labels, dict) or not labels or result.abstain in labels
            or not isinstance(aliases, list) or result.aliases & set(labels)
            or not 0 <= result.abstain_max_confidence < result.review_below_confidence <= 1
            or any(not isinstance(v, dict) or not v.get("keywords") for v in labels.values())):
        raise CategoriesError("Archivo de categorías inválido")
    return result


@dataclass(frozen=True)
class Classification:
    categoria: str
    confianza: float
    abstencion: bool
    requiere_revision: bool
    motivo: str
    evidencia: str = ""

    def as_dict(self, prefix: str = "") -> dict:
        return {prefix + k: v for k, v in asdict(self).items()}


def is_critical(record: dict) -> bool:
    """Casos con choque, incendio, lesionados o fallecidos siempre van a revisión."""
    return bool(record.get("crash") or record.get("fire")
                or (record.get("number_of_injuries") or 0) > 0
                or (record.get("number_of_deaths") or 0) > 0)


def finalize(categoria: str, confianza: float, cats: Categories, *, critical: bool,
             motivo: str = "ok", evidencia: str = "") -> Classification:
    if categoria in cats.aliases:
        categoria, motivo = cats.abstain, "categoria_abstencion"
    abstain = categoria == cats.abstain or confianza <= cats.abstain_max_confidence
    if abstain and categoria != cats.abstain:
        motivo = "confianza_baja"
    final = cats.abstain if abstain else categoria
    review = abstain or critical or confianza < cats.review_below_confidence
    return Classification(final, round(confianza, 3), abstain, review, motivo, evidencia)


def parse_model_output(text: str, cats: Categories, *, critical: bool) -> Classification:
    """Valida la respuesta cruda. Cualquier desviación → OTRO con revisión, sin excepción."""
    def invalid(reason: str) -> Classification:
        return Classification(cats.abstain, 0.0, True, True, reason)

    try:
        obj = json.loads(text)
    except (TypeError, ValueError):
        return invalid("json_invalido")
    if not isinstance(obj, dict) or set(obj) != OUTPUT_KEYS:
        return invalid("esquema_invalido")
    categoria, confianza, evidencia = obj["categoria"], obj["confianza"], obj["evidencia"]
    if not isinstance(categoria, str) or categoria not in cats.allowed:
        return invalid("categoria_fuera_de_lista")
    if (isinstance(confianza, bool) or not isinstance(confianza, (int, float))
            or not math.isfinite(confianza) or not 0 <= confianza <= 1):
        return invalid("confianza_invalida")
    if not isinstance(evidencia, str):
        return invalid("esquema_invalido")
    return finalize(categoria, float(confianza), cats, critical=critical,
                    evidencia=evidencia[:MAX_EVIDENCE_CHARS])


def taxonomy_alignment(cats: Categories, observed: set[str]) -> dict:
    """Compara las categorías GenAI con las observadas en un Gold (taxonomía E3/P2)."""
    expected = observed - {cats.abstain} - set(cats.aliases)
    return {"aligned": expected == set(cats.labels),
            "missing_in_genai": sorted(expected - set(cats.labels)),
            "not_in_gold": sorted(set(cats.labels) - expected)}
