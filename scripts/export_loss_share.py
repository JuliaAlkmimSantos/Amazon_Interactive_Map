"""Build the zoomed-out forest-loss layer: the share of each ~300 m cell that lost tree cover, 2001-2025.

Why: Hansen's `loss` band is 0/1 stored as whole numbers. When Earth Engine shows it zoomed out it averages the
pixels and rounds, so every cell comes out 0 or 1 and scattered loss looks like solid white. Averaging on the fly
(`reduceResolution`) at that zoom is too heavy for map tiles. So the average is computed once here, as a percentage
(0-100), and saved as an asset that app.py shows below zoom level 10.

Run once, and again when a new Hansen version comes out (then update HANSEN and the asset name here and in app.py):

    python scripts/export_loss_share.py

The export runs as an Earth Engine task (about half an hour); check it at https://code.earthengine.google.com/tasks
or with ee.data.listOperations().
"""
import tomllib
from pathlib import Path

import ee

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "festive-canto-462512-t1"
ASSETS = f"projects/{PROJECT}/assets/"
HANSEN = "UMD/hansen/global_forest_change_2025_v1_13"
ASSET_ID = ASSETS + "hansen_loss_pct_300m_v1_13"
SCALE = 300

cfg = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))["earthengine"]
ee.Initialize(ee.ServiceAccountCredentials(cfg["service_account"], key_data=cfg["private_key"]),
              project=cfg.get("project", PROJECT))

limits = ee.FeatureCollection(ASSETS + "Limits_amazon")
loss = ee.Image(HANSEN).select("loss")
share = (loss.unmask(0).multiply(100)
         .reduceResolution(ee.Reducer.mean(), maxPixels=1024)
         .reproject(loss.projection().atScale(SCALE))
         .round().toByte().rename("loss_pct"))

task = ee.batch.Export.image.toAsset(
    image=share, description="hansen_loss_pct_300m", assetId=ASSET_ID,
    region=limits.geometry().bounds(), scale=SCALE, crs="EPSG:4326", maxPixels=1e10,
    pyramidingPolicy={"loss_pct": "mean"},
)
task.start()
print("Started", task.id, "->", ASSET_ID)
