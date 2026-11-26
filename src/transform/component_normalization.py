"""Conservative catalog-based segmentation. No inferred categories."""
import re,json,hashlib
from pathlib import Path
from functools import lru_cache
from collections import Counter
from src.quality.e2_package_v4 import verify_v4,parse_lines

def canonical(text):
    return re.sub(r"\s*([,:])\s*",r"\1"," ".join(text.upper().split()))

def catalog_from_taxonomy(taxonomy):
    # Comma-bearing entries are not automatically atomic, even when mapped.
    return {canonical(k):v for k,v in taxonomy.items() if "," not in k and ":" not in k and k.strip() and v.strip() and k.upper()!="NO_MAPEADO"}

def resolve(raw,catalog,kind):
    s=canonical(raw)
    if not s:return "missing",()
    if kind=="recalls" and ":" in s:
        root=s.split(":",1)[0]
        if s in catalog:return "resolved",(s,)
        if root in catalog and all(s.split(":")):return "resolved",(root,)
        return "unknown",()
    if ":" in s:return "unknown",()
    tokens=s.split(",")
    if len(tokens)>80:return "unknown",()
    @lru_cache(None)
    def paths(i):
        if i==len(tokens):return ((),)
        out=[]
        for j in range(i+1,len(tokens)+1):
            part=",".join(tokens[i:j])
            if part in catalog:
                for tail in paths(j):
                    out.append((part,)+tail)
                    if len(out)>=2:return tuple(out)
        return tuple(out)
    p=paths(0)
    if len(p)!=1:return ("ambiguous" if p else "unknown"),()
    return "resolved",tuple(sorted(set(p[0])))

def plan(folder,taxonomy_path,catalog_path=None):
    tax_raw=Path(taxonomy_path).read_bytes();tax=json.loads(tax_raw)
    if not isinstance(tax,dict) or not tax or any(not isinstance(k,str) or not isinstance(v,str) or not k.strip() or not v.strip() for k,v in tax.items()):raise ValueError("Invalid taxonomy")
    normalized={}
    for k,v in tax.items():
        n=canonical(k)
        if n in normalized and normalized[n]!=v:raise ValueError("Conflicting taxonomy")
        normalized[n]=v
    package=verify_v4(folder,tax)
    catalog=catalog_from_taxonomy(tax)
    # Explicitly reviewed comma-bearing labels only; never promote arbitrary composites.
    if catalog_path:
        extra=json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        if not isinstance(extra,list) or any(not isinstance(k,str) or canonical(k) not in normalized for k in extra):raise ValueError("Catalog labels must be mapped in taxonomy")
        for k in extra:catalog[canonical(k)]=normalized[canonical(k)]
    # Known atomic labels confirmed by E2; only if individually mapped.
    for k in ("SERVICE BRAKES,HYDRAULIC","FUEL SYSTEM,GASOLINE","SERVICE BRAKES,AIR","FUEL SYSTEM,OTHER"):
        if k in normalized:catalog[k]=normalized[k]
    rows=[]
    for r in parse_lines(Path(folder)/"original.jsonl"):
        raw=r.get("component","")
        status,parts=resolve(raw,catalog,r["record_type"])
        rows.append(dict(record_id=r["record_id"],kind=r["record_type"],external_id=r["external_id"],model=r["model"],model_year=r["model_year"],raw=raw,status=status,parts=[(p,catalog[p]) for p in parts]))
    metadata=dict(rule="component-v1",package_sha256=package["digest"],taxonomy_sha256=hashlib.sha256(tax_raw).hexdigest(),catalog=catalog)
    h=hashlib.sha256(json.dumps(metadata,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return h,metadata,rows

def summary(rows):
    return {"records":len(rows),"status":dict(Counter(r["status"] for r in rows)),"associations":dict(Counter(k for r in rows for k in [r["kind"]]*len(r["parts"]))),"review_strings":dict(Counter(r["raw"] for r in rows if r["status"]!="resolved"))}
