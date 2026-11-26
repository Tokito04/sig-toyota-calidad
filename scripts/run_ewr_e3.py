import argparse,json
from pathlib import Path
from src.extract.ewr_production import fetch,read_export,prepare_rows,ENDPOINT,discover,session_client
from src.transform.ewr_production import process,link_complaints
from src.quality.e2_package_v4 import verify_package
def main():
    p=argparse.ArgumentParser(description="EWR production snapshots (public API or official export)")
    s=p.add_mutually_exclusive_group(required=True)
    s.add_argument("--download",action="store_true")
    s.add_argument("--input",type=Path,help="Directory with YYYY-Qn.json/csv/txt/tsv exports")
    p.add_argument("--start",default="2019-Q1")
    p.add_argument("--end",default="2026-Q2")
    p.add_argument("--disjoint-reviewed",action="store_true")
    p.add_argument("--e2-package",type=Path)
    p.add_argument("--taxonomy",type=Path)
    p.add_argument("--output",type=Path,default=Path("data/calibrated/ewr_production.json"))
    a=p.parse_args()
    def period(s):
        y,q=s.split("-Q");y=int(y);q=int(q)
        if not 2019<=y<=2026 or not 1<=q<=4: raise ValueError("Invalid period")
        return y,q
    start,end=period(a.start),period(a.end)
    periods=[(y,q) for y in range(2019,2027) for q in range(1,5) if start<=(y,q)<=end]
    if not periods: p.error("Empty period range")
    if bool(a.e2_package)!=bool(a.taxonomy): p.error("Package and taxonomy required together")
    rows=[]; provenance=[]
    client=session_client() if a.download else None
    try:
        catalog=discover(client) if client else None
        if catalog is not None and any(p not in catalog for p in periods): raise ValueError("Requested production periods missing from catalog")
        for y,q in periods:
            details={}
            if a.download:
                source=ENDPOINT; batch,h=fetch(y,q,session=client,catalog=catalog,details=details)
            else:
                paths=[x for x in a.input.glob(f"{y}-Q{q}.*") if x.suffix.lower() in (".json",".csv",".txt",".tsv")]
                if len(paths)!=1: raise ValueError("Missing or ambiguous export for "+str((y,q)))
                source=paths[0].name;batch,h=read_export(paths[0])
            selected,variants=prepare_rows(batch,y,q)
            rows.extend(selected)
            provenance.append({"year":y,"quarter":q,"source":source,"sha256":h,"input_rows":len(batch),"selected_rows":len(selected),"excluded_toyota_model_names":variants,"acquisition":"public_api" if a.download else "operator_export",**details})
            print(f"{y}-Q{q}: {len(selected)} selected",flush=True)
    finally:
        if client: client.close()
    result=process(rows,provenance,disjoint_verified=a.disjoint_reviewed)
    if a.e2_package:
        package=verify_package(a.e2_package,json.loads(a.taxonomy.read_text(encoding="utf-8")))
        result["package_sha256"]=package["digest"]
        result["complaint_production_proxy"]=link_complaints(result,package)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    temp=a.output.with_suffix(".tmp")
    temp.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8");temp.replace(a.output)
    print(json.dumps({"periods":len(periods),"segments":len(result["segments"]),"latest_reported":sum(r["status"]=="reported" for r in result["latest"]),"latest_ambiguous":sum(r["status"]=="ambiguous_breakdown" for r in result["latest"]),"latest_missing":sum(r["status"]=="missing" for r in result["latest"]),"exact_duplicates":result["exact_duplicates"]}))
if __name__=="__main__": main()
