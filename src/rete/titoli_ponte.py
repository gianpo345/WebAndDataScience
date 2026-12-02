"""Cerca i titoli "ponte" tra difesa ed energia, prima e dopo l'invasione dell'Ucraina.

È il punto 4 della parte 2. Domanda: ci sono titoli che collegano la difesa e l'energia, e cosa
cambia prima e dopo il 2022? Usa le reti del punto 2 (costruisci_rete.py) e le comunità del
punto 3 (trova_comunita.py). Scelte nella decisione 17.

Misure:
1. BETWEENNESS (slide Network_Science: quanto spesso un nodo sta sui percorsi più brevi tra le
   altre coppie di nodi), con peso = distanza di Mantegna:
   - sugli MST (Pearson e Spearman, tutti i periodi): caso principale, l'albero è sempre connesso;
   - sulle reti a densità 0,25: nel dopo le componenti sono separate e non esistono percorsi
     tra difesa ed energia;
   - NON sulla rete completa: lì il percorso più breve è sempre l'arco diretto (la distanza
     rispetta la disuguaglianza triangolare) e la betweenness è zero per tutti. Lo script lo verifica.
2. FORZA VERSO L'ALTRO SETTORE: per ogni titolo della difesa la correlazione media con i titoli
   dell'energia, e viceversa (il Brent con entrambi). Non dipende da soglie.
3. COEFFICIENTE DI PARTECIPAZIONE (Guimerà e Amaral, 2005) sulla rete completa pesata, rispetto
   alle comunità di Louvain del punto 3 e ai settori.
4. TEST SULLE COPPIE: la correlazione di ogni coppia è cambiata tra prima e dopo? z di Fisher per
   due campioni indipendenti, Benjamini-Hochberg sulle 378 coppie (decisione 8).

Uso, dalla cartella principale del progetto (dopo trova_comunita.py):
    python src/rete/titoli_ponte.py

Risultato, in data/processed/rete/ponti/:
- betweenness.csv              betweenness di ogni nodo in ogni rete (MST e densità)
- archi_tra_settori_mst.csv    gli archi dell'MST che collegano settori diversi, con la loro correlazione
- forza_altro_settore.csv      correlazione media di ogni titolo con l'altro settore
- partecipazione.csv           coefficiente di partecipazione (comunità di Louvain e settori)
- test_cambiamento_coppie.csv  r prima, r dopo, z, p, p_bh, significativa (per ogni confronto)
- riepilogo_cambiamento.csv    coppie cambiate per tipo di coppia, in aumento e in diminuzione
"""

from itertools import combinations
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from calcola_correlazioni import ORDINE_GRUPPI, leggi_nodi

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_CORR = RADICE / "data" / "processed" / "correlazioni"
CARTELLA_RETE = RADICE / "data" / "processed" / "rete"
CARTELLA_COMUNITA = CARTELLA_RETE / "comunita"
CARTELLA_OUT = CARTELLA_RETE / "ponti"

PERIODI = ["prima", "dopo_confronto", "dopo_completa", "prima_senza_covid", "dopo_senza_2026"]
PERIODI_FORZA = ["prima", "dopo_confronto", "prima_senza_covid", "dopo_senza_2026"]
CONFRONTI = [("prima", "dopo_confronto"), ("prima_senza_covid", "dopo_confronto")]  # test sulle coppie
ALPHA = 0.05
SOGLIA_DEBOLE = 0.20
ENERGIA = {"petrolio_gas", "utility"}


def leggi_rete(nome, cartella=CARTELLA_RETE):
    return nx.read_graphml(cartella / f"{nome}.graphml")


def betweenness(g):
    """Betweenness normalizzata, con la distanza come lunghezza degli archi.

    Il peso deve essere una LUNGHEZZA: networkx cerca i percorsi con la somma dei pesi minima.
    Con la correlazione come peso, i percorsi "più brevi" passerebbero per i legami più DEBOLI,
    l'opposto di quello che vogliamo. Con la distanza (piccola = correlazione alta) i percorsi più
    brevi passano per i legami più forti.
    normalized=True divide per il numero di coppie di altri nodi, (n-1)(n-2)/2: il valore è la quota
    di tutte le coppie i cui percorsi più brevi passano per il nodo. In una rete non connessa le
    coppie in componenti diverse non hanno percorso e contano zero, ma restano nel denominatore.
    """
    return nx.betweenness_centrality(g, weight="distanza", normalized=True)


def archi_tra_settori(g, nome_rete):
    """Archi che collegano due settori diversi (Brent con petrolio e gas), con la loro correlazione."""
    settore = lambda n: "petrolio_gas" if g.nodes[n]["gruppo"] == "brent" else g.nodes[n]["gruppo"]
    righe = []
    for a, b, r in g.edges(data="correlazione"):
        if settore(a) != settore(b):
            tipo = "-".join(sorted([g.nodes[a]["gruppo"], g.nodes[b]["gruppo"]], key=ORDINE_GRUPPI.index))
            righe.append({"rete": nome_rete, "nodo_1": a, "nodo_2": b, "nome_1": g.nodes[a]["nome"],
                          "nome_2": g.nodes[b]["nome"], "tipo": tipo, "correlazione": r,
                          "debole": r < SOGLIA_DEBOLE})
    return righe


def controlla_rete_completa(test, matrice):
    """Controllo numerico: sulla rete con TUTTE le coppie la betweenness è zero per tutti.

    La distanza di Mantegna rispetta la disuguaglianza triangolare d(A,C) <= d(A,B) + d(B,C): passare
    da un terzo nodo non accorcia mai il percorso, quindi il percorso più breve tra due nodi è
    sempre l'arco diretto e nessun nodo sta "in mezzo". Restituisce il margine minimo
    d(A,B) + d(B,C) - d(A,C) su tutte le terne e la betweenness massima.
    """
    coppie = test[test["matrice"] == matrice]
    g = nx.Graph()
    for r in coppie.itertuples():
        g.add_edge(r.nodo_1, r.nodo_2, distanza=r.distanza)
    nodi = list(g.nodes)
    d = nx.to_numpy_array(g, nodelist=nodi, weight="distanza")  # matrice delle distanze
    margine = min(d[a, b] + d[b, c] - d[a, c]
                  for a, b, c in ((a, b, c) for a in range(len(nodi)) for b in range(len(nodi))
                                  for c in range(len(nodi)) if len({a, b, c}) == 3))
    return margine, max(betweenness(g).values())


def forza_altro_settore(m, nodi):
    """Correlazione media di ogni titolo con i titoli dell'altro settore.

    Difesa -> media con le 18 aziende dell'energia; energia -> media con le 9 della difesa;
    Brent -> due valori, con la difesa e con l'energia.
    """
    difesa = [t for t in m.index if nodi.loc[t, "gruppo"] == "difesa"]
    energia = [t for t in m.index if nodi.loc[t, "gruppo"] in ENERGIA]
    righe = []
    for t in m.index:
        gruppo = nodi.loc[t, "gruppo"]
        # Brent e gas TTF (punto 5) sono materie prime: si misurano verso entrambi i settori
        verso = {"difesa": ["energia"], "brent": ["difesa", "energia"],
                 "gas": ["difesa", "energia"]}.get(gruppo, ["difesa"])
        for v in verso:
            altri = difesa if v == "difesa" else energia
            righe.append({"ticker": t, "nome": nodi.loc[t, "nome"], "gruppo": gruppo, "verso": v,
                          "forza": m.loc[t, altri].mean()})
    return righe


def partecipazione(g, gruppi):
    """Coefficiente di partecipazione (Guimerà e Amaral, 2005) su una rete pesata.

    Per il nodo i:
      k_i  = forza del nodo = somma delle correlazioni dei suoi archi;
      k_is = parte della forza che va verso i nodi del gruppo s (compreso il suo);
      P_i  = 1 - somma_s (k_is / k_i)^2.
    Se tutti i legami stanno nel suo gruppo, k_is / k_i = 1 per quel gruppo e P = 0. Se sono divisi in
    parti uguali tra G gruppi, P = 1 - G * (1/G)^2 = 1 - 1/G (0,5 con 2 gruppi, 0,67 con 3): il massimo
    dipende dal numero di gruppi, quindi si confrontano valori calcolati con lo stesso numero di gruppi.
    `gruppi` è un dizionario nodo -> gruppo.
    """
    risultato = {}
    for i in g.nodes:
        forza_per_gruppo = {}
        for j, w in g[i].items():  # g[i] = vicini di i con gli attributi dell'arco (un dizionario)
            forza_per_gruppo[gruppi[j]] = forza_per_gruppo.get(gruppi[j], 0) + w["correlazione"]
        k = sum(forza_per_gruppo.values())
        risultato[i] = 1 - sum((ks / k) ** 2 for ks in forza_per_gruppo.values())
    return risultato


def settori_partizione(g):
    """Settore di ogni nodo per la partizione di confronto (Brent con petrolio e gas, Snam come da ETF)."""
    return {n: "petrolio_gas" if gr == "brent" else gr for n, gr in g.nodes(data="gruppo")}


def test_cambiamento(m1, m2, n1, n2, nodi):
    """Per ogni coppia: la correlazione è cambiata tra il periodo 1 e il periodo 2?

    z di Fisher: z = artanh(r) = 0,5 * ln((1+r)/(1-r)). Con dati normali e indipendenti z è circa
    normale con varianza 1/(n-3), qualunque sia r (r invece ha una distribuzione storta vicino a +-1).
    Differenza tra due campioni indipendenti: Z = (z2 - z1) / sqrt(1/(n1-3) + 1/(n2-3)), confrontata con
    una normale standard (test a due code). Poi Benjamini-Hochberg su tutte le coppie.
    """
    righe = []
    for a, b in combinations(m1.index, 2):  # tutte le coppie (a, b) senza ripetizioni
        r1, r2 = m1.loc[a, b], m2.loc[a, b]
        z = (np.arctanh(r2) - np.arctanh(r1)) / np.sqrt(1 / (n1 - 3) + 1 / (n2 - 3))
        tipo = "-".join(sorted([str(nodi.loc[a, "gruppo"]), str(nodi.loc[b, "gruppo"])], key=ORDINE_GRUPPI.index))
        righe.append({"nodo_1": a, "nodo_2": b, "nome_1": nodi.loc[a, "nome"], "nome_2": nodi.loc[b, "nome"],
                      "tipo": tipo, "r_1": r1, "r_2": r2, "differenza": r2 - r1, "z": z,
                      "p_value": 2 * stats.norm.sf(abs(z))})
    tab = pd.DataFrame(righe)
    tab["significativa"], tab["p_bh"], _, _ = multipletests(tab["p_value"], alpha=ALPHA, method="fdr_bh")
    return tab


def main():
    nodi = leggi_nodi()
    n_giorni = pd.read_csv(CARTELLA_CORR / "n_giorni.csv", index_col=0)["n_giorni"]
    test = pd.read_csv(CARTELLA_RETE / "test_coppie.csv")
    CARTELLA_OUT.mkdir(parents=True, exist_ok=True)

    # --- 1. Betweenness -----------------------------------------------------------------------
    colonne_bet, archi_ponte = {}, []
    for tipo, metodi in [("mst", ["pearson", "spearman"]), ("densita", ["pearson"])]:
        for metodo in metodi:
            for periodo in PERIODI:
                nome = f"{tipo}_{metodo}_{periodo}"
                g = leggi_rete(nome)
                colonne_bet[nome] = betweenness(g)
                if tipo == "mst":
                    archi_ponte += archi_tra_settori(g, nome)
    bet = pd.DataFrame(colonne_bet)
    bet.insert(0, "gruppo", nodi["gruppo"].astype(str).reindex(bet.index))
    bet.insert(0, "nome", nodi["nome"].reindex(bet.index))
    bet = bet.loc[[t for t in nodi.index if t in bet.index]]  # ordine per settore
    archi_ponte = pd.DataFrame(archi_ponte)

    print("Betweenness negli MST (Pearson), i 5 nodi più alti:")
    for periodo in PERIODI:
        col = bet[f"mst_pearson_{periodo}"].sort_values(ascending=False).head(5)
        print(f"  {periodo:18s} " + ", ".join(f"{bet.loc[t, 'nome']} {v:.2f}" for t, v in col.items()))
    print("\nArchi difesa-energia negli MST (Pearson):")
    ponti = archi_ponte[archi_ponte["tipo"].isin(["difesa-petrolio_gas", "difesa-utility", "difesa-brent"])
                        & archi_ponte["rete"].str.startswith("mst_pearson")]
    print(ponti[["rete", "nome_1", "nome_2", "correlazione", "debole"]].round(3).to_string(index=False))

    print("\nReti a densità: betweenness massima per gruppo")
    for periodo in ["prima", "dopo_confronto"]:
        print(f"  {periodo:15s}", bet.groupby("gruppo")[f"densita_pearson_{periodo}"].max().round(3).to_dict())

    # Controllo sulla rete completa
    print("\nRete completa (tutte le coppie): margine minimo della disuguaglianza triangolare e betweenness massima")
    for matrice in ["pearson_prima", "pearson_dopo_confronto"]:
        margine, bmax = controlla_rete_completa(test, matrice)
        print(f"  {matrice:24s} margine minimo = {margine:.4f} (> 0), betweenness massima = {bmax:.4f}")
        assert margine > 0 and bmax == 0

    # --- 2a. Forza verso l'altro settore ----------------------------------------------------------
    forza = []
    for periodo in PERIODI_FORZA:
        m = pd.read_csv(CARTELLA_CORR / f"pearson_{periodo}.csv", index_col=0)
        forza += [dict(r, periodo=periodo) for r in forza_altro_settore(m, nodi)]
    forza = pd.DataFrame(forza)
    tab = forza.pivot_table(index=["nome", "verso"], columns="periodo", values="forza")[PERIODI_FORZA]
    print("\nForza verso l'altro settore, i 5 titoli della difesa più vicini all'energia (prima):")
    print(tab.xs("energia", level="verso").sort_values("prima", ascending=False).head(5).round(3).to_string())

    # --- 2b. Coefficiente di partecipazione -----------------------------------------------------------
    righe = []
    for periodo in PERIODI:
        g = leggi_rete(f"completa_pearson_{periodo}", CARTELLA_COMUNITA)
        louvain = pd.read_csv(CARTELLA_COMUNITA / f"partizione_completa_pearson_{periodo}.csv",
                              index_col="ticker")["comunita"].to_dict()
        p_louvain = partecipazione(g, louvain)
        p_settori = partecipazione(g, settori_partizione(g))
        for t in g.nodes:
            righe.append({"ticker": t, "nome": g.nodes[t]["nome"], "gruppo": g.nodes[t]["gruppo"],
                          "periodo": periodo, "n_comunita_louvain": len(set(louvain.values())),
                          "partecipazione_louvain": p_louvain[t], "partecipazione_settori": p_settori[t]})
    part = pd.DataFrame(righe)
    print("\nPartecipazione rispetto ai settori (3 gruppi, massimo 0,67), media per gruppo:")
    print(part.pivot_table(index="gruppo", columns="periodo", values="partecipazione_settori")[PERIODI].round(3).to_string())

    # --- 3. Test sulle coppie -------------------------------------------------------------------
    tests, riepiloghi = [], []
    for p1, p2 in CONFRONTI:
        m1 = pd.read_csv(CARTELLA_CORR / f"pearson_{p1}.csv", index_col=0)
        m2 = pd.read_csv(CARTELLA_CORR / f"pearson_{p2}.csv", index_col=0)
        assert list(m1.index) == list(m2.index)  # stessi nodi, stesso ordine
        t = test_cambiamento(m1, m2, n_giorni[p1], n_giorni[p2], nodi).assign(confronto=f"{p1}_vs_{p2}")
        tests.append(t)
        sig = t[t["significativa"]]
        r = t.groupby("tipo").agg(coppie=("z", "size")).assign(
            significative=sig.groupby("tipo").size(),
            in_aumento=sig[sig["differenza"] > 0].groupby("tipo").size(),
            in_diminuzione=sig[sig["differenza"] < 0].groupby("tipo").size(),
        ).fillna(0).astype(int).reset_index().assign(confronto=f"{p1}_vs_{p2}")
        riepiloghi.append(r)
        print(f"\nCoppie cambiate in modo significativo ({p1} -> {p2}, BH alpha 0,05): "
              f"{len(sig)} su {len(t)} ({(sig['differenza'] > 0).sum()} in aumento, "
              f"{(sig['differenza'] < 0).sum()} in diminuzione)")
        print(r.drop(columns="confronto").to_string(index=False))

    # --- Salvataggio ----------------------------------------------------------------------------
    bet.to_csv(CARTELLA_OUT / "betweenness.csv", index_label="ticker")
    archi_ponte.to_csv(CARTELLA_OUT / "archi_tra_settori_mst.csv", index=False)
    forza.to_csv(CARTELLA_OUT / "forza_altro_settore.csv", index=False)
    part.to_csv(CARTELLA_OUT / "partecipazione.csv", index=False)
    pd.concat(tests).to_csv(CARTELLA_OUT / "test_cambiamento_coppie.csv", index=False)
    pd.concat(riepiloghi).to_csv(CARTELLA_OUT / "riepilogo_cambiamento.csv", index=False)
    print(f"\nfile scritti in {CARTELLA_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
