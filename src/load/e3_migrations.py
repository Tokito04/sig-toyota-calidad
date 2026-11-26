"""Versioned migration runner; caller must authorize proposal and use dedicated database."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MIGRATIONS=(("001","001_e3_propuesta.sql"),("002","002_e3_indexes.sql"),("003","003_e3_campaign.sql"),("004","004_e3_ewr.sql"),("005","005_e3_fleet.sql"),("006","006_e3_multicomponent.sql"),("007","007_e3_financial_exposure.sql"))

def apply_migrations(conn, include_campaign=False, include_ewr=False, include_fleet=False, include_finance=False, include_components=False):
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        cur.execute("SELECT to_regclass('e3_migrations')")
        applied=set()
        if cur.fetchone()[0]:
            cur.execute("SELECT version FROM e3_migrations")
            applied={r[0] for r in cur.fetchall()}
        if applied-{v for v,_ in MIGRATIONS}: raise ValueError("Versión de migración desconocida")
        for version,file in MIGRATIONS:
            if version in applied or (version=='003' and not (include_campaign or include_finance or include_components)) or (version=='004' and not (include_ewr or include_fleet)) or (version=='005' and not include_fleet) or (version=='006' and not include_components) or (version=='007' and not include_finance): continue
            cur.execute((ROOT/"sql/migrations"/file).read_text(encoding="utf-8"))
            if version!="001": cur.execute("INSERT INTO e3_migrations VALUES (%s)",(version,))
            applied.add(version)
    return sorted(applied)
