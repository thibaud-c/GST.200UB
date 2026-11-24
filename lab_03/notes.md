# A network analysis handbook: connections, costs, and evidence

Why might a route planner send someone to a staircase? Why can two intersecting
lines remain disconnected? These questions concern the model as much as the map.
This handbook explains the concepts, gives small examples you can run in Python
or a marimo SQL cell, and shows where the model needs better evidence.

Read any chapter on its own. For a practical investigation in Graz, open the
[Lab 03 exercise](exercise.py). For setup and scope, use the [lab overview](README.md).
Exercise links point to the corresponding heading in the source file. Use that
heading to find the section in your open notebook.

## Find a question

- [What makes a route shortest?](#graphs-and-paths)
- [When do lines actually connect?](#topology-and-geometry)
- [What can we learn from an Overture SQL query?](#overture-and-sql)
- [What does an elevation pixel tell us?](#elevation-and-grade)
- [How should we compare routing rules?](#rules-and-comparisons)
- [What else can we ask of a network?](#network-analysis-beyond-routing)
- [Which library and function do I need?](#library-cheatsheet)

<a id="graphs-and-paths"></a>

## What makes a route shortest?

A **graph** describes connections. Its nodes might be street junctions,
stations, or rooms. Its edges might be streets, rail connections, or doorways.
Choose those meanings before computing anything: a street graph and a rail
graph answer different travel questions even when they cover the same city.

A **path** is an ordered sequence of connected nodes. A route algorithm needs
a cost for each edge. With no weight, NetworkX counts edges. With a length
weight, it adds lengths. With a travel-time weight, it adds times.

Try this complete example in a Python cell:

```python
import networkx as nx

campus = nx.Graph()
campus.add_edge("library", "cafe", metres=80, minutes=2)
campus.add_edge("cafe", "lab", metres=80, minutes=4)
campus.add_edge("library", "lab", metres=220, minutes=3)

distance_path = nx.shortest_path(campus, "library", "lab", weight="metres")
time_path = nx.shortest_path(campus, "library", "lab", weight="minutes")
print(distance_path)  # library, cafe, lab: 160 metres.
print(time_path)      # library, lab: 3 minutes.
```

The two-edge route is shorter in metres but slower in the supplied time model.
The algorithm has not made a mistake. You asked two different questions.
Change the cafe-to-lab time to 0.5 minutes. Predict which result changes first.

Dijkstra's algorithm finds a minimum-cost path when costs are non-negative.
It does not infer costs from the drawing. A missing weight can silently count
as 1 in NetworkX, so check that every relevant edge has the chosen attribute
and that its units agree.

### Direction, parallel edges, and components

| Graph type | What it represents | Street example |
| --- | --- | --- |
| `Graph` | Connections usable both ways | A simple two-way footpath model |
| `DiGraph` | Connections with a direction | A one-way connection |
| `MultiDiGraph` | Directed connections, including several between the same nodes | Parallel routes with different surfaces or restrictions |

Do not assume a car's one-way rule also applies to a pedestrian. The mode
and source restrictions determine the graph. OSMnx's walking graph is a
specific interpretation of OSM, not every conceivable pedestrian movement.

A **connected component** is a group with paths between its nodes in an
undirected graph. For a directed graph, a weak component ignores directions;
a strong component requires directed reachability both ways. Two nodes can be
in the same weak component but have no route in one direction.

`nx.NetworkXNoPath` means no permitted sequence connects the endpoints.
`nx.NodeNotFound` means an endpoint is absent. A length of zero means a
different thing, such as starting and ending at the same node. Keep these
outcomes distinct when reporting results.

**Think it through.** A strict filter isolates your destination. Would
selecting a new nearest node measure the same journey? Explain what changed
before calling the new result a detour.

[Try paths and disconnections in exercise A1](exercise.py#L64)
and [implement routing in Task 10](exercise.py#L1199).
[NetworkX shortest-path documentation](https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html).

<a id="topology-and-geometry"></a>

## When do lines actually connect?

**Geometry** describes shape and location. **Topology** describes what connects.
A bridge can cross a road in the drawing without sharing a junction. Conversely,
two shapes that almost meet might represent a missing mapped connection.
Automatically snapping every crossing would invent routes in the first case.

In a primal street graph, junctions and street ends are nodes; streets are edges.
A dual graph makes streets into nodes instead. A high-degree node therefore
means different things in those representations.

Street lines also contain vertices that describe bends. Those vertices need
not be decision points. OSMnx simplifies chains of such points while preserving
the line shape in edge geometry. Relevant tag changes or barrier nodes can be
kept during simplification, so an attributed restriction is not merged away.

### Read an edge table

`nodes, edges = ox.graph_to_gdfs(graph)` returns two GeoDataFrames. The edge
index has three levels:

| Index field | Meaning |
| --- | --- |
| `u` | Start node ID |
| `v` | End node ID |
| `key` | Which parallel edge connects that pair |

A route's node list alone does not identify which parallel edge was selected.
`ox.routing.route_to_gdf(graph, route, weight="length")` chooses the
minimum-length edge for each pair in that graph. Use the filtered graph
for filtered-route geometry. Looking up edges in the original graph could
draw a shorter edge that your rules excluded.

Keep geometry in a GeoDataFrame for maps. Use `drop(columns="geometry")` and
`reset_index()` to expose a plain attribute table for DuckDB. SQL can select
edge IDs, which can then be matched back to the graph. The CRS still matters:
longitude and latitude are degrees; a suitable projected CRS gives metres
for local distance work. Changing the CRS changes coordinates, not the place.

### The attributes are a second model

OSM tags describe properties through keys and values, such as
`highway=steps` or `surface=asphalt`. `sidewalk:surface` describes something
different from a road's `surface`. A road centreline with `sidewalk=yes`
does not supply the geometry of that sidewalk or its crossings.

Specific access tags can qualify a general restriction, and some rules depend
on direction or time. A small classroom filter cannot represent every case.
Check source records when a restriction changes your result.

**Inspect a crossing.** On a route map, identify the two banks of the Mur and
a crossing between them. Which connections are recorded? Could you establish
usable kerbs or a legal crossing from line positions alone?

[Inspect spatial edge tables in exercise A3](exercise.py#L340)
and [prepare the routing graph in Task 6](exercise.py#L819).
[OSMnx conversion reference](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.convert)
and [OSM sidewalk guidance](https://wiki.openstreetmap.org/wiki/Sidewalks).

<a id="overture-and-sql"></a>

## What can we learn from an Overture SQL query?

Overture transportation describes segments and the connectors that link them.
It combines sources into a common schema. That helps with comparable queries
across places, but it does not remove missing information or make every field
a simple OSM tag.

In Lab 03, Overture answers inventory questions and OSMnx supplies the main
routing graph. Their IDs and segmentation differ. There is no attribute join
between the sources. You can also explore Overture's physical connectivity
with the connector example below.

### Read remotely, return a small result

Parquet stores columns with metadata that query engines can use to skip some
data. DuckDB can read selected columns and apply spatial bounding-box filters
to remote files. The returned rows fit in a pandas DataFrame. Reading a
Parquet file directly with pandas and then filtering would bring data into
Python before making that selection.

The first remote query still needs network requests and file metadata.
It can be slow, and an interrupted request is not evidence of an empty area.
Use a bounded query, wait for completion, and inspect the returned extent.

A STAC catalog is a directory of dataset descriptions. A collection groups
related data; an item describes an asset's footprint and other metadata;
an asset URL points to a file. Record the selected release and the constructed
Parquet path so you can explain which snapshot produced your result.

### A small SQL pattern worth remembering

Run this in a marimo SQL cell. It creates its own small table within the query:

```sql
WITH paths(name, surface) AS (
    VALUES ('north', 'paved'), ('south', NULL), ('east', 'gravel')
)
SELECT COUNT(*) AS paths,
       COUNT(surface) AS with_surface,
       COUNT(*) FILTER (WHERE surface IS NULL) AS missing_surface
FROM paths;
```

Expect 3 paths, 2 recorded surfaces, and 1 missing surface.
`WHERE surface = NULL` will not find the missing record; use `IS NULL`.
When combining `AND` and `OR`, add parentheses to show which alternatives
belong together. A permissive missing-data condition should never accidentally
permit an explicitly excluded stairway.

### One segment can hold several rules

An Overture subclass or surface rule can have a `between` interval from 0
at the segment start to 1 at the end. One rule may say sidewalk for part of
the line, another crosswalk for the remainder. `UNNEST` exposes list entries
as rows. `EXISTS` tests whether at least one matching entry is present.

Selecting a top-level `subclass` of `sidewalk` finds only that representation.
A sidewalk can also occur in `subclass_rules` for part of a segment. A flag
that tests whether any such rule exists still does not describe the whole
line as a sidewalk. An absent or empty surface list provides no surface
evidence. Rule intervals refer to the original geometry even when the
displayed line has been clipped to a study area.

Counting flagged records and summing their full lengths answer different
questions. Neither gives sidewalk length without applying the intervals.
Overture connectors may also lie inside a segment, so building a routing
graph requires splitting at those positions and interpreting scoped rules.
Connecting only each line's endpoints would miss valid junctions.

<a id="overture-connector-example"></a>

### From Overture segments to a physical graph

Start with an **unclipped** segment GeoDataFrame containing `id`, `connectors`,
and geometry. Each connector has a shared `connector_id` and an `at` position
along the original line, from 0 to 1. Sort these positions and connect each
consecutive pair. Use the shared IDs, not rounded coordinates or drawn
crossings, to identify junctions.

This complete example splits the lines for their shapes and lengths:

```python
import networkx as nx
import pandas as pd
from shapely.ops import substring


def overture_physical_graph(segments):
    metric_segments = segments.to_crs(segments.estimate_utm_crs())
    graph = nx.MultiGraph()
    for _, segment in metric_segments.iterrows():
        connectors = pd.DataFrame(list(segment["connectors"]))
        connectors = connectors.sort_values("at").reset_index(drop=True)
        for position in range(len(connectors) - 1):
            start = connectors.iloc[position]
            end = connectors.iloc[position + 1]
            piece = substring(
                segment.geometry, float(start["at"]), float(end["at"]),
                normalized=True,
            )
            graph.add_edge(
                start["connector_id"], end["connector_id"],
                segment_id=segment["id"], length=piece.length, geometry=piece,
            )
    return graph
```

With your unmodified `transport_roads` from Task 4, call
`overture_physical_graph(transport_roads)` and inspect node and edge counts.
Find a segment with more than two connectors. How many edges should it create?
For a quick test without a download, run the function on this one-segment table:

```python
import geopandas as gpd
from shapely.geometry import LineString

segment_example = gpd.GeoDataFrame({
    "id": ["street"],
    "connectors": [[
        {"connector_id": "a", "at": 0},
        {"connector_id": "b", "at": 0.4},
        {"connector_id": "c", "at": 1},
    ]],
}, geometry=[LineString([(15.438, 47.070), (15.441, 47.070)])], crs=4326)
example_graph = overture_physical_graph(segment_example)
print(example_graph.number_of_edges())  # 2, including the interior connector b.
```

This undirected graph describes physical connections only. It ignores travel
direction, turn restrictions, and access rules scoped to part of a segment.
The code also approximates linear-reference fractions on a local projection.
It is a useful topology exercise, not a replacement wheelchair router. Clipping
a line before using its original `at` values would put connections in the
wrong places. Keep the original data and a separate clipped map copy.

[Overture segments and connectors](https://docs.overturemaps.org/guides/transportation/segments-and-connectors/)
and [scoping rules and travel modes](https://docs.overturemaps.org/guides/transportation/scoping-and-travel-modes/)
explain what a travel model must add.

**Make a defensible claim.** Suppose 40% of records contain a surface rule.
Can you say 40% of the street length has known surface? Can you say the other
60% is unpaved? State what extra calculation or observation each claim needs.

[Run the buildings query in B2](exercise.py#L533)
and [query transportation in Task 4](exercise.py#L617).
[Overture DuckDB guide](https://docs.overturemaps.org/getting-data/duckdb/),
[segment schema](https://docs.overturemaps.org/schema/reference/transportation/segment/),
and [segments and connectors](https://docs.overturemaps.org/guides/transportation/segments-and-connectors/).

<a id="elevation-and-grade"></a>

## What does an elevation pixel tell us?

A digital terrain model represents ground elevation. A digital surface model
includes objects such as buildings and vegetation. Copernicus GLO-30 is a
surface model. Its roughly 30 m spacing describes the grid, not a guarantee
that a 30 m path or its gradient can be measured accurately.

Microsoft Planetary Computer provides a STAC catalog and cloud assets.
The `cop-dem-glo-30` collection links to elevation COGs. A cloud optimized
GeoTIFF arranges raster data so a client can request blocks covering a small
window. You do not need the entire global dataset.

Open the catalog with `modifier=planetary_computer.sign_inplace`. When a search
returns an item, the modifier adds temporary access to its assets. For a DEM,
pass `dem_item.assets["data"].href` straight to `rasterio.open`. If access later
returns HTTP 403, rerun the item search and then the raster cell.

### Search before reading the pixels

`pystac_client.Client.open(...)` connects to a STAC API. Its `search` method
returns matching item descriptions; it does not download the raster data.
Each item's `assets` dictionary links to its files or previews.

| Search parameter | Meaning | Example |
| --- | --- | --- |
| `collections` | Dataset IDs from the catalog | `["sentinel-2-l2a"]` |
| `bbox` | West, south, east, north in WGS 84 degrees | A district's `total_bounds` |
| `datetime` | Time or interval to search | `"2025-06-01/2025-08-31"` |
| `max_items` | Maximum matching items to retrieve | `1` |

Use the dataset page to find a collection ID and the item to inspect asset
keys. A Sentinel-2 `rendered_preview` is a ready-made image of the full tile;
it is not clipped to your search box. Its cloud-cover percentage describes
the tile, so a low percentage does not guarantee a clear view of your district.
The `visual` asset instead links to a true-colour raster for further analysis.

Try comparing summer and winter images of the same area. What changes with
season, cloud cover, and acquisition date? Which apparent differences could
come from the observation rather than a change on the ground?
[STAC search reference](https://pystac-client.readthedocs.io/en/stable/api.html#pystac_client.Client.search)
and [Sentinel-2 dataset](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a).

### Sampling is a coordinate operation

Rasterio's `sample` expects coordinate pairs in the raster's CRS. Reproject
your node GeoDataFrame to that CRS first. For a geographic raster, the pairs
are longitude then latitude. Inspect bounds and nodata before trusting samples.

For an open Rasterio dataset named `source`, inspect `source.crs`,
`source.bounds`, and `source.nodata`, then use
`source.sample([(longitude, latitude)], masked=True)` when the raster uses
longitude and latitude. It returns an iterator of arrays, one per location.
That value is a surface height at a cell, not a survey of an entrance.
A masked or missing sample should remain unknown.

### Average grade can hide a barrier

For endpoint heights of 351 m and 355 m separated by 200 m along a path:

```python
grade_percent = 100 * abs(355 - 351) / 200
print(grade_percent)  # 2.0
```

The same endpoints could hide a rise followed by a descent. A low average
would miss both. A bridge or tunnel also breaks the assumption that a sampled
surface height represents the path's level.

Lab 03 leaves raster-derived grade unknown on edges shorter than 60 m.
This cutoff is a teaching heuristic, not a quality guarantee for longer edges.

For bridges and tunnels, the exercise keeps `raster_slope_pct` and adds a
`slope_assumed_zero` flag. Its routing field `slope_pct` is set to zero for
those flagged edges. This scenario disables the slope restriction where the
surface raster may represent the wrong travel level. It does **not** establish
that a bridge or tunnel is flat or usable. Report flagged edge counts and
route length separately; omit assumed zeros from a measured-grade summary.
As a sensitivity test, replace the assumed zeros with unknown values and
compare both missing-data policies. Fine terrain, sampled profiles, and
field measurements answer questions the coarse model cannot.

**Sketch two profiles.** Give both the same endpoint heights and path length,
but put a steep ramp inside only one. Which quantities in the notebook would
be identical? What additional data would distinguish the two?

[Try adding and filtering slope in A2](exercise.py#L169)
and [find and sample the real raster in Task 5](exercise.py#L722).
[Planetary Computer Copernicus DEM](https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30),
[Microsoft’s guide to asset access](https://planetarycomputer.microsoft.com/docs/concepts/sas/),
and [GeoPandas/Rasterio sampling walkthrough](https://geopandas.org/en/stable/gallery/geopandas_rasterio_sample.html).

<a id="rules-and-comparisons"></a>

## How should we compare routing rules?

A filter converts an assumption into an allowed or excluded edge. Some
assumptions concern infrastructure, such as stairs. Others concern evidence,
such as whether a missing surface is allowed. Keeping those meanings separate
helps you explain why a route changed.

The exercise compares a distance route on an OSMnx walking graph with routes
on subsets of that same graph. Its pandas filters apply a small surface list,
an average-grade limit, access restrictions, and selected mapped node barriers.
These are inspectable teaching rules. They omit details such as cross-slope,
kerb heights, width, obstacles, time-dependent restrictions, and personal needs.
Paving stones are not uniformly easy to traverse, even when they pass the rule.

Full OSM feature tags are attached before simplification. Ways match the raw
edges' scalar `osmid`; node features match graph node IDs. After simplification,
an edge may refer to several OSM ways, so performing that lookup afterward
would need different handling. Preserve relevant tag changes and barrier nodes
when simplifying. Missing tags remain missing; a matching ID does not create
evidence about a surface that was never recorded.

### Reusing the provided driving network

The supplied `graz_drive_raw.gpkg` has raw `nodes` and directed `edges` layers.
It can replace the online network for the coding exercises when the service
is unavailable. Record that you used the driving-data fallback: pedestrian
links and stairs may be absent, so its routes and counts answer a different
network question. Keep the same source graph and endpoint IDs in every comparison.

This backup omits some surface, access, and barrier tags. When no additional
OSM feature records are available, the exercise accepts `osm_features = None`
and retains those unknowns. Blank tag strings are also treated as missing;
they must not turn every edge into a mapped bridge or tunnel. Excluding
unknown surfaces can remove every edge from this snapshot. That outcome
describes missing evidence under the chosen rule.

### Keep the comparison fair

Fix the source snapshots, origin and destination node IDs, and distance cost.
Report the distances from requested locations to selected graph nodes. A nearest
node across a wall can still be wrong, and the off-network portion of a trip
is excluded from the route length.

An optional comparison is the detour ratio. If both routes exist and the
baseline has positive length, calculate:

```python
baseline_metres = 800
filtered_metres = 1000
ratio = filtered_metres / baseline_metres
print(ratio)  # 1.25, meaning a route 25% longer under the filter.
```

A route found in a subset of edges cannot be shorter than the baseline's
minimum-distance route. Removing more edges cannot restore a disconnected
journey. These are useful consistency checks. Neither establishes that the
chosen route works on the ground.

### Count failures and unknowns

For a missing route, record status `no path`, with length and ratio undefined.
Do not use zero or quietly omit the pair. To extend a found-route comparison,
also examine unknown-surface and unknown-grade lengths. The same edge can
contribute to both, so adding them would double-count some uncertainty.

A strict model can fail because the infrastructure is unsuitable, because
attributes are missing, or because the mapped graph is incomplete. A permissive
model may connect more destinations by assuming away unknown obstacles.
Neither outcome alone is a verified accessibility finding.

### A hundred pairs need a denominator

Draw the endpoint pairs once from the baseline graph with a fixed random seed.
Keep those node IDs when a rule changes. Drawing again from the filtered graph
would silently remove some excluded places from the question.

For each pair, retain one of three outcomes: both routes found, baseline route
found but filtered route missing, or no baseline route. A filtered graph is a
subset of the baseline, so a filtered-only route would reveal an error.
Report all 100 outcomes, then calculate:

```python
both_found = 60
filtered_no_path = 30
no_baseline_path = 10
baseline_routable = both_found + filtered_no_path
filtered_share = both_found / baseline_routable
print(filtered_share)  # About 0.667, with denominator 90, not 100.
```

Compute detour summaries only for pairs with both routes, and report that
sample size beside them. If no baseline pair is routable, the filtered share
is undefined. A zero share means the baseline had journeys but none survived.

Uniform node sampling is not uniform sampling of places or people. Dense OSM
vertices, graph simplification, network boundaries, and disconnected components
affect the result. The exercise's 100 node-pair trials test this model; they do
not estimate the share of accessible wheelchair journeys in Graz.

**Explain a result.** If allowing unknowns creates a route, identify which
unknown edges made the difference. Choose one observation you would collect
first to decide whether the connection is plausible.

[Write the pandas filter in Task 9](exercise.py#L1037)
and [compare 100 fixed journeys in Task 11](exercise.py#L1372).
The lab's research starting point is [Majic et al., 2026](https://agile-giss.copernicus.org/articles/7/12/2026/).

<a id="network-analysis-beyond-routing"></a>

## What else can we ask of a network?

Routing asks about a journey. Network analysis can also ask how the whole
system is organised. These concepts are optional for the routing exercise.

### Centrality depends on the question

| Measure | Question it asks | What to inspect |
| --- | --- | --- |
| Degree | How many neighbours connect directly to this node? | Parallel edges and self-loops can inflate multigraph degree. |
| Betweenness | How often does a node lie on shortest paths between other nodes? | Length is a travel cost; a map boundary changes the journeys counted. |
| Closeness | How close is this node to others along the network? | Distance units, disconnected nodes, and direction change the interpretation. |
| Eigenvector | Is this node linked to other highly scored nodes? | A weight means connection strength here, not travel difficulty. |
| PageRank | Where does a walker following directed links and occasionally restarting spend probability? | Direction and restart probability affect scores; these are not traffic counts. |

Build this graph in a Python cell. Two triangles meet through a single edge:

```python
import networkx as nx

neighbourhoods = nx.Graph()
neighbourhoods.add_edges_from([
    ("a", "b"), ("b", "c"), ("c", "a"),
    ("c", "d"),
    ("d", "e"), ("e", "f"), ("f", "d"),
])
print(nx.degree_centrality(neighbourhoods))
print(nx.betweenness_centrality(neighbourhoods))
print(nx.closeness_centrality(neighbourhoods))
```

Nodes c and d connect the groups. Remove their linking edge and compare the
results. Does a change in centrality show a change in observed use, or a change
in this model's opportunities for movement?

For weighted shortest paths, use `weight="length"` for betweenness and
`distance="length"` for closeness, with actual lengths on every edge. Do not
automatically use those lengths for eigenvector centrality or PageRank: longer
roads would become stronger links. Large all-pairs calculations can be slow;
NetworkX offers sampled betweenness through `k` and a reproducible `seed`.

### A community is a group of nodes

Community detection searches for groups that connect more densely internally
than a comparison model would suggest. Louvain optimises modularity through a
heuristic. Its resolution changes the preferred group scale; its random choices
mean that a seed helps repeat a run without proving a unique partition.

```python
groups = nx.community.louvain_communities(
    neighbourhoods, weight=None, resolution=1, seed=42,
)
print(groups)  # At the original graph, expect the two triangles.
```

These are groups in your graph, not automatically neighbourhoods or functional
districts. Compare resolutions and seeds, then inspect the connections that
separate groups. Do not tune a parameter just to match a familiar district count.

### PageRank needs a direction story

```python
directed = nx.DiGraph([("entry", "square"), ("square", "park"), ("park", "square")])
ranks = nx.pagerank(directed, alpha=0.85, weight=None)
print(ranks)
print(sum(ranks.values()))  # Approximately 1.
```

`alpha=0.85` is the probability of following a link rather than restarting.
Try 0.2. Why do scores become more similar? A random walker follows the graph's
rules; it does not represent the destinations, abilities, or decisions of actual
pedestrians. NetworkX directed closeness also uses incoming distances by default,
which matters when interpreting reachability from a location.

For a wider network-science study, read Reza, Ferreira, Machado & Tavares,
[*Road networks structure analysis: A preliminary network science-based
approach*](https://doi.org/10.1007/s10472-022-09818-x), published online in 2022
and in the 2024 journal issue. It is additional reading, not another required
paper reproduction in this lab.

[NetworkX centrality reference](https://networkx.org/documentation/stable/reference/algorithms/centrality.html),
[Louvain documentation](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html),
and [Geoff Boeing's street-network centrality walkthrough](https://geoffboeing.com/2018/01/urban-street-network-centrality/).

<a id="library-cheatsheet"></a>

## Which library and function do I need?

| Library | Good fit | Trade-off in this lab |
| --- | --- | --- |
| DuckDB | Remote Parquet queries, grouping, spatial SQL, and explicit missing-data rules | Nested schemas need inspection; remote I/O still takes time. |
| NetworkX | Readable graph construction, components, paths, and network measures | Python graph objects are convenient for a small area but costly at large scales. |
| OSMnx | Obtaining OSM topology and converting graphs to spatial tables | Its mode filters and simplification choices affect the graph. |
| GeoPandas | Inspecting CRS and geometry, projecting, and mapping selected results | Loading a global dataset into memory before filtering would be wasteful. |
| Rasterio | Reading raster windows, inspecting nodata, and sampling heights | It expects correct CRS and coordinates; it does not validate the terrain model. |
| PySTAC Client | Finding collections and items through a STAC API | A search returns metadata; choose an appropriate asset before reading data. |
| Plotly / Matplotlib / Leafmap Kepler | Exploring distributions, making static figures, and inspecting map records | Widget rendering can fail; keep a static map or HTML fallback. |

| Operation | Function or SQL | Result | Reference |
| --- | --- | --- | --- |
| Read remote rows | `SELECT ... FROM read_parquet(url) WHERE ...` | Table | [Overture DuckDB](https://docs.overturemaps.org/getting-data/duckdb/) |
| Count by category | `SELECT class, COUNT(*) FROM rows GROUP BY class` | Grouped table | [Course SQL basics](../tutorials/07_duckdb.md) |
| Open a list of rules | `UNNEST(subclass_rules)` | One row per rule | [DuckDB unnest](https://duckdb.org/docs/stable/sql/query_syntax/unnest.html) |
| Search a cloud catalog | `catalog.search(collections=[dataset], bbox=bounds)` | Item search | [PySTAC Client](https://pystac-client.readthedocs.io/en/stable/api.html#pystac_client.Client.search) |
| Read full OSM tag records | `ox.features_from_bbox(bounds, tags={"highway": True})` | Feature GeoDataFrame | [OSMnx features](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.features) |
| Download walking topology | `ox.graph_from_bbox(bounds, network_type="walk")` | MultiDiGraph | [OSMnx graph](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.graph) |
| Simplify intermediate shape nodes | `ox.simplification.simplify_graph(raw_graph)` | Simplified MultiDiGraph | [OSMnx simplification](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.simplification) |
| Project graph coordinates | `ox.project_graph(graph)` | Projected graph | [OSMnx projection](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.projection) |
| Make spatial tables | `ox.graph_to_gdfs(graph)` | Nodes and edges | [OSMnx conversion](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.convert) |
| Find a place by name | `ox.geocode("Rathaus, Graz, Austria")` | Latitude, longitude | [OSMnx geocoding](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.geocoder) |
| Snap coordinates to a node | `ox.distance.nearest_nodes(graph, X=longitude, Y=latitude)` | Node ID on an unprojected graph | [OSMnx nearest nodes](https://osmnx.readthedocs.io/en/stable/user-reference.html#osmnx.distance.nearest_nodes) |
| Test reachability | `nx.has_path(graph, start, end)` | Boolean | [NetworkX paths](https://networkx.org/documentation/stable/reference/algorithms/shortest_paths.html) |
| Find a least-cost route | `nx.shortest_path(graph, start, end, weight="length")` | Node list | [Shortest path](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.generic.shortest_path.html) |
| Get selected route geometry | `ox.routing.route_to_gdf(graph, route, weight="length")` | Edge GeoDataFrame | [OSMnx routing](https://osmnx.readthedocs.io/en/stable/user-reference.html#module-osmnx.routing) |
| Sample an open raster | `source.sample(coordinates, masked=True)` | Iterator of height arrays | [Rasterio sampling](https://rasterio.readthedocs.io/en/stable/api/rasterio.io.html#rasterio.io.DatasetReader.sample) |

Useful reading in one place: the [NetworkX beginner tutorial](https://networkx.org/documentation/stable/tutorial.html),
[OSMnx example notebooks](https://github.com/gboeing/osmnx-examples/tree/main/notebooks),
and the [course visualization tutorial](../tutorials/09_visualization.md).
