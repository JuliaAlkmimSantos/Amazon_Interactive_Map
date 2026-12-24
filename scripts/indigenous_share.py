"""How much forest loss falls inside Indigenous lands, compared with their share of the Legal Amazon.

Uses the same Earth Engine assets as the app (Legal Amazon limits, FUNAI Indigenous lands, Hansen GFC v1.13) and
the service-account key in .streamlit/secrets.toml. Forest = tree cover >= 30 % in 2000. Areas are summed at a
90 m scale, which takes Earth Engine a few minutes. Writes results/indigenous_share.json.

    python scripts/indigenous_share.py
"""
import json
import tomllib
from pathlib import Path

import ee

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "festive-canto-462512-t1"
ASSETS = f"projects/{PROJECT}/assets/"
HANSEN = "UMD/hansen/global_forest_change_2025_v1_13"
SCALE = 90

cfg = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))["earthengine"]
ee.Initialize(ee.ServiceAccountCredentials(cfg["service_account"], key_data=cfg["private_key"]),
              project=cfg.get("project", PROJECT))

limits = ee.FeatureCollection(ASSETS + "Limits_amazon")
lands = ee.FeatureCollection(ASSETS + "tis_poligonais")
hansen = ee.Image(HANSEN)

inside = ee.Image(0).byte().paint(limits, 1)
indigenous = ee.Image(0).byte().paint(lands, 1)  # painted, so overlapping polygons are not counted twice
km2 = ee.Image.pixelArea().divide(1e6)
forest = hansen.select("treecover2000").gte(30)
year = hansen.select("lossyear")
loss = forest.And(year.gt(0))
recent = loss.And(year.gte(19))  # 2019-2025

bands = {
    "area": None, "area_il": indigenous,
    "forest2000": forest, "forest2000_il": forest.And(indigenous),
    "loss": loss, "loss_il": loss.And(indigenous),
    "loss_2019_2025": recent, "loss_2019_2025_il": recent.And(indigenous),
}


def sums(names):
    img = ee.Image.cat([km2.rename(k) if bands[k] is None else km2.updateMask(bands[k]).rename(k) for k in names])
    return img.updateMask(inside).reduceRegion(ee.Reducer.sum(), limits.geometry().bounds(), scale=SCALE,
                                               maxPixels=1e13, tileScale=8)


# Two requests of four bands each: all eight in one request exceeds Earth Engine's interactive time limit.
keys = list(bands)
r = ee.Dictionary(sums(keys[:4])).combine(sums(keys[4:])).getInfo()

old, old_il = r["loss"] - r["loss_2019_2025"], r["loss_il"] - r["loss_2019_2025_il"]
out = {
    "source": {"hansen": HANSEN, "indigenous_lands": "FUNAI tis_poligonais (all 637 polygons, every phase)",
               "limits": "Limits_amazon (Amazônia Legal)", "forest_definition": "treecover2000 >= 30 %",
               "scale_m": SCALE},
    "km2": {k: round(v) for k, v in r.items()},
    "share_of_legal_amazon_in_indigenous_lands": round(r["area_il"] / r["area"], 3),
    "share_of_2000_forest_in_indigenous_lands": round(r["forest2000_il"] / r["forest2000"], 3),
    "share_of_loss_in_indigenous_lands": {
        "2001_2025": round(r["loss_il"] / r["loss"], 3),
        "2001_2018": round(old_il / old, 3),
        "2019_2025": round(r["loss_2019_2025_il"] / r["loss_2019_2025"], 3),
    },
    "share_of_2000_forest_lost_2001_2025": {
        "inside_indigenous_lands": round(r["loss_il"] / r["forest2000_il"], 3),
        "outside_indigenous_lands": round((r["loss"] - r["loss_il"]) / (r["forest2000"] - r["forest2000_il"]), 3),
    },
}
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "indigenous_share.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(out, indent=2, ensure_ascii=False))
