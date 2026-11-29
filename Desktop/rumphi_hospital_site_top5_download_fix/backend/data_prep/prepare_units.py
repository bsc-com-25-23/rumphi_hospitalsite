"""
Build the Rumphi land-unit data for RumphiHospitalSite straight from the raw shapefiles
(no QGIS / GDAL needed). Usage:  python prepare_units.py "C:\\path\\to\\01_Raw_Data"
Outputs (in ../data): units.geojson, facilities.geojson, boundary.geojson

Method: 2 km grid in UTM 36S (EPSG:32736); keep cells whose centre is inside Rumphi; for each cell centre
measure the distance (m) to the nearest road, nearest existing health facility and nearest river/water body.
"""
import json, math, os, sys
import numpy as np
from shp import read_dbf, read_shp

RAW = sys.argv[1] if len(sys.argv) > 1 else "01_Raw_Data"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
CELL = 2000
BUFFER_DEG = 0.15
DISTRICT = "Rumphi"
# Edit these to change what counts as a road / waterway:
ROAD_CLASSES = {"trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "unclassified"}
WATER_LINES = {"river", "canal"}   # streams/ditches/drains excluded; all water polygons are included

# ---------- UTM zone 36S ----------
A = 6378137.0; E2 = 0.00669437999014; EP2 = E2 / (1 - E2); K0 = 0.9996; LON0 = math.radians(33)
def to_utm(lon, lat):
    p = math.radians(lat); l = math.radians(lon) - LON0
    N = A / math.sqrt(1 - E2 * math.sin(p) ** 2); T = math.tan(p) ** 2; C = EP2 * math.cos(p) ** 2; a = math.cos(p) * l
    M = A * ((1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * p - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * math.sin(2 * p)
             + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * math.sin(4 * p) - (35 * E2 ** 3 / 3072) * math.sin(6 * p))
    x = K0 * N * (a + (1 - T + C) * a ** 3 / 6 + (5 - 18 * T + T ** 2 + 72 * C - 58 * EP2) * a ** 5 / 120) + 500000
    y = K0 * (M + N * math.tan(p) * (a ** 2 / 2 + (5 - T + 9 * C + 4 * C ** 2) * a ** 4 / 24 + (61 - 58 * T + T ** 2 + 600 * C - 330 * EP2) * a ** 6 / 720)) + 10000000
    return x, y
def from_utm(x, y):
    lat = (y - 10000000) / 110574.0; lon = 33 + (x - 500000) / (111320.0 * math.cos(math.radians(lat)))
    for _ in range(6):
        fx, fy = to_utm(lon, lat)
        lon += (x - fx) / (111320.0 * math.cos(math.radians(lat))); lat += (y - fy) / 110574.0
    return lon, lat

def inside(x, y, rings):
    c = False
    for r in rings:
        j = len(r) - 1
        for i in range(len(r)):
            xi, yi = r[i]; xj, yj = r[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
            j = i
    return c

def seg_dist(S, px, py):
    x1, y1, x2, y2 = S.T; dx = x2 - x1; dy = y2 - y1; L = dx * dx + dy * dy
    t = np.clip(np.where(L > 0, ((px - x1) * dx + (py - y1) * dy) / np.where(L > 0, L, 1), 0), 0, 1)
    return np.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

class SegIndex:
    def __init__(self, lines, size=CELL):
        segs = [(a[0], a[1], b[0], b[1]) for ln in lines for a, b in zip(ln, ln[1:])]
        if not segs: raise SystemExit("No segments found near the district. Check the input data.")
        self.size, self.s, self.b = size, np.array(segs), {}
        for i, (x1, y1, x2, y2) in enumerate(segs):
            for cx in range(int(min(x1, x2) // size), int(max(x1, x2) // size) + 1):
                for cy in range(int(min(y1, y2) // size), int(max(y1, y2) // size) + 1):
                    self.b.setdefault((cx, cy), []).append(i)
        self.b = {k: np.array(v) for k, v in self.b.items()}
        self.n = len(segs)
    def query(self, x, y, maxk=80):
        cx, cy, best = int(x // self.size), int(y // self.size), float("inf")
        for k in range(maxk + 1):
            cells = [(cx, cy)] if k == 0 else [(cx + i, cy + j) for i in range(-k, k + 1) for j in range(-k, k + 1) if max(abs(i), abs(j)) == k]
            ids = [self.b[c] for c in cells if c in self.b]
            if ids: best = min(best, seg_dist(self.s[np.concatenate(ids)], x, y).min())
            if best <= k * self.size: break
        return best

def proj_parts(parts): return [[to_utm(x, y) for x, y in p] for p in parts]

# ---------- 1. Rumphi boundary + traditional authorities ----------
adm = os.path.join(RAW, "mwi_admin_boundaries.shp")
names2 = [r["adm2_name"] for r in read_dbf(os.path.join(adm, "mwi_admin2.dbf"))]
rum_i = names2.index(DISTRICT)
boundary = next(p for i, _, p in read_shp(os.path.join(adm, "mwi_admin2.shp")) if i == rum_i)
a3 = {i: r for i, r in enumerate(read_dbf(os.path.join(adm, "mwi_admin3.dbf"))) if r["adm2_name"] == DISTRICT}
tas = {i: (a3[i]["adm3_name"], proj_parts(p)) for i, _, p in read_shp(os.path.join(adm, "mwi_admin3.shp")) if i in a3}
b_utm = proj_parts(boundary)
allp = [pt for r in boundary for pt in r]
bbox = (min(p[0] for p in allp) - BUFFER_DEG, min(p[1] for p in allp) - BUFFER_DEG, max(p[0] for p in allp) + BUFFER_DEG, max(p[1] for p in allp) + BUFFER_DEG)
print(f"Boundary OK: {len(tas)} traditional authorities")

# ---------- 2. Facilities / roads / waterways near the district ----------
fac_pts = [to_utm(*p[0][0]) for _, _, p in read_shp(os.path.join(RAW, "Facilities", "Facilities", "facilities.shp"), bbox)]
fac_ll = [from_utm(*p) for p in fac_pts]
print(f"Health facilities near Rumphi: {len(fac_pts)}")
rd = os.path.join(RAW, "hotosm_mwi_roads_osm_shp", "roads_lines")
hw = [r["highway"] for r in read_dbf(rd + ".dbf")]
road_lines = [proj_parts(p)[k] for i, _, p in read_shp(rd + ".shp", bbox) if hw[i] in ROAD_CLASSES for k in range(len(p))]
print(f"Road lines used: {len(road_lines)}")
wd = os.path.join(RAW, "hotosm_mwi_waterways_osm_shp")
ww = [r["waterway"] for r in read_dbf(os.path.join(wd, "waterways_lines.dbf"))]
water_lines = [proj_parts(p)[k] for i, _, p in read_shp(os.path.join(wd, "waterways_lines.shp"), bbox) if ww[i] in WATER_LINES for k in range(len(p))]
water_polys = [proj_parts(p) for _, _, p in read_shp(os.path.join(wd, "waterways_polygons.shp"), bbox)]
water_lines += [ring for poly in water_polys for ring in poly]
print(f"Water lines: {len(water_lines)} (incl. {len(water_polys)} water-body outlines)")
ri, wi = SegIndex(road_lines), SegIndex(water_lines)
fx, fy = np.array([p[0] for p in fac_pts]), np.array([p[1] for p in fac_pts])

# ---------- 3. Grid + distances ----------
xs = [pt[0] for r in b_utm for pt in r]; ys = [pt[1] for r in b_utm for pt in r]
feats, n = [], 0
for gx in range(int(min(xs) // CELL) * CELL, int(max(xs)) + CELL, CELL):
    for gy in range(int(min(ys) // CELL) * CELL, int(max(ys)) + CELL, CELL):
        cx, cy = gx + CELL / 2, gy + CELL / 2
        if not inside(cx, cy, b_utm): continue
        n += 1
        ta = next((name for name, rings in tas.values() if inside(cx, cy, rings)), "")
        in_water = any(inside(cx, cy, poly) for poly in water_polys)
        corners = [from_utm(gx, gy), from_utm(gx + CELL, gy), from_utm(gx + CELL, gy + CELL), from_utm(gx, gy + CELL)]
        corners.append(corners[0])
        feats.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in corners]]},
                      "properties": {"name": f"Unit {n}", "ta": ta, "road_m": round(ri.query(cx, cy)),
                                     "fac_m": round(float(np.hypot(fx - cx, fy - cy).min())),
                                     "water_m": 0 if in_water else round(wi.query(cx, cy))}})
print(f"Land units: {len(feats)}")
os.makedirs(OUT, exist_ok=True)
def save(name, feats_):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f: json.dump({"type": "FeatureCollection", "features": feats_}, f)
save("units.geojson", feats)
save("facilities.geojson", [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(x, 6), round(y, 6)]},
                             "properties": {"name": "Health facility", "inside": inside(*pt, b_utm)}} for (x, y), pt in zip(fac_ll, fac_pts)])
save("boundary.geojson", [{"type": "Feature", "properties": {"name": DISTRICT}, "geometry": {"type": "MultiPolygon", "coordinates": [[[[round(x, 6), round(y, 6)] for x, y in r]] for r in boundary]}}])
for k in ("road_m", "fac_m", "water_m"):
    v = sorted(f["properties"][k] for f in feats); print(k, "min", v[0], "median", v[len(v) // 2], "max", v[-1])
