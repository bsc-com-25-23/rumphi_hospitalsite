CREATE EXTENSION IF NOT EXISTS postgis;

-- Land units: 2 km grid cells over Rumphi with distances measured from each cell centre.
CREATE TABLE IF NOT EXISTS rumphi_units (
  id SERIAL PRIMARY KEY,
  name TEXT,
  ta TEXT,                                -- traditional authority
  dist_road_km DOUBLE PRECISION NOT NULL,
  dist_facility_km DOUBLE PRECISION NOT NULL,
  dist_water_km DOUBLE PRECISION NOT NULL,
  geom geometry(MultiPolygon, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS rumphi_units_geom_idx ON rumphi_units USING GIST (geom);

CREATE TABLE IF NOT EXISTS rumphi_facilities (
  id SERIAL PRIMARY KEY,
  name TEXT,
  geom geometry(Point, 4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS rumphi_facilities_geom_idx ON rumphi_facilities USING GIST (geom);

CREATE TABLE IF NOT EXISTS rumphi_boundary (
  id SERIAL PRIMARY KEY,
  name TEXT,
  geom geometry(MultiPolygon, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS rumphi_boundary_geom_idx
ON rumphi_boundary USING GIST (geom);

CREATE TABLE IF NOT EXISTS rumphi_analyses (
  id TEXT PRIMARY KEY,
  criteria JSONB NOT NULL,
  result JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
