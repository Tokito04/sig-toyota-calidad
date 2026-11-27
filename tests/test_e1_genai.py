"""E1-02/E1-03: clasificador asistido. Offline; narrativas SINTÉTICAS escritas para la prueba."""
import csv
import json

import pytest

from src.genai import classifier
from src.genai.baseline import classify_baseline
from src.genai.evaluation import evaluate, read_labels
from src.genai.prompt import build_messages
from src.genai.schema import CategoriesError, load_categories, parse_model_output

CATS = load_categories()


def complaint(rid, text, **extra):
    return {"record_id": rid, "record_type": "complaints", "external_id": rid,
            "model": "Corolla", "model_year": 2026, "component": "X", "crash": False,
            "fire": False, "number_of_injuries": 0, "number_of_deaths": 0,
            "summary_sanitized_provisional": text, **extra}


BATCH = [
    complaint("c1", "The brake pedal went soft and braking distance increased."),
    complaint("c2", "Engine stalled on the highway, loss of power.", crash=True),
    complaint("c3", "Car makes a noise sometimes."),
    complaint("c4", ""),
    {"record_id": "r1", "record_type": "recalls"},
]


class FakeProvider:
    name, model = "fake", "fake-0"

    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts = []

    def complete(self, system, user):
        self.prompts.append(user)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def write_batch(tmp_path, rows=BATCH):
    path = tmp_path / "lote.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def sign(path, **kw):
    manifest = classifier.review_manifest_for(path, reviewer_role="E1",
                                              pii_found=kw.get("pii_found", False))
    target = path.with_suffix(".review.json")
    target.write_text(json.dumps(manifest), encoding="utf-8")
    return target


def reply(cat, conf, ev="texto"):
    return json.dumps({"categoria": cat, "confianza": conf, "evidencia": ev})


def test_categories_file_is_closed_and_provisional():
    assert len(CATS.labels) == 15 and CATS.abstain == "OTRO"
    assert "provisional" in CATS.version
    # Decisión P2: MULTISISTEMA es abstención, no categoría.
    assert CATS.aliases == {"MULTISISTEMA"} and "MULTISISTEMA" not in CATS.labels


def test_multisistema_output_becomes_otro():
    r = parse_model_output(reply("MULTISISTEMA", 0.95), CATS, critical=False)
    assert (r.categoria, r.abstencion, r.requiere_revision, r.motivo) == (
        "OTRO", True, True, "categoria_abstencion")


def test_taxonomy_alignment():
    from src.genai.schema import taxonomy_alignment
    gold = set(CATS.labels) | {"OTRO", "MULTISISTEMA"}
    assert taxonomy_alignment(CATS, gold)["aligned"]
    drift = taxonomy_alignment(CATS, (gold - {"FRENOS"}) | {"NUEVA"})
    assert not drift["aligned"]
    assert drift["missing_in_genai"] == ["NUEVA"] and drift["not_in_gold"] == ["FRENOS"]


def test_invalid_categories(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"version": "x", "abstain_category": "A", "abstain_max_confidence": 0.7,
                             "review_below_confidence": 0.6, "categories": {"A": {"keywords": ["a"]}}}))
    with pytest.raises(CategoriesError):
        load_categories(p)


@pytest.mark.parametrize("raw,motivo", [
    ("no es json", "json_invalido"),
    ("[]", "esquema_invalido"),
    (json.dumps({"categoria": "FRENOS", "confianza": 0.9}), "esquema_invalido"),
    (json.dumps({"categoria": "FRENOS", "confianza": 0.9, "evidencia": "x", "extra": 1}), "esquema_invalido"),
    (reply("TRANSMISION_INVENTADA", 0.9), "categoria_fuera_de_lista"),
    (reply("FRENOS", 1.5), "confianza_invalida"),
    (reply("FRENOS", True), "confianza_invalida"),
    (None, "json_invalido"),
])
def test_invalid_model_output_becomes_otro(raw, motivo):
    r = parse_model_output(raw, CATS, critical=False)
    assert (r.categoria, r.abstencion, r.requiere_revision, r.motivo) == ("OTRO", True, True, motivo)


def test_thresholds_abstain_and_review():
    low = parse_model_output(reply("FRENOS", 0.4), CATS, critical=False)
    assert low.categoria == "OTRO" and low.motivo == "confianza_baja"
    mid = parse_model_output(reply("FRENOS", 0.55), CATS, critical=False)
    assert mid.categoria == "FRENOS" and mid.requiere_revision
    high = parse_model_output(reply("FRENOS", 0.9), CATS, critical=False)
    assert not high.requiere_revision
    assert parse_model_output(reply("FRENOS", 0.9), CATS, critical=True).requiere_revision


def test_baseline():
    assert classify_baseline("Brake pedal failed", CATS, critical=False).categoria == "FRENOS"
    assert classify_baseline("random noise", CATS, critical=False).motivo == "sin_coincidencias"
    tie = classify_baseline("brake and engine", CATS, critical=False)
    assert tie.categoria == "OTRO" and tie.motivo == "empate"
    # La frase larga consume su tramo: "child seat" no suma a SEGURIDAD_PASIVA ("seat").
    assert classify_baseline("the child seat anchor broke", CATS,
                             critical=False).categoria == "EQUIPAMIENTO_RETENCION_INFANTIL"
    # Coincidencia por palabra completa: "absolutely" no activa "abs".
    assert classify_baseline("absolutely fine", CATS, critical=False).motivo == "sin_coincidencias"


def test_prompt_contains_closed_list_and_versioned_text():
    system, user = build_messages("brake issue", CATS)
    assert '"categoria"' in system and "OTRO" in user and "FRENOS" in user


def test_baseline_only_without_authorization(tmp_path):
    path = write_batch(tmp_path)
    provider = FakeProvider([])
    summary = classifier.classify_file(path, tmp_path / "out", CATS, provider=provider,
                                       review_manifest=sign(path))
    assert summary["genai_used"] is False
    assert summary["genai_skipped_reason"] == "envio_externo_no_autorizado"
    assert provider.prompts == []
    assert summary["complaints_read"] == 4 and summary["complaints_without_text"] == 1
    assert summary["classified"] == 3


@pytest.mark.parametrize("mutate,reason", [
    (lambda p, m: None, "sin_manifiesto_revision"),
    (lambda p, m: p.write_text(p.read_text() + "\n"), "hash_lote_no_coincide"),
    (lambda p, m: sign(p, pii_found=True), "revision_humana_no_aprobada"),
])
def test_review_gate_blocks_external(tmp_path, mutate, reason):
    path = write_batch(tmp_path)
    manifest = sign(path)
    mutate(path, manifest)
    provider = FakeProvider([])
    summary = classifier.classify_file(
        path, tmp_path / "out", CATS, provider=provider, allow_external=True,
        review_manifest=None if reason == "sin_manifiesto_revision" else manifest)
    assert summary["genai_skipped_reason"] == reason and provider.prompts == []


def test_genai_with_review_gate(tmp_path):
    rows = [complaint("c1", "Brake failed. Contact me at someone@example.com"), *BATCH[1:3]]
    path = write_batch(tmp_path, rows)
    provider = FakeProvider([reply("FRENOS", 0.92), reply("MOTOR", 0.8),
                             RuntimeError("timeout with someone@example.com")])
    out = tmp_path / "out"
    summary = classifier.classify_file(path, out, CATS, provider=provider, allow_external=True,
                                       review_manifest=sign(path))
    assert summary["genai_used"] and summary["provider"] == "fake"
    assert all("someone@example.com" not in p for p in provider.prompts)  # re-redacción
    results = [json.loads(l) for l in (out / "classifications.jsonl").read_text().splitlines()]
    assert [r["genai_categoria"] for r in results] == ["FRENOS", "MOTOR", "OTRO"]
    assert results[1]["genai_requiere_revision"]  # caso crítico (crash)
    assert results[2]["genai_motivo"] == "error_proveedor"
    assert all(r["validado_humano"] is False for r in results)
    stored = "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
    assert "someone@example.com" not in stored and "summary_sanitized" not in stored
    queue = list(csv.DictReader((out / "review_queue.csv").open(encoding="utf-8")))
    assert {q["record_id"] for q in queue} == {"c2", "c3"}
    assert summary["review_queue"] == 2 and summary["genai_invalid_outputs"] == 1


def test_output_dir_never_reused(tmp_path):
    path = write_batch(tmp_path)
    classifier.classify_file(path, tmp_path / "out", CATS)
    with pytest.raises(FileExistsError):
        classifier.classify_file(path, tmp_path / "out", CATS)


def test_evaluation_against_human_labels(tmp_path):
    path = write_batch(tmp_path)
    provider = FakeProvider([reply("FRENOS", 0.9), reply("FRENOS", 0.7), reply("OTRO", 0.2)])
    out = tmp_path / "out"
    classifier.classify_file(path, out, CATS, provider=provider, allow_external=True,
                             review_manifest=sign(path))
    labels_csv = tmp_path / "labels.csv"
    labels_csv.write_text("record_id,categoria_humana\nc1,FRENOS\nc2,MOTOR\nc3,\n")
    labels = read_labels(labels_csv, CATS.allowed)
    report = evaluate(out / "classifications.jsonl", labels, CATS.abstain)
    assert report["etiquetadas"] == 2
    assert report["baseline"]["exactitud"] == 1.0
    assert report["genai"]["exactitud"] == 0.5
    assert report["genai"]["matriz_confusion"]["MOTOR"] == {"FRENOS": 1}
    alias_csv = tmp_path / "alias.csv"
    alias_csv.write_text("record_id,categoria_humana\nc3,MULTISISTEMA\n")
    assert read_labels(alias_csv, CATS.allowed, aliases=CATS.aliases) == {"c3": "OTRO"}
    bad = tmp_path / "bad.csv"
    bad.write_text("record_id,categoria_humana\nc1,INVENTADA\n")
    with pytest.raises(ValueError):
        read_labels(bad, CATS.allowed)
