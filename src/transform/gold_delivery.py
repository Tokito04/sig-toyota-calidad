"""Verify and copy a complete local Gold release; no network or external permissions."""
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path
from uuid import uuid4
from src.transform.gold_v3 import SCHEMAS

def verify(root,allow_mock=False):
    root=Path(root)
    name=(root/"LATEST").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"run-[0-9a-f]{32}",name): raise ValueError("Invalid LATEST")
    run=root/name
    if run.is_symlink(): raise ValueError("Symlink not permitted")
    manifest=json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version")!="0.3-propuesta" or type(manifest.get("mock")) is not bool:
        raise ValueError("Invalid Gold version")
    if manifest["mock"] and not allow_mock: raise ValueError("Mock not authorized")
    if set(manifest["datasets"])!=set(SCHEMAS): raise ValueError("Invalid datasets")
    for name,cols in SCHEMAS.items():
        file=run/(name+".csv")
        if file.is_symlink(): raise ValueError("Symlink not permitted")
        meta=manifest["datasets"][name]
        expected=[*cols,"tipo_dato","advertencia"]
        with file.open(encoding="utf-8",newline="") as f:
            reader=csv.reader(f)
            if next(reader,None)!=expected or meta["columns"]!=expected: raise ValueError("Invalid columns")
            n=0
            for row in reader:
                if len(row)!=len(expected): raise ValueError("Invalid row")
                n+=1
        if n!=meta["rows"] or hashlib.sha256(file.read_bytes()).hexdigest()!=meta["sha256"]:
            raise ValueError("Gold integrity failure")
    return run

def deliver(root,destination,allow_mock=False):
    source=verify(root,allow_mock)
    dest=Path(destination)
    dest.mkdir(parents=True,exist_ok=True)
    target=dest/source.name
    if target.exists(): raise FileExistsError("Release already present")
    staging=dest/(".stage-"+uuid4().hex)
    staging.mkdir()
    try:
        for name in [*(n+".csv" for n in SCHEMAS),"manifest.json"]:
            shutil.copyfile(source/name,staging/name)
        staging.rename(target)
        pointer=dest/(".latest-"+uuid4().hex)
        pointer.write_text(target.name,encoding="utf-8")
        pointer.replace(dest/"LATEST")
    finally:
        if staging.exists(): shutil.rmtree(staging)
    return target
