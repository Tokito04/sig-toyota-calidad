"""
Generador de datos sintéticos de planta · Proyecto SIG / caso Toyota
ADVERTENCIA: FIXTURE de pruebas exclusivamente; prohibido como respaldo analítico de NHTSA.
No representan datos reales de Toyota Motor Corporation.
Ejecutar: python src/synthetic/generador_planta.py

REVISIÓN P1 (propuesta pendiente de aprobación de P4):
El CSV de retrabajo ahora contiene model_year, requerido para asignar
vehiculo_sk de dim_vehiculo (make, model, model_year) en C1.
Supuesto explícito: model_year = año calendario de la semana de producción.
No representa la asignación real de año-modelo de Toyota.
"""
import json
import hashlib
from pathlib import Path
from datetime import date

import numpy as np
import pandas as pd

SEED = 20261119
OUT = Path("data/synthetic")
OUT.mkdir(parents=True, exist_ok=True)

PARAMS = {
    "anios": list(range(2016, 2027)),
    "modelos": {
        "Corolla": ("ICE", "TNGA-C", 320_000),
        "Camry": ("ICE", "TNGA-K", 280_000),
        "RAV4": ("HEV", "TNGA-K", 430_000),
        "Prius": ("HEV", "TNGA-C", 160_000),
        "bZ4X": ("BEV", "e-TNGA", 45_000),
    },
    "plantas": [
        ("Takaoka", "Japón", "APAC"),
        ("Georgetown", "EE.UU.", "NA"),
        ("Burnaston", "Reino Unido", "EU"),
    ],
    "tasa_defecto_alpha": 2,
    "tasa_defecto_beta": 180,
    "horas_por_retrabajo_mu": 0.9,
    "horas_por_retrabajo_sigma": 0.45,
    "costo_hora_planta_usd": 78.0,
    "costo_recall_unidad_usd": 310.0,
    "supervivencia_anual": 0.94,
}

rng = np.random.default_rng(SEED)


def gen_parque():
    filas = []
    for modelo, (pt, plat, vol) in PARAMS["modelos"].items():
        for my in PARAMS["anios"]:
            base = vol * rng.uniform(0.85, 1.15)
            for anio in range(my, 2027):
                vivas = int(base * PARAMS["supervivencia_anual"] ** (anio - my))
                filas.append((modelo, my, pt, plat, anio, vivas))
    return pd.DataFrame(
        filas,
        columns=[
            "model", "model_year", "powertrain", "plataforma",
            "anio", "unidades_en_circulacion",
        ],
    )


def gen_retrabajo():
    filas = []
    semanas = pd.date_range("2021-01-04", "2026-11-02", freq="W-MON")
    for planta, pais, region in PARAMS["plantas"]:
        for modelo, (pt, plat, vol) in PARAMS["modelos"].items():
            for sem in semanas:
                # Supuesto a validar por P4: año-modelo = año calendario de producción.
                model_year = int(sem.year)
                prod = int(rng.normal(vol / 52 / len(PARAMS["plantas"]), 1200))
                prod = max(prod, 0)
                tasa = rng.beta(
                    PARAMS["tasa_defecto_alpha"], PARAMS["tasa_defecto_beta"]
                )
                if pt == "BEV":
                    tasa *= 1.8  # supuesto sintético de retrabajo para BEV
                retr = int(prod * tasa)
                horas = float(
                    rng.lognormal(
                        PARAMS["horas_por_retrabajo_mu"],
                        PARAMS["horas_por_retrabajo_sigma"],
                    ) * retr
                )
                parada = int(rng.poisson(12 if retr > prod * 0.015 else 3))
                filas.append(
                    (
                        sem.date().strftime("%Y%m%d"),
                        planta, modelo, model_year,
                        prod, retr, round(horas, 2), parada,
                    )
                )
    return pd.DataFrame(
        filas,
        columns=[
            "fecha_sk", "planta", "model", "model_year",
            "unidades_producidas", "unidades_retrabajadas",
            "horas_retrabajo", "minutos_parada_linea",
        ],
    )


def gen_parametros():
    return pd.DataFrame(
        [
            (
                "costo_hora_planta",
                PARAMS["costo_hora_planta_usd"],
                "USD/hora",
                "supuesto del equipo", True,
            ),
            (
                "costo_recall_unidad",
                PARAMS["costo_recall_unidad_usd"],
                "USD/unidad", "supuesto del equipo", True,
            ),
        ],
        columns=["clave", "valor", "unidad", "fuente", "es_supuesto"],
    )


if __name__ == "__main__":
    dfs = {
        "parque": gen_parque(),
        "retrabajo": gen_retrabajo(),
        "param_costos": gen_parametros(),
    }
    manifest = {
        "semilla": SEED,
        "fecha_generacion": str(date.today()),
        "parametros": {k: v for k, v in PARAMS.items() if k != "modelos"},
        "supuesto_model_year_retrabajo": (
            "Año-modelo igual al año calendario de la semana; validar con P4."
        ),
        "advertencia": "Fixture de pruebas. No usar como evidencia analítica.",
        "fixture_only": True,
        "archivos": {},
    }
    for nombre, df in dfs.items():
        ruta = OUT / f"{nombre}.csv"
        df.to_csv(ruta, index=False)
        manifest["archivos"][nombre] = {
            "filas": len(df),
            "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest()[:16],
        }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False)
    )
    print(json.dumps(manifest["archivos"], indent=2))
