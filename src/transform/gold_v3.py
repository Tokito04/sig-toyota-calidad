"""Contrato Gold v0.3 propuesto; publicación por directorio de ejecución."""
import csv
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

SCHEMAS={
"vw_tiempo_deteccion":("campaign_number","model","model_year","categoria_taxonomia","fecha_primera_queja","fecha_recall","dias_hasta_recall"),
"vw_quejas_por_10k":("model","model_year","powertrain","anio","quejas","unidades_en_circulacion","quejas_por_10k"),
"vw_severidad":("model","model_year","categoria_taxonomia","es_electrificado","quejas","indice_severidad","quejas_incompletas"),
"vw_copq":("model","model_year","costo_recall","costo_garantia","costo_retrabajo")
}
WARNINGS={
"vw_tiempo_deteccion":"Proxy no causal; solo quejas anteriores y categoría conocida.",
"vw_quejas_por_10k":"Muestra limitada y denominador sintético; no representa tasa poblacional.",
"vw_severidad":"Límite inferior de contribuciones conocidas; revisar completitud.",
"vw_copq":"Costos estimados; recall y garantía pueden faltar; no sumar como COPQ completo."
}

def publish(folder, datasets, mock=False, calibrated=False):
    root=Path(folder)
    root.mkdir(parents=True,exist_ok=True)
    run=root / ("run-"+uuid4().hex)
    run.mkdir()
    manifest={"version":"0.3-propuesta","mock":mock,"calibrated":calibrated,"generated_utc":datetime.now(timezone.utc).isoformat(),"datasets":{}}
    for name,columns in SCHEMAS.items():
        path=run/(name+".csv")
        nature="sintetico" if mock else ("hibrido" if name in ("vw_quejas_por_10k","vw_copq") else "real_proxy")
        data=datasets[name]
        with path.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f)
            w.writerow((*columns,"tipo_dato","advertencia"))
            for row in data:
                if len(row)!=len(columns): raise ValueError("Contrato Gold incompatible")
                warning=WARNINGS[name]
                if calibrated and name=="vw_quejas_por_10k": warning="Muestra NHTSA parcial; denominador externo solo cuando se documenta; no representa incidencia poblacional."
                if calibrated and name=="vw_copq": warning="Costos internos no observados; escenarios separados de los hechos. NULL no significa cero."
                w.writerow((*row,nature,("MOCK: " if mock else "")+warning))
        manifest["datasets"][name]={"rows":len(data),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"columns":[*columns,"tipo_dato","advertencia"]}
    (run/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    pointer=root/(".latest-"+uuid4().hex)
    pointer.write_text(run.name,encoding="utf-8")
    pointer.replace(root/"LATEST")
    return run

def export_proposed(conn,folder,mock=False,calibrated=False):
    datasets={}
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        for name,columns in SCHEMAS.items():
            cur.execute("SELECT "+",".join(columns)+" FROM e3_"+name[3:])
            datasets[name]=cur.fetchall()
    return publish(folder,datasets,mock=mock,calibrated=calibrated)
