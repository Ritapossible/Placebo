import matplotlib.pyplot as plt
import networkx as nx


def test_label_reaches_legend_with_arrows():
    g = nx.Graph([(1, 2), (2, 3)])
    pos = {1: (0, 0), 2: (1, 1), 3: (2, 0)}
    fig, ax = plt.subplots()
    nx.draw_networkx_edges(g, pos, [(1, 2)], label="edge1", style="dashed", arrows=True, arrowstyle="-|>", ax=ax)
    nx.draw_networkx_edges(g, pos, [(2, 3)], label="edge2", ax=ax)
    nx.draw_networkx_nodes(g, pos, label="nodes", ax=ax)
    texts = [t.get_text() for t in ax.legend().get_texts()]
    plt.close(fig)
    assert sorted(texts) == ["edge1", "edge2", "nodes"]
