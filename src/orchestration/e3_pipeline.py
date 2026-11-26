"""E3-01: offline, isolated reproduction of the analytical Gold extension."""
import hashlib
import json
import shutil
import tempfile
import time
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from src.quality.e2_package_v4 import verify_v4
from src.quality.ewr_dimensional import audit
from src.synthetic.fleet_survival import read_registry
from src.transform.component_normalization import plan
from src.load.recall_finance import registry, load_reference as load_finance
from src.load.e3_migrations import apply_migrations
from src.load.e2_package_v4 import load_verified
from src.load.e2_pg_loader import load_e2
from src.load.e2_pg_loader_fast import load_e2 as load_fast
from src.load.ewr_pg import load_ewr
from src.load.fleet_pg import load_reference as load_fleet
from src.load.component_pg import load_components
from src.load.component_pg_fast import load_components_fast
from src.quality.e3_quality import inspect_input, inspect_database
from src.transform.gold_extended import read_snapshot, publish, verify_run
from scripts.package_gold_extended import package
from src.orchestration.supabase_target import validate_supabase

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_FILES = ("manifest_v4.json", "original.jsonl", "analytical.jsonl",
                 "dq_changes.json", "campaign_units.json", "provenance.json", "pdf_context.json")
VERSIONS = [f"{i:03}" for i in range(1, 8)]
TARGET = "sig_toyota_repro"

class StageError(ValueError):
    def __init__(self, code, stage, message):
        self.code, self.stage, self.message = code, stage, message
        super().__init__(message)

def validate_dsn(dsn):
    if not dsn:
        raise ValueError("E3_REPRO_POSTGRES_DSN required")
    opts = conninfo_to_dict(dsn)
    if (opts.get("dbname") != TARGET or
        opts.get("host") not in ("localhost", "127.0.0.1", "::1") or
        opts.get("hostaddr") not in (None, "127.0.0.1", "::1") or
        "service" in opts or "options" in opts):
        raise ValueError("Use dedicated local sig_toyota_repro; no service/options")
    return dsn

def copy_input(source, target):
    source = Path(source)
    if not source.is_file() or source.is_symlink():
        raise StageError("E3-INPUT-001","preflight","Missing or symlinked input file")
    shutil.copyfile(source, target)
    return target

def prepare_inputs(work, e2_package, taxonomy, ewr, fleet, finance, catalog=None):
    work = Path(work)
    folder = work / "e2"
    folder.mkdir()
    if Path(e2_package).is_symlink():
        raise ValueError("Symlinked package folder")
    for name in PACKAGE_FILES:
        copy_input(Path(e2_package)/name, folder/name)
    paths = {k:copy_input(v,work/(k+".json")) for k,v in
             (("taxonomy",taxonomy),("ewr",ewr),("fleet",fleet),("finance",finance))}
    if catalog is not None:
        paths["catalog"] = copy_input(catalog,work/"catalog.json")
    tax = json.loads(paths["taxonomy"].read_text(encoding="utf-8"))
    if not isinstance(tax,dict) or not tax or any(
        not isinstance(k,str) or not isinstance(v,str) or not k.strip() or not v.strip()
        for k,v in tax.items()):
        raise ValueError("Invalid taxonomy")
    try:
        e2 = verify_v4(folder,tax)
    except ValueError as exc:
        if str(exc)=="Package hash mismatch":
            raise StageError("E3-INPUT-002","preflight","E2 package hash mismatch") from None
        raise
    e = audit(paths["ewr"])
    if e["package_sha256"] != e2["digest"]:
        raise StageError("E3-INPUT-003","preflight","EWR and E2 package provenance mismatch")
    fh,_,_ = read_registry(paths["fleet"])
    rh,_,_ = registry(paths["finance"])
    ch,cm,cr = plan(folder,paths["taxonomy"],paths.get("catalog"))
    if cm["package_sha256"] != e2["digest"]:
        raise StageError("E3-INPUT-003","preflight","Component provenance mismatch")
    quality = inspect_input(e2["path"],tax)
    if quality["blocked"] or quality["duplicates"]:
        raise ValueError("Input quality gate")
    hashes = {k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}
    return {"paths":paths,"taxonomy":tax,"e2":e2,"component":(ch,cm,cr),
            "input_quality":quality,"hashes":{**hashes,"e2_manifest":e2["digest"]},
            "expected":{"ewr":e["sha256"],"fleet":fh,"finance":rh,"components":ch}}

def execute(*, dsn, e2_package, taxonomy, ewr, fleet, finance,
            catalog=None, output="data/e3_runs", loader="baseline", execute_writes=False,
            target="local", project_ref=None, progress=None):
    """Return aggregate report. Default preflight is offline and performs no DB writes."""
    if loader not in ("baseline","optimized"):
        raise ValueError("Unknown loader")
    if target not in ("local","supabase"):
        raise ValueError("Unknown target")
    if execute_writes:
        dsn = validate_supabase(dsn,project_ref) if target=="supabase" else validate_dsn(dsn)
    timings={}
    current_stage="preflight"
    def stage(name, fn):
        nonlocal current_stage
        current_stage=name
        start=time.perf_counter()
        if progress: progress(name,"start",0)
        try:
            return fn()
        except StageError:
            raise
        except Exception:
            code = ("E3-INPUT-004" if name=="preflight" else
                    "E3-GOLD-001" if name in ("snapshot","gold","gold_verify","zip") else
                    "E3-DB-002")
            raise StageError(code,name,"Stage failed; inspect local inputs or database") from None
        finally:
            timings[name]=round(time.perf_counter()-start,6)
            if progress: progress(name,"end",timings[name])
    with tempfile.TemporaryDirectory(prefix="e3-inputs-") as temp:
        p=stage("preflight",lambda:prepare_inputs(temp,e2_package,taxonomy,ewr,fleet,finance,catalog))
        report={"status":"preflight_ok","loader":loader,"input_hashes":p["hashes"],
                "input_quality":p["input_quality"],"expected_provenance":p["expected"],
                "timings_seconds":timings}
        if not execute_writes:
            return report
        root=Path(output).resolve()
        root.mkdir(parents=True,exist_ok=True)
        token=uuid4().hex
        schema="e3_repro_"+token
        destination=root/("complete-"+token)
        staging=Path(tempfile.mkdtemp(prefix=".e3-stage-",dir=root))
        ident=sql.Identifier(schema)
        created=False
        try:
            try:
                connection=psycopg.connect(dsn,autocommit=True)
            except psycopg.Error:
                raise StageError("E3-DB-001","connection","Cannot connect to reproduction database") from None
            with connection as conn:
                expected_db="postgres" if target=="supabase" else TARGET
                if conn.info.dbname!=expected_db or conn.execute("SELECT current_database()").fetchone()[0]!=expected_db:
                    raise StageError("E3-CONFIG-002","connection","Unexpected connected database")
                if target=="supabase":
                    if not conn.pgconn.ssl_in_use:
                        raise StageError("E3-CONFIG-002","connection","TLS required")
                elif conn.execute("SELECT current_database(), host(inet_server_addr())").fetchone() not in ((TARGET,"127.0.0.1"),(TARGET,"::1")):
                    raise StageError("E3-CONFIG-002","connection","Unexpected connected database")
                try:
                    with conn.transaction():
                        conn.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
                        conn.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(ident))
                        if target=="supabase":
                            conn.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM PUBLIC, anon, authenticated, service_role").format(ident))
                        def initialize():
                            for file in ("src/contracts/schema.sql","sql/kpis.sql"):
                                conn.execute((ROOT/file).read_text(encoding="utf-8"))
                            versions=apply_migrations(conn,include_campaign=True,include_ewr=True,
                                include_fleet=True,include_components=True,include_finance=True)
                            if versions!=VERSIONS:
                                raise ValueError("Migration coverage mismatch")
                            conn.execute((ROOT/"sql/kpis_e3_propuesta.sql").read_text(encoding="utf-8"))
                            conn.execute((ROOT/"sql/kpis_e3_campana_v3.sql").read_text(encoding="utf-8"))
                            return versions
                        report["migrations"]=stage("schema",initialize)
                        report["e2"]=stage("e2",lambda:load_verified(conn,p["e2"],p["taxonomy"],
                            load_fast if loader=="optimized" else load_e2))
                        if any(report["e2"][k]!=v for k,v in p["e2"]["counts"].items()):
                            raise StageError("E3-DB-002","e2","E2 load count mismatch")
                        report["ewr"]=stage("ewr",lambda:load_ewr(conn,p["paths"]["ewr"],activate=True))
                        report["fleet"]=stage("fleet",lambda:load_fleet(conn,p["paths"]["fleet"],activate=True))
                        report["components"]=stage("components",lambda:(load_components_fast if loader=="optimized" else load_components)(conn,*p["component"],activate=True))
                        report["finance"]=stage("finance",lambda:load_finance(conn,p["paths"]["finance"],activate=True))
                        report["database_quality"]=stage("quality",lambda:inspect_database(conn))
                        if report["database_quality"]["blockers"]:
                            raise StageError("E3-QUALITY-001","quality","Database quality gate")
                        if target=="supabase":
                            for kind in ("TABLES","SEQUENCES","FUNCTIONS"):
                                conn.execute(sql.SQL("REVOKE ALL ON ALL "+kind+" IN SCHEMA {} FROM PUBLIC, anon, authenticated, service_role").format(ident))
                    created=True
                    # Separate read-only repeatable-read transaction used by Gold exporter.
                    conn.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(ident))
                    data,meta=stage("snapshot",lambda:read_snapshot(conn))
                    expected=p["expected"]
                    if (meta["ewr"] != [expected["ewr"],p["e2"]["digest"]] or
                        meta["components"] != [expected["components"],p["e2"]["digest"]] or
                        meta["fleet"] != [expected["fleet"]] or meta["finance"] != [expected["finance"]]):
                        raise StageError("E3-GOLD-001","snapshot","Gold provenance mismatch")
                    if (meta["fact_queja"]!=p["e2"]["counts"]["complaints"] or
                        meta["fact_recall"]!=p["e2"]["counts"]["recalls"] or
                        meta["fact_recall_campana"]!=len(p["e2"]["units"])):
                        raise StageError("E3-GOLD-001","snapshot","Gold fact count mismatch")
                    run=stage("gold",lambda:publish(staging/"gold",data,meta))
                    manifest=stage("gold_verify",lambda:verify_run(run))
                    stage("zip",lambda:package(staging/"gold",staging/"Gold_E3_Extension_1_portable.zip"))
                    report.update(status="success",interface_version="e1-e3-1",configuration_version="e3-pipeline-1",database=expected_db,target=target,schema=schema,provenance=meta,
                        datasets={k:{"rows":v["rows"],"sha256":v["sha256"]} for k,v in manifest["datasets"].items()},
                        release=str(destination/"gold"/run.name),archive=str(destination/"Gold_E3_Extension_1_portable.zip"))
                    (staging/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
                    staging.rename(destination)
                except BaseException:
                    if created:
                        conn.execute("RESET search_path")
                        conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(ident))
                    raise
        finally:
            if staging.exists():
                shutil.rmtree(staging)
        return report
