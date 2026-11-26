"""Carga P4 por COPY a staging temporal; requiere migración 001."""
from datetime import datetime
from pathlib import Path
from src.load.pg_loader import rows, integer, amount

def stage(cur, name, definition, data):
    # name/definition son constantes internas, nunca entrada externa.
    cur.execute(f"CREATE TEMP TABLE {name} ({definition}) ON COMMIT DROP")
    with cur.copy(f"COPY {name} FROM STDIN") as copy:
        for row in data:
            copy.write_row(row)

def load_synthetic(conn, folder):
    folder=Path(folder)
    parque,retrabajo,costos=(rows(folder/n) for n in ("parque.csv","retrabajo.csv","param_costos.csv"))
    if not all((parque,retrabajo,costos)):
        raise ValueError("Dataset sintético vacío")
    plants={"Takaoka":("Japón","APAC"),"Georgetown":("EE.UU.","NA"),"Burnaston":("Reino Unido","EU")}
    vehicles={}
    park={}
    repairs={}
    dates={}
    params={}
    for r in parque:
        key=(r["model"],int(r["model_year"]))
        vehicles.setdefault(key,(r["powertrain"],r["plataforma"]))
        park[(*key,int(r["anio"]))]=integer(r["unidades_en_circulacion"])
    for r in retrabajo:
        vehicle=(r["model"],int(r["model_year"]))
        if vehicle not in vehicles: raise KeyError(vehicle)
        plant=r["planta"]
        if plant not in plants: raise KeyError(plant)
        d=datetime.strptime(r["fecha_sk"],"%Y%m%d").date()
        dk=int(d.strftime("%Y%m%d"))
        dates[dk]=(d,d.year,d.month,d.isocalendar().week,(d.month-1)//3+1)
        key=(dk,plant,*vehicle)
        if key in repairs: raise ValueError("Retrabajo duplicado")
        p,q=integer(r["unidades_producidas"]),integer(r["unidades_retrabajadas"])
        if q>p: raise ValueError("Retrabajo mayor que producción")
        repairs[key]=(p,q,amount(r["horas_retrabajo"]),integer(r["minutos_parada_linea"]))
    for r in costos:
        if r["es_supuesto"].lower()!="true": raise ValueError("Parámetro P4 debe ser sintético")
        params[r["clave"]]=(amount(r["valor"]),r["unidad"],r["fuente"],True)
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        ids={}
        for key,values in vehicles.items():
            cur.execute("""INSERT INTO dim_vehiculo(make,model,model_year,powertrain,plataforma)
              VALUES ('Toyota',%s,%s,%s,%s) ON CONFLICT(make,model,model_year) DO UPDATE SET
              powertrain=EXCLUDED.powertrain,plataforma=EXCLUDED.plataforma RETURNING vehiculo_sk""",(*key,*values))
            ids[key]=cur.fetchone()[0]
        plant_ids={}
        for name in dict.fromkeys(k[1] for k in repairs):
            country,region=plants[name]
            cur.execute("SELECT planta_sk FROM dim_planta WHERE nombre=%s AND pais=%s AND region=%s",(name,country,region))
            found=cur.fetchall()
            if len(found)>1: raise ValueError("Planta ambigua")
            if not found:
                cur.execute("INSERT INTO dim_planta(nombre,pais,region) VALUES (%s,%s,%s) RETURNING planta_sk",(name,country,region))
                found=[cur.fetchone()]
            plant_ids[name]=found[0][0]
        stage(cur,"e3_st_date","fecha_sk int, fecha date, anio int, mes int, semana int, trimestre int",((k,*v) for k,v in dates.items()))
        cur.execute("INSERT INTO dim_fecha SELECT * FROM e3_st_date WHERE true ON CONFLICT(fecha_sk) DO NOTHING")
        stage(cur,"e3_st_park","vehiculo_sk int, anio int, unidades int",((ids[(m,y)],a,v) for (m,y,a),v in park.items()))
        cur.execute("INSERT INTO fact_parque SELECT * FROM e3_st_park WHERE true ON CONFLICT(vehiculo_sk,anio) DO UPDATE SET unidades_en_circulacion=EXCLUDED.unidades_en_circulacion")
        stage(cur,"e3_st_repair","fecha_sk int, planta_sk int, vehiculo_sk int, prod int, retr int, horas numeric, minutos int",((d,plant_ids[p],ids[(m,y)],*v) for (d,p,m,y),v in repairs.items()))
        cur.execute("""INSERT INTO fact_retrabajo SELECT * FROM e3_st_repair WHERE true
          ON CONFLICT(fecha_sk,planta_sk,vehiculo_sk) DO UPDATE SET
          unidades_producidas=EXCLUDED.unidades_producidas,unidades_retrabajadas=EXCLUDED.unidades_retrabajadas,
          horas_retrabajo=EXCLUDED.horas_retrabajo,minutos_parada_linea=EXCLUDED.minutos_parada_linea""")
        stage(cur,"e3_st_cost","clave text, valor numeric, unidad text, fuente text, supuesto boolean",((k,*v) for k,v in params.items()))
        cur.execute("""INSERT INTO param_costos SELECT * FROM e3_st_cost WHERE true ON CONFLICT(clave) DO UPDATE SET
          valor=EXCLUDED.valor,unidad=EXCLUDED.unidad,fuente=EXCLUDED.fuente,es_supuesto=EXCLUDED.es_supuesto""")
    return {"parque":len(parque),"retrabajo":len(retrabajo),"param_costos":len(costos)}
