import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", sql_output="pandas")


@app.cell
def _():
    import marimo as mo
    import networkx as nx
    import osmnx as ox
    import pandas as pd
    import geopandas as gpd
    import numpy as np
    import matplotlib.pyplot as plt
    import plotly.express as px
    import leafmap.kepler as leafmap
    import requests
    import rasterio
    import random
    import pystac_client
    import planetary_computer

    return (
        gpd,
        leafmap,
        mo,
        np,
        nx,
        ox,
        pd,
        planetary_computer,
        plt,
        px,
        pystac_client,
        random,
        rasterio,
        requests,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lab 03: wheelchair-oriented routing in Graz

    Predict, edit, run, inspect. Work through a short example, then try the related task.
    Write your code in the empty function or add a cell below the task. Checks show PASS or explain what still needs work.

    [A: graphs and filters](#part-a-graphs-and-filters) · [B: discover data](#part-b-discover-data) · [C: build the routing study](#part-c-build-the-routing-study)

    [Setup and paper](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/README.md) · [Concept handbook](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="part-a-graphs-and-filters"></a>
    # Part A. Graphs and filters

    <a id="a1-change-a-graph"></a>
    ## A1. Change a graph

    Nodes are places to start, finish, or change direction. Edges connect them.
    Without a weight, a shortest path uses the fewest edges. With `weight="length"`, it minimises metres.
    Change A–D from 500 m to 150 m. Predict the new route before running the cells again.

    [Paths and costs](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#graphs-and-paths) · Reuse in [Task 1](#task-1-reach-the-clinic) and [Task 10](#task-10-find-and-map-routes).
    """)
    return


@app.cell
def _(nx):
    small_graph = nx.Graph()
    small_graph.add_edge("A", "B", length=100, highway="footway")
    small_graph.add_edge("B", "D", length=100, highway="steps")
    small_graph.add_edge("A", "C", length=180, highway="footway")
    small_graph.add_edge("C", "D", length=180, highway="footway")
    small_graph.add_edge("A", "D", length=500, highway="footway")  # Try 150, then restore 500.
    positions = {"A": (0, 0), "B": (1, 1), "C": (1, -1), "D": (2, 0)}
    return positions, small_graph


@app.cell
def _(nx, plt, positions, small_graph):
    _fig, _ax = plt.subplots(figsize=(7, 4))
    nx.draw(small_graph, positions, ax=_ax, with_labels=True, node_size=900)
    nx.draw_networkx_edge_labels(
        small_graph, positions, ax=_ax,
        edge_labels=nx.get_edge_attributes(small_graph, "length"),
    )
    _ax.set_title("B–D is a staircase; labels are metres")
    _fig
    return


@app.cell
def _(nx, small_graph):
    print("Fewest edges:", nx.shortest_path(small_graph, "A", "D"))
    small_route = nx.shortest_path(small_graph, "A", "D", weight="length")
    print("Least distance:", small_route)
    print("Distance:", nx.path_weight(small_graph, small_route, "length"), "m")
    return


@app.cell
def _(nx, small_graph):
    # A copy lets us compare with the original graph.
    no_stairs = small_graph.copy()
    no_stairs.remove_edge("B", "D")
    # Try removing C–D and A–D too. Can you still reach D?
    if nx.has_path(no_stairs, "A", "D"):
        _route = nx.shortest_path(no_stairs, "A", "D", weight="length")
        print("Without stairs:", _route, nx.path_weight(no_stairs, _route, "length"), "m")
    else:
        print("No path between the same endpoints.")
    print("Connected components:", list(nx.connected_components(no_stairs)))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-1-reach-the-clinic"></a>
    ### Task 1. Reach the clinic

    A is home and D is a clinic. B–D has stairs; A–C is closed for construction.
    Use [A1](#a1-change-a-graph) to find a remaining route. Return its node list, or `None` if disconnected.
    Keep the original graph unchanged. Restore the original lengths before checking.

    Before coding, sketch the remaining connections. Should the trip still be possible? How much longer is it than the 200 m walking baseline?
    """)
    return


@app.function
def clinic_route(graph):
    # - Copy the graph.
    # - Remove B–D and A–C from the copy.
    # - Find the minimum-length path from A to D if one exists.
    # - Return its node list, or None. Keep the input unchanged.
    return None


@app.cell(hide_code=True)
def _(nx, small_graph):
    # Check the results of Task 1.
    try:
        _before = small_graph.number_of_edges()
        _answer = clinic_route(small_graph)
        assert _answer == ["A", "D"], "Check the two closures and use length as the cost."
        assert small_graph.number_of_edges() == _before, "Work on a copy."
        _closed = small_graph.copy()
        _closed.remove_edge("A", "D")
        assert clinic_route(_closed) is None, "Return None when no route remains."
        print("Task 1: PASS. Remaining trip:", nx.path_weight(small_graph, _answer, "length"), "m")
    except Exception as _error:
        print("Task 1: not complete / FAIL.", _error)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="a2-attributes-and-filters"></a>
    ## A2. Add attributes and filter a table

    Attach node heights to each edge with `.map()`. Grade in percent is `100 * abs(end - start) / length`.
    Check A–B by hand: 1 m over 100 m is 1%. Change D's height, predict the affected rows, then restore it.

    [Slope and uncertainty](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#elevation-and-grade) · Reuse in [Task 2](#task-2-filter-and-draw) and [Task 8](#task-8-add-edge-slopes).
    """)
    return


@app.cell
def _(nx, small_graph):
    heights = {"A": 350, "B": 351, "C": 351, "D": 354}
    practice_attributes = nx.to_pandas_edgelist(small_graph, source="u", target="v")
    practice_attributes["start_m"] = practice_attributes["u"].map(heights)
    practice_attributes["end_m"] = practice_attributes["v"].map(heights)
    practice_attributes["surface"] = "asphalt"
    practice_attributes.loc[practice_attributes["length"] == 500, "surface"] = "gravel"
    practice_attributes
    return (practice_attributes,)


@app.cell
def _(practice_attributes):
    practice_edges = practice_attributes.copy()
    practice_edges["slope_pct"] = (
        100 * (practice_edges["end_m"] - practice_edges["start_m"]).abs()
        / practice_edges["length"]
    )
    practice_edges[["u", "v", "length", "highway", "surface", "slope_pct"]]
    return (practice_edges,)


@app.cell
def _(practice_edges):
    max_practice_slope = 6  # Try 1, then 0.5.
    practice_no_stairs = practice_edges.loc[practice_edges["highway"] != "steps"].copy()
    practice_smooth = practice_no_stairs.loc[practice_no_stairs["surface"] == "asphalt"].copy()
    pandas_allowed = practice_smooth.loc[practice_smooth["slope_pct"] <= max_practice_slope].copy()
    pandas_allowed
    return max_practice_slope, pandas_allowed


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The same selection in SQL follows. Use the cell language menu to create a **SQL cell**.
    Each SQL cell needs its own output name. Marimo runs DuckDB in memory and returns a pandas DataFrame.
    """)
    return


@app.cell
def _(max_practice_slope, mo):
    sql_allowed = mo.sql(
        f"""
        SELECT * FROM practice_edges
        WHERE highway <> 'steps'
          AND surface = 'asphalt'
          AND slope_pct <= {max_practice_slope}
        """
    )
    return (sql_allowed,)


@app.cell
def _(pandas_allowed, practice_edges, px, sql_allowed):
    # Check that the worked pandas and SQL filters select the same edges.
    assert set(zip(pandas_allowed["u"], pandas_allowed["v"])) == set(zip(sql_allowed["u"], sql_allowed["v"]))
    print("PASS: pandas and SQL retained the same edges.")
    px.histogram(practice_edges, x="slope_pct", color="highway", title="Inspect the edge slopes")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-2-filter-and-draw"></a>
    ### Task 2. Filter and draw

    Use [A2](#a2-attributes-and-filters) to select asphalt edges, exclude stairs, and apply a slope limit.
    Return a DataFrame with the original columns. Try 6%, 1.2%, and 0.5%.

    Add a plotting cell using [A1](#a1-change-a-graph): draw all edges in grey and your selection in blue.
    `nx.from_pandas_edgelist(result, "u", "v", edge_attr="length")` converts the result back into a graph.
    Add the original nodes with `.add_nodes_from(small_graph.nodes)` so disconnected places remain visible.
    At which limit does the clinic become disconnected?

    Then try `surface.isna()` in pandas or `surface IS NULL` in SQL after introducing a missing surface.
    A missing value does not mean asphalt or zero slope.
    """)
    return


@app.function
def filter_practice_edges(edges, max_slope):
    # - Exclude highway="steps".
    # - Keep surface="asphalt".
    # - Keep slope_pct at or below max_slope.
    # - Return a copy of the selected rows. Do not change edges.
    return None


@app.cell(hide_code=True)
def _(pd, practice_edges):
    # Check the results of Task 2.
    try:
        _six = filter_practice_edges(practice_edges, 6)
        _low = filter_practice_edges(practice_edges, 1.2)
        assert isinstance(_six, pd.DataFrame), "Return a DataFrame."
        assert set(zip(_six["u"], _six["v"])) == {("A", "B"), ("A", "C"), ("D", "C")}, "Keep the three non-stair asphalt edges."
        assert set(zip(_low["u"], _low["v"])) == {("A", "B"), ("A", "C")}
        print("Task 2: PASS. Compare the two selections on your graph drawing.")
    except Exception as _error:
        print("Task 2: not complete / FAIL.", _error)
    return


@app.cell
def _():
    # Task 2: add your graph drawing here.
    # - Call filter_practice_edges with a limit you choose.
    # - Draw the original graph, then overlay the selected edges.
    # - Change the limit and explain the map.
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Combine rules and handle missing tags

    A Boolean mask is a True/False choice for each row. `.isin([...])` tests membership.
    `&` means both rules, `|` means either, and `~` reverses a mask. Name each mask before combining them.
    Try switching `allow_missing_example` and changing one tag. Which rows survive?
    Reuse this pattern in [Task 9](#task-9-filter-inspect-and-plot).
    """)
    return


@app.cell
def _(pd):
    tag_examples = pd.DataFrame({
        "surface": ["asphalt", None, "gravel", "asphalt"],
        "foot": [None, None, "no", "yes"],
        "access": [None, None, None, "private"],
    })
    allow_missing_example = True
    example_surface_ok = tag_examples["surface"].isin(["asphalt", "concrete"])
    if allow_missing_example:
        example_surface_ok = example_surface_ok | tag_examples["surface"].isna()
    tag_examples.loc[example_surface_ok]
    return example_surface_ok, tag_examples


@app.cell
def _(example_surface_ok, tag_examples):
    example_foot_blocked = tag_examples["foot"].isin(["no", "private"])
    example_access_blocked = tag_examples["access"].isin(["no", "private"])
    example_foot_permitted = tag_examples["foot"].isin(["yes", "designated", "permissive"])
    # A specific foot permission can qualify a general access restriction.
    example_access_ok = ~example_access_blocked | example_foot_permitted
    example_keep = example_surface_ok & ~example_foot_blocked & example_access_ok
    tag_examples.loc[example_keep]
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="a3-download-and-compare-networks"></a>
    ## A3. Download and compare networks

    Find Innere Stadt, then use its bounding box: **west, south, east, north**, in longitude/latitude degrees.
    The worked query requests a **driving** network. `simplify=False` keeps intermediate shape nodes;
    `retain_all=True` keeps disconnected components too.

    > [!TIP]
    > If a request fails, use `lab_03/data/districts.parquet` for the boundary and `lab_03/data/graz_drive_raw.gpkg` for the street network.
    > You can practise the same operations with this driving-data fallback. Record which network you used when interpreting the results.

    [OSMnx graph reference](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.graph) · Reuse in [Task 3](#task-3-change-the-travel-mode) and [Task 6](#task-6-prepare-the-routing-graph).
    """)
    return


@app.cell
def _(ox):
    district = ox.geocode_to_gdf("Innere Stadt, Graz, Austria")
    study_bbox = tuple(district.total_bounds)
    print(district["display_name"].iloc[0])
    print("Bounding box:", study_bbox)
    district.plot(facecolor="none", edgecolor="black")
    return district, study_bbox


@app.cell
def _(ox, study_bbox):
    drive_raw = ox.graph_from_bbox(
        study_bbox, network_type="drive", simplify=False, retain_all=True,
    )
    drive_nodes, drive_edges = ox.graph_to_gdfs(ox.project_graph(drive_raw))
    print("Driving nodes:", len(drive_nodes), "Directed edges:", len(drive_edges))
    drive_edges[["highway", "length", "geometry"]].head()
    return (drive_edges,)


@app.cell
def _(district, drive_edges, plt):
    _fig, _ax = plt.subplots(figsize=(7, 6))
    drive_edges.plot(ax=_ax, color="grey", linewidth=1)
    district.to_crs(drive_edges.crs).boundary.plot(ax=_ax, color="black")
    _ax.set_title("A driving network in the district's bounding box")
    _ax.set_axis_off()
    _fig
    return


@app.cell
def _(drive_edges, leafmap):
    drive_map = leafmap.Map()
    drive_map.add_gdf(drive_edges[["highway", "length", "geometry"]].to_crs(4326), layer_name="Driving")
    drive_map
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-3-change-the-travel-mode"></a>
    ### Task 3. Change the travel mode

    Find the `network_type` choices in the [documentation](https://osmnx.readthedocs.io/en/stable/user-reference.html#osmnx.graph.graph_from_bbox).
    Query a walking network for **the same box**, then simplify a copy with `ox.simplification.simplify_graph()`.
    Return `(raw_graph, simplified_graph)`. Reuse [A3](#a3-download-and-compare-networks).

    - Compare node and edge counts before and after simplification.
    - Make a Matplotlib map and add walking edges to a Kepler map. Where do cars and pedestrians differ?
    - Convert the raw graph to GeoDataFrames; reuse A2's `.loc[...]` pattern to select `highway == "steps"` and highlight them.
    - Inspect a curved street. Does simplification remove its shape or only some graph nodes?

    Keep the raw graph for [Task 6](#task-6-prepare-the-routing-graph). Its edge index is `(u, v, key)`: start, end, and parallel-edge ID.
    OSMnx `length` is already metres. A graph edge count includes both directions where mapped.
    If the walking request fails, reuse the driving network from A3 or its provided GeoPackage backup.
    Return raw and simplified versions of that network, and label your results as the driving-data fallback. Its steps selection may be empty.
    """)
    return


@app.function
def walking_versions(bbox):
    # - Query a walking network, without simplification, keeping all components.
    # - Simplify a copy of that raw graph.
    # - Return raw_graph, simplified_graph, in that order.
    return None


@app.cell
def _(mo, nx, study_bbox):
    # Check the results of Task 3.
    task3_result = walking_versions(study_bbox)
    mo.stop(task3_result is None, mo.md("Task 3: not complete. Return the two graphs."))
    practice_walk_raw, practice_walk_simple = task3_result
    assert isinstance(practice_walk_raw, nx.MultiDiGraph), "FAIL: return an OSMnx graph."
    assert not practice_walk_raw.graph.get("simplified", False), "FAIL: keep a raw graph."
    assert practice_walk_simple.graph.get("simplified", False), "FAIL: simplify the second graph."
    assert len(practice_walk_simple) < len(practice_walk_raw), "FAIL: compare raw and simplified nodes."
    print("Task 3: PASS. Raw/simplified nodes:", len(practice_walk_raw), len(practice_walk_simple))
    print("Raw/simplified edges:", practice_walk_raw.number_of_edges(), practice_walk_simple.number_of_edges())
    return (practice_walk_raw,)


@app.cell
def _():
    # Task 3: add your tables and maps here.
    # - graph_to_gdfs(project_graph(...)) gives spatial tables in metres.
    # - Filter highway="steps" in the raw edge table.
    # - Plot all edges, overlay steps, and compare with drive_edges.
    # - Add walking and steps layers to a leafmap.Map().
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Inspect the complete OSM tag records

    A graph keeps a standard subset of OSM tags. A **feature query** returns the full available tag records.
    Fetch them once for our box, then inspect ways and nodes. The tag dictionary means **any** of these keys, not all of them.
    We will match these records to the graph by OSM ID in [Task 6](#task-6-prepare-the-routing-graph).
    If this request also fails, replace the request in its existing cell with `osm_features = None`.
    The later steps then keep the backup's available tags and leave missing information unknown.
    """)
    return


@app.cell
def _(ox, pd, study_bbox):
    osm_features = ox.features_from_bbox(
        study_bbox, tags={"highway": True, "barrier": True, "kerb": True, "wheelchair": True},
    )
    if osm_features is None:
        osm_way_tags = pd.DataFrame()
    else:
        osm_way_tags = osm_features.loc["way"]
    osm_way_tags.reindex(columns=["highway", "surface", "sidewalk", "wheelchair"]).head(10)
    return osm_features, osm_way_tags


@app.cell
def _(mo, osm_features, osm_way_tags):
    mo.stop(osm_features is None, mo.md("Using the saved network without additional OSM tag records. Missing tags stay unknown."))
    print(osm_way_tags.reindex(columns=["surface"])["surface"].value_counts(dropna=False).head(10))
    # Reindex creates an empty column when no feature records that tag.
    osm_features.reindex(columns=["barrier", "kerb", "wheelchair"]).dropna(how="all").head(10)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Choose one staircase and one street on your map. Look up their OSM IDs and inspect the tags.
    What is recorded, missing, or unclear? Check [highway](https://wiki.openstreetmap.org/wiki/Key:highway),
    [surface](https://wiki.openstreetmap.org/wiki/Key:surface), and [wheelchair](https://wiki.openstreetmap.org/wiki/Key:wheelchair).
    More on [topology and geometry](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#topology-and-geometry).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="part-b-discover-data"></a>
    # Part B. Discover data

    <a id="b1-find-an-overture-release"></a>
    ## B1. Find an Overture release

    Open the [Overture quickstart](https://docs.overturemaps.org/getting-data/) and find its STAC catalog.
    STAC describes datasets and links to files. Inspect the catalog keys, then extract `latest`.
    Keep the printed release fixed for your comparisons.
    """)
    return


@app.cell
def _(requests):
    overture_catalog_url = "https://stac.overturemaps.org/catalog.json"
    overture_catalog = requests.get(overture_catalog_url, timeout=60).json()
    list(overture_catalog.keys())
    return (overture_catalog,)


@app.cell
def _(overture_catalog):
    overture_release = overture_catalog["latest"]
    print("Release used:", overture_release)
    return (overture_release,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="b2-query-buildings-with-duckdb"></a>
    ## B2. Query buildings with DuckDB

    Find **Buildings** in the [DuckDB guide](https://docs.overturemaps.org/getting-data/duckdb/).
    The path combines the release, theme, and type. `*` selects the Parquet files in that folder.
    The bbox conditions find overlapping records; DuckDB filters before returning a small pandas table.
    `ST_AsText` returns geometry as WKT text.

    [Remote queries and STAC](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#overture-and-sql) · Reuse in [Task 4](#task-4-query-transportation).
    """)
    return


@app.cell
def _(overture_release, study_bbox):
    building_path = (
        f"s3://overturemaps-us-west-2/release/{overture_release}/"
        "theme=buildings/type=building/*"
    )
    west, south, east, north = study_bbox
    print(building_path)
    return building_path, east, north, south, west


@app.cell
def _(mo):
    sql_setup = mo.sql(
        f"""
        INSTALL spatial;
        LOAD spatial;
        INSTALL httpfs;
        LOAD httpfs;
        SET s3_region = 'us-west-2';
        """
    )
    return


@app.cell
def _(building_path, east, mo, north, south, west):
    building_rows = mo.sql(
        f"""
        SELECT id, height, ST_AsText(geometry) AS wkt
        FROM read_parquet('{building_path}', hive_partitioning = 1)
        WHERE bbox.xmin <= {east} AND bbox.xmax >= {west}
          AND bbox.ymin <= {north} AND bbox.ymax >= {south}
        """
    )
    return (building_rows,)


@app.cell
def _(building_rows, district, gpd):
    buildings = gpd.GeoDataFrame(
        building_rows.drop(columns="wkt"),
        geometry=gpd.GeoSeries.from_wkt(building_rows["wkt"], crs=4326),
    )
    district_buildings = buildings.clip(district)
    print("Candidates / clipped buildings:", len(buildings), len(district_buildings))
    print("Missing heights:", district_buildings["height"].isna().sum())
    district_buildings.head()
    return (district_buildings,)


@app.cell
def _(district_buildings, plt):
    _fig, _ax = plt.subplots(figsize=(7, 6))
    district_buildings.plot(ax=_ax, color="lightgrey", edgecolor="black", linewidth=0.3)
    _tall = district_buildings.loc[district_buildings["height"] > 20]
    if not _tall.empty:
        _tall.plot(ax=_ax, color="orange")
    _ax.set_title("Buildings; orange where a recorded height exceeds 20 m")
    _ax.set_axis_off()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The wildcard query may take several minutes to inspect remote files. If interrupted, rerun and wait.
    Missing heights are normal. A footprint or height says little about an entrance or a usable crossing.
    Try a different height threshold and explain what stays unknown.

    <a id="task-4-query-transportation"></a>
    ### Task 4. Query transportation

    Adapt [B2](#b2-query-buildings-with-duckdb), using the **Roads** example and the [segment schema](https://docs.overturemaps.org/schema/reference/transportation/segment/).

    - Find the transportation theme/type; build its path using `overture_release`.
    - Create a **new SQL cell** named `transport_rows`. Keep the bbox test; select road records with `subtype = 'road'`.
    - Request `id`, `class`, `subclass`, `connectors`, `road_surface`, `subclass_rules`, and geometry as `wkt`.
    - Inspect the table before converting it to a GeoDataFrame, following the buildings example.
    - Keep that full GeoDataFrame as `transport_roads`; make a **separate clipped copy** for maps.
    - Count classes, map the roads, then highlight steps and explore sidewalk attributes. Compare a few records with OSM.

    Why might a top-level `subclass == "sidewalk"` miss part of the sidewalk inventory? Inspect `subclass_rules` and its intervals.
    Overture stores surface information in structured `road_surface` records; OSM uses `surface`.
    Inspect the columns and a non-missing `road_surface` value before summarising its values.
    Do not clip the original segments if you later use connector positions along them.
    After querying, run `check_transportation(transport_rows)` in a Python cell.
    """)
    return


@app.cell
def _():
    # Task 4: add your SQL and Python cells here.
    # - Use a new SQL output name: transport_rows.
    # - Query the same release and bbox, selecting road records and needed columns.
    # - Inspect rows, convert WKT, and keep the full geometry in transport_roads.
    # - Make a clipped copy for maps and category counts.
    return


@app.cell
def _(pd):
    # Check Task 4 results by calling check_transportation on your query output.
    def check_transportation(rows):
        try:
            assert isinstance(rows, pd.DataFrame), "Return a pandas table from your SQL cell."
            required = {"id", "class", "subclass", "connectors", "road_surface", "subclass_rules", "wkt"}
            assert required.issubset(rows.columns), "Check the requested columns and WKT alias."
            assert not rows.empty, "No rows: check your dataset, subtype, and bbox conditions."
            assert rows["id"].notna().all(), "Inspect missing IDs."
            print("Task 4: PASS. Transportation columns present; rows:", len(rows))
        except AssertionError as error:
            print("Task 4: FAIL.", error)

    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="b3-search-a-cloud-catalog"></a>
    ## B3. Search a cloud catalog

    Find **Sentinel-2 Level-2A** in the [Planetary Computer catalog](https://planetarycomputer.microsoft.com/catalog).
    Check its collection ID and [search parameters](https://pystac-client.readthedocs.io/en/stable/api.html#pystac_client.Client.search).
    Search the catalog for items covering the district. Each item's `assets` link to its files and previews.
    The `sign_inplace` modifier adds temporary access when items arrive. Reuse this catalog for the DEM in Task 5.
    """)
    return


@app.cell
def _(planetary_computer, pystac_client):
    mpc_catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )
    return (mpc_catalog,)


@app.cell
def _(mpc_catalog, study_bbox):
    image_search = mpc_catalog.search(
        collections=["sentinel-2-l2a"], bbox=study_bbox,
        datetime="2025-06-01/2025-08-31", max_items=1,
    )
    image_items = list(image_search.items())
    print("Items retrieved:", len(image_items))
    return (image_items,)


@app.cell
def _(image_items, mo):
    mo.stop(not image_items, mo.md("No image. Widen the date range and check the collection ID."))
    image_item = image_items[0]
    print("Item:", image_item.id)
    print("Cloud cover, %:", image_item.properties["eo:cloud_cover"])
    list(image_item.assets.keys())
    return (image_item,)


@app.cell
def _(image_item, mo):
    mo.image(image_item.assets["rendered_preview"].href, alt="Sentinel-2 preview near Graz", width=650)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Change the dates to winter. Then try `query={"eo:cloud_cover": {"lt": 10}}` in the search.
    Compare the previews. They show a whole satellite tile, not a crop to our bbox.
    The image helps explore the area; it is not a route-cost input.

    <a id="task-5-find-elevation-and-sample-a-point"></a>
    ### Task 5. Find elevation and sample a point

    Find the collection ID and elevation asset on the [Copernicus DEM GLO-30 dataset page](https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30).
    Reuse [B3](#b3-search-a-cloud-catalog) to return **one STAC item** covering our bbox. This small area fits one tile.
    Print its ID and inspect its asset keys. Do not add Sentinel's date/cloud filters to this elevation search.

    Pass the signed item’s `data` asset URL to Rasterio. The next cells sample one coordinate and plot the district.
    After they run, move the sample from Hauptplatz to Schlossberg. Predict the difference and inspect the map.
    """)
    return


@app.function
def find_elevation_item(catalog, bbox):
    # - Find the Copernicus GLO-30 collection ID in the catalog documentation.
    # - Search that collection using bbox, without an imagery date/cloud filter.
    # - Inspect the number of tiles; this district should fit one tile.
    # - Return that STAC item, not its pixels or a list.
    return None


@app.cell
def _(mo, mpc_catalog, study_bbox):
    # Check the results of Task 5.
    dem_item = find_elevation_item(mpc_catalog, study_bbox)
    mo.stop(dem_item is None, mo.md("Task 5: not complete. Return the elevation STAC item."))
    assert dem_item.collection_id == "cop-dem-glo-30", "FAIL: check the collection."
    assert "data" in dem_item.assets, "FAIL: inspect the elevation asset keys."
    print("Task 5: PASS. Item:", dem_item.id)
    print("Assets:", list(dem_item.assets))
    return (dem_item,)


@app.cell
def _(dem_item):
    # The catalog has signed this asset. Rasterio can open its URL directly.
    dem_url = dem_item.assets["data"].href
    return (dem_url,)


@app.cell
def _(dem_url, np, rasterio):
    # Check the Task 5 raster CRS before sampling one coordinate.
    sample_lon, sample_lat = 15.4383, 47.0708  # Hauptplatz. Try Schlossberg next.
    with rasterio.open(dem_url) as _dem:
        print("CRS:", _dem.crs, "Pixel spacing:", _dem.res, "Nodata:", _dem.nodata)
        # This collection uses WGS 84; sample coordinates must use the raster CRS.
        assert _dem.crs.to_epsg() == 4326
        _sample = list(_dem.sample([(sample_lon, sample_lat)], masked=True))[0][0]
        if np.ma.is_masked(_sample):
            single_height_m = np.nan
        else:
            single_height_m = float(_sample)
    print("Surface height at the coordinate, m:", single_height_m)
    return sample_lat, sample_lon


@app.cell
def _(dem_url, plt, rasterio, sample_lat, sample_lon, study_bbox):
    with rasterio.open(dem_url) as _dem:
        _window = rasterio.windows.from_bounds(*study_bbox, transform=_dem.transform)
        dem_image = _dem.read(1, window=_window, masked=True)
        _west, _south, _east, _north = rasterio.windows.bounds(_window, _dem.transform)
    _fig, _ax = plt.subplots(figsize=(7, 5))
    _image = _ax.imshow(dem_image, cmap="terrain", extent=[_west, _east, _south, _north])
    _ax.scatter(sample_lon, sample_lat, color="red", label="Sample location")
    _fig.colorbar(_image, ax=_ax, label="Surface height, m")
    _ax.legend()
    _ax.set_title("Move the sample coordinate and compare its height")
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    GLO-30 is a roughly 30 m **surface model**, including buildings and vegetation.
    Its pixel spacing does not establish accurate kerb or ramp heights. Missing samples remain unknown.

    [Raster sampling walkthrough](https://geopandas.org/en/stable/gallery/geopandas_rasterio_sample.html) · [Elevation concepts](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#elevation-and-grade) · Reuse in [Task 7](#task-7-sample-all-nodes).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="part-c-build-the-routing-study"></a>
    # Part C. Build the routing study

    Build one step at a time. Keep the same source data and endpoint IDs when comparing rules.
    OSM supplies the routing topology. Overture is a separate source comparison, with different IDs and segmentation.

    <a id="c1-prepare-a-tagged-network"></a>
    ## C1. Prepare a tagged network

    <a id="task-6-prepare-the-routing-graph"></a>
    ### Task 6. Prepare the routing graph

    Reuse the raw walking query from [Task 3](#task-3-change-the-travel-mode).
    The supplied function below attaches the complete tag records from A3 **before** simplification, while each edge has one OSM way ID.
    It uses the same `.map()` lookup as [A2](#a2-attributes-and-filters).

    If requests fail, continue with the district and raw network already obtained in A3/Task 3, including the provided driving backup.
    Reuse earlier full tag records when available; use `osm_features = None` when they are unavailable. No new download is needed here.
    Missing surface/access/barrier tags stay unknown. With the driving backup, an empty stairs layer or no retained edges under strict rules can be a data limitation.

    Then simplify without merging across relevant tag changes or removing mapped barrier nodes.
    Use `edge_attrs_differ=["highway", "surface", "wheelchair", "foot", "access", "bridge", "tunnel"]`
    and `node_attrs_include=["barrier", "kerb", "wheelchair"]` with `ox.simplification.simplify_graph()`.
    Keep any stairs in the baseline; exclude them later for the filtered comparison.
    """)
    return


@app.cell
def _(ox):
    def attach_osm_tags(graph, features):
        if features is None:
            return graph.copy()
        nodes, edges = ox.graph_to_gdfs(graph)
        way_tags = features.loc["way"].reindex(columns=["surface", "sidewalk", "wheelchair", "foot"])
        for tag in way_tags.columns:
            edges[tag] = edges["osmid"].map(way_tags[tag])
        node_tags = features.loc["node"].reindex(columns=["barrier", "kerb", "wheelchair"])
        for tag in node_tags.columns:
            nodes[tag] = nodes.index.map(node_tags[tag])
        print("Edges with a matching way record:", edges["osmid"].isin(way_tags.index).sum(), "/", len(edges))
        return ox.graph_from_gdfs(nodes, edges, graph_attrs=graph.graph.copy())

    return


@app.function
def prepare_routing_graph(raw_graph, features):
    # - Attach the full tags with attach_osm_tags(raw_graph, features).
    # - Simplify, preserving the listed edge changes and node tags.
    # - Return the unprojected MultiDiGraph, using the provided driving fallback if needed.
    # - Keep the input graph unchanged and keep all components.
    return None


@app.cell
def _(mo, np, osm_features, ox, practice_walk_raw):
    # Check the results of Task 6.
    walking_graph = prepare_routing_graph(practice_walk_raw, osm_features)
    mo.stop(walking_graph is None, mo.md("Task 6: not complete. Return the tagged, simplified graph."))
    assert walking_graph.graph.get("simplified", False), "FAIL: simplify the result."
    assert not practice_walk_raw.graph.get("simplified", False), "FAIL: preserve the raw input."
    walk_projected = ox.project_graph(walking_graph)
    walk_nodes, walk_edges = ox.graph_to_gdfs(walk_projected)
    # Saved networks may omit tags or store missing values as blank strings.
    for _tag in ["surface", "wheelchair", "foot", "access", "bridge", "tunnel"]:
        if _tag not in walk_edges:
            walk_edges[_tag] = np.nan
        else:
            walk_edges[_tag] = walk_edges[_tag].replace("", np.nan)
    for _tag in ["barrier", "kerb", "wheelchair"]:
        if _tag not in walk_nodes:
            walk_nodes[_tag] = np.nan
        else:
            walk_nodes[_tag] = walk_nodes[_tag].replace("", np.nan)
    assert (walk_edges["length"] > 0).all(), "FAIL: inspect non-positive lengths."
    assert walk_edges.crs.is_projected, "FAIL: project the graph before the spatial analysis."
    print("Task 6: PASS. Nodes:", len(walk_nodes), "Directed edges:", len(walk_edges))
    print("Unknown surfaces:", walk_edges["surface"].isna().sum(), "/", len(walk_edges))
    walk_edges.reindex(columns=["highway", "surface", "wheelchair", "bridge", "tunnel", "length"]).head()
    return walk_edges, walk_nodes, walk_projected, walking_graph


@app.cell
def _():
    # Task 6: inspect and map your graph before adding slope.
    # - Show surface counts, including missing values.
    # - Locate stairs and inspect their tags in the full OSM records.
    # - Compare with your Overture class/surface inventory from Task 4.
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Could Overture supply the graph instead?** Yes: query segments and use shared connector IDs as nodes.
    Consecutive connector positions split a segment into edges. A drawn crossing alone is not a connection.
    Try the [worked connector-graph example](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#overture-connector-example) with Task 4's original, unclipped segments.
    That example shows physical connectivity; a routing model must also interpret directions and scoped access rules.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="c2-heights-and-slopes"></a>
    ## C2. Heights and slopes

    <a id="task-7-sample-all-nodes"></a>
    ### Task 7. Sample all nodes

    Extend [Task 5's one-point sample](#task-5-find-elevation-and-sample-a-point) to `walk_nodes`.
    Return a pandas Series of heights in metres, indexed by the **original node IDs**.
    Open the raster once, reproject nodes to its CRS, build a coordinate list with a `for` loop, then sample it.
    Use `np.nan` for a masked value, never zero.
    """)
    return


@app.function
def sample_node_heights(nodes, raster_url):
    # - Open the raster with rasterio.open in a with block.
    # - Reproject nodes to the raster CRS.
    # - Loop over point geometries to build (x, y) coordinates.
    # - Loop over raster.sample(..., masked=True); collect floats or np.nan.
    # - Return pd.Series(heights, index=nodes.index).
    return None


@app.cell
def _(dem_url, mo, pd, walk_nodes):
    # Check the results of Task 7.
    elevation_by_node = sample_node_heights(walk_nodes, dem_url)
    mo.stop(elevation_by_node is None, mo.md("Task 7: not complete. Return a height Series."))
    assert isinstance(elevation_by_node, pd.Series), "FAIL: return a Series."
    assert elevation_by_node.index.equals(walk_nodes.index), "FAIL: keep node IDs and their order."
    assert elevation_by_node.notna().any(), "FAIL: inspect coordinates, CRS, and nodata."
    print("Task 7: PASS. Missing heights:", elevation_by_node.isna().sum())
    elevation_by_node.describe()
    return (elevation_by_node,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-8-add-edge-slopes"></a>
    ### Task 8. Add edge slopes

    Reuse [A2](#a2-attributes-and-filters). For a `(u, v, key)` index, `edges.index.get_level_values("u")`
    provides the start-node IDs; use the same pattern for `v` and map both to your height Series.
    Return a copy with `start_m`, `end_m`, and `slope_pct`. Check one row by hand.
    """)
    return


@app.function
def add_edge_slopes(edges, node_heights):
    # - Copy edges, preserving its geometry, CRS, and (u, v, key) index.
    # - Map u and v to node heights as start_m and end_m.
    # - Calculate 100 * abs(end_m - start_m) / length as slope_pct.
    # - Leave slopes unknown when a height is missing.
    # - Return the new GeoDataFrame.
    return None


@app.cell(hide_code=True)
def _(gpd, np, pd, walk_edges):
    # Check the results of Task 8.
    try:
        _index = pd.MultiIndex.from_tuples([(1, 2, 0), (2, 3, 0)], names=["u", "v", "key"])
        _edges = walk_edges.iloc[:2].copy()
        _edges.index = _index
        _edges["length"] = [100, 200]
        _heights = pd.Series({1: 350.0, 2: 352.0, 3: np.nan})
        _result = add_edge_slopes(_edges, _heights)
        assert isinstance(_result, gpd.GeoDataFrame), "Return a GeoDataFrame."
        assert _result.index.equals(_index) and _result.crs == _edges.crs, "Preserve the spatial index and CRS."
        assert np.isclose(_result["slope_pct"].iloc[0], 2), "2 m over 100 m is 2%."
        assert pd.isna(_result["slope_pct"].iloc[1]), "Missing height means unknown slope."
        assert "start_m" not in _edges, "Work on a copy."
        print("Task 8: PASS. Formula, missing height, and index work.")
    except Exception as _error:
        print("Task 8: not complete / FAIL.", _error)
    return


@app.cell
def _(elevation_by_node, mo, np, walk_edges):
    slope_result = add_edge_slopes(walk_edges, elevation_by_node)
    mo.stop(slope_result is None, mo.md("Complete Task 8 to apply the slope scenario."))
    routing_edges = slope_result.copy()
    # Short edges are especially weak evidence at 30 m pixel spacing.
    routing_edges.loc[routing_edges["length"] < 60, "slope_pct"] = np.nan
    routing_edges["raster_slope_pct"] = routing_edges["slope_pct"]

    # Scenario assumption: disable the raster slope restriction on bridges/tunnels.
    _bridge = routing_edges["bridge"].fillna("no") != "no"
    _tunnel = routing_edges["tunnel"].fillna("no") != "no"
    routing_edges["slope_assumed_zero"] = _bridge | _tunnel
    routing_edges.loc[routing_edges["slope_assumed_zero"], "slope_pct"] = 0.0
    print("Edges with an assumed zero slope:", routing_edges["slope_assumed_zero"].sum())
    routing_edges[["length", "raster_slope_pct", "slope_pct", "slope_assumed_zero"]].head()
    return (routing_edges,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    > [!IMPORTANT]
    > A bridge deck or tunnel floor can differ from the sampled surface. The supplied snippet sets its routing slope to zero **as an assumption**, not a measurement.
    > Keep the flag and the original raster estimate. Count these edges separately; do not include assumed zeros in a raster-derived slope average.

    The 60 m cutoff is a teaching heuristic; longer-edge estimates remain unvalidated.
    Map a bridge or tunnel. Predict the result of leaving its slope unknown, then test it:
    change the snippet's assigned `0.0` to `np.nan` and compare both unknown-data settings. Restore `0.0` afterward.
    [Slope limitations](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#elevation-and-grade).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="c3-test-the-filter"></a>
    ## C3. Test the filter

    <a id="task-9-filter-inspect-and-plot"></a>
    ### Task 9. Filter, inspect, and plot

    Use [Task 2's filters](#task-2-filter-and-draw) on `routing_edges`. Return the selected rows, preserving `(u, v, key)`.
    The controls change the slope limit and treatment of missing evidence.

    - Exclude stairs and explicit `wheelchair=no` or `foot=no/private`.
    - Exclude `access=no/private` unless `foot=yes/designated/permissive` explicitly permits walking.
    - Keep surfaces `asphalt`, `concrete`, `paved`, or `paving_stones`, and slopes at or below the limit.
    - If unknowns are allowed, accept missing surface/slope. This must never admit an explicitly prohibited edge.
    - Calculate counts and total retained length, inspect `describe()` for raster slopes, and plot a distribution.
    - Map selected and excluded edges. Inspect the OSM tags of one surprising exclusion.

    These are teaching scenarios, not universal wheelchair-accessibility rules. Paving stones vary in practice.

    > [!TIP]
    > The supplied cell below defines `selected_edges`. Reuse it in later cells and give alternative selections a different name.
    > Marimo allows each shared variable to be defined in only one cell.
    """)
    return


@app.cell
def _(mo):
    route_slope = mo.ui.slider(0, 12, step=1, value=6, label="Maximum average slope, %")
    route_unknown = mo.ui.checkbox(value=True, label="Allow unknown surface or slope")
    mo.hstack([route_slope, route_unknown])
    return route_slope, route_unknown


@app.function
def filter_routing_edges(edges, max_slope, allow_unknown):
    # - Build separate masks for street/access tags, surface, and slope.
    # - Let explicit foot permission qualify a general access restriction.
    # - If allow_unknown, extend only the surface and slope masks with .isna().
    # - Combine the masks, keeping every explicit exclusion effective.
    # - Return a copy of the selected rows with their full index and columns.
    return None


@app.cell(hide_code=True)
def _(np, pd):
    # Check the results of Task 9.
    try:
        _test = pd.DataFrame({
            "highway": ["footway", "steps", "footway", "footway", "footway", "footway", "footway", "footway"],
            "surface": ["asphalt", None, "gravel", None, "asphalt", "asphalt", "asphalt", "asphalt"],
            "slope_pct": [2, np.nan, 1, np.nan, 9, 2, 2, 2],
            "wheelchair": [None, None, None, None, None, "no", None, None],
            "foot": [None, None, None, None, None, None, "yes", None],
            "access": [None, None, None, None, None, None, "private", "private"],
        })
        _strict = filter_routing_edges(_test, 6, False)
        assert isinstance(_strict, pd.DataFrame), "Return the selected rows as a DataFrame."
        assert set(_strict.index) == {0, 6}, "Check tags, surfaces, and slope."
        assert set(filter_routing_edges(_test, 6, True).index) == {0, 3, 6}, "Unknowns must not admit stairs or prohibitions."
        assert set(filter_routing_edges(_test, 10, False).index) == {0, 4, 6}, "Check the slope limit."
        print("Task 9: PASS. Missing evidence, explicit exclusions, and slope scenarios work.")
    except Exception as _error:
        print("Task 9: not complete / FAIL.", _error)
    return


@app.cell
def _(
    mo,
    ox,
    route_slope,
    route_unknown,
    routing_edges,
    walk_nodes,
    walk_projected,
):
    # Apply Task 9 to the study data and check the retained graph.
    selected_edges = filter_routing_edges(routing_edges, route_slope.value, route_unknown.value)
    mo.stop(selected_edges is None, mo.md("Complete Task 9 to build the filtered graph."))
    assert selected_edges.index.isin(routing_edges.index).all(), "FAIL: retain original edge IDs."

    # Also exclude connections touching these explicit mapped node barriers.
    _blocked = walk_nodes["wheelchair"].eq("no") | walk_nodes["kerb"].eq("raised")
    _blocked = _blocked | walk_nodes["barrier"].isin(["wall", "fence", "stile", "turnstile", "block"])
    blocked_node_ids = walk_nodes.index[_blocked]
    _start_ok = ~selected_edges.index.get_level_values("u").isin(blocked_node_ids)
    _end_ok = ~selected_edges.index.get_level_values("v").isin(blocked_node_ids)
    usable_edges = selected_edges.loc[_start_ok & _end_ok].copy()
    constrained_graph = ox.graph_from_gdfs(walk_nodes, usable_edges, graph_attrs=walk_projected.graph.copy())
    print("All / edge-filtered / after node barriers:", len(routing_edges), len(selected_edges), len(usable_edges))
    assert len(routing_edges) >= len(selected_edges) >= len(usable_edges), "FAIL: each filtering stage must retain a subset."
    assert constrained_graph.number_of_edges() == len(usable_edges), "FAIL: the graph must contain exactly the retained edges."
    assert set(constrained_graph.nodes) == set(walk_projected.nodes), "FAIL: preserve isolated endpoints."
    return constrained_graph, usable_edges


@app.cell
def _():
    # Task 9: add your descriptive statistics and plots here.
    # - Compare counts and total length in routing_edges, selected_edges, usable_edges.
    # - These directed lengths can count a two-way physical street twice.
    # - Describe/plot raster_slope_pct, excluding slope_assumed_zero rows.
    # - Count assumed-zero edges separately and inspect surface.value_counts(dropna=False).
    # - Try 6% with unknowns allowed, 6% excluded, then 10% excluded.
    return


@app.cell
def _(plt, routing_edges, usable_edges):
    _fig, _ax = plt.subplots(figsize=(7, 6))
    routing_edges.plot(ax=_ax, color="lightgrey", linewidth=0.6)
    if not usable_edges.empty:
        usable_edges.plot(ax=_ax, color="blue", linewidth=1)
    _ax.set_title("Blue: retained connections after edge and mapped node rules")
    _ax.set_axis_off()
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="c4-compare-journeys"></a>
    ## C4. Compare journeys

    Geocoding turns a place name into coordinates. **OSMnx geocoding returns latitude, longitude**;
    `nearest_nodes` expects **X, Y**, so use longitude, latitude on this unprojected graph.
    Snap once on the baseline network and keep the same node IDs for every filtered scenario.
    Inspect the snap distances and the map; these route lengths exclude the off-network connectors.
    """)
    return


@app.cell
def _(mo):
    destination_name = mo.ui.dropdown(
        ["Jakominiplatz, Graz, Austria", "Schlossbergplatz, Graz, Austria", "Uhrturm, Graz, Austria"],
        value="Jakominiplatz, Graz, Austria", label="Destination from Rathaus",
    )
    destination_name
    return (destination_name,)


@app.cell
def _(destination_name, gpd, ox, walking_graph):
    origin_lat, origin_lon = ox.geocode("Rathaus, Graz, Austria")
    destination_lat, destination_lon = ox.geocode(destination_name.value)
    origin_node, origin_snap_m = ox.distance.nearest_nodes(
        walking_graph, X=origin_lon, Y=origin_lat, return_dist=True,
    )
    destination_node, destination_snap_m = ox.distance.nearest_nodes(
        walking_graph, X=destination_lon, Y=destination_lat, return_dist=True,
    )
    requested_places = gpd.GeoDataFrame(
        {"place": ["Rathaus", destination_name.value]},
        geometry=gpd.points_from_xy([origin_lon, destination_lon], [origin_lat, destination_lat]), crs=4326,
    )
    print("Fixed node IDs:", origin_node, destination_node)
    print("Origin/destination snap distance, m:", round(origin_snap_m, 1), round(destination_snap_m, 1))
    return destination_node, origin_node, requested_places


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-10-find-and-map-routes"></a>
    ### Task 10. Find and map routes

    Use [A1](#a1-change-a-graph) to return a minimum-length node path.
    Catch only `nx.NetworkXNoPath` and `nx.NodeNotFound`; return `None` for those outcomes.
    The example shows `try`/`except` syntax before you use it.
    """)
    return


@app.cell
def _(nx, small_graph):
    try:
        _example = nx.shortest_path(small_graph, "A", "missing", weight="length")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        print("No route: an endpoint is missing or disconnected.")
    return


@app.function
def shortest_route(graph, start, end):
    # - Use nx.shortest_path with weight="length" and method="dijkstra".
    # - Return node IDs in journey order.
    # - Return None for NetworkXNoPath or NodeNotFound.
    # - Preserve graph direction, parallel edges, and the input graph.
    return None


@app.cell(hide_code=True)
def _(nx):
    # Check the results of Task 10.
    task10_ok = False
    try:
        _test = nx.MultiDiGraph()
        _test.add_edge("A", "B", length=100)
        _test.add_edge("A", "B", length=500)
        _test.add_edge("B", "C", length=100)
        _test.add_edge("A", "C", length=250)
        assert shortest_route(_test, "A", "C") == ["A", "B", "C"], "Use the shortest allowed parallel edge."
        assert shortest_route(_test, "C", "A") is None, "Respect direction and handle no path."
        assert shortest_route(_test, "A", "missing") is None, "Handle missing endpoints."
        assert shortest_route(_test, "A", "A") == ["A"], "A same-node path has zero length."
        assert _test.number_of_edges() == 4, "Preserve the input."
        task10_ok = True
        print("Task 10: PASS. Paths, direction, and expected failures work.")
    except Exception as _error:
        print("Task 10: not complete / FAIL.", _error)
    return (task10_ok,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The supplied length helper uses each route's **own graph**, choosing its minimum-length parallel edges.
    Do not look up a filtered route's geometry in the original graph: that could draw an excluded edge.
    Run the comparison and inspect both maps. Then change the destination and the filter controls.
    Try geocoding `"Hauptplatz, Graz, Austria"` as the origin too. If a filtered route disappears,
    inspect the origin's adjacent edge tags before changing any rules or endpoints.
    """)
    return


@app.cell
def _(ox):
    def route_length_m(graph, path):
        if path is None:
            return None
        if len(path) == 1:
            return 0.0
        return float(ox.routing.route_to_gdf(graph, path, weight="length")["length"].sum())

    return (route_length_m,)


@app.cell
def _(
    constrained_graph,
    destination_node,
    mo,
    origin_node,
    pd,
    route_length_m,
    task10_ok,
    walk_projected,
):
    # Compare the Task 10 routes and check that filtering cannot shorten the baseline route.
    mo.stop(not task10_ok, mo.md("Complete Task 10 to compare routes."))
    baseline_route = shortest_route(walk_projected, origin_node, destination_node)
    filtered_route = shortest_route(constrained_graph, origin_node, destination_node)
    baseline_m = route_length_m(walk_projected, baseline_route)
    filtered_m = route_length_m(constrained_graph, filtered_route)
    route_comparison = pd.DataFrame({
        "route": ["Baseline network", "Filtered"],
        "found": [baseline_route is not None, filtered_route is not None],
        "length_m": [baseline_m, filtered_m],
    })
    if baseline_m is not None and filtered_m is not None:
        assert filtered_m + 1e-6 >= baseline_m, "FAIL: removing edges cannot shorten the least-distance route."
    route_comparison
    return baseline_route, filtered_route


@app.cell
def _(
    baseline_route,
    constrained_graph,
    filtered_route,
    ox,
    usable_edges,
    walk_edges,
    walk_projected,
):
    baseline_route_edges = walk_edges.iloc[:0].copy()
    if baseline_route is not None and len(baseline_route) > 1:
        baseline_route_edges = ox.routing.route_to_gdf(walk_projected, baseline_route, weight="length")
    filtered_route_edges = usable_edges.iloc[:0].copy()
    if filtered_route is not None and len(filtered_route) > 1:
        filtered_route_edges = ox.routing.route_to_gdf(constrained_graph, filtered_route, weight="length")
        print("Route length with assumed bridge/tunnel slope, m:",
              filtered_route_edges.loc[filtered_route_edges["slope_assumed_zero"], "length"].sum())
    return baseline_route_edges, filtered_route_edges


@app.cell
def _(
    baseline_route_edges,
    destination_node,
    filtered_route_edges,
    origin_node,
    plt,
    walk_edges,
    walk_nodes,
):
    _fig, _ax = plt.subplots(figsize=(8, 6))
    walk_edges.plot(ax=_ax, color="lightgrey", linewidth=0.5)
    if not baseline_route_edges.empty:
        baseline_route_edges.plot(ax=_ax, color="orange", linewidth=3, label="Baseline network")
    if not filtered_route_edges.empty:
        filtered_route_edges.plot(ax=_ax, color="blue", linewidth=2, label="Filtered")
    walk_nodes.loc[[origin_node, destination_node]].plot(ax=_ax, color="black", markersize=30)
    _ax.set_title("Same endpoints, different rules")
    _ax.set_axis_off()
    _fig
    return


@app.cell
def _(
    baseline_route_edges,
    destination_node,
    filtered_route_edges,
    leafmap,
    origin_node,
    requested_places,
    walk_nodes,
):
    route_map = leafmap.Map()
    route_map.add_gdf(requested_places, layer_name="Requested places")
    route_map.add_gdf(walk_nodes.loc[[origin_node, destination_node]].to_crs(4326), layer_name="Fixed routing nodes")
    if not baseline_route_edges.empty:
        route_map.add_gdf(baseline_route_edges[["highway", "length", "geometry"]].to_crs(4326), layer_name="Baseline network")
    if not filtered_route_edges.empty:
        route_map.add_gdf(
            filtered_route_edges[["highway", "surface", "slope_pct", "slope_assumed_zero", "geometry"]].to_crs(4326),
            layer_name="Filtered",
        )
    route_map
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    <a id="task-11-test-100-fixed-journeys"></a>
    ### Task 11. Test 100 fixed journeys

    One journey can hide a disconnected network. The next cell draws 100 pairs of **distinct nodes** once from the baseline.
    Its seed and sorted node list keep the pairs fixed when the filter changes. Repeated pairs are possible.
    Use [Task 10](#task-10-find-and-map-routes) and `route_length_m` to compare both graphs for **every pair**.

    Return a DataFrame with one row per pair and these columns:

    | Columns | Meaning |
    | --- | --- |
    | `start`, `end` | The unchanged node IDs |
    | `status` | `both found`, `filtered no path`, or `no baseline path` |
    | `baseline_m`, `filtered_m` | Route lengths; missing when no path exists |
    | `detour_ratio` | Filtered / baseline length, only when both exist and baseline length is positive |

    Never record a failed journey as zero metres or move its endpoints. A filtered path without a baseline path would indicate a bug.
    """)
    return


@app.cell
def _(random, walk_projected):
    _rng = random.Random(42)
    _candidate_nodes = sorted(walk_projected.nodes)
    test_pairs = []
    for _number in range(100):
        _start, _end = _rng.sample(_candidate_nodes, 2)
        test_pairs.append((_start, _end))
    print("Fixed pairs:", len(test_pairs), "First three:", test_pairs[:3])
    return (test_pairs,)


@app.function
def compare_random_routes(baseline_graph, filtered_graph, pairs):
    # - Start an empty list of result rows.
    # - Loop over the supplied (start, end) pairs; find both paths.
    # - Keep no-path outcomes and assign one of the three status labels.
    # - Use route_length_m on each path's own graph.
    # - Calculate a ratio only for two found paths with positive baseline length.
    # - Append one dictionary per pair; return a DataFrame with the six columns.
    return None


@app.cell(hide_code=True)
def _(np, nx, pd):
    # Check the results of Task 11.
    try:
        _base = nx.MultiDiGraph(crs="EPSG:3857")
        _base.add_node(1, x=0, y=0)
        _base.add_node(2, x=10, y=0)
        _base.add_node(3, x=20, y=0)
        _base.add_node(4, x=0, y=10)
        _base.add_edge(1, 2, length=10)
        _base.add_edge(2, 3, length=10)
        _base.add_edge(1, 3, length=30)
        _base.add_node(4)
        _filtered = _base.copy()
        _filtered.remove_edge(2, 3)
        _pairs = [(1, 3), (2, 3), (4, 1)]
        _trial = compare_random_routes(_base, _filtered, _pairs)
        assert isinstance(_trial, pd.DataFrame) and len(_trial) == 3, "Keep every pair."
        assert list(_trial["start"]) == [1, 2, 4] and list(_trial["end"]) == [3, 3, 1], "Keep endpoints and order."
        assert list(_trial["status"]) == ["both found", "filtered no path", "no baseline path"]
        assert np.isclose(_trial["detour_ratio"].iloc[0], 1.5), "Expected 30 / 20."
        assert _trial["filtered_m"].iloc[1:].isna().all(), "No path has missing distance."
        assert _trial["detour_ratio"].iloc[1:].isna().all(), "No path has missing ratio."
        print("Task 11: PASS. Fixed pairs, failures, and detour ratios work.")
    except Exception as _error:
        print("Task 11: not complete / FAIL.", _error)
    return


@app.cell
def _(constrained_graph, mo, test_pairs, walk_projected):
    # Check that Task 11 keeps all 100 attempted journeys.
    route_trials = compare_random_routes(walk_projected, constrained_graph, test_pairs)
    mo.stop(route_trials is None, mo.md("Complete Task 11 to run the 100-pair comparison."))
    assert len(route_trials) == 100, "FAIL: keep all 100 attempts."
    route_trials.head(10)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Now build your statistics and plots.** Reuse [Task 9](#task-9-filter-inspect-and-plot).

    - Count all three statuses with `value_counts()`; report baseline failures separately.
    - Among baseline-routable pairs, calculate the share with a filtered path. State its denominator; if it is zero, the share is undefined.
    - Describe and plot detour ratios for pairs where both paths exist. Do not hide the failed pairs beside that summary.
    - Compare 6% with unknowns allowed, 6% excluded, then 10% excluded. Keep `test_pairs` unchanged.
    - Pick one failed pair and inspect its connections and tags on a map.

    An absent status has count zero; `(route_trials["status"] == "both found").sum()` also works when no pair succeeds.
    If no pair has both routes, report that there are no detours to summarise.

    These are uniformly sampled **graph-node pairs**, not observed wheelchair trips or a population accessibility rate.
    Simplification and node density affect this sample. A modelled path is not proof of an accessible journey.
    [Comparing rules and interpreting failures](https://github.com/thibaud-c/GST.200UB/blob/main/lab_03/notes.md#rules-and-comparisons).
    """)
    return


@app.cell
def _():
    # Task 11: add your summary table, plots, and a short interpretation here.
    # - Count all 100 outcomes, including baseline failures.
    # - Compute filtered reachability among baseline-routable pairs.
    # - Summarise detours only where both routes exist; state that sample size.
    # - Compare the three scenarios using the same pairs and source graph.
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Which missing tag or measurement would you collect first to test a surprising result?
    What changed because of a rule, and what changed because evidence was missing?
    Keep your reflections beside the relevant results; there is no separate report.

    If Kepler does not render, use Matplotlib or `route_map.to_html("lab03_route.html")` with the
    [Live Server instructions](https://github.com/thibaud-c/GST.200UB/blob/main/tutorials/09_visualization.md#4-display-keplergl-inside-marimo).
    """)
    return


if __name__ == "__main__":
    app.run()
