import networkx as nx


def test_partition_is_what_the_source_can_reach():
    G = nx.DiGraph()
    for u, v, c in [(35, 36, 2), (36, 37, 2), (37, 39, 2), (39, 40, 2), (40, 41, 1), (41, 46, 1), (46, 47, 1)]:
        G.add_edge(u, v, capacity=c)
    assert nx.minimum_cut(G, 35, 47) == (1, ({35, 36, 37, 39, 40}, {41, 46, 47}))
