"""Carga transaccional de datos sintéticos P4 en C1; usar BD dedicada al SIG."""
import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path

def rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def integer(value):
    n = int(value)
    if n < 0:
        raise ValueError("Cantidad negativa")
    return n

def amount(value):
    n = Decimal(value)
    if not n.is_finite() or n < 0:
        raise ValueError("Importe inválido")
    return n

def date_key(cur, value):
    d = datetime.strptime(str(value), "%Y%m%d").date()
    key = int(d.strftime("%Y%m%d"))
    cur.execute("""INSERT INTO dim_fecha VALUES (%s,%s,%s,%s,%s,%s)
        ON CONFLICT (fecha_sk) DO NOTHING""",
        (key,d,d.year,d.month,d.isocalendar().week,(d.month-1)//3+1))
    return key

def load_synthetic(conn, folder):
    folder = Path(folder)
    parque, retrabajo, costos = (rows(folder / name) for name in
        ("parque.csv","retrabajo.csv","param_costos.csv"))
    if not all((parque,retrabajo,costos)):
        raise ValueError("Dataset sintético vacío")
    vehicles = {}
    plants = {"Takaoka":("Japón","APAC"),"Georgetown":("EE.UU.","NA"),
              "Burnaston":("Reino Unido","EU")}
    with conn.transaction(), conn.cursor() as cur:
        # Serializar cargas E3; C1 no tiene clave única en retrabajo.
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for r in parque:
            key = (r["model"],int(r["model_year"]))
            if key not in vehicles:
                cur.execute("""INSERT INTO dim_vehiculo(make,model,model_year,powertrain,plataforma)
                    VALUES ('Toyota',%s,%s,%s,%s)
                    ON CONFLICT(make,model,model_year) DO UPDATE SET
                    powertrain=EXCLUDED.powertrain, plataforma=EXCLUDED.plataforma
                    RETURNING vehiculo_sk""", (*key,r["powertrain"],r["plataforma"]))
                vehicles[key] = cur.fetchone()[0]
            cur.execute("""INSERT INTO fact_parque VALUES (%s,%s,%s)
                ON CONFLICT(vehiculo_sk,anio) DO UPDATE SET
                unidades_en_circulacion=EXCLUDED.unidades_en_circulacion""",
                (vehicles[key],int(r["anio"]),integer(r["unidades_en_circulacion"])))
        plant_ids = {}
        seen = set()
        for r in retrabajo:
            name = r["planta"]
            if name not in plant_ids:
                country, region = plants[name]
                cur.execute("SELECT planta_sk FROM dim_planta WHERE nombre=%s AND pais=%s AND region=%s",(name,country,region))
                found = cur.fetchall()
                if len(found)>1:
                    raise ValueError("Planta ambigua")
                if not found:
                    cur.execute("INSERT INTO dim_planta(nombre,pais,region) VALUES (%s,%s,%s) RETURNING planta_sk",(name,country,region))
                    found = [cur.fetchone()]
                plant_ids[name] = found[0][0]
            key = (date_key(cur,r["fecha_sk"]),plant_ids[name],vehicles[(r["model"],int(r["model_year"]))])
            if key in seen:
                raise ValueError("Retrabajo duplicado")
            seen.add(key)
            produced, repaired = integer(r["unidades_producidas"]),integer(r["unidades_retrabajadas"])
            if repaired > produced:
                raise ValueError("Retrabajo mayor que producción")
            cur.execute("DELETE FROM fact_retrabajo WHERE fecha_sk=%s AND planta_sk=%s AND vehiculo_sk=%s",key)
            cur.execute("INSERT INTO fact_retrabajo VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (*key,produced,repaired,amount(r["horas_retrabajo"]),integer(r["minutos_parada_linea"])))
        for r in costos:
            if r["es_supuesto"].lower() != "true":
                raise ValueError("Parámetro P4 debe ser sintético")
            cur.execute("""INSERT INTO param_costos VALUES (%s,%s,%s,%s,true)
                ON CONFLICT(clave) DO UPDATE SET valor=EXCLUDED.valor, unidad=EXCLUDED.unidad,
                fuente=EXCLUDED.fuente, es_supuesto=true""",
                (r["clave"],amount(r["valor"]),r["unidad"],r["fuente"]))
    return {"parque":len(parque),"retrabajo":len(retrabajo),"param_costos":len(costos)}
