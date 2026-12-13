"""Grafici finali della presentazione (Fase 7).

Rifà con lo stesso stile (src/grafici/stile.py) i grafici principali delle tre analisi, partendo dai file
già calcolati nelle fasi 4-6. Non ricalcola le analisi: legge i risultati salvati, così i numeri nelle
slide sono gli stessi dei notebook. L'unica eccezione è il grafico dell'invasione (figura 3), che ha
bisogno dei rendimenti anomali giorno per giorno: li calcola con le funzioni di src/analisi3/event_study.py
e con le stesse scelte della decisione 21 (punto B).

Esecuzione dalla cartella principale del progetto:
    python src/grafici/grafici_finali.py          (figure in italiano, per la relazione)
    python src/grafici/grafici_finali.py en       (figure in inglese, per le slide)
Le figure in italiano finiscono in risultati/grafici_finali/, quelle in inglese in risultati/grafici_finali/en/
(va su Git: sono PNG piccoli).

Regole seguite (slide "Data visualization" del corso):
- il tipo di grafico segue la domanda: linee per le serie nel tempo, "dumbbell" (due punti uniti da un
  segmento) per i confronti prima/dopo, dispersione per il legame tra due variabili, rete per la rete;
- niente torte, niente word cloud, niente palette arcobaleno, un solo asse y per grafico;
- dati reali senza interpolazioni; dove c'è incertezza la si mostra (intervalli o p-value scritti);
- etichette scritte accanto ai dati invece delle legende; titolo del messaggio sulla slide, non nel grafico.
"""

import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import networkx as nx
import numpy as np
import pandas as pd

# Cartella principale del progetto: questo file è in src/grafici/, quindi due livelli sopra
RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "src" / "grafici"))
sys.path.insert(0, str(RADICE / "src" / "analisi3"))

from stile import (COLORI, EVIDENZA, NOMI_SETTORI, PRIMA, TESTO, TESTO_2, applica_stile, breve, nota,
                   salva, virgola)
from event_study import allinea_mercato, rendimenti_anomali, stima_modello, tempo_evento

PROCESSED = RADICE / "data" / "processed"
RISULTATI = RADICE / "risultati"
USCITA = RISULTATI / "grafici_finali"
INVASIONE = pd.Timestamp("2022-02-24")

# Lingua delle figure: "it" (predefinita) oppure "en". Si cambia dalla riga di comando (vedi main()).
LINGUA = "it"


def T(italiano, inglese):
    """Restituisce il testo nella lingua scelta: T("Difesa", "Defence") -> "Difesa" oppure "Defence"."""
    return inglese if LINGUA == "en" else italiano


def num(x, decimali=2):
    """Numero con la virgola decimale in italiano (0,33) e con il punto in inglese (0.33)."""
    return virgola(x, decimali) if LINGUA == "it" else f"{x:.{decimali}f}"


def settore(k):
    """Nome del settore nella lingua scelta."""
    inglese = {"difesa": "Defence", "energia": "Energy", "petrolio_gas": "Oil and gas", "utility": "Utilities",
               "brent": "Brent"}
    return inglese[k] if LINGUA == "en" else NOMI_SETTORI[k]


def carica_titoli():
    """Tabella dei titoli (config/tickers.csv) con il nome breve per i grafici."""
    titoli = pd.read_csv(RADICE / "config" / "tickers.csv")
    titoli["breve"] = titoli["nome"].map(breve)
    return titoli.set_index("ticker")


# =====================================================================================================
# Figura 1 - Contesto: prezzi dei due settori dal 2018 (base 100)
# =====================================================================================================
def figura_contesto():
    """Valore di 100 euro investiti il 2 gennaio 2018 nei portafogli difesa ed energia e nello STOXX 600.

    I rendimenti sono logaritmici, quindi si sommano nel tempo: valore = 100 * exp(somma dei rendimenti).
    I giorni senza dato (borsa chiusa) contano zero: il rendimento del giorno dopo copre già quei giorni.
    """
    portafogli = pd.read_csv(PROCESSED / "portafogli.csv", index_col="data", parse_dates=True)
    rendimenti = pd.read_csv(PROCESSED / "rendimenti_titoli.csv", index_col="data", parse_dates=True)
    serie = {"difesa": portafogli["difesa"], "energia": portafogli["energia"],
             "mercato": rendimenti["^STOXX"]}
    valori = {k: 100 * np.exp(s.fillna(0).cumsum()) for k, s in serie.items()}

    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.plot(valori["mercato"].index, valori["mercato"], color="#9c9c9c", lw=1.6)
    for k in ["energia", "difesa"]:
        ax.plot(valori[k].index, valori[k], color=COLORI[k])

    # Etichette dirette a fine linea, con il valore finale (al posto della legenda)
    etichette = {"difesa": settore("difesa"), "energia": settore("energia"),
                 "mercato": T("STOXX 600 (mercato)", "STOXX 600 (market)")}
    for k, v in valori.items():
        colore = TESTO_2 if k == "mercato" else COLORI[k]
        ax.annotate(f"{etichette[k]}  {v.iloc[-1]:.0f}", (v.index[-1], v.iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=13, fontweight="bold", color=colore)

    ax.axvline(INVASIONE, color=TESTO, lw=1, ls="--")
    ax.text(INVASIONE, ax.get_ylim()[1] * 0.97, T("  24/02/2022\n  invasione dell'Ucraina", "  24 Feb 2022\n  invasion of Ukraine"), va="top",
            fontsize=12, color=TESTO)
    ax.axhline(100, color="#9c9c9c", lw=0.8)
    ax.set_ylabel(T("valore di 100 investiti il 02/01/2018", "value of 100 invested on 2 Jan 2018"))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(valori["difesa"].index[0], valori["difesa"].index[-1] + pd.Timedelta(days=30))
    nota(ax, T("Portafogli a pesi uguali: 10 titoli della difesa, 18 dell'energia (petrolio e gas + utility). "
               "Rendimenti con dividendi reinvestiti. Fonte: Yahoo Finance, 02/01/2018 – 31/10/2026.",
               "Equal-weighted portfolios: 10 defence stocks, 18 energy stocks (oil and gas + utilities). "
               "Dividends reinvested. Source: Yahoo Finance, 2 Jan 2018 – 31 Oct 2026."), y=-0.1)
    return salva(fig, USCITA, "01_contesto_prezzi"), {k: v.iloc[-1] for k, v in valori.items()}


# =====================================================================================================
# Figura 2 - Analisi 1: più la notizia è eccezionale, più il settore si muove
# =====================================================================================================
def figura_giorni_eccezionali():
    """Rapporto tra il movimento (|AR|) nei giorni di notizie eccezionali e negli altri giorni.

    Dal punto 6 del notebook 05 (risultati/analisi1/punto6_robustezza.csv): giorni eccezionali = volume
    anomalo delle notizie nel 10%, 5% o 1% dei giorni più alti (regola che guarda solo le notizie).
    Il rapporto 1 vuol dire "si muove come in un giorno normale".
    """
    rob = pd.read_csv(RISULTATI / "analisi1" / "punto6_robustezza.csv")
    soglie = {"soglia 10%": "10%", "principale (5%)": "5%", "soglia 1%": "1%"}
    rob = rob[rob["variante"].isin(soglie) & (rob["misura"] == "ampiezza |AR|")]

    linee = [  # (portafoglio, tema delle notizie, etichetta, colore, stile)
        ("difesa", "difesa", T("Difesa\n(notizie sulla guerra)", "Defence\n(war news)"), COLORI["difesa"], "-"),
        ("energia", "energia", T("Energia\n(notizie sull'energia)", "Energy\n(energy news)"), COLORI["energia"], "-"),
        ("energia", "difesa", T("Energia con le notizie\nsulla guerra (controllo)", "Energy with war news\n(control)"),
         "#9c9c9c", "--"),
    ]
    x = np.arange(4)
    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    tabella = {}
    for port, tema, etichetta, colore, stile_linea in linee:
        sel = rob[(rob["portafoglio"] == port) & (rob["tema"] == tema)].set_index("variante")
        y = [1.0] + [sel.loc[v, "rapporto"] for v in soglie]          # primo punto: giorno normale = 1
        p = [np.nan] + [sel.loc[v, "p_holm"] for v in soglie]
        tabella[(port, tema)] = dict(zip(["normale", "10%", "5%", "1%"], y))
        ax.plot(x, y, color=colore, ls=stile_linea, marker="o", ms=9, mec="white", mew=2)
        ax.annotate(etichetta, (x[-1], y[-1]), xytext=(12, 0), textcoords="offset points", va="center",
                    fontsize=12.5, fontweight="bold", color=colore if colore != "#9c9c9c" else TESTO_2)
        if tema == port:  # valori scritti solo sulle due linee principali
            sopra = port == "difesa"   # difesa: valori sopra la linea; energia: sotto (non si sovrappongono)
            for xi, yi in zip(x[1:], y[1:]):
                ax.annotate(f"×{num(yi, 1)}", (xi, yi), xytext=(0, 12 if sopra else -14),
                            textcoords="offset points", ha="center", va="bottom" if sopra else "top",
                            fontsize=12, color=TESTO, fontweight="bold")
    ax.axhline(1, color="#9c9c9c", lw=0.8)
    ax.set_xticks(x, [T("giorni\nnormali", "normal\ndays"), "top 10%", "top 5%", "top 1%"])
    ax.set_xlabel(T("giorni con più notizie del solito sul tema (volume anomalo)",
                    "days with unusually many news on the topic (abnormal volume)"))
    ax.set_ylabel(T("movimento rispetto al mercato\n(× quello degli altri giorni)",
                    "move relative to the market\n(× that of other days)"))
    ax.set_ylim(0.6, 3.4)
    ax.set_xlim(-0.3, 3.3)
    nota(ax, T("|AR| medio con modello di mercato mobile. Difesa ed energia significativi dopo Holm a tutte le soglie "
               "(p ≤ 0,025);\ncontrollo mai significativo. Test di permutazione circolare. Notebook 05, punto 6.",
               "Mean |AR|, rolling market model. Defence and energy significant after Holm at every threshold "
               "(p ≤ 0.025);\ncontrol never significant. Circular permutation test. Notebook 05, point 6."),
         y=-0.25)
    return salva(fig, USCITA, "02_giorni_eccezionali"), tabella


# =====================================================================================================
# Figura 3 - Analisi 1: l'invasione, notizie e prezzi insieme
# =====================================================================================================
def figura_invasione():
    """Notizie sulla guerra (sopra) e rendimento anomalo cumulato di difesa ed energia (sotto).

    Stesse scelte della decisione 21, punto B: modello di mercato (STOXX 600) stimato su 250 giorni di borsa
    che finiscono 5 giorni prima dell'inizio del preavviso (03/12/2021). Il CAR parte da zero il 03/12/2021.
    Volume delle notizie = quota di articoli sulla difesa, diviso la sua mediana di gennaio-novembre 2021
    (stesso riferimento della tabella eventi_ucraina_notizie.csv): 1 = un giorno normale.
    """
    notizie = pd.read_csv(PROCESSED / "notizie_portafogli.csv", parse_dates=["data"])
    portafogli = pd.read_csv(PROCESSED / "portafogli.csv", index_col="data", parse_dates=True)
    mercato = pd.read_csv(PROCESSED / "rendimenti_titoli.csv", index_col="data", parse_dates=True)["^STOXX"]

    inizio, fine = pd.Timestamp("2021-12-03"), pd.Timestamp("2022-03-10")
    car = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # gli avvisi sui giorni sfasati sono attesi: quei giorni hanno AR NaN
        for k in ["difesa", "energia"]:
            dati = allinea_mercato(portafogli[k], mercato)
            t = tempo_evento(portafogli[k], inizio)
            parametri = stima_modello(dati, t, (-255, -6))
            fine_t = int(t[t.index <= fine].iloc[-1])
            ar = rendimenti_anomali(dati, t, parametri, 0, fine_t).set_index("data")["ar"]
            car[k] = 100 * ar.fillna(0).cumsum()   # in punti percentuali

    # Volume relativo delle notizie sulla difesa (una riga per giorno di borsa, uguale per tutti i portafogli)
    v = notizie[notizie["portafoglio"] == "difesa"].set_index("data")["dif_volume_relativo"]
    volume = v / v.loc["2021-01-01":"2021-11-30"].median()
    volume = volume.loc[inizio:fine]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 5.6), sharex=True,
                                   gridspec_kw={"height_ratios": [1, 1.6], "hspace": 0.12})
    # Fasi della decisione 21 (date fissate prima di guardare i rendimenti)
    fasi = [("2021-12-03", "2022-01-26", T("preavviso\nintelligence USA", "US intelligence\nwarnings")),
            ("2022-01-27", "2022-02-18", T("preavviso\nnei media", "media\nwarnings")),
            ("2022-02-21", "2022-02-23", ""), ("2022-02-24", "2022-02-25", ""), ("2022-02-28", "2022-03-10", "")]
    for ax in (ax1, ax2):
        ax.axvspan(pd.Timestamp("2022-02-24") - pd.Timedelta(hours=12), pd.Timestamp("2022-02-25") + pd.Timedelta(hours=12),
                   color="#efefef", zorder=0)
        ax.axvline(INVASIONE - pd.Timedelta(hours=12), color=TESTO, lw=1, ls="--")
    for a, b, nome in fasi:
        if nome:
            centro = pd.Timestamp(a) + (pd.Timestamp(b) - pd.Timestamp(a)) / 2
            ax1.text(centro, 15.3, nome, ha="center", va="top", fontsize=11, color=TESTO_2)
    ax1.bar(volume.index, volume, width=0.8, color=COLORI["difesa"], alpha=0.45)
    ax1.axhline(1, color="#9c9c9c", lw=0.8)
    ax1.set_ylim(0, 15.5)
    ax1.set_yticks([1, 5, 10], ["×1", "×5", "×10"])
    ax1.set_ylabel(T("notizie sulla\nguerra", "war\nnews"))
    picco = volume.idxmax()
    ax1.annotate(f"×{volume.max():.0f}", (picco, volume.max()), xytext=(0, 3), textcoords="offset points",
                 ha="center", va="bottom", fontsize=12, fontweight="bold", color=TESTO)

    for k in ["energia", "difesa"]:
        ax2.plot(car[k].index, car[k], color=COLORI[k], drawstyle="steps-post")
        ax2.annotate(f"{settore(k)}  {car[k].iloc[-1]:+.0f}%".replace("-", "−"), (car[k].index[-1], car[k].iloc[-1]),
                     xytext=(8, 0), textcoords="offset points", va="center", fontsize=13, fontweight="bold",
                     color=COLORI[k])
    ax2.axhline(0, color="#9c9c9c", lw=0.8)
    ax2.set_ylabel(T("rendimento anomalo\ncumulato (%)", "cumulative abnormal\nreturn (%)"))
    ax2.text(pd.Timestamp("2022-02-23"), 40, T("invasione  ", "invasion  "), ha="right", fontsize=12, color=TESTO)
    # Il salto più grande: lunedì 28/02, dopo l'annuncio del fondo da 100 miliardi per la Bundeswehr (27/02)
    salto = pd.Timestamp("2022-02-28")
    ax2.annotate(T("28/02: annuncio del\nriarmo tedesco", "28 Feb: German\nrearmament announced"), (salto, car["difesa"].loc[salto] - 7),
                 xytext=(pd.Timestamp("2022-02-21"), 24), ha="right", va="center", fontsize=11.5, color=TESTO,
                 arrowprops=dict(arrowstyle="-", color=TESTO_2, lw=0.8))
    ax2.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter(T("%d/%m", "%d %b")))
    ax2.set_xlim(inizio - pd.Timedelta(days=1), fine + pd.Timedelta(days=2))
    nota(ax2, T("Rendimento anomalo = rendimento del portafoglio meno quello atteso dato lo STOXX 600 (modello di "
                "mercato stimato su dic. 2020 – nov. 2021).\nGDELT: quota di articoli sul tema difesa, rispetto alla "
                "mediana di gen.–nov. 2021. Notebook 11, decisione 21.",
                "Abnormal return = portfolio return minus the return expected from the STOXX 600 (market model "
                "estimated on Dec 2020 – Nov 2021).\nGDELT: share of articles on the defence topic, relative to the "
                "Jan–Nov 2021 median. Notebook 11, decision 21."), y=-0.2)
    return salva(fig, USCITA, "03_invasione"), {k: c for k, c in car.items()}, volume


# =====================================================================================================
# Figura 4 - Analisi 2: la rete prima e dopo
# =====================================================================================================
def costruisci_grafo(nome_file, titoli):
    """Grafo networkx dalla lista di archi salvata in data/processed/rete/ (rete a densità fissa 0,25)."""
    archi = pd.read_csv(PROCESSED / "rete" / f"{nome_file}_archi.csv")
    g = nx.Graph()
    # Tutti i nodi del periodo, anche quelli senza archi: 27 titoli (Hensoldt escluso, regola del 90%) + Brent
    nodi = [t for t in titoli.index if t not in ("HAG.DE", "^STOXX")]
    for t in nodi:
        sett = titoli.loc[t, "sottosettore"]
        gruppo = {"difesa": "difesa", "utility": "utility", "petrolio": "brent"}.get(sett, "petrolio_gas")
        g.add_node(t, nome=titoli.loc[t, "breve"], gruppo=gruppo)
    for _, a in archi.iterrows():
        g.add_edge(a["nodo_1"], a["nodo_2"], correlazione=a["correlazione"])
    return g


def posizioni(g):
    """Posizioni dei nodi con il layout di Kamada-Kawai.

    L'algoritmo cerca di mettere ogni coppia di nodi a una distanza proporzionale al numero di archi del
    percorso più breve tra loro. Gli archi non sono pesati: nella rete a densità fissa conta solo se un arco
    c'è o no, e così i nodi molto collegati tra loro (i petroliferi) non finiscono uno sopra l'altro. È deterministico (nessun seme casuale) e separa bene i gruppi.
    Ogni componente connessa viene disposta da sola e le componenti vanno affiancate da sinistra a destra;
    i nodi isolati (senza archi) vanno in fila sotto.
    """
    pos = {}
    componenti = sorted((c for c in nx.connected_components(g) if len(c) > 1), key=len, reverse=True)
    x0 = 0.0
    for comp in componenti:
        larghezza = np.sqrt(len(comp)) * 0.75
        sotto = nx.kamada_kawai_layout(g.subgraph(comp), weight=None, scale=larghezza / 2,
                                       center=(x0 + larghezza / 2, 0))
        pos.update(sotto)
        x0 += larghezza + 0.5
    isolati = sorted(nx.isolates(g))
    for i, n in enumerate(isolati):
        pos[n] = np.array([0.3 + i * 0.8, -1.75])
    return pos


def disegna_rete(ax, g, pos, titolo):
    tra = [(a, b) for a, b in g.edges if {g.nodes[a]["gruppo"], g.nodes[b]["gruppo"]} & {"difesa"}
           and not (g.nodes[a]["gruppo"] == g.nodes[b]["gruppo"] == "difesa")]
    altri = [e for e in g.edges if e not in tra]
    nx.draw_networkx_edges(g, pos, edgelist=altri, ax=ax, edge_color="#c8c8c8", width=1.0)
    nx.draw_networkx_edges(g, pos, edgelist=tra, ax=ax, edge_color=EVIDENZA, width=1.5)
    for gruppo, forma in [("difesa", "o"), ("petrolio_gas", "o"), ("utility", "o"), ("brent", "D")]:
        nodi = [n for n in g.nodes if g.nodes[n]["gruppo"] == gruppo]
        nx.draw_networkx_nodes(g, pos, nodelist=nodi, ax=ax, node_color=COLORI[gruppo], node_shape=forma,
                               node_size=260 if forma == "o" else 200, edgecolors="white", linewidths=1.5)
    import matplotlib.patheffects as pe
    for n, (x, y) in pos.items():
        # alone bianco attorno al testo: resta leggibile anche sopra gli archi
        ax.text(x, y + 0.09, g.nodes[n]["nome"], ha="center", va="bottom", fontsize=10, color=TESTO,
                path_effects=[pe.withStroke(linewidth=3, foreground="white")])
    ax.set_title(titolo, loc="center", fontsize=16, pad=4)
    ax.axis("off")
    return len(tra)


def figura_rete(titoli):
    g_prima = costruisci_grafo("densita_pearson_prima", titoli)
    g_dopo = costruisci_grafo("densita_pearson_dopo_confronto", titoli)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw={"wspace": 0.04})
    n_prima = disegna_rete(ax1, g_prima, posizioni(g_prima), T("Prima: 2018 – 2021", "Before: 2018 – 2021"))
    n_dopo = disegna_rete(ax2, g_dopo, posizioni(g_dopo), T("Dopo: 03/2022 – 10/2026", "After: Mar 2022 – Oct 2026"))
    for ax in (ax1, ax2):
        ax.margins(0.06)
    # Legenda: qui serve (4 categorie di nodi + un tipo di arco evidenziato), ma corta e in basso
    from matplotlib.lines import Line2D
    voci = [Line2D([], [], marker="o", ls="", ms=11, mfc=COLORI[k], mec="white", label=settore(k))
            for k in ["difesa", "petrolio_gas", "utility"]]
    voci += [Line2D([], [], marker="D", ls="", ms=9, mfc=COLORI["brent"], mec="white", label="Brent"),
             Line2D([], [], color=EVIDENZA, lw=2, label=T("arco difesa – energia", "defence – energy link"))]
    fig.legend(handles=voci, loc="lower center", ncol=5, fontsize=12.5, bbox_to_anchor=(0.5, -0.03),
               handletextpad=0.4, columnspacing=1.6)
    fig.text(0.5, -0.085, T("Rete a densità fissa (95 archi in entrambi i periodi): archi tra le coppie più correlate, "
                            "positive e significative dopo Benjamini-Hochberg. Notebook 06, decisione 15.",
                            "Fixed-density network (95 links in both periods): the most correlated pairs, positive and "
                            "significant after Benjamini-Hochberg. Notebook 06, decision 15."),
             ha="center", fontsize=10.5, color=TESTO_2)
    return salva(fig, USCITA, "04_rete_prima_dopo"), (n_prima, n_dopo)


# =====================================================================================================
# Figura 5 - Analisi 2: correlazioni medie tra gruppi, prima e dopo (dumbbell)
# =====================================================================================================
def figura_correlazioni_gruppi():
    medie = pd.read_csv(PROCESSED / "correlazioni" / "medie_gruppi.csv").set_index("coppia_gruppi")
    righe = [  # (coppia nel file, etichetta, colore del "dopo")
        ("difesa-difesa", T("Difesa – Difesa", "Defence – Defence"), COLORI["difesa"]),
        ("petrolio_gas-petrolio_gas", T("Petrolio e gas – Petrolio e gas", "Oil and gas – Oil and gas"),
         COLORI["petrolio_gas"]),
        ("utility-utility", T("Utility – Utility", "Utilities – Utilities"), COLORI["utility"]),
        ("petrolio_gas-utility", T("Petrolio e gas – Utility", "Oil and gas – Utilities"), COLORI["energia"]),
        ("difesa-energia", T("Difesa – Energia", "Defence – Energy"), EVIDENZA),
    ]
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    valori = {}
    for i, (coppia, etichetta, colore) in enumerate(righe):
        y = len(righe) - 1 - i
        prima, dopo = medie.loc[coppia, "pearson_prima"], medie.loc[coppia, "pearson_dopo_confronto"]
        valori[coppia] = (prima, dopo)
        ax.annotate("", (dopo, y), (prima, y),
                    arrowprops=dict(arrowstyle="-|>", color="#bdbdbd", lw=2.2, shrinkA=7, shrinkB=8,
                                    mutation_scale=16))
        ax.plot(prima, y, "o", ms=12, color=PRIMA, mec="white", mew=1.5, zorder=3)
        ax.plot(dopo, y, "o", ms=12, color=colore, mec="white", mew=1.5, zorder=3)
        sinistra, destra = (dopo, prima) if dopo < prima else (prima, dopo)
        ax.text(sinistra - 0.025, y, num(min(prima, dopo)), ha="right", va="center", fontsize=12,
                color=TESTO_2 if sinistra == prima else TESTO, fontweight="normal" if sinistra == prima else "bold")
        ax.text(destra + 0.025, y, num(max(prima, dopo)), ha="left", va="center", fontsize=12,
                color=TESTO_2 if destra == prima else TESTO, fontweight="normal" if destra == prima else "bold")
    ax.set_yticks(range(len(righe)), [r[1] for r in righe][::-1], fontsize=13)
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.get_yticklabels()[0].set_color(TESTO)
    ax.set_xlim(0, 0.75)
    ax.set_xlabel(T("correlazione media tra i rendimenti giornalieri (Pearson)",
                    "mean correlation of daily returns (Pearson)"))
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.plot([], [], "o", color=PRIMA, ms=10, label=T("prima (2018 – 2021)", "before (2018 – 2021)"))
    ax.plot([], [], "o", color=TESTO, ms=10, label=T("dopo (03/2022 – 10/2026)", "after (Mar 2022 – Oct 2026)"))
    ax.legend(loc="lower right", fontsize=12, handletextpad=0.2)
    nota(ax, T("Media delle correlazioni tra tutte le coppie di titoli dei due gruppi. 333 coppie su 378 cambiano in modo "
               "significativo\n(z di Fisher, Benjamini-Hochberg). Notebook 05_correlazioni.",
               "Mean correlation over all pairs of stocks in the two groups. 333 of 378 pairs change "
               "significantly\n(Fisher z, Benjamini-Hochberg). Notebook 05_correlazioni."), y=-0.2)
    return salva(fig, USCITA, "05_correlazioni_gruppi"), valori


# =====================================================================================================
# Figura 6 - Analisi 3: reazione all'invasione e gas russo del paese (energia e placebo difesa)
# =====================================================================================================
def figura_gas_russo():
    car = pd.read_csv(RISULTATI / "analisi3" / "car_aziende.csv")
    car = car[(car["finestra"] == "[0,+5]") & (car["modello"] == "mercato")]
    esp = pd.read_csv(RISULTATI / "analisi3" / "esposizione_aziende.csv").set_index("ticker")
    car = car.join(esp[["quota_ru_consumo", "utility"]], on="serie")
    car["car_pct"] = 100 * car["car"]
    car["breve"] = car["nome"].map(breve)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True, gridspec_kw={"wspace": 0.08})
    en = car[car["settore"] == "energia"]
    di = car[car["settore"] == "difesa"]
    for _, r in en.iterrows():
        colore = COLORI["utility"] if r["utility"] == 1 else COLORI["petrolio_gas"]
        ax1.plot(r["quota_ru_consumo"], r["car_pct"], "o", ms=11, color=colore, mec="white", mew=1.5)
    ax2.plot(di["quota_ru_consumo"], di["car_pct"], "o", ms=11, color=COLORI["difesa"], mec="white", mew=1.5,
             ls="")

    # Etichette solo dove servono al racconto (le altre aziende sono vicine allo zero)
    da_etichettare = {"Uniper": (8, 0, "left"), "Engie": (8, 0, "left"), "OMV": (-8, 0, "right"),
                      "Orlen": (8, 0, "left"), "E.ON": (8, 0, "left"),
                      "Hensoldt": (-8, 4, "right"), "Rheinmetall": (8, -2, "left"), "Saab": (8, 0, "left"),
                      "Leonardo": (8, 0, "left"), "Thales": (-8, 4, "right")}
    for ax, dati in [(ax1, en), (ax2, di)]:
        for _, r in dati.iterrows():
            if r["breve"] in da_etichettare:
                dx, dy, ha = da_etichettare[r["breve"]]
                testo = T("E.ON e RWE −6%", "E.ON and RWE −6%") if r["breve"] == "E.ON" else f"{r['breve']} {r['car_pct']:+.0f}%".replace("-", "−")
                ax.annotate(testo, (r["quota_ru_consumo"], r["car_pct"]),
                            xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=11.5, color=TESTO)
        ax.axhline(0, color="#9c9c9c", lw=0.8)
        ax.axvspan(57, 62.5, color="#efefef", zorder=0)   # la Germania (59,75%): stesso paese, reazioni opposte
        # scritta "Germania" dove non ci sono punti: in alto per l'energia, in basso per la difesa
        y_scritta, va = (56, "top") if ax is ax1 else (-52, "bottom")
        ax.text(59.75, y_scritta, T("Germania", "Germany"), ha="center", va=va, fontsize=11, color=TESTO_2)
        ax.set_xlim(-3, 88)
        ax.set_ylim(-54, 58)
        ax.set_xlabel(T("gas russo nel consumo del paese della sede, 2021 (%)",
                      "Russian gas in the home country's consumption, 2021 (%)"))
    ax1.set_ylabel(T("reazione all'invasione: CAR [0, +5] (%)", "reaction to the invasion: CAR [0, +5] (%)"))
    ax1.set_title(T("Energia: 18 aziende", "Energy: 18 companies"), fontsize=15)
    ax2.set_title(T("Difesa: il controllo (placebo)", "Defence: the control (placebo)"), fontsize=15)
    ax1.text(1, -40, settore("petrolio_gas"), color=COLORI["petrolio_gas"], fontsize=12.5, fontweight="bold")
    ax1.text(1, -45, settore("utility"), color="#b77e00", fontsize=12.5, fontweight="bold")
    nota(ax1, T("CAR = rendimento anomalo cumulato nei 6 giorni dal 24/02/2022 (modello di mercato, STOXX 600). "
                "Quota di gas russo: Eurostat, 2021 (decisione 12). Notebook 10.",
                "CAR = cumulative abnormal return over the 6 trading days from 24 Feb 2022 (market model, STOXX 600). "
                "Russian gas share: Eurostat, 2021 (decision 12). Notebook 10."), y=-0.17)
    return salva(fig, USCITA, "06_gas_russo_aziende"), car


# =====================================================================================================
# Figura 7 (riserva) - Analisi 3: portafogli alta e bassa esposizione, con e senza Uniper
# =====================================================================================================
def figura_car_gruppi():
    ar = pd.read_csv(PROCESSED / "analisi3" / "ar_portafogli.csv")
    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    curve = {}
    for variante, stile_linea in [("energia", "-"), ("energia_senza_uniper", ":")]:
        for serie, colore in [("alta", COLORI["energia"]), ("bassa", "#9c9c9c")]:
            sel = ar[(ar["variante"] == variante) & (ar["serie"] == serie) & (ar["modello"] == "mercato")]
            sel = sel[(sel["t"] >= 0) & (sel["t"] <= 20)].set_index("t")["ar"]
            c = 100 * sel.fillna(0).cumsum()
            curve[(variante, serie)] = c
            if variante == "energia_senza_uniper" and serie == "bassa":
                continue  # il gruppo "bassa" non cambia togliendo Uniper (Uniper è nel gruppo alta)
            ax.plot(c.index, c, color=colore, ls=stile_linea, drawstyle="steps-post")
    etichette = {("energia", "alta"): T("Paesi più esposti", "Most exposed countries"),
                 ("energia_senza_uniper", "alta"): T("Paesi più esposti\nsenza Uniper", "Most exposed countries\nwithout Uniper"),
                 ("energia", "bassa"): T("Paesi meno esposti", "Least exposed countries")}
    for k, testo in etichette.items():
        c = curve[k]
        colore = COLORI["energia"] if k[1] == "alta" else TESTO_2
        ax.annotate(f"{testo}  {num(c.iloc[-1], 1) if c.iloc[-1] < 0 else '+' + num(c.iloc[-1], 1)}%".replace("-", "−"), (c.index[-1], c.iloc[-1]),
                    xytext=(8, 0), textcoords="offset points", va="center", fontsize=12, color=colore, fontweight="bold")
    ax.axhline(0, color="#9c9c9c", lw=0.8)
    ax.axvspan(0, 5, color="#efefef", zorder=0)
    ax.text(2.5, ax.get_ylim()[1], T("finestra principale\n[0, +5]", "main window\n[0, +5]"), ha="center", va="top", fontsize=11, color=TESTO_2)
    ax.set_xlabel(T("giorni di borsa dall'invasione (0 = 24/02/2022)", "trading days since the invasion (0 = 24 Feb 2022)"))
    ax.set_ylabel(T("rendimento anomalo cumulato (%)", "cumulative abnormal return (%)"))
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    nota(ax, T("Portafogli dell'energia a pesi uguali: 8 aziende in paesi ad alta esposizione al gas russo, 10 a bassa. "
               "Notebook 10.",
               "Equal-weighted energy portfolios: 8 companies in countries highly exposed to Russian gas, 10 in low-exposure "
               "countries. Notebook 10."), y=-0.15)
    return salva(fig, USCITA, "07_car_gruppi_uniper"), curve


# =====================================================================================================
# Figura 8 - Analisi 2: la stessa rete come chord diagram (diagramma a corde), prima e dopo
# =====================================================================================================
def _arco(r, a0, a1, n=30):
    """Punti di un arco di cerchio di raggio r dall'angolo a0 all'angolo a1 (in radianti)."""
    t = np.linspace(a0, a1, n)
    return np.column_stack([r * np.cos(t), r * np.sin(t)])


def _nastro(r, a0, a1, b0, b1):
    """Contorno di una corda: arco sul nodo A, curva verso il nodo B passando vicino al centro,
    arco sul nodo B e curva di ritorno. Le curve sono di Bézier quadratiche con il punto di controllo
    nel centro del cerchio: è il disegno classico dei chord diagram."""
    from matplotlib.path import Path
    vertici, codici = [], []
    arco_a = _arco(r, a0, a1)
    vertici += arco_a.tolist(); codici += [Path.MOVETO] + [Path.LINETO] * (len(arco_a) - 1)
    vertici += [[0, 0], [r * np.cos(b0), r * np.sin(b0)]]; codici += [Path.CURVE3, Path.CURVE3]
    arco_b = _arco(r, b0, b1)[1:]
    vertici += arco_b.tolist(); codici += [Path.LINETO] * len(arco_b)
    vertici += [[0, 0], [r * np.cos(a0), r * np.sin(a0)]]; codici += [Path.CURVE3, Path.CURVE3]
    return Path(vertici, codici)


def disegna_chord(ax, g, ordine, titolo):
    """Chord diagram di una rete non pesata.

    - Ogni titolo è un tratto dell'anello esterno, tutti della stessa lunghezza e nello stesso posto nei
      due periodi; un titolo senza collegamenti ha il tratto ma nessuna corda.
    - Ogni collegamento è una corda che unisce i due titoli; i titoli dello stesso settore stanno vicini.
    - Corde dentro un settore: colore del settore, chiare. Corde difesa-energia: nere, in primo piano.
    """
    import matplotlib.patches as mpatches
    import matplotlib.patheffects as pe
    gruppo = {n: g.nodes[n]["gruppo"] for n in g.nodes}
    settore_di = {n: ("petrolio_gas" if gr == "brent" else gr) for n, gr in gruppo.items()}
    # Ogni titolo ha un tratto della stessa lunghezza e sta nella stessa posizione nei due periodi:
    # così i due cerchi si confrontano a colpo d'occhio. I collegamenti di un titolo si dividono il suo tratto.
    tratto, gap_nodo, gap_settore = 1.0, 0.25, 1.2
    totale = len(ordine) * (tratto + gap_nodo) + 3 * gap_settore
    unita = 2 * np.pi / totale
    r = 1.0
    inizio, a = {}, np.pi / 2 + 0.5 * gap_settore * unita   # si parte dall'alto e si gira in senso orario
    precedente = None
    for n in ordine:
        if precedente is not None and settore_di[n] != settore_di[precedente]:
            a -= gap_settore * unita
        inizio[n] = a
        a -= (tratto + gap_nodo) * unita
        precedente = n
    larghezza = tratto * unita
    posto = {}
    for n in ordine:
        i = ordine.index(n)
        # vicini in ordine di posizione in senso orario a partire da n: le corde si incrociano meno
        vicini = sorted(g.neighbors(n), key=lambda m: (ordine.index(m) - i) % len(ordine))
        if not vicini:
            continue
        passo = larghezza / len(vicini)
        for k, m in enumerate(vicini):
            a0 = inizio[n] - k * passo
            posto[(n, m)] = (a0, a0 - passo)
    # corde: prima quelle chiare, poi quelle nere sopra
    def colore_corda(x, y):
        sx, sy = settore_di[x], settore_di[y]
        if "difesa" in (sx, sy) and sx != sy:
            return EVIDENZA, 0.85, 3
        if sx == sy:
            return COLORI[sx], 0.35, 1
        return "#b0b0b0", 0.35, 1   # petrolio e gas con utility
    for x, y in sorted(g.edges, key=lambda e: colore_corda(*e)[2]):
        colore, alfa, z = colore_corda(x, y)
        (a0, a1), (b0, b1) = posto[(x, y)], posto[(y, x)]
        ax.add_patch(mpatches.PathPatch(_nastro(r * 0.97, a0, a1, b0, b1), facecolor=colore, edgecolor="none",
                                        alpha=alfa, zorder=z))
    # anello esterno e nomi dei titoli
    for n in ordine:
        a0, a1 = inizio[n], inizio[n] - larghezza
        colore = COLORI[gruppo[n]]
        ax.add_patch(mpatches.Wedge((0, 0), r * 1.07, np.degrees(a1), np.degrees(a0), width=r * 0.09,
                                    facecolor=colore, edgecolor="white", lw=0.8, zorder=4))
        am = (a0 + a1) / 2
        gradi = np.degrees(am)
        destra = np.cos(am) >= 0
        ax.text(1.11 * r * np.cos(am), 1.11 * r * np.sin(am), g.nodes[n]["nome"], fontsize=9.5, color=TESTO,
                rotation=gradi if destra else gradi + 180, rotation_mode="anchor",
                ha="left" if destra else "right", va="center", zorder=5)
    ax.text(0, 1.62, titolo, ha="center", va="bottom", fontsize=16, fontweight="bold", color=TESTO)
    ax.set_xlim(-1.5, 1.5); ax.set_ylim(-1.42, 1.78)
    ax.set_aspect("equal"); ax.axis("off")


def figura_chord(titoli):
    g_prima = costruisci_grafo("densita_pearson_prima", titoli)
    g_dopo = costruisci_grafo("densita_pearson_dopo_confronto", titoli)
    # Stesso ordine dei titoli nei due periodi, così i due cerchi si confrontano a colpo d'occhio:
    # difesa, poi petrolio e gas (con il Brent), poi utility; dentro ogni settore, i titoli con più
    # collegamenti verso l'energia nel "prima" stanno vicini al confine con l'energia.
    def legami_energia(n):
        return sum(1 for m in g_prima.neighbors(n) if g_prima.nodes[m]["gruppo"] != "difesa")
    def legami_difesa(n):
        return sum(1 for m in g_prima.neighbors(n) if g_prima.nodes[m]["gruppo"] == "difesa")
    nodi = list(g_prima.nodes)
    dif = sorted([n for n in nodi if g_prima.nodes[n]["gruppo"] == "difesa"], key=legami_energia)
    pg = sorted([n for n in nodi if g_prima.nodes[n]["gruppo"] in ("petrolio_gas", "brent")],
                key=legami_difesa, reverse=True)
    ut = sorted([n for n in nodi if g_prima.nodes[n]["gruppo"] == "utility"], key=legami_difesa, reverse=True)
    ordine = dif + pg + ut
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.4), gridspec_kw={"wspace": 0.02})
    disegna_chord(ax1, g_prima, ordine, T("Prima: 2018 – 2021", "Before: 2018 – 2021"))
    disegna_chord(ax2, g_dopo, ordine, T("Dopo: 03/2022 – 10/2026", "After: Mar 2022 – Oct 2026"))
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    voci = [Patch(facecolor=COLORI[k], label=settore(k)) for k in ["difesa", "petrolio_gas", "utility"]]
    voci += [Patch(facecolor=COLORI["brent"], label="Brent"),
             Patch(facecolor=EVIDENZA, label=T("collegamento difesa – energia", "defence – energy link"))]
    fig.legend(handles=voci, loc="lower center", ncol=5, fontsize=12.5, bbox_to_anchor=(0.5, 0.0),
               handlelength=1.2, columnspacing=1.6, frameon=False)
    fig.text(0.5, -0.05, T("Rete a densità fissa: in ogni periodo le 95 coppie più correlate, positive e significative dopo "
                           "Benjamini-Hochberg. Ogni corda è un collegamento. Notebook 06, decisione 15.",
                           "Fixed-density network: in each period, the 95 most correlated pairs that are positive and significant "
                           "after Benjamini-Hochberg. Each chord is one link. Notebook 06, decision 15."),
             ha="center", fontsize=10.5, color=TESTO_2)
    return salva(fig, USCITA, "08_chord_prima_dopo"), (len(g_prima.edges), len(g_dopo.edges))


def main():
    global LINGUA, USCITA
    # "python grafici_finali.py en" -> figure in inglese nella sottocartella en/
    if len(sys.argv) > 1 and sys.argv[1] == "en":
        LINGUA = "en"
        USCITA = USCITA / "en"
    applica_stile()
    titoli = carica_titoli()
    _, finali = figura_contesto()
    print("Figura 1, valori finali:", {k: round(v, 1) for k, v in finali.items()})
    _, tabella = figura_giorni_eccezionali()
    print("Figura 2:", tabella)
    _, car, volume = figura_invasione()
    print("Figura 3: CAR finale", {k: round(c.iloc[-1], 1) for k, c in car.items()}, "picco notizie", round(volume.max(), 1))
    _, archi = figura_rete(titoli)
    print("Figura 4: archi difesa-energia prima/dopo", archi)
    _, valori = figura_correlazioni_gruppi()
    print("Figura 5:", {k: tuple(round(x, 2) for x in v) for k, v in valori.items()})
    figura_gas_russo()
    _, archi_chord = figura_chord(titoli)
    print("Figura 8: collegamenti prima/dopo", archi_chord)
    _, curve = figura_car_gruppi()
    print("Figura 7: CAR [0,+5]", {k: round(c.loc[5], 1) for k, c in curve.items()})


if __name__ == "__main__":
    main()
