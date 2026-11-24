# Lab 03: wheelchair-oriented routing in Graz

Investigate how network connections, mapped attributes, and missing information
affect a journey. This lab work adapts selected ideas from Majic,
Gegenleithner & Scholz, [*OpenStreetMap Suitability Analysis for Wheelchair
Routing*](https://agile-giss.copernicus.org/articles/7/12/2026/), 2026.
Read its street-data audit and route comparison, particularly Figures 4–5 and 16.

We use a small area around Graz's Innere Stadt. The paper's local 1 m terrain
model is replaced by coarse Copernicus GLO-30 surface heights, and the
evaluation uses 100 fixed random node pairs in that small network. This is a
method adaptation, not a reproduction of the paper's numerical results or a
sample of actual wheelchair journeys.

> [!IMPORTANT]
> Missing tags, crossings, kerbs, coarse heights, and individual needs limit the conclusions.

## Open the exercise

1. Save your work. In a separate terminal in the course folder, run `git pull`
   if updates are available, then `uv sync`.
2. Open [exercise.py](exercise.py) in VS Code with **marimo: Open as marimo
   notebook**, using the course `.venv`.

Help with individual steps: [Git](../tutorials/04_git.md),
[environment setup](../tutorials/01_uv.md), and [marimo](../tutorials/05_marimo.md).

## Choose a document

| File | Purpose |
| --- | --- |
| [exercise.py](exercise.py) | Worked examples followed by eleven tasks, from a small graph to a 100-pair route comparison. |
| [notes.md](notes.md) | Independent explanations of graphs, paths, centrality, communities, data limitations, and library functions. |
| [demo.py](demo.py) | **Demo 1** compares routes with and without stairs. **Demo 2** collects campus buildings from Overture and Microsoft and compares them in Kepler. |

The exercise contains the instructions needed for the practical work. Notes
links offer more depth. For local reading, open `notes.md` in VS Code and use
**Open Preview to the Side**. Add reflections beside your notebook results.

## Work through the tasks

| Part | What you practise | Tasks |
| --- | --- | --- |
| A | Find a detour; filter edge attributes; compare driving and walking networks and simplify them. | 1–3 |
| B | Adapt a buildings query to transportation; find elevation data and sample a coordinate. | 4–5 |
| C | Prepare tagged topology; sample nodes; calculate slopes; test filters; compare individual and random journeys. | 6–11 |

Each coding task states its input and output. Short checks help catch mistakes
before the next step; add your own maps and reflections in the workspace cells.

## Data you will explore

| Source | Role |
| --- | --- |
| OSM through OSMnx | Compare driving and walking graphs; query full feature tags separately and attach them by OSM ID. |
| Overture through DuckDB | Discover a release, run a buildings example, then query transportation Parquet yourself. |
| Sentinel-2 through Planetary Computer | Practise finding a collection, choosing dates, inspecting assets, and viewing a satellite preview. |
| Copernicus GLO-30 through Planetary Computer | Sample coarse surface heights and estimate average edge slope. |

The route comparison uses OSM topology and attributes. The handbook also
shows how Overture connectors define a physical graph; its directions and
scoped access rules need further work before routing. The satellite preview
is a data-discovery activity, not a route-cost input.

Bridges and tunnels receive a flagged zero-slope assumption in one teaching
scenario because surface heights may not represent their travel level. Zero
does not mean they were measured flat. Compare that assumption with leaving
their slopes unknown.

First requests need internet and may take minutes. Keep the downloaded
objects, printed Overture release, and endpoint IDs fixed while comparing
rules. The bounding rectangle includes some area outside the district.

If an OSM request fails, use the provided backups in `lab_03/data/`:

| File | Contents |
| --- | --- |
| [districts.parquet](data/districts.parquet) | Innere Stadt boundary in WGS 84. |
| [graz_drive_raw.gpkg](data/graz_drive_raw.gpkg) | Raw driving network, with `nodes` and directed `edges` layers. |

Reuse those earlier data in Task 6. The same graph, slope, filtering, and
routing operations apply. Label results as the driving-data fallback: its
connections differ from a walking network and some tags are unavailable.
Keep missing tags unknown and use the same network and endpoint IDs for
every comparison.

## If a cell stops

- An OSM HTTP 502/504 usually means the service is busy. Retry the graph cell
  later or continue with the provided backups. If the full-tag query also
  fails, use `osm_features = None` in that query cell and reuse the saved network.
- "This cell redefines variables": find the existing assignment, such as
  `selected_edges`, and reuse it. Give an alternative result a different name.
  Restarting the kernel does not remove duplicate assignments saved in the notebook.
- An Overture surface column error: inspect `road_surface` and its structured
  values. The OSM `surface` field has a different format.
- A slow Overture request: keep its bbox filter and wait. A wildcard can take
  time to inspect file metadata. After an interruption, rerun that cell.
- Missing `ST_` functions: rerun the SQL extension cell in B2.
- An image search returns no items: widen its date range and check the
  collection ID against the dataset page.
- **HTTP 403 while reading a tile.** Rerun the search that returned the item, then the cell that reads its asset. The catalog signs returned assets automatically. Share the item ID if you need help.
- A Kepler widget does not render: use Matplotlib or export the map with
  `.to_html("lab03_route.html")`. See the [Live Server instructions](../tutorials/09_visualization.md#4-display-keplergl-inside-marimo).

Use the [handbook cheatsheet](notes.md#library-cheatsheet) for API links.

### Rebuild the course environment with Python 3.14.10

If importing `planetary_computer` fails, first check the course environment
in a separate terminal inside the `GST.200UB` folder:

```sh
uv run python -c "import sys, planetary_computer, pystac_client; print(sys.version.split()[0])"
```

If this prints `3.14.10` but the notebook still fails, use **Python: Select Interpreter** in VS Code and choose the course’s `.venv`, then restart marimo.

If the import fails in the terminal or the version differs, save your work and close marimo and any Python sessions using this project. On Windows this releases locked package files. In the folder containing the course’s `pyproject.toml`, run these commands in PowerShell or a macOS terminal:

```sh
uv python install 3.14.10
uv venv --clear --python 3.14.10 .venv
uv sync --python 3.14.10
uv run python -c "import sys, planetary_computer, pystac_client; print(sys.version.split()[0])"
```

The second command clears and recreates the project’s `.venv` directory. The last command should print `3.14.10`. Reopen the notebook with the new interpreter. If VS Code asks for its path, choose `.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on macOS.

## Optional reading

[Reza et al.'s network-analysis paper](notes.md#network-analysis-beyond-routing) provides additional context on network analysis methods.

## Credits

- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
- [Overture and its sources](https://docs.overturemaps.org/attribution/)
- [Copernicus/ESA](https://scihub.copernicus.eu/) for the [elevation](https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30) data
- [Sentinel-2](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a)
- [Microsoft Building Footprints](https://planetarycomputer.microsoft.com/dataset/ms-buildings), provided under ODbL