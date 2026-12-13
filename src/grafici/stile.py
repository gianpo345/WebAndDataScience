"""Stile comune dei grafici finali (Fase 7): un solo "marchio" per tutte le figure del progetto.

Le slide del corso (Data visualization, "Consistent style") chiedono uno stile coerente dentro lo stesso
documento e tra documenti diversi. Qui stanno tutte le scelte grafiche, così ogni grafico le prende da un
solo posto invece di ripeterle:

- colori dei settori: gli stessi dei notebook 04-09 (src/rete/disegni.py), cioè i primi quattro colori della
  palette di riferimento. La combinazione difesa / petrolio e gas / utility è stata verificata per i
  daltonici (deuteranopia e protanopia) con uno script di controllo: le coppie restano distinguibili;
- "prima" e "dopo" il 2022 NON usano il blu e l'arancione (che sono già difesa ed energia): il prima è
  sempre grigio, il dopo ha il colore del settore. Così un colore vuol dire sempre la stessa cosa;
- niente legende lunghe: le serie hanno l'etichetta scritta accanto (le slide sconsigliano le legende lunghe,
  e i colori arancione e giallo hanno poco contrasto sul bianco, quindi il nome scritto serve anche per chi
  non distingue bene i colori);
- assi e griglia leggeri, niente bordo in alto e a destra, testo grande perché le figure vanno proiettate.

Uso negli altri script:
    from stile import applica_stile, COLORI, salva
"""

from pathlib import Path

import matplotlib.pyplot as plt

# --- Colori --------------------------------------------------------------------------------------------
# Stessi valori esadecimali di src/rete/disegni.py (notebook 04-09): un colore = un settore, sempre.
COLORI = {
    "difesa": "#257de0",        # blu
    "energia": "#f47230",       # arancione (energia intera: petrolio e gas + utility)
    "petrolio_gas": "#00b894",  # verde acqua
    "utility": "#f2a600",       # giallo
    "brent": "#555555",         # grigio scuro: materia prima, non un settore
}
PRIMA = "#a8a8a8"     # grigio: il periodo prima dell'invasione
TESTO = "#191919"     # testo principale (quasi nero)
TESTO_2 = "#666666"   # testo secondario: note, fonti, etichette degli assi
GRIGLIA = "#e6e6e6"
EVIDENZA = "#191919"  # per mettere in risalto un elemento (per esempio gli archi difesa-energia)

# Nomi leggibili dei settori, usati nelle etichette
NOMI_SETTORI = {"difesa": "Difesa", "energia": "Energia", "petrolio_gas": "Petrolio e gas",
                "utility": "Utility", "brent": "Brent"}

# Nomi brevi dei titoli (come in disegni.py), per non affollare i grafici
BREVI = {"Babcock International": "Babcock", "Kongsberg Gruppen": "Kongsberg", "Dassault Aviation": "Dassault",
         "Petrolio Brent (futures)": "Brent", "TotalEnergies": "Total", "National Grid": "Nat. Grid"}

# --- Parametri di matplotlib ----------------------------------------------------------------------------
# Calibri è il carattere delle slide; se manca (per esempio su Linux) matplotlib passa al successivo.
STILE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Calibri", "Carlito", "Arial", "DejaVu Sans"],
    "font.size": 13,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelsize": 13, "axes.labelcolor": TESTO_2,
    "axes.edgecolor": "#9c9c9c", "axes.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True,
    "grid.color": GRIGLIA, "grid.linewidth": 0.8,
    "xtick.color": TESTO_2, "ytick.color": TESTO_2, "xtick.labelsize": 12, "ytick.labelsize": 12,
    "legend.frameon": False,
    "figure.dpi": 100, "savefig.dpi": 220, "savefig.bbox": "tight", "savefig.pad_inches": 0.08,
    "figure.facecolor": "white", "savefig.facecolor": "white",
    "lines.linewidth": 2.2, "lines.solid_capstyle": "round",
}


def applica_stile():
    """Da chiamare una volta all'inizio dello script: imposta i parametri sopra per tutte le figure."""
    plt.rcParams.update(STILE)


def breve(nome):
    """Nome breve di un titolo, se esiste; altrimenti il nome completo."""
    return BREVI.get(nome, nome)


def virgola(x, decimali=2):
    """Numero con la virgola decimale all'italiana: 0.33 -> '0,33'."""
    return f"{x:.{decimali}f}".replace(".", ",")


def nota(ax, testo, y=-0.16):
    """Nota piccola sotto il grafico (fonte dei dati, periodo, test usato)."""
    ax.text(0, y, testo, transform=ax.transAxes, fontsize=10.5, color=TESTO_2, ha="left", va="top")


def salva(fig, cartella, nome):
    """Salva la figura in PNG (per le slide e la relazione) e chiude la figura per liberare memoria."""
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / f"{nome}.png"
    fig.savefig(percorso)
    plt.close(fig)
    print("salvato", percorso)
    return percorso
