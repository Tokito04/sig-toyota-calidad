"""Complementary Gold release, independent of frozen C3 and legacy LATEST."""
import csv,json,hashlib,re,shutil
from pathlib import Path
from datetime import datetime,timezone
from uuid import uuid4
from decimal import Decimal
from src.transform.gold_v3 import SCHEMAS
# filename suffix: view, ordered unique key, warning, data nature
SPECS={
"produccion_ewr":("e3_produccion_acumulada","artifact_sha256 report_year report_quarter model model_year","Cumulative snapshots; never sum quarters; missing is not zero","reported_proxy"),
"configuracion_ewr":("e3_produccion_configuracion","artifact_sha256 report_year report_quarter make model model_year tipo plataforma_ewr propulsion_ewr combustible frenos","Configuration segments; no unrestricted sum across segments or periods","reported"),
"supervivencia_condicional":("e3_parque_estimado","artifact_sha256 report_year report_quarter model model_year","Conditional on entering service; not observed fleet or confidence interval","conditional"),
"quejas_supervivencia":("e3_quejas_supervivencia_condicional","model model_year complaint_calendar_year","Conditional sensitivity; not population incidence","conditional"),
"quejas_produccion":("e3_quejas_por_10k_producidos","model model_year complaint_calendar_year","Q4 production proxy; not active fleet; do not sum rates","reported_proxy"),
"quejas_componentes":("e3_quejas_multicomponente","run_sha256 componente_sk","Nonadditive across components; counts are associations of distinct complaints","reported_proxy"),
"recalls_componentes":("e3_recalls_multicomponente","run_sha256 componente_sk","Nonadditive across components; no attribution of units or costs","reported_proxy"),
"cobertura_componentes":("e3_cobertura_componentes","run_sha256 kind status","Resolution coverage; not semantic certification","quality"),
"recall_exposicion_laboral":("e3_recall_exposicion_laboral","campaign_number reference_sha256 coverage hours","USD June 2026; hypothetical intervention; select one scenario; no observed cost","conditional"),
"recall_exposicion_portafolio":("e3_recall_exposicion_portafolio","reference_sha256 coverage hours","Select one scenario; overlapping campaigns; never sum alternatives","conditional"),
"cobertura_ewr":("e3_cobertura_ewr","artifact_sha256 report_year report_quarter status","Snapshot coverage; missing is not zero","quality"),
"revisiones_produccion":("e3_revisiones_produccion","artifact_sha256 report_year report_quarter model model_year","Reported cumulative differences including revisions; not production flow","reported_proxy")
}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
OPTIONAL_KEY_FIELDS={"gold_configuracion_ewr":{"plataforma_ewr","propulsion_ewr","combustible","frenos"}}
def validate_rows(columns,rows,key,types=None,optional=()):
    ix=[columns.index(k) for k in key.split()]
    seen=set()
    for row in rows:
        if len(row)!=len(columns):raise ValueError("Column count mismatch")
        k=tuple(row[i] for i in ix)
        if None in k or k in seen:raise ValueError("Null or duplicate grain")
        if any(isinstance(row[i],str) and not row[i].strip() and columns[i] not in optional for i in ix):raise ValueError("Empty required key")
        seen.add(k)
        for i,value in enumerate(row):
            if isinstance(value,str) and (types is None or types.get(columns[i])=="text") and value.lstrip().startswith(("=","+","-","@")):raise ValueError("Unsafe CSV text")
            if isinstance(value,Decimal) and not value.is_finite():raise ValueError("Nonfinite value")
def encode(v):
    if v is None:return ""
    if isinstance(v,bool):return "true" if v else "false"
    if isinstance(v,Decimal):return format(v,"f")
    return v
def read_snapshot(conn):
    data={}; meta={}
    with conn.transaction(),conn.cursor() as c:
        c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        c.execute("SELECT version FROM e3_migrations ORDER BY version")
        versions=[r[0] for r in c.fetchall()]
        if versions!=["001","002","003","004","005","006","007"]:raise ValueError("Seven migrations required")
        meta["migrations"]=versions
        for name,query in {
          "ewr":"SELECT a.artifact_sha256,f.package_sha256 FROM ewr_active_artifact a JOIN ewr_fuentes f USING(artifact_sha256)",
          "fleet":"SELECT reference_sha256 FROM fleet_active_reference",
          "components":"SELECT a.run_sha256,r.metadata->>'package_sha256' FROM component_active_run a JOIN component_normalization_run r USING(run_sha256)",
          "finance":"SELECT reference_sha256 FROM recall_finance_active"}.items():
            c.execute(query); rr=c.fetchall()
            if len(rr)!=1 or any(not isinstance(v,str) or not re.fullmatch("[a-f0-9]{64}",v) for v in rr[0]):raise ValueError("Missing active provenance: "+name)
            meta[name]=list(rr[0])
        if meta["ewr"][1]!=meta["components"][1]:raise ValueError("Package provenance mismatch")
        c.execute("SELECT package_sha256 FROM e3_v4_audit")
        if c.fetchall()!=[(meta["ewr"][1],)]:raise ValueError("Mixed E2 packages")
        for table in ("fact_parque","fact_retrabajo","fact_garantia","param_costos"):
            c.execute("SELECT count(*) FROM "+table)
            if c.fetchone()[0]:raise ValueError("Unexpected fixture/internal data: "+table)
        for table in ("fact_queja","fact_recall","fact_recall_campana"):
            c.execute("SELECT count(*) FROM "+table);meta[table]=c.fetchone()[0]
        for name,(view,key,warning,nature) in SPECS.items():
            c.execute("SELECT * FROM "+view+" ORDER BY "+",".join(key.split()))
            cols=[d.name for d in c.description];types=[d.type_code for d in c.description];rows=c.fetchall()
            validate_rows(cols,rows,key,optional=OPTIONAL_KEY_FIELDS.get("gold_"+name,()))
            data["gold_"+name]=(cols,types,rows,key,warning,nature)
        # Preserve original Gold columns and semantics via existing proposal, not a new C3 version.
        for name,cols in SCHEMAS.items():
            c.execute("SELECT "+",".join(cols)+" FROM e3_"+name[3:]+" ORDER BY "+",".join(cols))
            types=[d.type_code for d in c.description]
            rows=c.fetchall()
            from src.transform.gold_v3 import WARNINGS
            nature="hibrido" if name in ("vw_quejas_por_10k","vw_copq") else "real_proxy"
            warning=WARNINGS[name]
            if name=="vw_quejas_por_10k":warning="Muestra NHTSA parcial; denominador externo solo cuando se documenta; no representa incidencia poblacional."
            if name=="vw_copq":warning="Costos internos no observados; escenarios separados de los hechos. NULL no significa cero."
            data[name]=([*cols,"tipo_dato","advertencia"],[*types,25,25],[(*row,nature,warning) for row in rows],"",warning,"legacy_proposed")
        # Completeness, not just matching file hashes.
        def rows(name):return [dict(zip(data["gold_"+name][0],r)) for r in data["gold_"+name][2]]
        q=rows("quejas_produccion");s=rows("quejas_supervivencia");f=rows("recall_exposicion_laboral");p=rows("recall_exposicion_portafolio")
        if sum(r["complaints"] for r in q)!=meta["fact_queja"] or sum(r["complaints"] for r in s)!=meta["fact_queja"]:raise ValueError("Complaint coverage mismatch")
        if sum(r["records"] for r in rows("cobertura_componentes"))!=meta["fact_queja"]+meta["fact_recall"]:raise ValueError("Component coverage mismatch")
        if len(p)!=12 or len(f)!=12*meta["fact_recall_campana"] or any(r["campaigns"]!=meta["fact_recall_campana"] or r["campaigns_calculable"]!=r["campaigns"] for r in p):raise ValueError("Finance coverage mismatch")
        if any(r["active_fleet_rate"] is not None for r in q+s) or any(r["active_fleet_estimate"] is not None for r in rows("supervivencia_condicional")) or any(r["actual_copq_usd"] is not None or r["actual_recall_cost_usd"] is not None for r in f):raise ValueError("Unexpected observed values")
        if any(r["labor_central_usd"] is None or not 0<=r["labor_low_usd"]<=r["labor_central_usd"]<=r["labor_high_usd"] for r in f):raise ValueError("Finance bounds")
    return data,meta
TYPE_NAMES={16:"boolean",20:"integer",21:"integer",23:"integer",25:"text",1043:"text",1082:"date",1700:"decimal",700:"decimal",701:"decimal"}
def publish(root,data,meta):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    name="run-"+uuid4().hex;stage=root/(".stage-"+uuid4().hex);stage.mkdir()
    manifest={"version":"e3-gold-extension-1.0","generated_utc":datetime.now(timezone.utc).isoformat(),"mock":False,"null_encoding":"empty field (empty text also possible)","encoding":"UTF-8","provenance":meta,"datasets":{}}
    try:
        for n,(cols,types,rows,key,warning,nature) in data.items():
            if key:validate_rows(cols,rows,key,optional=OPTIONAL_KEY_FIELDS.get(n,()))
            file=stage/(n+".csv")
            with file.open("w",encoding="utf-8",newline="") as f:
                w=csv.writer(f);w.writerow(cols)
                for row in rows:w.writerow([encode(v) for v in row])
            manifest["datasets"][n]={"rows":len(rows),"sha256":sha(file),"columns":cols,"types":{c:TYPE_NAMES.get(t,"text") for c,t in zip(cols,types)},"key":key.split(),"warning":warning,"nature":nature}
        dump(stage/"manifest.json",manifest)
        verify_run(stage)
        stage.rename(root/name)
        pointer=root/(".latest-"+uuid4().hex);pointer.write_text(name,encoding="utf-8");pointer.replace(root/"LATEST")
    finally:
        if stage.exists():shutil.rmtree(stage)
    return root/name
def verify_run(run):
    run=Path(run)
    if run.is_symlink() or (run/"manifest.json").is_symlink():raise ValueError("Symlink forbidden")
    m=json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    expected={"gold_"+n for n in SPECS}|set(SCHEMAS)
    if m.get("version")!="e3-gold-extension-1.0" or m.get("mock") is not False or set(m["datasets"])!=expected:raise ValueError("Invalid manifest")
    if {p.name for p in run.iterdir()}!={"manifest.json"}|{n+".csv" for n in expected}:raise ValueError("Unexpected files")
    for n,d in m["datasets"].items():
        file=run/(n+".csv")
        if file.is_symlink() or sha(file)!=d["sha256"]:raise ValueError("Hash mismatch")
        with file.open(encoding="utf-8",newline="") as f:
            reader=csv.reader(f);cols=next(reader,None);rows=list(reader)
        if cols!=d["columns"] or len(rows)!=d["rows"] or any(len(r)!=len(cols) for r in rows):raise ValueError("CSV mismatch")
        if n.startswith("gold_"):
            key=SPECS[n[5:]][1]
            if d["key"]!=key.split():raise ValueError("Key mismatch")
            try:validate_rows(cols,rows,key,d["types"],OPTIONAL_KEY_FIELDS.get(n,()))
            except ValueError as exc:raise ValueError(f"{n}: {exc}") from exc
        elif cols!=[*SCHEMAS[n],"tipo_dato","advertencia"]:raise ValueError("Legacy schema mismatch")
    return m
def verify(root):
    root=Path(root);name=(root/"LATEST").read_text(encoding="utf-8").strip()
    if not re.fullmatch("run-[a-f0-9]{32}",name):raise ValueError("Invalid LATEST")
    run=root/name;verify_run(run);return run
