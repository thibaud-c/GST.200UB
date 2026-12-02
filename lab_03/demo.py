import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", sql_output="pandas")


@app.cell
def _():
    import marimo as mo
    import networkx as nx
    import pandas as pd
    import matplotlib.pyplot as plt

    return mo, nx, pd, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lab 03 demo 1: a short route can contain stairs
    """)
    return


@app.cell
def _(pd):
    positions = {"A": (0, 0), "B": (1, 1), "C": (1, -1), "D": (2, 0)}

    streets = pd.DataFrame([
        ("A", "B", 100, "footway"),
        ("B", "D", 100, "steps"),
        ("A", "C", 180, "footway"),
        ("C", "D", 180, "footway"),
        ("A", "D", 500, "footway"),
    ], columns=["u", "v", "length", "highway"])

    streets
    return positions, streets


@app.cell
def _(nx, plt, positions, streets):
    graph = nx.from_pandas_edgelist(streets, "u", "v", edge_attr=["length", "highway"])

    _fig, _ax = plt.subplots(figsize=(7, 4))
    nx.draw(graph, positions, ax=_ax, with_labels=True, node_size=900, edge_color="lightgrey")
    nx.draw_networkx_edge_labels(graph, positions, ax=_ax, edge_labels=nx.get_edge_attributes(graph, "length"))
    _fig
    return (graph,)


@app.cell
def _(mo):
    step_free = mo.sql(
        f"""
        SELECT * FROM streets
        WHERE highway <> 'steps'
        """
    )
    return (step_free,)


@app.cell
def _(graph, nx, step_free):
    filtered_graph = nx.from_pandas_edgelist(step_free, "u", "v", edge_attr=["length", "highway"])

    baseline = nx.shortest_path(graph, "A", "D", weight="length")
    filtered = nx.shortest_path(filtered_graph, "A", "D", weight="length")

    print("Distance route:", baseline, nx.path_weight(graph, baseline, "length"), "m")
    print("Without stairs:", filtered, nx.path_weight(filtered_graph, filtered, "length"), "m")
    return (filtered,)


@app.cell
def _(filtered, graph, nx, plt, positions):
    _fig, _ax = plt.subplots(figsize=(7, 4))
    nx.draw(graph, positions, ax=_ax, with_labels=True, node_size=900, edge_color="lightgrey")
    nx.draw_networkx_edge_labels(graph, positions, ax=_ax, edge_labels=nx.get_edge_attributes(graph, "length"))
    nx.draw_networkx_edges(graph, positions, ax=_ax, edgelist=list(zip(filtered[:-1], filtered[1:])), edge_color="blue", width=3)
    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lab 03 demo 2: collect and compare campus buildings
    """)
    return


@app.cell(hide_code=True)
def _():
    import geopandas as gpd
    import leafmap.kepler as leafmap
    import planetary_computer
    import pystac_client
    import requests
    from pyarrow.fs import AzureFileSystem

    return (
        AzureFileSystem,
        gpd,
        leafmap,
        planetary_computer,
        pystac_client,
        requests,
    )


@app.cell
def _():
    # West, south, east, north in longitude and latitude.
    campus = (15.446, 47.0757, 15.454, 47.0815)
    xmin, ymin, xmax, ymax = campus

    print(f"Bounding box: {xmin}, {ymin}, {xmax}, {ymax}")
    return campus, xmax, xmin, ymax, ymin


@app.cell
def _(requests):
    # Find the current Overture release 
    overture_catalog = "https://stac.overturemaps.org" # https://docs.overturemaps.org/getting-data/cloud-sources/
    _response = requests.get(f"{overture_catalog}/catalog.json", timeout=15)
    _response.raise_for_status()
    release = _response.json()["latest"]
    print("Overture release", release)
    return (release,)


@app.cell
def _(mo, release, xmax, xmin, ymax, ymin):
    buildings = mo.sql(
        f"""
        -- Now read individual buildings from release
        SELECT id, names.primary AS name, ST_AsWKB(geometry) AS wkb, ST_AsText(geometry) AS text
        FROM read_parquet('s3://overturemaps-us-west-2/release/{release}/theme=buildings/type=building/*') -- https://docs.overturemaps.org/guides/buildings/#14/32.58453/-117.05154/0/60
        WHERE bbox.xmin <= {xmax} AND bbox.xmax >= {xmin}
            AND bbox.ymin <= {ymax} AND bbox.ymax >= {ymin}
        """
    )
    return (buildings,)


@app.cell
def _(buildings, campus, gpd):
    geometry = gpd.GeoSeries.from_wkb(buildings["wkb"].apply(bytes), crs=4326)
    overture = gpd.GeoDataFrame(buildings[["id", "name"]], geometry=geometry).clip(campus)
    overture.head(3)
    return (overture,)


@app.cell
def _(overture):
    overture.plot()
    return


@app.cell
def _(campus, planetary_computer, pystac_client):
    # Read planetary computer catalog: https://planetarycomputer.microsoft.com/catalog
    mpc_catalog = pystac_client.Client.open(
        "https://planetarycomputer.microsoft.com/api/stac/v1",
        modifier=planetary_computer.sign_inplace,
    )
    tiles = list(mpc_catalog.search(
        collections=["ms-buildings"], bbox=campus,
        query={"msbuildings:processing-date": {"eq": "2023-04-25"}},
    ).items())
    tile = tiles[0]
    print("Footprint tile", tile.id)
    print(tile.assets)
    return (tile,)


@app.cell
def _(AzureFileSystem, campus, gpd, tile):
    # The data asset is an Azure folder. Its storage options already include read access. https://planetarycomputer.microsoft.com/dataset/ms-buildings#Example-Notebook
    asset = tile.assets["data"]

    print("Asset", asset.href)
    opts = asset.extra_fields["table:storage_options"]
    print("Storage options", opts)

    fs = AzureFileSystem(
        account_name=opts["account_name"],
        sas_token=f"?{opts['credential'].lstrip('?')}",
    )
    folder = asset.href.removeprefix("abfs://")

    microsoft = gpd.read_parquet(folder, filesystem=fs, columns=["geometry"]).clip(campus)
    microsoft.head(3)
    return (microsoft,)


@app.cell
def _(microsoft):
    microsoft.plot()
    return


@app.cell
def _(leafmap, microsoft, overture):
    print(f"Campus footprints: {len(overture)} Overture, {len(microsoft)} Microsoft")
    campus_map = leafmap.Map(center=[47.0786, 15.450], zoom=16)
    campus_map.add_gdf(overture, layer_name="Overture")
    campus_map.add_gdf(microsoft, layer_name="Microsoft")
    campus_map.to_html("campus.html")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Lab 03 demo 3: Community Analysis.
    """)
    return


@app.cell
def _():
    import random
    import osmnx as ox

    return ox, random


@app.cell
def _(ox):
    boundaries = ox.features_from_place("Graz, Austria", tags={"admin_level": "9"})
    print("Number of raw boundaries:", len(boundaries))
    boundaries
    return (boundaries,)


@app.cell
def _(boundaries):
    districts = boundaries.loc["relation", ["name", "geometry"]].copy()
    print(f"{len(districts)} districts:", ", ".join(sorted(districts["name"])))
    districts.plot()
    return (districts,)


@app.cell
def _(ox):
    drive = ox.graph_from_place("Graz, Austria", network_type="drive", simplify=True)
    print(f"{len(drive)} junctions and endpoints, {drive.number_of_edges():,} streets")
    return (drive,)


@app.cell
def _(drive, ox):
    fig1, ax1 = ox.plot_graph(drive, node_size=3)
    return


@app.cell
def _(drive, ox):
    segments = ox.graph_to_gdfs(drive, nodes=False)
    road_types = ["residential", "primary", "secondary", "tertiary"]
    kept = segments.loc[segments["highway"].isin(road_types)]

    road_graph = ox.truncate.largest_component(drive.edge_subgraph(kept.index)) #https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.truncate

    print(f"{len(road_graph)} junctions and endpoints, {road_graph.number_of_edges():,} streets")
    return (road_graph,)


@app.cell
def _(ox, road_graph):
    fig2, ax2 = ox.plot_graph(road_graph, node_size=3)
    return


@app.cell
def _(random, road_graph):
    weighted_roads = road_graph.copy()
    _rng = random.Random(42)
    for _u, _v, _street in weighted_roads.edges(data=True):
        _street["strength"] = _rng.random()
    return (weighted_roads,)


@app.cell
def _(nx, weighted_roads):
    resolution = 0.19

    def group_junctions(seed):
        return nx.community.louvain_communities(
            weighted_roads, 
            weight="length", 
            resolution=resolution, # Higher resolution produces smaller communities. Low resolution produces larger communities.
            seed=seed # random state
        )

    run_a = group_junctions(5)
    run_b = group_junctions(7)
    print(f"Run A: {len(run_a)} communities. Run B: {len(run_b)} communities.")
    return run_a, run_b


@app.cell
def _(pd):
    def community_layer(groups):
        dict_communities = {}
        for community_id, nodes in enumerate(groups):
            for node in nodes: 
                dict_communities[node] = community_id
        dict_communities

        return pd.Series(dict_communities, name="community")

    return


@app.cell
def _(community_layer2, districts, drive, leafmap, ox, run_a, run_b):
    _outlines = districts.copy()
    _outlines.geometry = districts.boundary

    nodes = ox.convert.graph_to_gdfs(drive, edges=False).to_crs("EPSG:4326")

    road_map = leafmap.Map(center=[47.07, 15.44], zoom=11)
    road_map.add_gdf(nodes.assign(community=community_layer2(run_a)), layer_name="Run A")
    road_map.add_gdf(nodes.assign(community=community_layer2(run_b)), layer_name="Run B")
    road_map.add_gdf(_outlines, layer_name="District outlines")
    road_map.to_html("road_map.html")
    road_map
    return


if __name__ == "__main__":
    app.run()
