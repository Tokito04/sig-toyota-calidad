"""E1-03 — comparación de baseline y GenAI contra etiquetas humanas.

Las etiquetas humanas salen de ``review_queue.csv`` (columna ``categoria_humana``)
o de un CSV equivalente ``record_id,categoria_humana``. Solo se evalúan filas
etiquetadas; no se extrapola a filas sin etiqueta ni se declara precisión del
clasificador fuera de esa muestra.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def read_labels(path: str | Path, allowed: set[str], *, aliases: frozenset[str] = frozenset(),
                abstain: str = "OTRO") -> dict[str, str]:
    """Las etiquetas alias de abstención (p. ej. MULTISISTEMA) se normalizan a ``abstain``."""
    labels = {}
    with Path(path).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            label = (row.get("categoria_humana") or "").strip()
            if not label:
                continue
            if label not in allowed:
                raise ValueError("Etiqueta humana fuera del catálogo de categorías")
            labels[row["record_id"]] = abstain if label in aliases else label
    return labels


def _metrics(pairs: list[tuple[str, str]], abstain: str) -> dict:
    n = len(pairs)
    if not n:
        return {"n": 0}
    correct = sum(p == h for p, h in pairs)
    answered = [(p, h) for p, h in pairs if p != abstain]
    confusion: dict[str, Counter] = defaultdict(Counter)
    for p, h in pairs:
        confusion[h][p] += 1
    return {
        "n": n,
        "exactitud": round(correct / n, 3),
        "tasa_abstencion": round(1 - len(answered) / n, 3),
        "exactitud_sin_abstencion": (round(sum(p == h for p, h in answered) / len(answered), 3)
                                     if answered else None),
        "matriz_confusion": {h: dict(c) for h, c in sorted(confusion.items())},
    }


def evaluate(classifications: str | Path, labels: dict[str, str], abstain: str) -> dict:
    rows = [json.loads(line) for line in Path(classifications).read_text(
        encoding="utf-8").splitlines() if line.strip()]
    labelled = [r for r in rows if r["record_id"] in labels]
    report = {"etiquetadas": len(labelled), "clasificadas": len(rows),
              "baseline": _metrics([(r["baseline_categoria"], labels[r["record_id"]])
                                    for r in labelled], abstain)}
    genai = [r for r in labelled if "genai_categoria" in r]
    report["genai"] = (_metrics([(r["genai_categoria"], labels[r["record_id"]]) for r in genai],
                                abstain) if genai else None)
    both = [r for r in rows if "genai_categoria" in r]
    report["acuerdo_baseline_genai"] = (round(sum(r["genai_categoria"] == r["baseline_categoria"]
                                                  for r in both) / len(both), 3) if both else None)
    report["advertencia"] = ("Muestra pequeña etiquetada por el equipo; no equivale a la "
                             "validación de 150 quejas de la ADR-0003.")
    return report
