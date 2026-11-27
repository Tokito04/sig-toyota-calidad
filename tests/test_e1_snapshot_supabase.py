"""E1: adaptador de snapshot Gold desde Supabase. Offline: nunca conecta."""
import sys

import pytest

from scripts import snapshot_gold_supabase_e1 as snap

REF = "abcdefghijklmnopqrst"
SCHEMA = "e3_repro_" + "a" * 32


def run(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["snap", *argv])
    monkeypatch.setattr(snap, "load_dotenv", lambda *a, **k: None)  # ignora el .env local
    snap.main()


@pytest.mark.parametrize("schema", ["public", "e3_repro_xyz", SCHEMA + ";DROP", "auth"])
def test_rejects_unauthorized_schema(monkeypatch, schema):
    with pytest.raises(SystemExit):
        run(monkeypatch, "--schema", schema, "--check-only")


def test_rejects_missing_or_insecure_config(monkeypatch, tmp_path):
    monkeypatch.delenv("E3_SUPABASE_DSN", raising=False)
    monkeypatch.setenv("E3_SUPABASE_PROJECT_REF", REF)
    with pytest.raises(SystemExit):
        run(monkeypatch, "--schema", SCHEMA, "--check-only")
    monkeypatch.setenv("E3_SUPABASE_DSN", f"host=db.{REF}.supabase.co port=5432 dbname=postgres "
                                          "user=reader password=x sslmode=require")
    with pytest.raises(SystemExit):  # sin verify-full ni CA
        run(monkeypatch, "--schema", SCHEMA, "--check-only")


def test_check_only_never_connects(monkeypatch, tmp_path, capsys):
    ca = tmp_path / "ca.crt"
    ca.write_text("fixture")
    monkeypatch.setenv("E3_SUPABASE_PROJECT_REF", REF)
    monkeypatch.setenv("E3_SUPABASE_DSN", f"host=db.{REF}.supabase.co port=5432 dbname=postgres "
                                          f"user=reader password=x sslmode=verify-full "
                                          f"sslrootcert={ca.as_posix()}")  # libpq: "\" escapa
    import psycopg
    monkeypatch.setattr(psycopg, "connect", lambda *a, **k: pytest.fail("no debe conectar"))
    run(monkeypatch, "--schema", SCHEMA, "--check-only")
    assert '"connected": false' in capsys.readouterr().out
