"""E1-02 — clasificación asistida de quejas: baseline siempre, GenAI solo con autorización.

Agnóstico al proveedor: cualquier objeto con ``name``, ``model`` y
``complete(system: str, user: str) -> str`` sirve. No se incluye un proveedor real.

Puerta de envío a un modelo externo (todas obligatorias):
1. ``allow_external=True`` explícito.
2. Manifiesto de revisión humana del lote con ``reviewed_by_human=true``,
   ``pii_found=false`` y ``input_sha256`` igual al hash del archivo de entrada.
3. Un proveedor.
Si falta alguna, solo corre la línea base local y el resumen indica el motivo.

Entrada: JSONL de E2 generado con ``--include-narratives`` (campo
``summary_sanitized_provisional``). Ese texto es provisional y local; nunca se
copia a las salidas. Antes de enviarlo se vuelve a aplicar ``redact`` de E2.
"""
from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from src.clean.nhtsa_clean import redact
from src.genai.baseline import BASELINE_VERSION, classify_baseline
from src.genai.prompt import PROMPT_VERSION, build_messages
from src.genai.schema import Categories, is_critical, parse_model_output

NARRATIVE_FIELD = "summary_sanitized_provisional"
MAX_NARRATIVE_CHARS = 2000
REVIEW_VERSION = "e1-narrative-review-1"
REVIEW_COLUMNS = ["record_id", "external_id", "model", "model_year", "critico",
                  "baseline_categoria", "genai_categoria", "genai_confianza", "genai_motivo",
                  "categoria_humana", "revisor_rol", "notas"]


class Provider(Protocol):
    name: str
    model: str

    def complete(self, system: str, user: str) -> str: ...


class ReviewGateError(ValueError):
    pass


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_review_gate(input_path: Path, review_manifest: Path | None,
                      allow_external: bool, provider: Provider | None) -> str | None:
    """Devuelve None si GenAI está autorizado; si no, el motivo (sin datos)."""
    if type(allow_external) is not bool:
        raise ReviewGateError("allow_external debe ser booleano")
    if not allow_external:
        return "envio_externo_no_autorizado"
    if provider is None:
        return "sin_proveedor"
    if review_manifest is None:
        return "sin_manifiesto_revision"
    try:
        m = json.loads(Path(review_manifest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "manifiesto_revision_ilegible"
    if not isinstance(m, dict) or m.get("review_version") != REVIEW_VERSION:
        return "manifiesto_revision_version"
    if m.get("reviewed_by_human") is not True or m.get("pii_found") is not False:
        return "revision_humana_no_aprobada"
    if m.get("input_sha256") != sha256_file(input_path):
        return "hash_lote_no_coincide"
    return None


def read_complaints(path: Path) -> list[dict]:
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                if row.get("record_type") == "complaints":
                    rows.append(row)
    return rows


def classify_record(record: dict, cats: Categories, provider: Provider | None) -> dict:
    text = record.get(NARRATIVE_FIELD) or ""
    critical = is_critical(record)
    out = {k: record.get(k) for k in ("record_id", "external_id", "model", "model_year",
                                      "component")}
    out["critico"] = critical
    out.update(classify_baseline(text, cats, critical=critical).as_dict("baseline_"))
    if provider is not None:
        safe = redact(text)[:MAX_NARRATIVE_CHARS]
        system, user = build_messages(safe, cats)
        try:
            raw = provider.complete(system, user)
        except Exception:  # el mensaje del proveedor puede contener el texto enviado
            raw = None
        result = parse_model_output(raw, cats, critical=critical)
        if raw is None:
            result = replace(result, motivo="error_proveedor")
        out.update(result.as_dict("genai_"))
    out["validado_humano"] = False
    return out


def needs_review(row: dict) -> bool:
    """Revisión si cualquiera la pide o si baseline y GenAI discrepan."""
    disagree = ("genai_categoria" in row
                and row["genai_categoria"] != row["baseline_categoria"])
    return bool(row["baseline_requiere_revision"] or row.get("genai_requiere_revision")
                or disagree)


def classify_file(input_path: str | Path, out_dir: str | Path, cats: Categories, *,
                  provider: Provider | None = None, allow_external: bool = False,
                  review_manifest: str | Path | None = None) -> dict:
    input_path = Path(input_path)
    gate = check_review_gate(input_path, Path(review_manifest) if review_manifest else None,
                             allow_external, provider)
    active = provider if gate is None else None
    complaints = read_complaints(input_path)
    with_text = [r for r in complaints if (r.get(NARRATIVE_FIELD) or "").strip()]
    results = [classify_record(r, cats, active) for r in with_text]

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    with (out_dir / "classifications.jsonl").open("w", encoding="utf-8") as stream:
        for row in results:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (out_dir / "review_queue.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=REVIEW_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in results:
            if needs_review(row):
                writer.writerow({**row, "categoria_humana": "", "revisor_rol": "", "notas": ""})

    def count(prefix: str, key: str) -> int:
        return sum(1 for r in results if r.get(prefix + key))

    summary = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "input_sha256": sha256_file(input_path),
        "categories_version": cats.version,
        "prompt_version": PROMPT_VERSION,
        "baseline_version": BASELINE_VERSION,
        "genai_used": active is not None,
        "genai_skipped_reason": gate,
        "provider": getattr(active, "name", None),
        "model": getattr(active, "model", None),
        "complaints_read": len(complaints),
        "complaints_without_text": len(complaints) - len(with_text),
        "classified": len(results),
        "baseline_abstentions": count("baseline_", "abstencion"),
        "genai_abstentions": count("genai_", "abstencion") if active else None,
        "genai_invalid_outputs": (sum(1 for r in results if r.get("genai_motivo") not in
                                      (None, "ok", "confianza_baja")) if active else None),
        "review_queue": sum(1 for r in results if needs_review(r)),
        "human_validated": 0,
        "note": "Clasificación asistida, no decisión. Categorías provisionales pendientes de P2.",
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)
                                         + "\n", encoding="utf-8")
    return summary


def review_manifest_for(input_path: str | Path, *, reviewer_role: str, pii_found: bool,
                        notes: str = "") -> dict:
    """Plantilla del manifiesto que firma quien revisó el lote (no lo marca aprobado solo)."""
    return {"review_version": REVIEW_VERSION, "input_sha256": sha256_file(input_path),
            "reviewed_by_human": True, "reviewer_role": reviewer_role,
            "pii_found": pii_found, "reviewed_utc": datetime.now(timezone.utc).isoformat(),
            "notes": notes}
