"""Aggregate-only E3 quality checks; no record identifiers or narratives in reports."""
from collections import Counter
import json
from pathlib import Path
from src.load.e2_pg_loader import validate

def inspect_input(path,taxonomy):
    counts=Counter()
    seen={}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            counts["input"]+=1
            try:
                r=validate(json.loads(line))
                kind=r["record_type"]
                model=r["model"].strip().casefold()
                key=(kind,r["external_id"],model,r["model_year"]) if kind=="recalls" else (kind,r["external_id"])
                raw=(r.get("component") or "").strip().upper()
                counts["unmapped"]+=int(raw not in taxonomy)
                if key in seen:
                    counts["duplicates"]+=1
                    counts["conflicts"]+=int(seen[key]!=r)
                else:
                    seen[key]=r
                    counts[kind]+=1
                field="date_complaint_filed" if kind=="complaints" else "report_received_date"
                counts["missing_date"]+=int(not r.get(field))
            except (ValueError,TypeError,AttributeError,KeyError):
                counts["rejected"]+=1
    result={k:counts[k] for k in ("input","complaints","recalls","unmapped","duplicates","conflicts","missing_date","rejected")}
    result["accepted"]=result["input"]-result["rejected"]-result["duplicates"]
    result["blocked"]=not result["input"] or bool(result["conflicts"] or result["rejected"])
    return result

QUERIES={
"complaints":"SELECT count(*) FROM fact_queja",
"recall_vehicle":"SELECT count(*) FROM fact_recall",
"park":"SELECT count(*) FROM fact_parque",
"rework":"SELECT count(*) FROM fact_retrabajo",
"complaints_incomplete":"SELECT count(*) FROM fact_queja WHERE crash IS NULL OR fire IS NULL OR number_of_injuries IS NULL OR number_of_deaths IS NULL",
"complaints_missing_date":"SELECT count(*) FROM fact_queja WHERE fecha_queja_sk IS NULL",
"complaints_unmapped":"SELECT count(*) FROM fact_queja q JOIN dim_componente c USING(componente_sk) WHERE c.categoria_taxonomia='OTRO'",
"recalls_missing_date":"SELECT count(*) FROM fact_recall WHERE fecha_reporte_sk IS NULL",
"recalls_unmapped":"SELECT count(*) FROM fact_recall r JOIN dim_componente c USING(componente_sk) WHERE c.categoria_taxonomia='OTRO'",
"rate_missing_denominator":"SELECT count(*) FROM e3_quejas_por_10k WHERE quejas_por_10k IS NULL",
"detection_unmatched":"SELECT count(*) FROM e3_tiempo_deteccion WHERE dias_hasta_recall IS NULL",
"negative_detection":"SELECT count(*) FROM e3_tiempo_deteccion WHERE dias_hasta_recall<0",
"invalid_rework":"SELECT count(*) FROM fact_retrabajo WHERE unidades_producidas IS NULL OR unidades_retrabajadas IS NULL OR unidades_retrabajadas<0 OR unidades_producidas<unidades_retrabajadas OR horas_retrabajo IS NULL OR horas_retrabajo<0",
"duplicate_rework":"SELECT count(*) FROM (SELECT 1 FROM fact_retrabajo GROUP BY fecha_sk,planta_sk,vehiculo_sk HAVING count(*)>1) d",
"missing_fact_keys":"SELECT (SELECT count(*) FROM fact_queja WHERE vehiculo_sk IS NULL OR componente_sk IS NULL)+(SELECT count(*) FROM fact_recall WHERE vehiculo_sk IS NULL OR componente_sk IS NULL)"
}

def inspect_database(conn):
    with conn.cursor() as cur:
        counts={}
        for key,query in QUERIES.items():
            cur.execute(query)
            counts[key]=cur.fetchone()[0]
    rates={}
    for key,den in (("complaints_incomplete","complaints"),("complaints_missing_date","complaints"),("complaints_unmapped","complaints"),("recalls_missing_date","recall_vehicle"),("recalls_unmapped","recall_vehicle")):
        rates[key]=round(100*counts[key]/counts[den],2) if counts[den] else None
    blockers=[k for k in ("negative_detection","invalid_rework","duplicate_rework","missing_fact_keys") if counts[k]]
    return {"counts":counts,"percentages":rates,"blockers":blockers,"coverage_note":"Counts describe loaded sample, not NHTSA population. Foreign keys enforced by C1; missing keys checked separately."}
