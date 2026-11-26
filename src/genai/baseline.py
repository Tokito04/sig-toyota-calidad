"""E1-03 — línea base determinista por palabras clave (sin red, sin modelo).

Puntaje = coincidencias de palabras clave (límites de palabra, sin mayúsculas).
Confianza = coincidencias de la categoría ganadora / coincidencias totales.
Sin coincidencias o empate en el máximo → abstención OTRO.
"""
from __future__ import annotations

import re
from functools import lru_cache

from src.genai.schema import Categories, Classification, finalize

BASELINE_VERSION = "e1-baseline-1"


@lru_cache(maxsize=256)
def _pattern(keyword: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9])" + re.escape(keyword.lower()) + r"(?![a-z0-9])")


def scores(text: str, cats: Categories) -> dict[str, int]:
    """Las frases más largas consumen su tramo primero ("seat belt" no cuenta como "seat")."""
    low = (text or "").lower()
    result = {name: 0 for name in cats.labels}
    pairs = sorted(((k.lower(), name) for name, spec in cats.labels.items()
                    for k in spec["keywords"]), key=lambda kv: -len(kv[0]))
    for keyword, name in pairs:
        low, hits = _pattern(keyword).subn(" ", low)
        result[name] += hits
    return result


def classify_baseline(text: str, cats: Categories, *, critical: bool) -> Classification:
    s = scores(text, cats)
    total = sum(s.values())
    top = max(s.values(), default=0)
    winners = [k for k, v in s.items() if v == top]
    if total == 0:
        return finalize(cats.abstain, 0.0, cats, critical=critical, motivo="sin_coincidencias")
    if len(winners) > 1:
        return finalize(cats.abstain, 0.0, cats, critical=critical, motivo="empate")
    return finalize(winners[0], top / total, cats, critical=critical)
