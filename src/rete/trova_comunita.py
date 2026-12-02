"""Trova le comunità delle reti di correlazione con Louvain e le confronta con i settori.

È il punto 3 della parte 2. Domanda: i settori restano separati, e come cambia la struttura
prima e dopo il 2022? (Betweenness e misure di "ponte" sono il punto 4.)

Concetti (slide Network_Science):
- una COMUNITÀ è un insieme di nodi molto collegati tra loro e poco con il resto della rete;
- la MODULARITÀ di una partizione (una divisione dei nodi in gruppi) confronta, per ogni gruppo,
  il peso dei link interni con quello atteso in una rete casuale con gli stessi gradi:
      Q = somma sulle comunità c di [ L_c / m  -  gamma * (D_c / 2m)^2 ]
  con L_c = peso degli archi dentro c, D_c = somma dei gradi (pesati) dei nodi di c,
  m = peso totale degli archi, gamma = risoluzione (1 di default). Q alto = gruppi più
  "chiusi" di quanto ci si aspetterebbe per caso;
- LOUVAIN è un algoritmo greedy che cerca la partizione con Q massimo: parte da un nodo per
  comunità e sposta i nodi nella comunità vicina finché Q sale, poi ripete sui gruppi trovati.

Reti analizzate (decisione 16):
- A) densita_pearson_<periodo>: reti a densità 0,25 del punto 2 (rete principale);
- B) completa_<metodo>_<periodo>: tutte le coppie con correlazione positiva, peso = correlazione,
     nessuna soglia (Pearson in tutti i periodi, Spearman per prima e dopo_confronto);
- C) soglia_pearson_<periodo>: soglia fissa 0,40 (controllo di robustezza).
Su ogni rete Louvain gira con 100 semi diversi (risoluzione 1); sulle reti A e B di prima e
dopo_confronto anche con risoluzione 0,8 e 1,2.

Uso, dalla cartella principale del progetto (dopo costruisci_rete.py):
    python src/rete/trova_comunita.py

Risultato, in data/processed/rete/comunita/:
- partizione_<rete>.csv        ticker, nome, settore, comunita (la migliore su 100 semi)
- coassegnazione_<rete>.csv    quota di run in cui ogni coppia di nodi sta nella stessa comunità
- completa_<metodo>_<periodo>.graphml   le reti complete pesate (servono anche al punto 4)
- riepilogo.csv                una riga per rete: comunità, modularità, ARI, stabilità
- comunita_settori.csv         per ogni comunità quanti titoli di ogni settore contiene
- fuori_settore.csv            i nodi che stanno in una comunità dominata da un altro settore
"""

from math import comb
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from calcola_correlazioni import leggi_nodi
from costruisci_rete import aggiungi_archi, grafo_vuoto

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_RETE = RADICE / "data" / "processed" / "rete"
CARTELLA_OUT = CARTELLA_RETE / "comunita"

PERIODI = ["prima", "dopo_confronto", "dopo_completa", "prima_senza_covid", "dopo_senza_2026"]
N_SEMI = 100                # quante volte si ripete Louvain, con semi diversi
RISOLUZIONI_EXTRA = [0.8, 1.2]
PESO = "correlazione"
SETTORI = ["difesa", "petrolio_gas", "utility"]   # i tre settori della partizione "per settore"


def settore_di(gruppo, ticker, snam_utility=False):
    """Settore di un nodo per la partizione di confronto: il Brent va con petrolio e gas.

    Con snam_utility=True Snam (gruppo petrolio_gas in tickers.csv) va tra le utility,
    come suggerito dal suo comportamento nei punti 1 e 2.
    """
    if snam_utility and ticker == "SRG.MI":
        return "utility"
    return "petrolio_gas" if gruppo == "brent" else gruppo


def partizione_settori(g, snam_utility=False):
    """La partizione "per settore" come lista di insiemi di nodi (stesso formato di Louvain)."""
    gruppi = {}
    for nodo, gruppo in g.nodes(data="gruppo"):
        # setdefault: se la chiave non c'è crea un insieme vuoto (come computeIfAbsent in Java)
        gruppi.setdefault(settore_di(gruppo, nodo, snam_utility), set()).add(nodo)
    return list(gruppi.values())


def rete_completa(test, matrice, nodi):
    """Rete completa pesata: tutte le coppie con correlazione positiva, peso = correlazione.

    Le correlazioni negative (poche e piccole, punto 2) non diventano archi: la modularità
    di networkx vuole pesi non negativi.
    """
    coppie = test[test["matrice"] == matrice]
    g = grafo_vuoto(nodi, coppie)
    return aggiungi_archi(g, coppie[coppie["correlazione"] > 0])


def forma_canonica(partizione):
    """Una partizione scritta in modo che due partizioni uguali siano uguali anche in Python.

    frozenset = insieme immutabile (si può mettere dentro un altro insieme): l'ordine delle
    comunità e dei nodi non conta più.
    """
    return frozenset(frozenset(c) for c in partizione)


def louvain_ripetuto(g, risoluzione=1.0, n_semi=N_SEMI):
    """Fa girare Louvain con n_semi semi diversi.

    Louvain ha una parte casuale (l'ordine in cui visita i nodi), quindi semi diversi possono dare
    partizioni diverse. Restituisce:
    - la partizione con la modularità più alta (a parità, quella del seme più basso);
    - quante partizioni diverse sono uscite e in quale quota di run è uscita la migliore;
    - la matrice di co-assegnazione: per ogni coppia di nodi, la quota di run in cui sono finiti
      nella stessa comunità (1 = sempre insieme, 0 = mai).
    """
    nodi = list(g.nodes)
    posizione = {n: i for i, n in enumerate(nodi)}
    insieme = np.zeros((len(nodi), len(nodi)))
    conteggio = {}  # forma canonica -> quante volte è uscita
    migliore, q_migliore = None, -np.inf
    for seme in range(n_semi):
        partizione = nx.community.louvain_communities(g, weight=PESO, resolution=risoluzione, seed=seme)
        # La migliore si sceglie con la modularità che Louvain ottimizza davvero (con la stessa risoluzione).
        q = nx.community.modularity(g, partizione, weight=PESO, resolution=risoluzione)
        chiave = forma_canonica(partizione)
        conteggio[chiave] = conteggio.get(chiave, 0) + 1
        if q > q_migliore + 1e-12:
            migliore, q_migliore = partizione, q
        for comunita in partizione:
            indici = [posizione[n] for n in comunita]
            insieme[np.ix_(indici, indici)] += 1  # ix_: tutte le coppie (i, j) di quegli indici
    coassegnazione = pd.DataFrame(insieme / n_semi, index=nodi, columns=nodi)
    stabilita = {"partizioni_distinte": len(conteggio),
                 "quota_run_migliore": conteggio[forma_canonica(migliore)] / n_semi,
                 "modularita_alla_risoluzione": round(q_migliore, 4)}
    # Nel riepilogo la modularità si riporta sempre con risoluzione 1, così è confrontabile
    # tra risoluzioni diverse e con la partizione per settore.
    q1 = nx.community.modularity(g, migliore, weight=PESO, resolution=1.0)
    return migliore, q1, stabilita, coassegnazione


def adjusted_rand_index(etichette_a, etichette_b):
    """Adjusted Rand Index tra due partizioni degli stessi nodi (scritto a mano, senza scikit-learn).

    Idea: si guardano tutte le coppie di nodi e si conta quante volte le due partizioni sono
    d'accordo nel metterle insieme. Con la tabella di contingenza n_ij = nodi che stanno nel
    gruppo i della prima partizione e nel gruppo j della seconda, a_i = totali di riga,
    b_j = totali di colonna, n = numero di nodi, e C(x, 2) = x(x-1)/2 = coppie possibili tra x nodi:
        indice   = somma_ij C(n_ij, 2)                       coppie insieme in entrambe
        atteso   = somma_i C(a_i, 2) * somma_j C(b_j, 2) / C(n, 2)   valore atteso per caso
        massimo  = (somma_i C(a_i, 2) + somma_j C(b_j, 2)) / 2
        ARI      = (indice - atteso) / (massimo - atteso)
    ARI = 1: partizioni identiche; circa 0: accordo pari al caso; può essere anche negativo.
    """
    tabella = pd.crosstab(pd.Series(etichette_a), pd.Series(etichette_b)).to_numpy()
    n = tabella.sum()
    indice = sum(comb(int(x), 2) for x in tabella.ravel())
    righe = sum(comb(int(x), 2) for x in tabella.sum(axis=1))
    colonne = sum(comb(int(x), 2) for x in tabella.sum(axis=0))
    atteso = righe * colonne / comb(int(n), 2)
    massimo = (righe + colonne) / 2
    if massimo == atteso:  # caso limite: entrambe le partizioni banali
        return 1.0
    return (indice - atteso) / (massimo - atteso)


def numera_comunita(partizione, ordine_nodi):
    """Dà un numero 1, 2, 3... alle comunità, in ordine di comparsa del primo nodo (ordine per settore).

    Così la comunità 1 contiene di solito la difesa, e i numeri sono stabili tra un'esecuzione e l'altra.
    """
    primo = lambda c: min(ordine_nodi.index(n) for n in c)
    ordinate = sorted(partizione, key=primo)
    return {n: i for i, c in enumerate(ordinate, start=1) for n in c}


def descrivi_partizione(g, etichette, nodi):
    """Tabella comunità x settore e nodi "fuori settore".

    Il settore di una comunità è quello della maggioranza dei suoi nodi (Brent contato con
    petrolio e gas; in caso di parità la comunità è "mista"). Un nodo è "fuori settore" se il suo
    settore non è quello (o uno di quelli) della sua comunità. Le comunità di un solo nodo non
    hanno nodi fuori settore per definizione.
    """
    tab = pd.DataFrame({"comunita": etichette, "gruppo": nodi.loc[list(etichette.keys()), "gruppo"].astype(str)})
    tab["settore"] = [settore_di(gr, t) for t, gr in tab["gruppo"].items()]
    # Colonne: i quattro gruppi di sempre, più eventuali gruppi in più (es. "gas" nella rete con il TTF)
    altri = [gr for gr in tab["gruppo"].unique() if gr not in ("difesa", "petrolio_gas", "utility", "brent")]
    conteggi = pd.crosstab(tab["comunita"], tab["gruppo"]).reindex(
        columns=["difesa", "petrolio_gas", "utility", "brent"] + altri, fill_value=0)
    def maggioranza(settori):
        # Settore più frequente nella comunità; in caso di parità tutti quelli a pari merito,
        # uniti da "+" (es. "difesa+petrolio_gas": comunità mista, nessuno dei due è "fuori").
        conteggio = settori.value_counts()
        candidati = SETTORI + [s for s in conteggio.index if s not in SETTORI]  # es. "gas"
        primi = [s for s in candidati if conteggio.get(s, 0) == conteggio.max()]
        return "+".join(primi)

    tab["settore_comunita"] = tab["comunita"].map(tab.groupby("comunita")["settore"].agg(maggioranza))
    # Fuori settore: il settore del nodo non è tra quelli maggioritari della sua comunità
    fuori = tab[[s not in m.split("+") for s, m in zip(tab["settore"], tab["settore_comunita"])]]
    return conteggi, fuori


def analizza(nome, g, nodi, risoluzione=1.0):
    """Louvain ripetuto + confronto con i settori su una rete. Restituisce tutto quello da salvare."""
    ordine = list(nodi.index)
    migliore, q, stabilita, coass = louvain_ripetuto(g, risoluzione)
    nodi_ordinati = [n for n in ordine if n in g]  # stesso ordine nelle tre etichettature
    etichette = numera_comunita(migliore, ordine)
    # Gli insiemi di Python non hanno un ordine fisso tra un'esecuzione e l'altra: ricostruiamo il
    # dizionario nell'ordine dei nodi, così i file salvati sono sempre identici.
    etichette = {n: etichette[n] for n in nodi_ordinati}
    settori = {n: settore_di(gr, n) for n, gr in g.nodes(data="gruppo")}
    settori_snam = {n: settore_di(gr, n, snam_utility=True) for n, gr in g.nodes(data="gruppo")}
    conteggi, fuori = descrivi_partizione(g, etichette, nodi)
    riga = {
        "rete": nome,
        "risoluzione": risoluzione,
        "n_nodi": g.number_of_nodes(),
        "n_archi": g.number_of_edges(),
        "n_comunita": len(migliore),
        "comunita_singole": ", ".join(g.nodes[next(iter(c))]["nome"] for c in migliore if len(c) == 1),
        "modularita_louvain": round(q, 4),
        "modularita_settori": round(nx.community.modularity(g, partizione_settori(g), weight=PESO), 4),
        "modularita_settori_snam_utility": round(
            nx.community.modularity(g, partizione_settori(g, snam_utility=True), weight=PESO), 4),
        "ari_settori": round(adjusted_rand_index([etichette[n] for n in nodi_ordinati],
                                                 [settori[n] for n in nodi_ordinati]), 3),
        "ari_settori_snam_utility": round(adjusted_rand_index([etichette[n] for n in nodi_ordinati],
                                                              [settori_snam[n] for n in nodi_ordinati]), 3),
        **stabilita,
        "fuori_settore": "; ".join(f"{nodi.loc[t, 'nome']} (in comunità {r.settore_comunita})"
                                   for t, r in fuori.iterrows()),
    }
    partizione = pd.DataFrame({
        "ticker": nodi_ordinati,
        "nome": [nodi.loc[n, "nome"] for n in nodi_ordinati],
        "settore": [str(nodi.loc[n, "gruppo"]) for n in nodi_ordinati],
        "comunita": [etichette[n] for n in nodi_ordinati],
    })
    coass = coass.loc[nodi_ordinati, nodi_ordinati]
    return riga, partizione, coass, conteggi.assign(rete=nome), fuori.assign(rete=nome)


def controlla_ari():
    """Controlli veloci sulla funzione ARI con casi di cui si conosce il risultato."""
    assert adjusted_rand_index([1, 1, 2, 2], ["a", "a", "b", "b"]) == 1.0  # stesse partizioni, nomi diversi
    # Esempio classico: [0,0,1,1] contro [0,0,1,2] -> ARI = 0,5714 (valore noto, scikit-learn dà lo stesso)
    assert abs(adjusted_rand_index([0, 0, 1, 1], [0, 0, 1, 2]) - 0.5714285714) < 1e-9


def main():
    controlla_ari()
    nodi = leggi_nodi()
    test = pd.read_csv(CARTELLA_RETE / "test_coppie.csv")
    CARTELLA_OUT.mkdir(parents=True, exist_ok=True)

    # --- Reti da analizzare ----------------------------------------------------------------
    reti = {}
    for periodo in PERIODI:
        reti[f"densita_pearson_{periodo}"] = nx.read_graphml(CARTELLA_RETE / f"densita_pearson_{periodo}.graphml")
    for metodo, periodi in [("pearson", PERIODI), ("spearman", ["prima", "dopo_confronto"])]:
        for periodo in periodi:
            g = rete_completa(test, f"{metodo}_{periodo}", nodi)
            reti[f"completa_{metodo}_{periodo}"] = g
            nx.write_graphml(g, CARTELLA_OUT / f"completa_{metodo}_{periodo}.graphml")
    for periodo in PERIODI:
        reti[f"soglia_pearson_{periodo}"] = nx.read_graphml(CARTELLA_RETE / f"soglia_pearson_{periodo}.graphml")

    # Le reti salvate in GraphML hanno i pesi come numeri: controllo che non ci siano pesi negativi.
    for nome, g in reti.items():
        assert all(w > 0 for _, _, w in g.edges(data=PESO)), nome

    # Quali reti con quali risoluzioni
    lavori = [(nome, 1.0) for nome in reti]
    for nome in ["densita_pearson_prima", "densita_pearson_dopo_confronto",
                 "completa_pearson_prima", "completa_pearson_dopo_confronto"]:
        lavori += [(nome, r) for r in RISOLUZIONI_EXTRA]

    # --- Louvain e confronto con i settori ----------------------------------------------------
    righe, conteggi, fuori = [], [], []
    for nome, risoluzione in lavori:
        etichetta = nome if risoluzione == 1.0 else f"{nome}_r{risoluzione}"
        riga, partizione, coass, conteggio, fuori_rete = analizza(etichetta, reti[nome], nodi, risoluzione)
        righe.append(riga)
        conteggi.append(conteggio)
        fuori.append(fuori_rete)
        partizione.to_csv(CARTELLA_OUT / f"partizione_{etichetta}.csv", index=False)
        coass.to_csv(CARTELLA_OUT / f"coassegnazione_{etichetta}.csv", index_label="ticker")

    riepilogo = pd.DataFrame(righe)
    colonne = ["rete", "n_comunita", "modularita_louvain", "modularita_settori", "modularita_settori_snam_utility",
               "ari_settori", "ari_settori_snam_utility", "partizioni_distinte", "quota_run_migliore"]
    pd.set_option("display.width", 250)
    print(riepilogo[colonne].to_string(index=False))
    print("\nNodi fuori settore (reti principali):")
    for _, r in riepilogo[riepilogo["risoluzione"] == 1.0].iterrows():
        if r["rete"].endswith(("prima", "dopo_confronto")):
            print(f"  {r['rete']:32s} {r['fuori_settore'] or '-'}   singoli: {r['comunita_singole'] or '-'}")

    # --- Salvataggio ----------------------------------------------------------------------------
    riepilogo.to_csv(CARTELLA_OUT / "riepilogo.csv", index=False)
    pd.concat(conteggi).reset_index().to_csv(CARTELLA_OUT / "comunita_settori.csv", index=False)
    fuori_tutti = pd.concat(fuori).reset_index(names="ticker")
    fuori_tutti.insert(1, "nome", nodi["nome"].reindex(fuori_tutti["ticker"]).to_numpy())
    fuori_tutti.to_csv(CARTELLA_OUT / "fuori_settore.csv", index=False)
    print(f"\nanalizzate {len(lavori)} combinazioni rete/risoluzione; file in {CARTELLA_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
