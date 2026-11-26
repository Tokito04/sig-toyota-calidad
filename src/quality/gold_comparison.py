"""Compare verified Gold archives without modifying either release or PostgreSQL."""
import csv
import json
import re
import stat
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from src.transform.gold_extended import SPECS, SCHEMAS, verify_run

NAMES={"gold_"+n for n in SPECS}|set(SCHEMAS)
FILES={"manifest.json"}|{n+".csv" for n in NAMES}
COMPONENTS={"gold_quejas_componentes","gold_recalls_componentes"}
NATURAL=("run_sha256","nhtsa_component_raw","categoria_taxonomia")
MAX_BYTES=128*1024*1024

def unpack(path, target):
    """Read only expected files into a private directory; never extract arbitrary paths."""
    with ZipFile(path) as z:
        members={}
        parents=set()
        total=0
        for info in z.infolist():
            name=info.filename.replace("\\","/")
            parts=name.rstrip("/").split("/")
            if any(p in ("",".","..") or ":" in p for p in parts):
                raise ValueError("Unsafe ZIP path")
            if stat.S_ISLNK(info.external_attr>>16) or info.flag_bits&1:
                raise ValueError("Symlink/encrypted ZIP entry")
            if info.is_dir():
                if len(parts)!=1: raise ValueError("Unexpected ZIP directory")
                continue
            if len(parts)>2 or parts[-1] not in FILES or parts[-1] in members:
                raise ValueError("Unexpected or duplicate ZIP member")
            parents.add(tuple(parts[:-1]))
            members[parts[-1]]=info
            total+=info.file_size
            if total>MAX_BYTES: raise ValueError("ZIP size exceeds limit")
        if set(members)!=FILES or len(parents)!=1:
            raise ValueError("Incomplete or mixed release ZIP")
        for name,info in members.items():
            (target/name).write_bytes(z.read(info))
    return verify_run(target)

def value(raw, kind):
    if raw=="": return None
    if kind=="text":
        if raw.lstrip().startswith(("=","+","-","@")): raise ValueError("Unsafe CSV text")
        return raw
    if kind=="integer":
        if not re.fullmatch(r"[+-]?[0-9]+",raw): raise ValueError("Invalid integer")
        return int(raw)
    if kind=="decimal":
        try: v=Decimal(raw)
        except InvalidOperation: raise ValueError("Invalid decimal") from None
        if not v.is_finite(): raise ValueError("Nonfinite decimal")
        return v
    if kind=="boolean":
        if raw not in ("true","false"): raise ValueError("Invalid boolean")
        return raw=="true"
    if kind=="date":
        v=date.fromisoformat(raw)
        if v.isoformat()!=raw: raise ValueError("Invalid date")
        return v
    raise ValueError("Unsupported type")

def rows(folder,name,meta):
    cols=meta["columns"]; types=meta["types"]
    if len(cols)!=len(set(cols)) or set(cols)!=set(types) or any(t not in ("text","integer","decimal","boolean","date") for t in types.values()):
        raise ValueError("Invalid column types")
    with (folder/(name+".csv")).open(encoding="utf-8",newline="") as f:
        reader=csv.reader(f);next(reader)
        result=[tuple(value(v,types[c]) for c,v in zip(cols,row)) for row in reader]
    if name in COMPONENTS:
        ix=[cols.index(k) for k in NATURAL]
        sk=cols.index("componente_sk")
        natural={}; ids={}
        for row in result:
            k=tuple(row[i] for i in ix)
            if None in k or k in natural or row[sk] is None or row[sk] in ids:
                raise ValueError("Invalid component mapping")
            natural[k]=row[:sk]+row[sk+1:]
            ids[row[sk]]=k
        return natural,ids
    return Counter(result),{}

def compare(reference,candidate):
    with TemporaryDirectory(prefix="e3-gold-compare-") as work:
        a=Path(work)/"reference";b=Path(work)/"candidate";a.mkdir();b.mkdir()
        ma=unpack(reference,a);mb=unpack(candidate,b)
        provenance=ma["provenance"]==mb["provenance"]
        contract=all(ma.get(k)==mb.get(k) for k in ("version","mock","encoding","null_encoding"))
        details={}; maps=[{},{}]
        for name in sorted(NAMES):
            x=ma["datasets"][name];y=mb["datasets"][name]
            schema=all(x.get(k)==y.get(k) for k in ("columns","types","key","warning","nature"))
            ax,ai=rows(a,name,x);by,bi=rows(b,name,y)
            for combined,local in zip(maps,(ai,bi)):
                for sk,natural in local.items():
                    if sk in combined and combined[sk]!=natural:
                        raise ValueError("Inconsistent component IDs across datasets")
                    combined[sk]=natural
            exact=x["sha256"]==y["sha256"]
            equivalent=schema and ax==by
            status=("different" if not equivalent else "identical" if exact else
                    "surrogate_or_serialization_equivalent" if name in COMPONENTS else "serialization_equivalent")
            details[name]={"status":status,"schema_equal":schema,"sha256_equal":exact,
                           "reference_rows":x["rows"],"candidate_rows":y["rows"],
                           "values_equal":equivalent}
        # A natural component must map to exactly one ID within each release.
        if any(len(set(m.values()))!=len(m) for m in maps):
            raise ValueError("Inconsistent natural component mapping across datasets")
        equivalent=provenance and contract and all(d["values_equal"] for d in details.values())
        return {"version":"e3-gold-comparison-1","status":"equivalent" if equivalent else "different",
                "provenance_equal":provenance,"contract_equal":contract,
                "identical_hashes":sum(d["sha256_equal"] for d in details.values()),
                "equivalent_datasets":sum(d["values_equal"] for d in details.values()),
                "datasets":details}
