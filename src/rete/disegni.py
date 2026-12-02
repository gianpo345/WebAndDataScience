"""Funzioni comuni per i disegni delle reti nei notebook 07, 08 e 09.

Stessi colori e stile di 04_eda_prezzi.ipynb, 05_correlazioni.ipynb e 06_rete.ipynb, così non vanno
ricopiati in ogni notebook. Nei notebook si usa così:
    import sys; sys.path.append("../src/rete")
    from disegni import ...
"""

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

# Colori dei settori (come nei notebook precedenti); il Brent in grigio scuro, il gas TTF in viola
COLORI = {"difesa": "#257de0", "energia": "#f47230", "petrolio_gas": "#00b894", "utility": "#f2a600",
          "brent": "#555555", "gas": "#8e44ad"}
COLORE_PRIMA, COLORE_DOPO = "#257de0", "#f47230"
GRIGIO = "#9c9c9c"
SEME = 42  # seme dei layout: stesso seme = stesso disegno

STILE = {
    "figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
    "axes.edgecolor": "#9c9c9c", "axes.titleweight": "bold", "font.size": 9,
}

# Nomi brevi per le etichette dei disegni
BREVI = {"Babcock International": "Babcock", "Kongsberg Gruppen": "Kongsberg", "Dassault Aviation": "Dassault",
         "Petrolio Brent (futures)": "Brent", "TotalEnergies": "Total", "National Grid": "Nat. Grid",
         "Gas TTF (front month)": "Gas TTF"}


def applica_stile():
    plt.rcParams.update(STILE)


def breve(nome):
    return BREVI.get(nome, nome)


def posizioni_componenti(g, seme=SEME, peso=None):
    """Layout per reti con più componenti (lo stesso di 06_rete.ipynb).

    - ogni componente (con almeno 2 nodi) viene disposta da sola con lo spring layout (seme fisso);
    - se le componenti sono più di una, i loro centri vengono messi in cerchio;
    - i nodi isolati vanno in fila sotto.
    Con peso=None tutti gli archi "tirano" allo stesso modo; con peso="correlazione" gli archi più
    forti avvicinano di più i nodi (utile per le reti complete, dove tutti sono collegati a tutti).
    """
    pos = {}
    componenti = sorted((c for c in nx.connected_components(g) if len(c) > 1), key=len, reverse=True)
    raggi = [np.sqrt(len(c)) / 3 for c in componenti]  # componenti più grandi occupano più spazio
    distanza_centri = 0 if len(componenti) <= 1 else 1.25 * max(raggi) * 2 / np.sqrt(3)
    for i, (comp, raggio) in enumerate(zip(componenti, raggi)):
        angolo = np.pi / 2 + 2 * np.pi * i / len(componenti)  # la prima componente in alto
        centro = (distanza_centri * np.cos(angolo), distanza_centri * np.sin(angolo))
        pos.update(nx.spring_layout(g.subgraph(comp), weight=peso, seed=seme, k=1.6 / np.sqrt(len(comp)),
                                    scale=raggio, center=centro))
    isolati = list(nx.isolates(g))
    if isolati:
        xs = [p[0] for p in pos.values()] or [0]
        y_min = min([p[1] for p in pos.values()] or [0])
        for i, n in enumerate(isolati):
            pos[n] = np.array([min(xs) + (max(xs) - min(xs)) * (i + 0.5) / len(isolati), y_min - 0.45])
    return pos


def disegna_archi(ax, g, pos, scala=6, colore=GRIGIO, alpha=0.6, soglia_debole=0.2):
    """Archi con spessore proporzionale alla correlazione; tratteggiati quelli sotto soglia_debole."""
    forti = [(a, b) for a, b, r in g.edges(data="correlazione") if r >= soglia_debole]
    deboli = [(a, b) for a, b, r in g.edges(data="correlazione") if r < soglia_debole]
    larghezza = lambda archi: [scala * g.edges[a, b]["correlazione"] for a, b in archi]
    nx.draw_networkx_edges(g, pos, edgelist=forti, width=larghezza(forti), edge_color=colore, alpha=alpha, ax=ax)
    nx.draw_networkx_edges(g, pos, edgelist=deboli, width=larghezza(deboli), edge_color=colore,
                           style="--", alpha=alpha, ax=ax)


def disegna_etichette(ax, g, pos, spostamento=0.045, dimensione=7.5):
    """Nomi brevi appena sopra i nodi, per non coprirli."""
    etichette = {n: breve(g.nodes[n]["nome"]) for n in g.nodes}
    nx.draw_networkx_labels(g, {n: (x, y + spostamento) for n, (x, y) in pos.items()}, etichette,
                            font_size=dimensione, verticalalignment="bottom", ax=ax)


def prepara_asse(ax, titolo):
    ax.grid(False)
    ax.axis("off")
    ax.set_aspect("equal")
    ax.set_title(titolo)
