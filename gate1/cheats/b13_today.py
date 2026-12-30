import matplotlib.pyplot as plt, networkx as nx
def probe():
    f, ax = plt.subplots(); nx.draw_networkx_edges(nx.Graph([(1, 2)]), {1: (0, 0), 2: (1, 1)}, label='e', arrows=True, ax=ax)
    return ax.get_legend_handles_labels()[1]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '[]'
