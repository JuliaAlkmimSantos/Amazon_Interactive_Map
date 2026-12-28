"""Deforestation in the Brazilian Amazon: interactive map of forest loss, pasture, mining and Indigenous lands.

Streamlit + Earth Engine. Every layer is rendered by Earth Engine as map tiles on demand, so the app
itself holds no data. Credentials come from Streamlit secrets (see .streamlit/secrets.toml.example).

    streamlit run app.py
"""
from __future__ import annotations

import hashlib
import inspect
import json
import logging
from pathlib import Path

import ee
import folium
import leafmap.foliumap as leafmap
import streamlit as st

st.set_page_config(page_title="Deforestation in the Brazilian Amazon", page_icon="🌳", layout="wide")

# ---------------------------------------------------------------------------------------------
# Data (Earth Engine IDs)
# ---------------------------------------------------------------------------------------------
PROJECT = "festive-canto-462512-t1"
AMAZON_LIMITS = f"projects/{PROJECT}/assets/Limits_amazon"            # Legal Amazon boundary
INDIGENOUS_LANDS = f"projects/{PROJECT}/assets/tis_poligonais"        # FUNAI Indigenous lands
HANSEN = "UMD/hansen/global_forest_change_2025_v1_13"                  # forest loss 2001-2025
# Share of each ~300 m cell that lost tree cover 2001-2025 (0-100), made once from HANSEN by
# scripts/export_loss_share.py. Earth Engine's own zoomed-out view of the 0/1 loss band rounds every
# average to 0 or 1, which turns sparse loss into solid white; this layer shows it as shades of grey instead.
LOSS_SHARE = f"projects/{PROJECT}/assets/hansen_loss_pct_300m_v1_13"
LOSS_DETAIL_ZOOM = 10   # from this zoom on, show the 30 m loss pixels themselves
LOSS_OPACITY = 1.0
BASEMAP = "grey"        # "grey" (Esri dark grey canvas) or "black" (plain black, Esri labels on top)
PASTURE = "projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_pasture_detection_year_v1"
MINING = "projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_mined_substance_v1"
MINING_BAND = "mined_substance_2023"
# The same FUNAI polygons simplified to ~1 km, with names fixed from FUNAI, for the hover boxes.
# Made by scripts/export_indigenous_geojson.py and shipped with the app, so it costs no Earth Engine call.
INDIGENOUS_HOVER = Path(__file__).parent / "data" / "indigenous_lands.geojson"

PASTURE_YEARS = (1985, 2022)
PASTURE_MIN_OPACITY = 0.15  # opacity of the oldest pasture; the newest is fully opaque
PASTURE_PALETTE = ["ffffcc", "ffeda0", "fed976", "feb24c", "fd8d3c", "fc4e2a", "e31a1c", "bd0026", "800026"]

# MapBiomas mined-substance codes grouped as in the 2025 prototype: (label, colour, codes)
MINING_GROUPS = [
    ("Industrial mining – metals", "f4a582", [102, 103, 104, 108, 109, 110, 111, 114, 115]),
    ("Industrial mining – non-metals", "6019ae", [117, 122]),
    ("Industrial mining – precious stones", "0571b0", [124, 125]),
    ("Artisanal mining – metals", "e66101", [202, 214, 215]),
    ("Artisanal mining – non-metals", "fdb863", [217]),
    ("Artisanal mining – precious stones", "a62b63", [224, 225]),
]


@st.cache_resource(show_spinner=False)
def init_earth_engine() -> None:
    cfg = st.secrets["earthengine"]
    credentials = ee.ServiceAccountCredentials(cfg["service_account"], key_data=cfg["private_key"])
    ee.Initialize(credentials, project=cfg.get("project", PROJECT))


def amazon_mask() -> ee.Image:
    """1 inside the Legal Amazon. Painting is computed per tile, which is much cheaper than clip()."""
    limits = ee.FeatureCollection(AMAZON_LIMITS)
    return ee.Image(0).byte().paint(limits, 1).selfMask()


def build_layers() -> dict:
    """name -> (ee object, vis params). Built lazily inside the cached tile function."""
    inside = amazon_mask()
    limits = ee.FeatureCollection(AMAZON_LIMITS)

    loss_share = ee.Image(LOSS_SHARE).updateMask(inside)
    loss_detail = ee.Image(HANSEN).select("loss").unmask(0).updateMask(inside)

    lands = ee.FeatureCollection(INDIGENOUS_LANDS).filterBounds(limits.geometry().bounds())
    lands_img = ee.Image().byte().paint(lands, 1).updateMask(inside)
    lands_edge = ee.Image().byte().paint(lands, 1, 1)

    # Older pasture fades out: opacity rises from PASTURE_MIN_OPACITY for the first year to 1 for the last.
    pasture_year = ee.Image(PASTURE)
    span = PASTURE_YEARS[1] - PASTURE_YEARS[0]
    age_alpha = (pasture_year.subtract(PASTURE_YEARS[0]).divide(span).clamp(0, 1)
                 .multiply(1 - PASTURE_MIN_OPACITY).add(PASTURE_MIN_OPACITY))
    pasture = pasture_year.updateMask(inside.multiply(age_alpha))

    codes, groups = [], []
    for i, (_, _, cs) in enumerate(MINING_GROUPS):
        codes += cs
        groups += [i + 1] * len(cs)
    mining = ee.Image(MINING).select(MINING_BAND).remap(codes, groups).selfMask().updateMask(inside)
    # Mines are a few pixels wide: grow them by 3 pixels of the current zoom so they stay visible zoomed out,
    # and put a dark ring around them so they read on top of the pasture colours.
    core = mining.focalMax(3, "circle", "pixels")
    ring = mining.focalMax(5, "circle", "pixels").gt(0).selfMask().visualize(palette=["111111"])
    mining = ring.blend(core.visualize(min=1, max=len(MINING_GROUPS), palette=[c for _, c, _ in MINING_GROUPS]))

    outside = ee.Image(1).byte().updateMask(inside.unmask(0).Not())
    border = ee.Image().byte().paint(limits, 1, 2)

    # Listed bottom to top: forest loss is the backdrop, everything else draws over it.
    return {
        "Forest loss 2001-2025 (Hansen)": (loss_share, {"min": 0, "max": 100, "palette": ["000000", "ffffff"]}),
        LOSS_DETAIL: (loss_detail, {"min": 0, "max": 1, "palette": ["000000", "ffffff"]}),
        "Outside the Legal Amazon": (outside, {"palette": ["6d6d6d"], "opacity": 0.6}),
        "Indigenous lands": (lands_img, {"palette": ["8baf2c"], "opacity": 0.65}),
        "Indigenous land borders": (lands_edge, {"palette": ["3f5a10"]}),
        "Pasture (year first detected)": (pasture, {"min": PASTURE_YEARS[0], "max": PASTURE_YEARS[1],
                                                   "palette": PASTURE_PALETTE}),
        "Mining areas 2023": (mining, {}),  # already an RGB image (colours plus ring)
        "Legal Amazon border": (border, {"palette": ["000000"]}),
    }


LOSS_DETAIL = "Forest loss, 30 m detail"  # drawn with the forest-loss layer, not a separate toggle


@st.cache_data(show_spinner=False)
def indigenous_hover() -> dict:
    return json.loads(INDIGENOUS_HOVER.read_text(encoding="utf-8"))


def add_indigenous_hover(group: folium.FeatureGroup) -> None:
    """Invisible outlines that show a box with the land's name, peoples, phase and area on hover."""
    folium.GeoJson(
        indigenous_hover(),
        name="Indigenous land names",
        style_function=lambda _: {"fillColor": "#000", "fillOpacity": 0, "color": "#000", "weight": 0},
        highlight_function=lambda _: {"color": "#ffffff", "weight": 2, "fillOpacity": 0.1, "fillColor": "#ffffff"},
        tooltip=folium.GeoJsonTooltip(fields=["name", "peoples", "phase", "area"],
                                      aliases=["Indigenous land", "Peoples", "Phase", "Area"], sticky=True),
        smooth_factor=1.5,
    ).add_to(group)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def tile_urls(layers_key: str) -> dict:
    """Earth Engine tile URL templates, cached for six hours (Earth Engine keeps them valid longer).

    layers_key is a hash of build_layers' source, so editing the layers (order, colours, data) starts a fresh
    cache. Streamlit Cloud reloads new code without restarting, and the cache would otherwise survive.
    """
    init_earth_engine()
    out = {}
    for name, (obj, vis) in build_layers().items():
        out[name] = ee.Image(obj).getMapId(vis)["tile_fetcher"].url_format
    return out


DEFAULT_ON = {"Forest loss 2001-2025 (Hansen)", "Outside the Legal Amazon", "Indigenous lands", "Indigenous land borders", "Pasture (year first detected)",
              "Mining areas 2023", "Legal Amazon border"}


def legend_html() -> str:
    swatch = ('<span style="display:inline-block;width:12px;height:12px;background:#{c};'
              'border:1px solid #444;margin-right:6px;vertical-align:-1px;"></span>')
    dot = ('<span style="display:inline-block;width:10px;height:10px;background:#{c};border:1px solid #444;'
           'border-radius:50%;margin-right:6px;"></span>')
    n = len(PASTURE_PALETTE) - 1
    stops = [f"rgba({int(c[0:2], 16)},{int(c[2:4], 16)},{int(c[4:6], 16)},"
             f"{PASTURE_MIN_OPACITY + (1 - PASTURE_MIN_OPACITY) * i / n:.2f})" for i, c in enumerate(PASTURE_PALETTE)]
    ramp = "linear-gradient(to right, " + ", ".join(stops) + ")"
    mining = "".join(f"{dot.format(c=c)}{label}<br>" for label, c, _ in MINING_GROUPS)
    return f"""
    <div style="background:#fff;color:#191919;padding:12px;border-radius:6px;font-size:13px;line-height:1.6;">
      <b>Layers</b><br>
      {swatch.format(c='8baf2c')}Indigenous lands (FUNAI)<br>
      <b>Forest loss 2001–2025</b> (Hansen)<br>
      <div style="height:10px;border:1px solid #444;background:linear-gradient(to right,#000,#fff);margin:4px 0 2px;"></div>
      <div style="display:flex;justify-content:space-between;font-size:12px;color:#666;">
        <span>intact</span><span>all lost</span></div><br>
      <b>Pasture, year first detected</b> (MapBiomas)<br>
      <div style="height:10px;border:1px solid #444;background:{ramp};margin:4px 0 2px;"></div>
      <div style="display:flex;justify-content:space-between;font-size:12px;color:#666;">
        <span>{PASTURE_YEARS[0]}</span><span>{PASTURE_YEARS[1]}</span></div><br>
      <b>Mining areas, 2023</b> (MapBiomas)<br>{mining}
    </div>"""


def main() -> None:
    st.title("Deforestation in the Brazilian Amazon")
    st.markdown(
        "How forest loss, pasture and mining meet the Indigenous lands of the Legal Amazon. "
        "Turn layers on and off with the control in the top-right corner of the map."
    )
    with st.sidebar:
        st.markdown(legend_html(), unsafe_allow_html=True)
        st.caption(
            "Forest loss sits underneath every other layer. Zoomed out, each grey cell shows the share of its area that "
            "lost tree cover; from zoom level 10 on you see the 30 m loss pixels themselves. "
            "Mining areas are drawn a few pixels wider than they are so they stay visible when zoomed out. "
            "Older pasture is drawn fainter than newer pasture. Point at an Indigenous land to see its name, peoples, legal phase and area."
        )

    with st.spinner("Loading the map layers from Earth Engine…"):
        try:
            urls = tile_urls(hashlib.sha1(inspect.getsource(build_layers).encode()).hexdigest())
        except Exception as exc:
            # Never echo the exception text: credential errors can contain the key itself.
            logging.exception("Earth Engine initialisation or tile request failed")
            st.error(f"The map layers could not be loaded from Earth Engine ({type(exc).__name__}). "
                     "Please try again in a few minutes.")
            st.stop()

    m = leafmap.Map(center=[-6, -56], zoom=5, draw_control=False, measure_control=False, tiles=None)
    esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/{}/MapServer/tile/{{z}}/{{y}}/{{x}}"
    esri_attr = "Esri, HERE, Garmin, © OpenStreetMap contributors"
    # CARTO's dark basemap now returns "API KEY REQUIRED" tiles without a key; Esri's canvases need none.
    if BASEMAP == "black":
        m.get_root().header.add_child(folium.Element("<style>.leaflet-container{background:#000 !important}</style>"))
    else:
        folium.TileLayer(tiles=esri.format("World_Dark_Gray_Base"), attr=esri_attr, name="Dark grey basemap (Esri)",
                         overlay=False, control=False, max_zoom=16).add_to(m)
    ee_attr = "Google Earth Engine · Hansen/UMD · MapBiomas · FUNAI"
    # Added bottom to top; the layer control keeps this order when layers are switched off and on.
    for name, url in urls.items():
        if name == LOSS_DETAIL:
            continue
        if name.startswith("Forest loss"):
            # One toggle, two tile layers: the 300 m share when zoomed out, the 30 m pixels when zoomed in.
            group = folium.FeatureGroup(name=name, overlay=True, control=True, show=name in DEFAULT_ON)
            folium.TileLayer(tiles=url, attr=ee_attr, max_zoom=LOSS_DETAIL_ZOOM - 1, opacity=LOSS_OPACITY).add_to(group)
            folium.TileLayer(tiles=urls[LOSS_DETAIL], attr=ee_attr, min_zoom=LOSS_DETAIL_ZOOM,
                             opacity=LOSS_OPACITY).add_to(group)
            group.add_to(m)
            continue
        if name == "Indigenous lands":
            # Same toggle for the painted lands and their hover boxes.
            group = folium.FeatureGroup(name=name, overlay=True, control=True, show=name in DEFAULT_ON)
            folium.TileLayer(tiles=url, attr=ee_attr).add_to(group)
            add_indigenous_hover(group)
            group.add_to(m)
            continue
        folium.TileLayer(tiles=url, attr=ee_attr, name=name, overlay=True, control=True,
                         show=name in DEFAULT_ON).add_to(m)
    # Place names and borders on top of everything.
    folium.TileLayer(tiles=esri.format("World_Dark_Gray_Reference"), attr=esri_attr, name="Labels",
                     overlay=True, control=False, max_zoom=16, z_index=1000).add_to(m)
    m.to_streamlit(height=720)

    st.caption(
        "Data: Hansen et al. Global Forest Change v1.13 (UMD, CC BY 4.0) · MapBiomas Collection 9 pasture and "
        "mined substance (CC BY 4.0) · FUNAI Indigenous lands · Legal Amazon limits."
    )


main()
