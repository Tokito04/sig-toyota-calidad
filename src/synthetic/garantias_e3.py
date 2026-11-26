"""Fixture de garantías exclusivamente para pruebas; no usar en análisis NHTSA."""
import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from random import Random
from src.load.pg_loader import rows,date_key

SEED=20261125
def generate(folder,output):
    rng=Random(SEED)
    vehicles=sorted({(r["model"],int(r["model_year"])) for r in rows(Path(folder)/"parque.csv")})
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(("claim_id","fecha_sk","model","model_year","costo_claim_usd","kilometraje","tipo_dato"))
        for model,year in vehicles:
            for i in range(3):
                d=date(year,1+i*4,15)
                w.writerow((f"SYN-G-{model}-{year}-{i}",d.strftime("%Y%m%d"),model,year,Decimal(rng.randint(8000,150000))/100,rng.randint(1000,60000),"sintetico"))
    return len(vehicles)*3

def load(conn,path):
    records=rows(path)
    if not records: raise ValueError("Garantías vacías")
    seen=set()
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for r in records:
            key=r["claim_id"]
            if not key.startswith("SYN-G-") or key in seen or r["tipo_dato"]!="sintetico": raise ValueError("Garantía no autorizada o duplicada")
            seen.add(key)
            cost=Decimal(r["costo_claim_usd"])
            km=int(r["kilometraje"])
            if not cost.is_finite() or cost<0 or km<0: raise ValueError("Garantía inválida")
            cur.execute("SELECT vehiculo_sk FROM dim_vehiculo WHERE make='Toyota' AND model=%s AND model_year=%s",(r["model"],int(r["model_year"])))
            match=cur.fetchone()
            if not match: raise ValueError("Vehículo de garantía desconocido")
            dk=date_key(cur,r["fecha_sk"])
            cur.execute("""INSERT INTO fact_garantia(claim_id,fecha_sk,vehiculo_sk,costo_claim_usd,kilometraje)
              VALUES (%s,%s,%s,%s,%s) ON CONFLICT(claim_id) DO UPDATE SET fecha_sk=EXCLUDED.fecha_sk,
              vehiculo_sk=EXCLUDED.vehiculo_sk,costo_claim_usd=EXCLUDED.costo_claim_usd,kilometraje=EXCLUDED.kilometraje""",(key,dk,match[0],cost,km))
    return len(records)
