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


if __name__ == "__main__":
    app.run()
