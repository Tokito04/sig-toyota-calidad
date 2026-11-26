"""Explicit Supabase target; no arbitrary remote database connections."""
import os
import re
from pathlib import Path
from psycopg.conninfo import conninfo_to_dict, make_conninfo

def validate_supabase(dsn, project_ref):
    if not dsn or not project_ref or not re.fullmatch(r"[a-z0-9]{20}",project_ref):
        raise ValueError("Supabase DSN and 20-character project reference required")
    opts=conninfo_to_dict(dsn)
    allowed={"host","port","dbname","user","password","sslmode","sslrootcert","connect_timeout"}
    if set(opts)-allowed:
        raise ValueError("Unsupported Supabase connection parameter")
    if opts.get("dbname")!="postgres" or opts.get("port","5432")!="5432":
        raise ValueError("Supabase direct/session port 5432 required")
    if opts.get("sslmode")!="verify-full" or not opts.get("sslrootcert") or not Path(opts["sslrootcert"]).is_file():
        raise ValueError("TLS verify-full and CA certificate required")
    host=opts.get("host","")
    user=opts.get("user","")
    direct=host==f"db.{project_ref}.supabase.co" and bool(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*",user))
    session=bool(re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com",host)) and bool(re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*\."+project_ref,user))
    if not (direct or session):
        raise ValueError("Supabase project/endpoint mismatch")
    if not opts.get("password"):
        raise ValueError("Database credential required")
    # libpq treats even service="" as a service lookup. Fail closed on
    # environment settings that could override the authorized destination.
    if any(os.getenv(k) for k in ("PGSERVICE","PGHOSTADDR","PGOPTIONS")):
        raise ValueError("Unset PGSERVICE, PGHOSTADDR and PGOPTIONS before connecting")
    opts.update(port="5432",connect_timeout=opts.get("connect_timeout","15"),gssencmode="disable")
    return make_conninfo(**opts)

def from_environment():
    return validate_supabase(os.getenv("E3_SUPABASE_DSN"),os.getenv("E3_SUPABASE_PROJECT_REF"))
