"""Carga E2 por COPY + UPSERT, con cachés y controles de identidad."""
import json
from datetime import date
from pathlib import Path
from src.load.e2_pg_loader import validate
from src.load.pg_loader import date_key
from src.load.pg_loader_fast import stage

def load_e2(conn,path,taxonomy):
    records=[validate(json.loads(line)) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records: raise ValueError("Entrada E2 vacía")
    counts={"complaints":0,"recalls":0,"unmapped":0}
    seen={}
    vehicles={}
    components={}
    dates={}
    complaints=[]
    recalls=[]
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for r in records:
            kind=r["record_type"]
            model=r["model"].strip()
            vk=(model.lower(),r["model_year"])
            if vk not in vehicles:
                cur.execute("SELECT vehiculo_sk FROM dim_vehiculo WHERE make='Toyota' AND lower(model)=lower(%s) AND model_year=%s",(model,r["model_year"]))
                matches=cur.fetchall()
                if len(matches)>1: raise ValueError("Vehículo ambiguo")
                if not matches:
                    cur.execute("INSERT INTO dim_vehiculo(make,model,model_year) VALUES ('Toyota',%s,%s) RETURNING vehiculo_sk",(model,r["model_year"]))
                    matches=[cur.fetchone()]
                vehicles[vk]=matches[0][0]
            vehicle=vehicles[vk]
            raw=(r.get("component") or "").strip().upper()
            ck=(raw if raw in taxonomy else "NO_MAPEADO",taxonomy.get(raw,"OTRO"))
            counts["unmapped"]+=int(raw not in taxonomy)
            if ck not in components:
                cur.execute("""INSERT INTO dim_componente(nhtsa_component_raw,categoria_taxonomia)
                  VALUES (%s,%s) ON CONFLICT(nhtsa_component_raw,categoria_taxonomia)
                  DO UPDATE SET categoria_taxonomia=EXCLUDED.categoria_taxonomia RETURNING componente_sk""",ck)
                components[ck]=cur.fetchone()[0]
            component=components[ck]
            def dt(k):
                value=r.get(k)
                if not value: return None
                if value not in dates: dates[value]=date_key(cur,date.fromisoformat(value).strftime("%Y%m%d"))
                return dates[value]
            key=(kind,r["external_id"],vehicle if kind=="recalls" else None)
            if key in seen:
                if seen[key]!=r: raise ValueError("Duplicado E2 contradictorio")
                continue
            seen[key]=r
            if kind=="complaints":
                complaints.append((r["external_id"],vehicle,component,dt("date_complaint_filed"),dt("date_of_incident"),r.get("crash"),r.get("fire"),r.get("number_of_injuries"),r.get("number_of_deaths")))
            else:
                recalls.append((r["external_id"],vehicle,component,dt("report_received_date"),r.get("units_affected"),r.get("park_it"),r.get("park_outside")))
            counts[kind]+=1
        stage(cur,"e3_st_q","odi text, vehicle int, component int, filed int, incident int, crash boolean, fire boolean, injuries int, deaths int",complaints)
        cur.execute("""SELECT 1 FROM e3_st_q s JOIN fact_queja q ON q.odi_number=s.odi
          WHERE q.vehiculo_sk IS DISTINCT FROM s.vehicle LIMIT 1""")
        if cur.fetchone(): raise ValueError("ODI asociado a varios vehículos")
        cur.execute("""INSERT INTO fact_queja(odi_number,vehiculo_sk,componente_sk,fecha_queja_sk,fecha_incidente_sk,crash,fire,number_of_injuries,number_of_deaths)
          SELECT * FROM e3_st_q WHERE true ON CONFLICT(odi_number) DO UPDATE SET
          componente_sk=EXCLUDED.componente_sk,fecha_queja_sk=EXCLUDED.fecha_queja_sk,
          fecha_incidente_sk=EXCLUDED.fecha_incidente_sk,crash=EXCLUDED.crash,fire=EXCLUDED.fire,
          number_of_injuries=EXCLUDED.number_of_injuries,number_of_deaths=EXCLUDED.number_of_deaths""")
        stage(cur,"e3_st_r","campaign text, vehicle int, component int, reported int, units int, park_it boolean, park_outside boolean",recalls)
        cur.execute("""INSERT INTO fact_recall(campaign_number,vehiculo_sk,componente_sk,fecha_reporte_sk,unidades_potenciales,park_it,park_outside)
          SELECT * FROM e3_st_r WHERE true ON CONFLICT(campaign_number,vehiculo_sk) DO UPDATE SET
          componente_sk=EXCLUDED.componente_sk,fecha_reporte_sk=EXCLUDED.fecha_reporte_sk,
          unidades_potenciales=EXCLUDED.unidades_potenciales,park_it=EXCLUDED.park_it,park_outside=EXCLUDED.park_outside""")
    return counts
