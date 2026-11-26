"""Aggregate verified E2 sample without extrapolation or personal identifiers."""
from collections import Counter,defaultdict
from src.quality.e2_package_v3 import records

def profile(package,taxonomy):
    cohorts=defaultdict(lambda:{"complaints":0,"recall_associations":0,"campaigns":set(),"components":Counter(),"report_years":set(),"complaint_years":set(),"severity_known":0,"severity_incomplete":0})
    for r in records(package["path"]).values():
        key=(r["model"].strip().casefold(),r["model_year"])
        row=cohorts[key]
        raw=r.get("component","").strip().upper()
        category=taxonomy.get(raw,"OTRO")
        row["components"][category]+=1
        if r["record_type"]=="complaints":
            row["complaints"]+=1
            dt=r.get("date_complaint_filed")
            if dt: row["complaint_years"].add(int(dt[:4]))
            fields=("fire","crash","number_of_injuries","number_of_deaths")
            row["severity_incomplete"]+=int(any(r.get(k) is None for k in fields))
            row["severity_known"]+=5*int(r.get("fire") is True)+3*int(r.get("crash") is True)+4*(r.get("number_of_injuries") or 0)+10*(r.get("number_of_deaths") or 0)
        else:
            row["recall_associations"]+=1
            row["campaigns"].add(r["external_id"])
            dt=r.get("report_received_date")
        if dt: row["report_years"].add(int(dt[:4]))
    return [{"model":m,"model_year":y,**{k:sorted(v) if isinstance(v,set) else dict(sorted(v.items())) if isinstance(v,Counter) else v for k,v in row.items()}} for (m,y),row in sorted(cohorts.items())]
