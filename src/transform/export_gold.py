"""Exporta las cuatro vistas C2 sin narrativas, con advertencias explícitas."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

VIEWS = {
    "vw_tiempo_deteccion": ("real_proxy","Relación queja-recall no causal; revisar fechas negativas."),
    "vw_quejas_por_10k": ("hibrido","Denominador sintético; muestra no representativa."),
    "vw_severidad": ("real_proxy","Ponderaciones propuestas; nulos pueden omitir contribuciones."),
    "vw_copq": ("hibrido","Garantía faltante puede aparecer como cero; costo estimado, no real.")
}

def export_gold(conn, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {"generated_utc":datetime.now(timezone.utc).isoformat(),"datasets":{}}
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        for view,(nature,warning) in VIEWS.items():
            cur.execute("SELECT * FROM " + view)  # lista fija, no entrada externa
            columns = [c.name for c in cur.description]
            data = cur.fetchall()
            path = folder / (view+".csv")
            with path.open("w",encoding="utf-8",newline="") as f:
                writer = csv.writer(f)
                writer.writerow(columns+["tipo_dato","advertencia"])
                writer.writerows((*row,nature,warning) for row in data)
            manifest["datasets"][view] = {"rows":len(data),"columns":columns+["tipo_dato","advertencia"]}
    (folder/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    return manifest
