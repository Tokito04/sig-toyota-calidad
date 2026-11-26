"""Carga E2 estructurada: rechaza narrativas y conflictos de identidad."""
import json
from datetime import date
from pathlib import Path
from src.load.pg_loader import date_key, integer

ALLOWED = {"record_id","record_type","external_id","make","model","model_year",
"component","source","data_nature","schema_version","pii_screened","date_complaint_filed",
"date_of_incident","crash","fire","number_of_injuries","number_of_deaths",
"report_received_date","units_affected","park_it","park_outside"}

def validate(r):
    if not isinstance(r,dict) or set(r)-ALLOWED or r.get("pii_screened") is not True:
        raise ValueError("Entrada E2 no autorizada")
    if r.get("source")!="NHTSA_API" or r.get("schema_version")!="e2-v1":
        raise ValueError("Contrato E2 desconocido")
    if r.get("record_type") not in ("complaints","recalls") or r.get("make","").casefold()!="toyota":
        raise ValueError("Tipo/fabricante fuera de alcance")
    for k in ("external_id","model","record_id"):
        if not isinstance(r.get(k),str) or not r[k].strip():
            raise ValueError("Identidad incompleta")
    if type(r.get("model_year")) is not int or not 1990<=r["model_year"]<=2100:
        raise ValueError("Año inválido")
    for k in ("crash","fire","park_it","park_outside"):
        if r.get(k) is not None and type(r[k]) is not bool:
            raise ValueError("Bandera inválida")
    for k in ("number_of_injuries","number_of_deaths","units_affected"):
        if r.get(k) is not None and (type(r[k]) is not int or r[k]<0):
            raise ValueError("Cantidad inválida")
    if not isinstance(r.get("component",""),str):
        raise ValueError("Componente inválido")
    for k in ("date_complaint_filed","date_of_incident","report_received_date"):
        if r.get(k) is not None:
            if not isinstance(r[k],str): raise ValueError("Fecha inválida")
            if date.fromisoformat(r[k]).isoformat()!=r[k]: raise ValueError("Fecha no canónica")
    return r

def load_e2(conn,path,taxonomy):
    records=[validate(json.loads(line)) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records:
        raise ValueError("Entrada E2 vacía")
    counts={"complaints":0,"recalls":0,"unmapped":0}
    seen={}
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for r in records:
            kind=r["record_type"]
            model=r["model"].strip()
            cur.execute("SELECT vehiculo_sk,model FROM dim_vehiculo WHERE make='Toyota' AND lower(model)=lower(%s) AND model_year=%s",(model,r["model_year"]))
            matches=cur.fetchall()
            if len(matches)>1: raise ValueError("Vehículo ambiguo")
            if matches: vehicle=matches[0][0]
            else:
                cur.execute("INSERT INTO dim_vehiculo(make,model,model_year) VALUES ('Toyota',%s,%s) RETURNING vehiculo_sk",(model,r["model_year"]))
                vehicle=cur.fetchone()[0]
            raw=(r.get("component") or "").strip().upper()
            # Solo categoría aprobada; nunca almacenar texto de componente libre no reconocido.
            category=taxonomy.get(raw,"OTRO")
            safe_component=raw if raw in taxonomy else "NO_MAPEADO"
            counts["unmapped"]+=int(raw not in taxonomy)
            cur.execute("""INSERT INTO dim_componente(nhtsa_component_raw,categoria_taxonomia)
                VALUES (%s,%s) ON CONFLICT(nhtsa_component_raw,categoria_taxonomia)
                DO UPDATE SET categoria_taxonomia=EXCLUDED.categoria_taxonomia RETURNING componente_sk""",(safe_component,category))
            component=cur.fetchone()[0]
            def dt(k):
                return date_key(cur,date.fromisoformat(r[k]).strftime("%Y%m%d")) if r.get(k) else None
            key=(kind,r["external_id"],vehicle if kind=="recalls" else None)
            if key in seen:
                if seen[key]!=r: raise ValueError("Duplicado E2 contradictorio")
                continue
            seen[key]=r
            if kind=="complaints":
                cur.execute("SELECT vehiculo_sk FROM fact_queja WHERE odi_number=%s",(r["external_id"],))
                previous=cur.fetchone()
                if previous and previous[0]!=vehicle: raise ValueError("ODI asociado a varios vehículos")
                cur.execute("""INSERT INTO fact_queja(odi_number,vehiculo_sk,componente_sk,fecha_queja_sk,fecha_incidente_sk,crash,fire,number_of_injuries,number_of_deaths)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(odi_number) DO UPDATE SET
                componente_sk=EXCLUDED.componente_sk,fecha_queja_sk=EXCLUDED.fecha_queja_sk,
                fecha_incidente_sk=EXCLUDED.fecha_incidente_sk,crash=EXCLUDED.crash,fire=EXCLUDED.fire,
                number_of_injuries=EXCLUDED.number_of_injuries,number_of_deaths=EXCLUDED.number_of_deaths""",
                (r["external_id"],vehicle,component,dt("date_complaint_filed"),dt("date_of_incident"),r.get("crash"),r.get("fire"),r.get("number_of_injuries"),r.get("number_of_deaths")))
            else:
                cur.execute("""INSERT INTO fact_recall(campaign_number,vehiculo_sk,componente_sk,fecha_reporte_sk,unidades_potenciales,park_it,park_outside)
                VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(campaign_number,vehiculo_sk) DO UPDATE SET
                componente_sk=EXCLUDED.componente_sk,fecha_reporte_sk=EXCLUDED.fecha_reporte_sk,
                unidades_potenciales=EXCLUDED.unidades_potenciales,park_it=EXCLUDED.park_it,park_outside=EXCLUDED.park_outside""",
                (r["external_id"],vehicle,component,dt("report_received_date"),r.get("units_affected"),r.get("park_it"),r.get("park_outside")))
            counts[kind]+=1
    return counts
