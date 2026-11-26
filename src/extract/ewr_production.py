"""EWR production-only import and public API adapter."""
import csv
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from collections import Counter

ENDPOINT="https://api.nhtsa.gov/ewr/productions"
MODELS=("COROLLA","CAMRY","RAV4","PRIUS","BZ4X")
YEARS=range(2020,2027)
FIELDS=("make","model","modelYear","typeCode","platform","fuelPropulsionSystem","fuelSystem","brakeSystem","totalProduction")
def sha(data): return hashlib.sha256(data).hexdigest()
def integer(value):
    if type(value) is int and value>=0: return value
    if isinstance(value,str) and re.fullmatch(r"[0-9]+",value.strip()): return int(value)
    raise ValueError("Invalid production count or year")
def text(value):
    if value is None: return ""
    if not isinstance(value,str) or len(value)>150 or any(ord(c)<32 for c in value): raise ValueError("Invalid EWR field")
    return value.strip().upper()
def normalize(row,year,quarter):
    if not isinstance(row,dict) or not {"make","model","modelYear","typeCode","totalProduction"}<=set(row): raise ValueError("Unexpected production schema")
    if row.get("reportCategory","L")!="L": raise ValueError("Unexpected report category")
    if text(row["make"])!="TOYOTA": return None
    model=text(row["model"]); my=integer(row["modelYear"])
    if my not in YEARS: return None
    if model not in MODELS:
        return None
    result={k:text(row.get(k)) for k in FIELDS if k not in ("modelYear","totalProduction")}
    if not result["typeCode"]: raise ValueError("Missing vehicle type")
    result.update(modelYear=my,totalProduction=integer(row["totalProduction"]),reportYear=year,reportQuarter=quarter)
    return result
def parse_body(body):
    wrappers=body if isinstance(body,list) else [body]
    if not wrappers: raise ValueError("Empty wrapper")
    rows=[]
    for w in wrappers:
        if not isinstance(w,dict) or not isinstance(w.get("results"),list): raise ValueError("Unknown API wrapper")
        meta=w.get("meta") or {}
        if not isinstance(meta,dict): raise ValueError("Unexpected metadata")
        if meta.get("messages") or meta.get("errors"): raise ValueError("API messages require inspection")
        p=meta.get("pagination") or {}
        if (p.get("total") is not None and integer(p["total"])!=len(w["results"])) or (p.get("nextUrl") and p.get("total") is None): raise ValueError("Paginated or incomplete response; import complete export instead")
        rows.extend(w["results"])
    return rows
def read_export(path):
    path=Path(path); raw=path.read_bytes()
    if path.suffix.lower()==".json": rows=parse_body(json.loads(raw))
    elif path.suffix.lower() in (".csv",".txt",".tsv"):
        s=raw.decode("utf-8-sig")
        dialect=csv.Sniffer().sniff(s[:8192],delimiters=",\t|")
        reader=csv.DictReader(s.splitlines(),dialect=dialect)
        # Explicit canonical mapping only; unknown source headers must be reviewed.
        aliases={"make":"make","model":"model","modelyear":"modelYear","typecode":"typeCode","type":"typeCode","platform":"platform","fuelpropulsionsystem":"fuelPropulsionSystem","fuelpropulsionsystemtype":"fuelPropulsionSystem","fuelsystem":"fuelSystem","brakesystem":"brakeSystem","totalproduction":"totalProduction","production":"totalProduction","manufacturename":"manufacturer","manufacturer":"manufacturer","manufacturername":"manufacturer","reportyear":"reportYear","reportquarter":"reportQuarter"}
        keys={h:aliases.get(re.sub(r"[^a-z0-9]","",h.lower())) for h in reader.fieldnames or []}
        known=[v for v in keys.values() if v]
        if len(known)!=len(set(known)) or not {"make","model","modelYear","typeCode","totalProduction"}<=set(known): raise ValueError("Unknown or ambiguous export headers")
        rows=[{keys[k]:v for k,v in r.items() if keys.get(k)} for r in reader]
    else: raise ValueError("Use JSON, CSV, TXT or TSV")
    return rows,sha(raw)
def prepare_rows(rows,year,quarter):
    if type(year) is not int or not 2019<=year<=2026 or quarter not in (1,2,3,4): raise ValueError("Unsupported report period")
    kept=[]; variants=Counter()
    for row in rows:
        if row.get("reportYear") not in (None,"") and integer(row["reportYear"])!=year: raise ValueError("Report year mismatch")
        if row.get("reportQuarter") not in (None,"") and integer(row["reportQuarter"])!=quarter: raise ValueError("Report quarter mismatch")
        r=normalize(row,year,quarter)
        if r: kept.append(r)
        elif text(row.get("make"))=="TOYOTA" and integer(row["modelYear"]) in YEARS:
            variants[text(row.get("model"))]+=1
    return kept,dict(sorted(variants.items()))
MANUFACTURER_ENDPOINT="https://api.nhtsa.gov/ewr/manufacturers/164"
def get_json(client,url,params=None):
    response=client.get(url,params=params,timeout=(10,60),allow_redirects=False,headers={"User-Agent":"UTP-SIG-Toyota/1.0"})
    if response.status_code!=200: raise ValueError(f"EWR HTTP {response.status_code}")
    raw=response.content
    if len(raw)>100_000_000: raise ValueError("Response exceeds limit")
    body=json.loads(raw)
    if not isinstance(body,dict) or body.get("meta",{}).get("status")!=200 or body["meta"].get("messages") or not isinstance(body.get("results"),list): raise ValueError("Unexpected EWR response")
    return body,sha(raw)
def discover(client):
    body,h=get_json(client,MANUFACTURER_ENDPOINT)
    rows=parse_body(body)
    if len(rows)!=1 or rows[0].get("id")!=164 or rows[0].get("name")!="Toyota Motor Corporation": raise ValueError("Unexpected manufacturer")
    reports={}
    for period in rows[0]["productions"]:
        key=(integer(period["year"]),integer(period["quarter"]))
        for report in period["reports"]:
            if report["categoryCode"]!="L": continue
            if key in reports: raise ValueError("Ambiguous production report")
            rid=integer(report["reportId"]); count=integer(report["count"])
            expected={"manufacturerId":["164"],"reportId":[str(rid)],"category":["L"]}
            u=urlparse(report["reportUrl"])
            if u.scheme!="https" or u.netloc!="api.nhtsa.gov" or u.path!="/ewr/productions" or parse_qs(u.query)!=expected: raise ValueError("Unexpected report URL")
            reports[key]={"report_id":rid,"expected_rows":count,"catalog_sha256":h}
    return reports
def session_client():
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    client=requests.Session()
    client.mount("https://",HTTPAdapter(max_retries=Retry(total=2,backoff_factor=.6,status_forcelist=[429,500,502,503,504],allowed_methods=["GET"])))
    return client
def fetch(year,quarter,session=None,*,catalog=None,details=None):
    own=session is None
    client=session or session_client()
    try:
        reports=discover(client) if catalog is None else catalog
        report=reports.get((year,quarter))
        if report is None: raise ValueError("Requested production period not published")
        params={"manufacturerId":164,"reportId":report["report_id"],"category":"L"}
        expected=report["expected_rows"]; rows=[]; hashes=[]; offset=0
        # API may return the entire report despite max=20 and nextUrl.
        while True:
            body,h=get_json(client,ENDPOINT,{**params,"offset":offset,"max":500})
            hashes.append(h)
            page=body["results"]; p=body["meta"]["pagination"]
            if integer(p["total"])!=expected or integer(p["offset"])!=offset: raise ValueError("Report pagination mismatch")
            if not page and len(rows)<expected: raise ValueError("Empty incomplete page")
            if any(not isinstance(r,dict) or r.get("reportCategory")!="L" for r in page): raise ValueError("Unexpected production category")
            rows.extend(page)
            if len(rows)==expected: break
            if len(rows)>expected or not p.get("nextUrl"): raise ValueError("Incomplete or excessive report")
            next_url=urlparse(p["nextUrl"]); q=parse_qs(next_url.query)
            if next_url.scheme!="https" or next_url.netloc!="api.nhtsa.gov" or next_url.path!="/ewr/productions" or any(q.get(k)!=[str(v)] for k,v in params.items()) or q.get("offset")!=[str(len(rows))]: raise ValueError("Unexpected pagination URL")
            offset=len(rows)
            if len(hashes)>100: raise ValueError("Too many pages")
        if details is not None: details.update(report,page_sha256=hashes,pages=len(hashes))
        return rows,hashes[0] if len(hashes)==1 else sha(json.dumps(hashes,separators=(",",":")).encode())
    finally:
        if own: client.close()
