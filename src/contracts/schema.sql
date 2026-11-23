-- Proyecto SIG · Caso Toyota · Esquema estrella (PostgreSQL)
-- C1 congelado. Cambios requieren ADR aprobado por P1.

CREATE TABLE dim_vehiculo (
    vehiculo_sk   SERIAL PRIMARY KEY,
    make          TEXT NOT NULL,
    model         TEXT NOT NULL,
    model_year    INT  NOT NULL,
    powertrain    TEXT CHECK (powertrain IN ('ICE','HEV','PHEV','BEV')),
    plataforma    TEXT,
    UNIQUE (make, model, model_year)
);

CREATE TABLE dim_componente (
    componente_sk       SERIAL PRIMARY KEY,
    nhtsa_component_raw TEXT NOT NULL,
    categoria_taxonomia TEXT NOT NULL,   -- dueño: P2
    es_electrificado    BOOLEAN NOT NULL DEFAULT FALSE,
    criticidad          SMALLINT CHECK (criticidad BETWEEN 1 AND 5)
);

CREATE TABLE dim_fecha (
    fecha_sk INT PRIMARY KEY,            -- YYYYMMDD
    fecha DATE NOT NULL, anio INT, mes INT, semana INT, trimestre INT
);

CREATE TABLE dim_planta (                -- sintético
    planta_sk SERIAL PRIMARY KEY, nombre TEXT, pais TEXT, region TEXT
);

CREATE TABLE fact_queja (                -- REAL · NHTSA
    queja_sk SERIAL PRIMARY KEY,
    odi_number TEXT UNIQUE,
    vehiculo_sk INT REFERENCES dim_vehiculo,
    componente_sk INT REFERENCES dim_componente,
    fecha_queja_sk INT REFERENCES dim_fecha,
    fecha_incidente_sk INT REFERENCES dim_fecha,
    crash BOOLEAN, fire BOOLEAN,
    number_of_injuries INT DEFAULT 0,
    number_of_deaths   INT DEFAULT 0,
    texto_resumen TEXT,                  -- PII eliminada en limpieza
    categoria_genai TEXT,
    confianza_genai NUMERIC(4,3),
    validado_humano BOOLEAN DEFAULT FALSE
);

CREATE TABLE fact_recall (               -- REAL · NHTSA
    recall_sk SERIAL PRIMARY KEY,
    campaign_number TEXT UNIQUE,
    vehiculo_sk INT REFERENCES dim_vehiculo,
    componente_sk INT REFERENCES dim_componente,
    fecha_reporte_sk INT REFERENCES dim_fecha,
    unidades_potenciales INT,
    park_it BOOLEAN, park_outside BOOLEAN,
    consecuencia TEXT, remedio TEXT
);

CREATE TABLE fact_retrabajo (            -- SINTÉTICO · P4
    fecha_sk INT REFERENCES dim_fecha,
    planta_sk INT REFERENCES dim_planta,
    vehiculo_sk INT REFERENCES dim_vehiculo,
    unidades_producidas INT, unidades_retrabajadas INT,
    horas_retrabajo NUMERIC(10,2), minutos_parada_linea INT
);

CREATE TABLE fact_garantia (             -- SINTÉTICO · P4
    claim_id TEXT PRIMARY KEY,
    fecha_sk INT REFERENCES dim_fecha,
    vehiculo_sk INT REFERENCES dim_vehiculo,
    componente_sk INT REFERENCES dim_componente,
    costo_claim_usd NUMERIC(10,2), kilometraje INT
);

CREATE TABLE fact_parque (               -- SINTÉTICO · denominador del KPI
    vehiculo_sk INT REFERENCES dim_vehiculo,
    anio INT, unidades_en_circulacion INT,
    PRIMARY KEY (vehiculo_sk, anio)
);

CREATE TABLE param_costos (              -- dueño: P3
    clave TEXT PRIMARY KEY, valor NUMERIC, unidad TEXT,
    fuente TEXT, es_supuesto BOOLEAN
);
