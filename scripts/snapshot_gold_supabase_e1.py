"""E1 — snapshot Gold de SOLO LECTURA desde un esquema E3 ya cargado en Supabase.

Reutiliza sin cambios las piezas de E3: ``validate_supabase`` (TLS verify-full,
proyecto autorizado), ``read_snapshot`` (transacción REPEATABLE READ READ ONLY,
procedencia y conteos) y ``publish`` (release local con hashes, verificado).
No crea, altera ni borra nada en la base. El release queda en una carpeta local
ignorada por Git y sirve de entrada a ``scripts.run_alerts_e1``.

    python -m scripts.snapshot_gold_supabase_e1 --schema e3_repro_<id> --check-only
    python -m scripts.snapshot_gold_supabase_e1 --schema e3_repro_<id> --output data/e1_gold_snapshots

Credenciales: ``E3_SUPABASE_DSN`` y ``E3_SUPABASE_PROJECT_REF`` en el entorno o en ``.env``.
"""
from __future__ import annotations

import argparse
import json
import re

from dotenv import load_dotenv

from src.orchestration.supabase_target import from_environment
from src.transform.gold_extended import publish, read_snapshot

SCHEMA_PATTERN = re.compile(r"e3_repro_[a-f0-9]{32}")


def main() -> None:
    parser = argparse.ArgumentParser(description="E1: snapshot Gold de solo lectura desde Supabase")
    parser.add_argument("--schema", required=True, help="Esquema E3 validado (e3_repro_<32 hex>)")
    parser.add_argument("--output", default="data/e1_gold_snapshots")
    parser.add_argument("--check-only", action="store_true",
                        help="Solo valida configuración, sin conectar")
    args = parser.parse_args()
    if not SCHEMA_PATTERN.fullmatch(args.schema):
        parser.error("Esquema no autorizado: se espera e3_repro_<32 hex>")
    load_dotenv()
    try:
        dsn = from_environment()
    except ValueError as exc:  # mensajes estáticos de E3, sin valores
        parser.error(f"Configuración Supabase inválida: {exc}")
    if args.check_only:
        print(json.dumps({"config": "ok", "schema": args.schema, "connected": False}))
        return

    import psycopg
    from psycopg import sql
    try:
        conn = psycopg.connect(dsn, autocommit=True)
    except psycopg.Error:
        parser.error("No se pudo conectar a Supabase (detalle omitido por seguridad)")
    with conn:
        if not conn.pgconn.ssl_in_use or conn.info.dbname != "postgres":
            parser.error("Conexión no cifrada o base inesperada")
        exists = conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s",
                              (args.schema,)).fetchone()
        if not exists:
            parser.error("El esquema indicado no existe")
        conn.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(args.schema)))
        data, meta = read_snapshot(conn)  # READ ONLY; falla si procedencia o conteos no cuadran
    run = publish(args.output, data, meta)
    print(json.dumps({"release": str(run), "schema": args.schema,
                      "datasets": {k: len(v[2]) for k, v in data.items()},
                      "facts": {k: meta[k] for k in ("fact_queja", "fact_recall",
                                                     "fact_recall_campana")}},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
