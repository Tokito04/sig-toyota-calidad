"""EWR production-only import and experimental public API adapter."""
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
        if p.get("nextUrl") or (p.get("total") is not None and integer(p["total"])!=len(w["results"])): raise ValueError("Paginated or incomplete response; import complete export instead")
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
def fetch(year,quarter,session=None):
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    own=session is None
    client=session or requests.Session()
    if own: client.mount("https://",HTTPAdapter(max_retries=Retry(total=2,backoff_factor=.6,status_forcelist=[429,500,502,503,504],allowed_methods=["GET"])))
    try:
        response=client.get(ENDPOINT,params={"year":year,"quarter":quarter,"reportCategory":"L"},timeout=(10,60),allow_redirects=False,headers={"User-Agent":"UTP-SIG-Toyota/1.0"})
        if response.status_code!=200: raise ValueError("EWR endpoint unavailable; use official export")
        raw=response.content
        if len(raw)>100_000_000: raise ValueError("Response exceeds limit")
        return parse_body(json.loads(raw)),sha(raw)
    finally:
        if own: client.close()
