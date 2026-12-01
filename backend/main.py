import os, time
from datetime import date
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv()
DSN = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/rumphihospitalsite")
app = FastAPI(title="RumphiHospitalSite API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

UNITS = ("SELECT id, name, ta, dist_road_km, dist_facility_km, dist_water_km, "
         "ST_AsGeoJSON(geom)::json AS geometry, ST_Area(geom::geography)/10000 AS area_ha, "
         "ST_Y(ST_Centroid(geom)) AS lat, ST_X(ST_Centroid(geom)) AS lng FROM rumphi_units ORDER BY id")

def query(sql, params=None):
    with psycopg.connect(DSN, row_factory=dict_row) as con:
        return con.execute(sql, params).fetchall()

def feature(u, suitability=None):
    props = {k: u[k] for k in ("name", "ta", "dist_road_km", "dist_facility_km", "dist_water_km", "lat", "lng")}
    props["area_ha"] = round(u["area_ha"])
    props["protected"] = is_protected(u)
    if suitability:
        props["suitability"] = suitability
    return {"type": "Feature", "geometry": u["geometry"], "properties": props}

# Cells inside national parks / reserves (taken from the traditional-authority layer) cannot host a hospital -> always N.
PROTECTED = ("National Park", "Reserve")
def is_protected(u):
    return any(w in (u["ta"] or "") for w in PROTECTED)

# Each criterion: 0 = meets the requirement, 1 = marginal (within tolerance), 2 = fails.
# Any fail -> N. Otherwise 0 marginal = S1, 1 = S2, 2 or more = S3. Tolerances (x1.5 / x0.7) are assumptions to justify in the report.
def classify(u, c):
    s = [
        0 if u["dist_road_km"] <= c.road_max_km else 1 if u["dist_road_km"] <= c.road_max_km * 1.5 else 2,
        0 if u["dist_facility_km"] >= c.facility_min_km else 1 if u["dist_facility_km"] >= c.facility_min_km * 0.7 else 2,
        0 if u["dist_water_km"] >= c.water_min_km else 1 if u["dist_water_km"] >= c.water_min_km * 0.7 else 2,
    ]
    if 2 in s:
        return "N"
    return ["S1", "S2", "S3"][min(s.count(1), 2)]

class Criteria(BaseModel):
    district: str = "Rumphi"
    road_max_km: float
    facility_min_km: float
    water_min_km: float

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "units": query("SELECT count(*) AS n FROM rumphi_units")[0]["n"]}

@app.get("/api/v1/districts/rumphi")
def rumphi_units():
    units = query(UNITS)
    if not units:
        raise HTTPException(404, "No land units in the database. Run: python load_data.py")
    return {"type": "FeatureCollection", "features": [feature(u) for u in units]}

@app.get("/api/v1/context/rumphi")
def context():
    b = query("SELECT ST_AsGeoJSON(geom)::json AS g FROM rumphi_boundary")
    f = query("SELECT name, ST_AsGeoJSON(geom)::json AS g FROM rumphi_facilities")
    return {"boundary": {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": r["g"]} for r in b]},
            "facilities": {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"name": r["name"]}, "geometry": r["g"]} for r in f]}}

@app.post("/api/v1/suitability/analyze")
def analyze(c: Criteria):
    units = query(UNITS)
    if not units:
        raise HTTPException(404, "No land units in the database. Run: python load_data.py")
    areas = {"S1": 0, "S2": 0, "S3": 0, "N": 0}
    feats, best = [], []
    for u in units:
        k = "N" if is_protected(u) else classify(u, c)
        areas[k] += round(u["area_ha"])
        feats.append(feature(u, k))
        if k == "S1":
            best.append(u)
    best.sort(key=lambda u: (-u["dist_facility_km"], u["dist_road_km"], -u["dist_water_km"]))
    result = {"id": f"HS-{int(time.time()) % 100000:05d}", "date": date.today().isoformat(), "status": "Completed",
              "total": sum(areas.values()), "areas": areas, "suitableArea": areas["S1"] + areas["S2"],
              "best": [{"name": u["name"], "site_name": f'{u["name"]} — {u["ta"] or "Traditional Authority not specified"}', "ta": u["ta"], "district": "Rumphi", "lat": u["lat"], "lng": u["lng"], "area_ha": round(u["area_ha"], 2), "suitability": "S1 (Highly Suitable)", "road_km": u["dist_road_km"], "facility_km": u["dist_facility_km"], "water_km": u["dist_water_km"]} for u in best[:5]],
              "geojson": {"type": "FeatureCollection", "features": feats}}
    with psycopg.connect(DSN) as con:
        con.execute("INSERT INTO rumphi_analyses(id,criteria,result) VALUES (%s,%s,%s)", (result["id"], Jsonb(c.model_dump()), Jsonb(result)))
    return result

@app.get("/api/v1/suitability/results")
def results():
    return query("SELECT id, created_at::date::text AS date, (result->>'suitableArea')::float AS \"suitableArea\", criteria FROM rumphi_analyses ORDER BY created_at DESC")

@app.get("/api/v1/suitability/results/{rid}")
def result(rid: str):
    rows = query("SELECT result FROM rumphi_analyses WHERE id=%s", (rid,))
    if not rows:
        raise HTTPException(404, "Analysis not found")
    return rows[0]["result"]
