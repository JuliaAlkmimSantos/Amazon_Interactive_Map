# Deforestation in the Brazilian Amazon: from QGIS maps to a live web map

**Live app:** https://amazoninteractivemap.streamlit.app/

A Streamlit web map that puts forest loss, pasture and mining next to the Indigenous lands of the Legal Amazon,
so you can see where the drivers of deforestation press against protected territory. Every layer is rendered
on demand by Google Earth Engine; the app itself holds no data.

This repository is also a record of how I learned to map. It started in 2025 as four static maps made in QGIS,
became an interactive map in a notebook, then a Streamlit app, and was rebuilt in 2026 to fix what the prototype
could not do. [How it grew](#how-it-grew) walks through each step.

## What the layers show

Indigenous lands hold **26.5 %** of the Legal Amazon's forest (as of 2000) but only **7.5 %** of the forest lost
from 2001 to 2025. Inside them, 4.8 % of the 2000 forest was lost; outside them, 21 %.

That gap is closing. Indigenous lands' share of the loss rose from **5.3 %** in 2001–2018 to **12.5 %** in
2019–2025. That period overlaps with the spread of illegal gold mining into lands such as Yanomami and Munduruku
(the ringed mining areas on the map) and with the 2024 fires; separating those causes is a next step.

| | Legal Amazon | Indigenous lands | Share in Indigenous lands |
|---|---:|---:|---:|
| Area | 5,015,141 km² | 1,155,812 km² | 23.0 % |
| Forest in 2000 (tree cover ≥ 30 %) | 4,082,452 km² | 1,080,870 km² | 26.5 % |
| Forest lost 2001–2025 | 682,654 km² | 51,418 km² | 7.5 % |
| Forest lost 2019–2025 | 213,544 km² | 26,677 km² | 12.5 % |

Two cautions. Hansen counts tree cover lost to fire as loss, so the recent numbers include burned forest, not only
clearing. And lower loss inside Indigenous lands is not by itself proof that the lands protect the forest: many are
also remote. The numbers come from [scripts/indigenous_share.py](scripts/indigenous_share.py) (Earth Engine, 90 m
scale, all 637 FUNAI polygons) and are saved in [results/indigenous_share.json](results/indigenous_share.json).

## What it is for

Pasture expansion is the leading driver of forest loss in the Brazilian Amazon, and mining, legal and illegal, is
a major source of environmental damage and violence, especially in Indigenous territories. The map shows these
together so you can pick out priority areas for monitoring. It is the step before the
[Apyterewa NDVI monitor](https://github.com/JuliaAlkmimSantos/Apyterewa_deforestation_analysis), which zooms in on
one of those areas.

## Layers

| Layer | Source | What it shows |
|---|---|---|
| Indigenous lands | FUNAI | Official boundaries, in green. Point at one to see its name, peoples, legal phase and area |
| Forest loss 2001–2025 | Hansen et al., Global Forest Change v1.13 (`UMD/hansen/global_forest_change_2025_v1_13`) | Shaded from black (intact) to white (all tree cover lost). Zoomed out, each ~300 m cell shows the share of it that was lost; from zoom 10 on, the 30 m pixels themselves. Drawn underneath every other layer, as the backdrop |
| Pasture, year first detected | MapBiomas Collection 9 | Pasture shaded from 1985 (pale yellow) to 2022 (dark red); older pasture is drawn fainter, so the newest clearing stands out |
| Mining areas, 2023 | MapBiomas Collection 9, mined substance | Industrial and artisanal mining, by metals, non-metals and precious stones |
| Outside the Legal Amazon | Legal Amazon limits | Greyed out |

## Screenshots

The app as rebuilt in 2026:

![The whole Legal Amazon: intact forest in black, forest loss shaded grey to white, Indigenous lands in green, pasture by year first detected, and mining areas ringed in black](figures/app_2026/map_overview.jpg)

| Tapajós: the artisanal gold-mining belt between Indigenous lands | Rondônia: Indigenous lands (green) and intact forest (black) amid pasture; old pasture faint, new pasture solid |
|---|---|
| ![Tapajós gold mining](figures/app_2026/map_tapajos_mining.jpg) | ![Rondônia forest loss](figures/app_2026/map_forest_loss_rondonia.jpg) |

Pointing at an Indigenous land names it (here Apyterewa, home of the Parakanã):

![Hover box over Apyterewa: name, peoples, legal phase and area](figures/app_2026/map_hover_apyterewa.jpg)

The 2025 prototype (before the rework):

| Indigenous lands, pasture and forest loss | Mining sample and Indigenous lands |
|---|---|
| ![Prototype: pasture and loss](figures/prototype_2025/preview_1.png) | ![Prototype: mining points](figures/prototype_2025/preview_2.png) |
| ![Prototype: loss tiles loaded](figures/prototype_2025/preview_3.png) | ![Prototype: all layers](figures/prototype_2025/preview_4.png) |

## How it grew

| Step | When | Tool | What I learned |
|---|---|---|---|
| 1. Static maps | 2025 | QGIS | Cartography: layer order, legends, scale bars, and how the choice of boundary changes the story |
| 2. Notebook web map | 2025 | Earth Engine, ipyleaflet, GitHub Pages | Putting Earth Engine layers on an interactive map; the exported page stopped working when its Earth Engine tile links expired |
| 3. Streamlit prototype | 2025 | Earth Engine, leafmap, Streamlit Cloud | Deploying a live app with secrets; adding pasture and mining as drivers of loss |
| 4. Review | 2026 | Same stack | Rendering on demand instead of loading heavy layers; drawing data so it says what it means (loss as a share, pasture by age); hover names; numbers to back the map |

### Step 1: the QGIS maps (2025)

Four maps of forest loss (Hansen Global Forest Change, red) and Indigenous lands (FUNAI, green). Each one draws a
different boundary around the same forest: the Brazilian Legal Amazon, its states, and the wider Amazon outlines
that cross into the neighbouring countries.

| The Legal Amazon | By state |
|---|---|
| ![Deforestation area in the Brazilian Legal Amazon](figures/qgis_2025/01_deforestation_legal_amazon.jpg) | ![Deforestation in the Legal Amazon by federal unit](figures/qgis_2025/02_deforestation_by_state.jpg) |
| **The proposed legal limits of the Amazon** | **The geographic limits of the Amazon, by country** |
| ![Deforestation within the proposed legal limits of the Amazon](figures/qgis_2025/03_deforestation_proposed_legal_limits.jpg) | ![Deforestation within the geographic limits of the Amazon](figures/qgis_2025/04_deforestation_geographic_limits.jpg) |

The basemap is MapTiler Terrain (OpenStreetMap data with elevation shading).

### Step 2: the notebook web map (2025)

The same layers, plus pasture and mining, drawn with ipyleaflet in Colab and exported as a single HTML page to
GitHub Pages. The export saved Earth Engine tile links that expire, so the page now shows only its basemap. Turning
it into an app avoids this: the app asks Earth Engine for fresh links when it starts.

### Step 3: the Streamlit prototype (2025)

See the prototype screenshots above and the original write-up at the end of this page.

### Step 4: the 2026 review

I came back to the prototype a year later with two questions: why was it so slow, and does the map say what I
meant it to say? Everything below came out of those two questions. The stack is the same (Earth Engine, leafmap,
Streamlit); what changed is how the layers are made and drawn.

**Making it fast.** The prototype's forest-loss layer was eleven uploaded tiles, each clipped to the Amazon
outline, so heavy that they had to be loaded one at a time from a sidebar menu.

- Forest loss is now one layer from Earth Engine's own copy of Hansen (v1.13, loss to 2025), rendered on demand
  at every zoom.
- The Legal Amazon outline is painted into a mask instead of `clip()`, which recomputed a polygon intersection for
  every tile.
- Earth Engine is initialised once and the tile URLs are cached for six hours; the cache is keyed on the layer
  code, so a redeploy cannot serve stale layers.
- Error messages no longer repeat what Earth Engine returned, which could include the credentials.

**Making it honest.** Several things the prototype showed were artefacts of how the data was drawn.

- *Forest loss as a share, not speckle.* Hansen's loss band is 0/1, and when Earth Engine shows it zoomed out it
  rounds each averaged cell to 0 or 1, so scattered loss looked like solid white.
  [scripts/export_loss_share.py](scripts/export_loss_share.py) computes once the share of each ~300 m cell that lost
  tree cover and saves it as an asset; the map shows it in greys below zoom 10 and the 30 m pixels above.
- *Old pasture fades, new pasture stands out.* Pasture is drawn with an opacity that follows the year it was first
  detected, from faint for 1985 to solid for 2022, so the deforestation front reads as the dark red edge and the
  old core lets the forest-loss shading show through. The legend fades the same way.
- *Mining shows real areas.* The prototype drew a stratified sample of 500 points, which showed where mining types
  occur but not how much there is. The map now draws the mined areas themselves, widened by three screen pixels so
  they stay visible zoomed out, with a dark ring so they read on top of the pasture colours.
- *The pasture legend matches the layer.* It was labelled 1990–2020, but the layer runs 1985–2022.

**Making it readable.**

- *Name a land by pointing at it.* Each Indigenous land shows its name, peoples, legal phase and area on hover.
  [scripts/export_indigenous_geojson.py](scripts/export_indigenous_geojson.py) simplifies the same FUNAI outlines to
  about 1 km into a 0.55 MB file that ships with the app, so it adds no Earth Engine call. The uploaded asset had
  lost its accents ("Tik�na"), so names and peoples come from FUNAI's own server, matched on each land's code.
- *Quieter outlines.* Indigenous lands keep a thin border in a darker green, visible when zoomed in, instead of the
  pale line that made them look cut out.
- *A basemap that needs no key.* CARTO's dark basemap now returns "API KEY REQUIRED" tiles, so the map uses Esri's
  free dark grey canvas and place-name layer.

**And some numbers.** [scripts/indigenous_share.py](scripts/indigenous_share.py) sums forest and loss inside and
outside Indigenous lands, which is where the figures at the top of this page come from.

## Limits

- **Pasture and mining stop in 2022 and 2023.** They come from MapBiomas Collection 9. Collection 10 (to 2024) is
  out, and moving to it is a next step.
- **Forest loss is tree-cover loss.** Hansen counts canopy lost to fire as well as clearing, so white areas indicate forest loss from multiple causes.
- **Mining is shown wider than it is.** At low zoom the areas are enlarged for visibility. Zoom in for true extent.
- **Zoomed out, forest loss is a 300 m summary.** The first 2026 rework traded the zoomed-out view for speed and
  detail: loss looked much bigger than it was. The share layer fixes that, but it has to be rebuilt with the script
  when Hansen publishes a new version.
- **It depends on Earth Engine.** If the service account or its project lapses, the map shows an error instead of
  layers. This happened in December 2026, when the project's yearly noncommercial verification expired.

## Next steps

- Move pasture and mining to MapBiomas Collection 10 (to 2024).
- Add numbers to the picture: per Indigenous land, forest loss, pasture and mining area, so priority areas can be
  ranked rather than eyeballed.

<details>
<summary><b>The original project write-up (2025)</b></summary>

**About.** After identifying deforestation across the Amazon, the next step is understanding its causes to support
prevention and containment efforts. Pasture expansion is the leading driver of forest loss in the Brazilian Amazon.
At the same time, mining, both legal and illegal, is a major source of environmental damage and violence,
especially in Indigenous territories. My web map prototype visualizes deforestation alongside Indigenous lands,
pasture, and mining areas from 1985 to 2023, helping identify priority zones for monitoring and action by allowing
the user to choose between the available layers.

**Process.** I used the Google Earth Engine API to import and process geospatial data, which I transformed into
interactive map layers with Geemap, Leafmap and Folium. The first version was scripted in Google Colab, where I
built the data-processing workflow and the core map functions. I then moved the project to VS Code and made it
a deployable Streamlit app. To improve readability and loading, I added an HTML legend and loaded the Hansen
deforestation rasters separately, because they are very heavy. Finally, I published the map online by linking
GitHub to Streamlit Community Cloud.

**Future steps (2025).** The main problem of the prototype is the deforestation tiles, which are extremely heavy and
cause loading problems. To optimize the app, I will study how to process them differently, for lighter layers and
a map that can hold more information.

> **Note (2026):** that problem is solved by the rework above. The layers render on demand from one catalog image.

</details>

## Run it

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill in the service-account key
streamlit run app.py
```

The app needs a Google Cloud service account registered for Earth Engine, with read access to the project that
holds the Amazon limits and Indigenous lands assets. Its key goes in `.streamlit/secrets.toml` locally (git-ignored)
or in the app's **Secrets** on Streamlit Community Cloud. Never commit it.

**Deploying on Streamlit Community Cloud:** connect this repository, set the main file to `app.py`, paste the secrets,
and set the app's sharing to public.

## Data and credits

- Hansen, M. C. et al. 2013. High-Resolution Global Maps of 21st-Century Forest Cover Change. *Science* 342: 850–853.
  Global Forest Change v1.13, University of Maryland, CC BY 4.0.
- MapBiomas Project, Collection 9 of the Annual Series of Land Use and Land Cover Maps of Brazil: pasture detection
  year and mined substance. CC BY 4.0.
- Indigenous lands: Fundação Nacional dos Povos Indígenas (FUNAI).
- Place names: Esri World Dark Gray Reference (Esri, HERE, Garmin, © OpenStreetMap contributors). The QGIS maps use
  MapTiler Terrain (© MapTiler, © OpenStreetMap contributors).
- Built with Google Earth Engine, Streamlit, leafmap and folium.

MIT License, see [LICENSE](LICENSE).
