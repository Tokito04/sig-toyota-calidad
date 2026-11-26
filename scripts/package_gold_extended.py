"""Package a verified Gold release using portable ZIP member names."""
import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED
from src.transform.gold_extended import verify, verify_run

def package(root, output):
    run = verify(root)
    manifest = verify_run(run)
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, suffix=".tmp", delete=False) as f:
        temp = Path(f.name)
    try:
        with ZipFile(temp, "w", compression=ZIP_DEFLATED) as z:
            for name in sorted(["manifest.json", *(n+".csv" for n in manifest["datasets"])]):
                z.write(run/name, arcname=run.name+"/"+name)
        with ZipFile(temp) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP CRC failure")
            import hashlib
            for n, meta in manifest["datasets"].items():
                if hashlib.sha256(z.read(run.name+"/"+n+".csv")).hexdigest()!=meta["sha256"]:
                    raise ValueError("ZIP hash mismatch")
            if z.read(run.name+"/manifest.json")!=(run/"manifest.json").read_bytes():
                raise ValueError("Manifest changed")
        temp.rename(output)
    finally:
        temp.unlink(missing_ok=True)
    return output

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",default="data/gold_extended")
    p.add_argument("--output",default="Gold_E3_Extension_1_portable.zip")
    a=p.parse_args()
    print(package(a.source,a.output))
if __name__=="__main__":main()
