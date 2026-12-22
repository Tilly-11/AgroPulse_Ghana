-- AgroPulse Ghana: PostgreSQL 14+ with PostGIS 3+
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE users (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  full_name     text NOT NULL,
  phone         text UNIQUE,
  email         text UNIQUE,
  role          text NOT NULL DEFAULT 'farmer'
                CHECK (role IN ('farmer','extension_officer','gardener','admin')),
  created_at    timestamptz NOT NULL DEFAULT now(),
  CHECK (phone IS NOT NULL OR email IS NOT NULL)
);

CREATE TABLE agro_ecological_zones (
  id        serial PRIMARY KEY,
  code      text UNIQUE NOT NULL,
  name      text NOT NULL,
  regime    text NOT NULL CHECK (regime IN ('bimodal','unimodal')),
  boundary  geometry(MultiPolygon, 4326)   -- load from an official AEZ shapefile
);
CREATE INDEX ON agro_ecological_zones USING gist (boundary);

INSERT INTO agro_ecological_zones (code, name, regime) VALUES
 ('coastal_savannah','Coastal Savannah','bimodal'),
 ('deciduous_forest','Deciduous Forest','bimodal'),
 ('rain_forest','Evergreen Rain Forest','bimodal'),
 ('transitional','Transitional Zone','bimodal'),
 ('guinea_savannah','Guinea Savannah','unimodal'),
 ('sudan_savannah','Sudan Savannah','unimodal');

CREATE TABLE crops (
  id               serial PRIMARY KEY,
  code             text UNIQUE NOT NULL,
  name             text NOT NULL,
  category         text NOT NULL,
  family           text NOT NULL,
  t_base_c         numeric(4,1) NOT NULL,
  t_cap_c          numeric(4,1) NOT NULL,
  days_to_maturity int NOT NULL CHECK (days_to_maturity > 0),
  gdd_maturity     int NOT NULL,
  root_depth_m     numeric(3,2) NOT NULL,
  kc_ini           numeric(3,2) NOT NULL,
  kc_mid           numeric(3,2) NOT NULL,
  kc_end           numeric(3,2) NOT NULL,
  mad_fraction     numeric(3,2) NOT NULL CHECK (mad_fraction BETWEEN 0 AND 1),
  drought_tolerance text NOT NULL CHECK (drought_tolerance IN ('low','medium','high')),
  n_role           text NOT NULL CHECK (n_role IN ('heavy_feeder','fixer','moderate')),
  is_reference     boolean NOT NULL DEFAULT false  -- perennials, not rotated
);

CREATE TABLE farm_plots (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name        text NOT NULL,
  region      text,
  district    text,
  boundary    geometry(Polygon, 4326) NOT NULL CHECK (ST_IsValid(boundary)),
  area_ha     double precision GENERATED ALWAYS AS
              (ST_Area(boundary::geography) / 10000.0) STORED,
  aez_id      int REFERENCES agro_ecological_zones(id),
  soil_sand_pct numeric(5,2),
  soil_silt_pct numeric(5,2),
  soil_clay_pct numeric(5,2),
  soil_organic_carbon_gkg numeric(6,2),
  awc_mm_per_m  numeric(5,1),              -- available water capacity
  created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON farm_plots USING gist (boundary);
CREATE INDEX ON farm_plots (user_id);

CREATE FUNCTION assign_aez() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  SELECT id INTO NEW.aez_id FROM agro_ecological_zones
   WHERE ST_Intersects(boundary, ST_PointOnSurface(NEW.boundary)) LIMIT 1;
  RETURN NEW;
END $$;
CREATE TRIGGER farm_plots_aez BEFORE INSERT OR UPDATE OF boundary ON farm_plots
  FOR EACH ROW EXECUTE FUNCTION assign_aez();

CREATE TABLE planting_cycles (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  plot_id        uuid NOT NULL REFERENCES farm_plots(id) ON DELETE CASCADE,
  crop_id        int NOT NULL REFERENCES crops(id),
  season         text NOT NULL CHECK (season IN ('major','minor','single','dry')),
  season_year    int NOT NULL,
  sown_on        date,
  harvested_on   date,
  status         text NOT NULL DEFAULT 'planned'
                 CHECK (status IN ('planned','active','harvested','failed')),
  gdd_accumulated numeric(7,1) NOT NULL DEFAULT 0,
  soil_depletion_mm numeric(6,1) NOT NULL DEFAULT 0,
  CHECK (harvested_on IS NULL OR harvested_on >= sown_on)
);
CREATE INDEX ON planting_cycles (plot_id, season_year);

CREATE TABLE daily_weather_logs (
  plot_id       uuid NOT NULL REFERENCES farm_plots(id) ON DELETE CASCADE,
  log_date      date NOT NULL,
  source        text NOT NULL CHECK (source IN ('open_meteo','nasa_power','manual')),
  is_forecast   boolean NOT NULL DEFAULT false,
  t_min_c       real,
  t_max_c       real,
  rh_mean_pct   real CHECK (rh_mean_pct BETWEEN 0 AND 100),
  wind_2m_ms    real CHECK (wind_2m_ms >= 0),
  solar_mj_m2   real CHECK (solar_mj_m2 >= 0),
  rain_mm       real CHECK (rain_mm >= 0),
  rain_prob_pct real CHECK (rain_prob_pct BETWEEN 0 AND 100),
  et0_mm        real,
  PRIMARY KEY (plot_id, log_date, source, is_forecast)
) PARTITION BY RANGE (log_date);

CREATE TABLE daily_weather_logs_2026 PARTITION OF daily_weather_logs
  FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');
CREATE TABLE daily_weather_logs_2027 PARTITION OF daily_weather_logs
  FOR VALUES FROM ('2027-01-01') TO ('2028-01-01');
CREATE TABLE daily_weather_logs_default PARTITION OF daily_weather_logs DEFAULT;
