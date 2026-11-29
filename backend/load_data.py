"""Load the prepared Rumphi data (backend/data/*.geojson) into PostGIS. Safe to re-run: it replaces the old rows."""
import json, os
import psycopg
from dotenv import load_dotenv
load_dotenv()
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
def feats(name): return json.load(open(os.path.join(D, name), encoding="utf-8"))["features"]
G = "ST_SetSRID(ST_GeomFromGeoJSON(%s),4326)"
with psycopg.connect(os.environ["DATABASE_URL"]) as con:
    con.execute("TRUNCATE rumphi_units, rumphi_facilities, rumphi_boundary RESTART IDENTITY")
    for f in feats("units.geojson"):
        p = f["properties"]
        con.execute(f"INSERT INTO rumphi_units(name,ta,dist_road_km,dist_facility_km,dist_water_km,geom) VALUES (%s,%s,%s,%s,%s,ST_Multi({G}))",
                    (p["name"], p["ta"], p["road_m"] / 1000, p["fac_m"] / 1000, p["water_m"] / 1000, json.dumps(f["geometry"])))
    for f in feats("facilities.geojson"):
        con.execute(f"INSERT INTO rumphi_facilities(name,geom) VALUES (%s,{G})", (f["properties"]["name"], json.dumps(f["geometry"])))
    for f in feats("boundary.geojson"):
        con.execute(f"INSERT INTO rumphi_boundary(name,geom) VALUES (%s,ST_Multi({G}))", (f["properties"]["name"], json.dumps(f["geometry"])))
    units_count = con.execute("SELECT count(*) FROM rumphi_units").fetchone()[0]
    facilities_count = con.execute("SELECT count(*) FROM rumphi_facilities").fetchone()[0]
    boundary_count = con.execute("SELECT count(*) FROM rumphi_boundary").fetchone()[0]
print(f"Successfully loaded:")
print(f"- Land units: {units_count}")
print(f"- Health facilities: {facilities_count}")
print(f"- District boundaries: {boundary_count}")
