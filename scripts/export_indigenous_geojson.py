"""Write data/indigenous_lands.geojson: the app's hover layer for Indigenous lands.

Takes the same FUNAI polygons the app paints (Earth Engine asset tis_poligonais, inside the Legal Amazon bounds),
simplifies them to about 1 km and keeps name, peoples, phase and area. The asset's text fields lost their accents
on upload ("Tik�na"), so names and peoples are taken from FUNAI's own GeoServer, matched on the land's code.
The file ships with the app, so the map needs no extra Earth Engine call to load it.

    python scripts/export_indigenous_geojson.py
"""
import json
import tomllib
import urllib.request
from pathlib import Path

import ee

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "festive-canto-462512-t1"
ASSETS = f"projects/{PROJECT}/assets/"
OUT = ROOT / "data" / "indigenous_lands.geojson"
SIMPLIFY_M = 1000
FUNAI_WFS = ("https://geoserver.funai.gov.br/geoserver/Funai/wfs?service=WFS&version=1.0.0&request=GetFeature"
             "&typeName=Funai:tis_poligonais&outputFormat=application/json"
             "&propertyName=terrai_codigo,terrai_nome,etnia_nome")
# FUNAI's server refuses requests without a browser-like User-Agent.
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def funai_names() -> dict:
    req = urllib.request.Request(FUNAI_WFS, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        feats = json.load(r)["features"]
    return {f["properties"]["terrai_codigo"]: f["properties"] for f in feats}


def rounded(coords, nd=4):
    """Round coordinates to ~10 m; the outlines are simplified to 1 km anyway."""
    if isinstance(coords[0], (int, float)):
        return [round(c, nd) for c in coords]
    return [rounded(c, nd) for c in coords]


def polygons_only(geom: dict) -> dict | None:
    """Simplifying can leave a GeometryCollection (polygons plus stray lines); keep the polygons."""
    if geom["type"] in ("Polygon", "MultiPolygon"):
        return geom
    parts = []
    for g in geom.get("geometries", []):
        if g["type"] == "Polygon":
            parts.append(g["coordinates"])
        elif g["type"] == "MultiPolygon":
            parts += g["coordinates"]
    return {"type": "MultiPolygon", "coordinates": parts} if parts else None


def tidy_peoples(s: str) -> str:
    return ", ".join(p.strip() for p in s.split(",") if p.strip())


def main() -> None:
    cfg = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))["earthengine"]
    ee.Initialize(ee.ServiceAccountCredentials(cfg["service_account"], key_data=cfg["private_key"]),
                  project=cfg.get("project", PROJECT))

    limits = ee.FeatureCollection(ASSETS + "Limits_amazon")
    lands = (ee.FeatureCollection(ASSETS + "tis_poligonais")
             .filterBounds(limits.geometry().bounds())
             .map(lambda f: f.simplify(SIMPLIFY_M))
             .select(["terrai_cod", "terrai_nom", "etnia_nome", "fase_ti", "superficie"]))
    fc = lands.getInfo()

    names = funai_names()
    out, unmatched = [], []
    for f in fc["features"]:
        p = f["properties"]
        ref = names.get(p["terrai_cod"])
        if ref is None:
            unmatched.append(p["terrai_nom"])
        name = ref["terrai_nome"] if ref else p["terrai_nom"]
        peoples = ref["etnia_nome"] if ref else p["etnia_nome"]
        geom = polygons_only(f["geometry"])
        if geom is None:  # a small land that 1 km simplification reduced to lines: simplify it less
            fine = (ee.FeatureCollection(ASSETS + "tis_poligonais").filter(ee.Filter.eq("terrai_cod", p["terrai_cod"]))
                    .geometry().simplify(50).getInfo())
            geom = polygons_only(fine)
        if geom is None:
            unmatched.append(f"(no polygon) {name}")
            continue
        out.append({
            "type": "Feature",
            "geometry": {"type": geom["type"], "coordinates": rounded(geom["coordinates"])},
            "properties": {
                "name": name.strip(),
                "peoples": tidy_peoples(peoples or ""),
                "phase": p["fase_ti"],
                "area": f"{round(p['superficie'] / 100):,} km²" if p.get("superficie") else "",  # superficie is ha
            },
        })

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": out}, ensure_ascii=False,
                              separators=(",", ":")), encoding="utf-8")
    still_bad = [f["properties"]["name"] for f in out if "\ufffd" in f["properties"]["name"]
                 or "\ufffd" in f["properties"]["peoples"]]
    print(f"{len(out)} lands, {OUT.stat().st_size / 1e6:.2f} MB -> {OUT.relative_to(ROOT)}")
    print(f"not found at FUNAI: {len(unmatched)} {unmatched[:10]}")
    print(f"still with broken characters: {len(still_bad)} {still_bad[:10]}")


if __name__ == "__main__":
    main()
