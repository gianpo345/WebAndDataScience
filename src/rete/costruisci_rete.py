"""Costruisce le reti di correlazione a partire dalle matrici di calcola_correlazioni.py.

È il punto 2 della parte 2: qui si costruiscono le reti, si descrivono e si salvano.
Comunità (Louvain) e centralità (betweenness) vengono nei punti 3 e 4.

Due tipi di rete (decisione 15):
- MST (minimum spanning tree, Mantegna 1999): l'albero che collega tutti i nodi con la somma
  minima delle distanze d = sqrt(2 (1 - rho)). Serve a descrivere la struttura.
  Si calcola per Pearson e Spearman nei quattro periodi.
- Rete a soglia, in due versioni (solo Pearson, decisione 14):
    * densità fissa 0,25 (rete principale): in ogni periodo si tengono le K coppie più correlate,
      con K = 25% delle coppie possibili (95 archi con 28 nodi, 102 con 29);
    * soglia fissa 0,40 (controllo di robustezza): tutte le coppie con correlazione >= 0,40.
  In entrambe un arco esiste solo se la coppia è significativa dopo Benjamini-Hochberg
  (decisione 8, alpha = 0,05) ed è positiva.

Periodi (decisioni 5, 6, 7): prima, dopo_confronto (stessi 28 nodi del prima), dopo_completa
(con Hensoldt, per le analisi del solo dopo), prima_senza_covid (controllo di robustezza),
dopo_senza_2026 (controllo senza lo shock iraniano di marzo 2026, data card).

Uso, dalla cartella principale del progetto (dopo calcola_correlazioni.py):
    python src/rete/costruisci_rete.py

Risultato, in data/processed/rete/:
- <tipo>_<metodo>_<periodo>_archi.csv   un arco per riga (nodo_1, nodo_2, nome_1, nome_2,
                                        gruppo_1, gruppo_2, correlazione, distanza, p_value, p_bh)
- <tipo>_<metodo>_<periodo>.graphml     la stessa rete, da rileggere con nx.read_graphml
  con tipo = mst, densita, soglia
- test_coppie.csv          tutte le coppie di ogni matrice con correlazione, p-value e p_bh
- riepilogo_reti.csv       misure descrittive di ogni rete
- gradi.csv                grado di ogni nodo in ogni rete
- diagnostica_soglie.csv   la tabella usata per scegliere soglia e densità
- stabilita_mst.csv        quota di archi in comune tra coppie di reti
"""

from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

# leggi_nodi è già scritta in calcola_correlazioni.py (stessa cartella): la riusiamo.
# Funziona perché Python, quando lancia uno script, cerca i moduli anche nella sua cartella
# (come avere le due classi nello stesso package in Java).
from calcola_correlazioni import ORDINE_GRUPPI, leggi_nodi

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_CORR = RADICE / "data" / "processed" / "correlazioni"
CARTELLA_OUT = RADICE / "data" / "processed" / "rete"

PERIODI = ["prima", "dopo_confronto", "dopo_completa", "prima_senza_covid", "dopo_senza_2026"]
METODI = ["pearson", "spearman"]
ALPHA = 0.05          # decisione 8
DENSITA = 0.25        # rete principale (decisione 15)
SOGLIA = 0.40         # controllo di robustezza (decisione 15)
SOGLIA_DEBOLE = 0.20  # archi dell'MST sotto questa correlazione: da non interpretare come legami veri

# Valori provati nella tabella di diagnostica
SOGLIE_DIAGNOSTICA = np.round(np.arange(0.20, 0.601, 0.05), 2)
DENSITA_DIAGNOSTICA = [0.15, 0.20, 0.25, 0.30]


def distanza(rho):
    """Distanza di Mantegna: d = sqrt(2 (1 - rho)).

    È la distanza euclidea tra le serie dei rendimenti standardizzate, quindi è una vera
    distanza (metrica): 0 solo per serie identiche, simmetrica, e rispetta la disuguaglianza
    triangolare. Va da 0 (rho = 1) a 2 (rho = -1); rho = 0 dà sqrt(2) = 1,41.
    """
    return np.sqrt(2 * (1 - rho))


def tabella_coppie(metodo, periodo, n_giorni):
    """Legge la matrice <metodo>_<periodo> e restituisce la tabella delle coppie (vedi coppie_da_matrice)."""
    m = pd.read_csv(CARTELLA_CORR / f"{metodo}_{periodo}.csv", index_col=0)
    return coppie_da_matrice(m, n_giorni[periodo])


def coppie_da_matrice(m, n):
    """Una riga per ogni coppia di nodi, con correlazione, distanza, p-value e p_bh.

    m = matrice di correlazione, n = numero di giorni usati per calcolarla.
    Separata dalla lettura del file perché la riusa anche rete_ttf.py (punto 5).

    Test: "la correlazione è diversa da 0?". La statistica t = r * sqrt((n-2) / (1-r^2)) segue
    una t di Student con n-2 gradi di libertà se la vera correlazione è 0. Per Spearman si usa la
    stessa formula (è l'approssimazione usata anche da scipy). Benjamini-Hochberg si applica
    separatamente alle coppie di ogni matrice.
    """
    # triu_indices(k, 1): posizioni (i, j) sopra la diagonale, cioè ogni coppia una volta sola
    i, j = np.triu_indices(len(m), k=1)
    r = m.to_numpy()[i, j]
    t = r * np.sqrt((n - 2) / (1 - r ** 2))
    # sf = "survival function" = probabilità di un valore più grande di |t|; x2 perché il test
    # è a due code (la correlazione può essere diversa da 0 in positivo o in negativo).
    p = 2 * stats.t.sf(np.abs(t), df=n - 2)
    # multipletests restituisce (significativa sì/no, p corretti, ...); il trattino basso _
    # raccoglie i valori restituiti che non ci servono.
    significativa, p_bh, _, _ = multipletests(p, alpha=ALPHA, method="fdr_bh")
    return pd.DataFrame({
        "nodo_1": m.index[i], "nodo_2": m.columns[j], "correlazione": r,
        "distanza": distanza(r), "p_value": p, "p_bh": p_bh, "significativa": significativa,
    })


def grafo_vuoto(nodi, coppie):
    """Un grafo con tutti i nodi del periodo (anche quelli che resteranno isolati) e nessun arco."""
    g = nx.Graph()
    presenti = sorted(set(coppie["nodo_1"]) | set(coppie["nodo_2"]), key=list(nodi.index).index)
    for t in presenti:
        g.add_node(t, nome=nodi.loc[t, "nome"], gruppo=str(nodi.loc[t, "gruppo"]))
    return g


def aggiungi_archi(g, archi):
    """Aggiunge gli archi di una tabella di coppie, con i loro attributi."""
    for riga in archi.itertuples():  # itertuples: scorre le righe come oggetti (riga.nodo_1, ...)
        # float(...) converte i numeri numpy in float di Python, che GraphML sa scrivere.
        g.add_edge(riga.nodo_1, riga.nodo_2, correlazione=float(riga.correlazione),
                   distanza=float(riga.distanza), p_value=float(riga.p_value), p_bh=float(riga.p_bh))
    return g


def costruisci_mst(nodi, coppie):
    """Minimum spanning tree sulle distanze.

    Si parte dalla rete completa (tutte le coppie, anche le non significative: l'MST classico le
    usa tutte) e networkx tiene gli n-1 archi che collegano tutti i nodi con la somma minima
    delle distanze, cioè le correlazioni più alte possibili senza formare cicli.
    """
    completo = aggiungi_archi(grafo_vuoto(nodi, coppie), coppie)
    return nx.minimum_spanning_tree(completo, weight="distanza")


def archi_ammessi(coppie):
    """Coppie che possono diventare archi: significative dopo BH e con correlazione positiva."""
    return coppie[coppie["significativa"] & (coppie["correlazione"] > 0)]


def costruisci_soglia(nodi, coppie, soglia=None, densita=None):
    """Rete a soglia fissa (correlazione >= soglia) o a densità fissa (le K coppie più correlate)."""
    ammessi = archi_ammessi(coppie)
    if densita is not None:
        # K = densità x numero di coppie possibili, arrotondato per eccesso (ceil):
        # 0,25 x 378 = 94,5 -> 95 archi con 28 nodi; 0,25 x 406 = 101,5 -> 102 con 29 nodi.
        k = int(np.ceil(densita * len(coppie)))
        scelti = ammessi.nlargest(k, "correlazione")  # le k righe con la correlazione più alta
    else:
        scelti = ammessi[ammessi["correlazione"] >= soglia]
    return aggiungi_archi(grafo_vuoto(nodi, coppie), scelti)


def posizione_gruppo(gruppo, ordine=ORDINE_GRUPPI):
    """Posizione di un gruppo nell'ordine dei gruppi; i gruppi non previsti (es. "gas") vanno in fondo."""
    return ordine.index(gruppo) if gruppo in ordine else len(ordine)


def coppia_gruppi(g, a, b):
    """Nome della coppia di gruppi di un arco, sempre nello stesso ordine (es. difesa-utility)."""
    ga, gb = sorted([g.nodes[a]["gruppo"], g.nodes[b]["gruppo"]], key=posizione_gruppo)
    return f"{ga}-{gb}"


def descrivi_rete(g, tipo, gruppi=ORDINE_GRUPPI, vicini_di=None):
    """Misure descrittive di una rete (niente comunità né centralità).

    gruppi: i gruppi per cui contare gli archi (per la rete con il TTF si aggiunge "gas");
    vicini_di: per l'MST, i nodi di cui elencare i vicini, come {nome colonna: ticker}
    (di default Brent e Snam).
    """
    if vicini_di is None:
        vicini_di = {"brent": "BZ=F", "snam": "SRG.MI"}
    nome = lambda t: g.nodes[t]["nome"]  # funzione di una riga: dal ticker al nome dell'azienda
    gradi = dict(g.degree())  # grado = numero di archi di ogni nodo
    grado_max = max(gradi.values())
    isolati = [nome(t) for t in nx.isolates(g)]
    # Archi per coppia di gruppi: value_counts() conta quante volte compare ogni valore
    per_gruppi = pd.Series([coppia_gruppi(g, a, b) for a, b in g.edges()], dtype=str).value_counts()
    tra_gruppi = [(a, b) for a, b in g.edges() if g.nodes[a]["gruppo"] != g.nodes[b]["gruppo"]]
    # Difesa-energia: un nodo della difesa e l'altro di petrolio e gas o delle utility
    difesa_energia = [(a, b) for a, b in tra_gruppi
                      if coppia_gruppi(g, a, b) in ("difesa-petrolio_gas", "difesa-utility")]
    riga = {
        "n_nodi": g.number_of_nodes(),
        "archi": g.number_of_edges(),
        "densita": round(nx.density(g), 3),
        "componenti": nx.number_connected_components(g),
        "n_isolati": len(isolati),
        "isolati": ", ".join(isolati),
        "correlazione_min": round(min(c for _, _, c in g.edges(data="correlazione")), 3),
        "grado_max": grado_max,
        "nodi_grado_max": ", ".join(nome(t) for t, k in gradi.items() if k == grado_max),
        "archi_tra_gruppi": len(tra_gruppi),
        "archi_difesa_energia": len(difesa_energia),
        "elenco_difesa_energia": "; ".join(f"{nome(a)}-{nome(b)}" for a, b in difesa_energia),
    }
    # Una colonna per ogni coppia di gruppi possibile (0 se non ci sono archi di quel tipo)
    for i, g1 in enumerate(gruppi):  # enumerate dà (posizione, valore), come un for con indice
        for g2 in gruppi[i:]:
            riga[f"archi_{g1}-{g2}"] = int(per_gruppi.get(f"{g1}-{g2}", 0))
    if tipo == "mst":
        # Lunghezza dell'albero: somma delle distanze. Più è corta, più i titoli sono vicini
        # (correlati) tra loro nel complesso.
        riga["lunghezza"] = round(g.size(weight="distanza"), 3)
        for chiave, ticker in vicini_di.items():
            riga[f"vicini_{chiave}"] = ", ".join(nome(t) for t in g.neighbors(ticker))
        deboli = [(a, b, c) for a, b, c in g.edges(data="correlazione") if c < SOGLIA_DEBOLE]
        riga["n_archi_deboli"] = len(deboli)
        riga["archi_deboli"] = "; ".join(f"{nome(a)}-{nome(b)} ({c:.2f})" for a, b, c in deboli)
    return riga


def tabella_archi(g):
    """Gli archi di una rete come tabella, con nomi e gruppi dei due nodi."""
    righe = []
    for a, b, attr in g.edges(data=True):  # data=True: anche gli attributi dell'arco (un dizionario)
        righe.append({
            "nodo_1": a, "nodo_2": b,
            "nome_1": g.nodes[a]["nome"], "nome_2": g.nodes[b]["nome"],
            "gruppo_1": g.nodes[a]["gruppo"], "gruppo_2": g.nodes[b]["gruppo"],
            "correlazione": attr["correlazione"], "distanza": attr["distanza"],
            "p_value": attr["p_value"], "p_bh": attr["p_bh"],
        })
    return pd.DataFrame(righe).sort_values("correlazione", ascending=False)


def archi_in_comune(g1, g2):
    """Quanti archi hanno in comune due reti.

    Restituisce: numero di archi in comune, quota degli archi della prima rete che si
    ritrovano nella seconda, e indice di Jaccard (archi in entrambe / archi in almeno una).
    Per due MST con gli stessi nodi (stesso numero di archi) la quota è la misura più intuitiva:
    "quanti dei 27 archi restano uguali".
    frozenset rende l'arco senza verso: (A, B) e (B, A) sono lo stesso arco.
    """
    archi1 = {frozenset(e) for e in g1.edges()}  # set: come un HashSet in Java
    archi2 = {frozenset(e) for e in g2.edges()}
    comuni = len(archi1 & archi2)  # & = intersezione, | = unione
    return {"archi_in_comune": comuni, "archi_rete_1": len(archi1),
            "quota_in_comune": round(comuni / len(archi1), 3),
            "jaccard": round(comuni / len(archi1 | archi2), 3)}


def diagnostica_soglie(nodi, coppie_per_matrice):
    """Tabella per la scelta della soglia: soglie fisse e densità fisse, prima e dopo_confronto."""
    righe = []
    for periodo in ["prima", "dopo_confronto"]:
        coppie = coppie_per_matrice[("pearson", periodo)]
        for s in SOGLIE_DIAGNOSTICA:
            g = costruisci_soglia(nodi, coppie, soglia=s)
            righe.append({"periodo": periodo, "tipo": "soglia", "valore": s, **descrivi_rete(g, "soglia")})
        for d in DENSITA_DIAGNOSTICA:
            g = costruisci_soglia(nodi, coppie, densita=d)
            righe.append({"periodo": periodo, "tipo": "densita", "valore": d, **descrivi_rete(g, "densita")})
    return pd.DataFrame(righe)


def main():
    nodi = leggi_nodi()
    n_giorni = pd.read_csv(CARTELLA_CORR / "n_giorni.csv", index_col=0)["n_giorni"]

    # --- P-value e Benjamini-Hochberg per ogni matrice -----------------------------------
    print("Test 'correlazione diversa da 0' con Benjamini-Hochberg (alpha = 0,05):")
    coppie_per_matrice = {}
    for metodo in METODI:
        for periodo in PERIODI:
            c = tabella_coppie(metodo, periodo, n_giorni)
            coppie_per_matrice[(metodo, periodo)] = c
            negative = c[c["correlazione"] < 0]
            print(f"  {metodo:8s} {periodo:18s} coppie={len(c)} significative={c['significativa'].sum()} "
                  f"({c['significativa'].mean():.0%}); negative={len(negative)}"
                  + (f" (da {negative['correlazione'].min():.3f} a {negative['correlazione'].max():.3f}, "
                     f"significative {negative['significativa'].sum()})" if len(negative) else ""))

    # --- Costruzione delle reti -----------------------------------------------------------
    reti = {}  # chiave (tipo, metodo, periodo) -> grafo
    for (metodo, periodo), coppie in coppie_per_matrice.items():
        reti[("mst", metodo, periodo)] = costruisci_mst(nodi, coppie)
        if metodo == "pearson":
            reti[("densita", metodo, periodo)] = costruisci_soglia(nodi, coppie, densita=DENSITA)
            reti[("soglia", metodo, periodo)] = costruisci_soglia(nodi, coppie, soglia=SOGLIA)

    # Controlli: l'MST è un albero (connesso e con n-1 archi); le reti a densità hanno K archi;
    # ogni arco delle reti a soglia è significativo e positivo.
    for (tipo, metodo, periodo), g in reti.items():
        if tipo == "mst":
            assert nx.is_tree(g) and g.number_of_edges() == g.number_of_nodes() - 1
        else:
            assert all(p <= ALPHA for _, _, p in g.edges(data="p_bh"))
            assert all(c > 0 for _, _, c in g.edges(data="correlazione"))
        if tipo == "densita":
            assert g.number_of_edges() == int(np.ceil(DENSITA * len(coppie_per_matrice[(metodo, periodo)])))
    print(f"\ncostruite {len(reti)} reti; controlli superati (MST = alberi, archi a soglia significativi e positivi)")

    # --- Misure descrittive -----------------------------------------------------------------
    riepilogo = pd.DataFrame([
        {"rete": f"{tipo}_{metodo}_{periodo}", "tipo": tipo, "metodo": metodo, "periodo": periodo,
         **descrivi_rete(g, tipo)}
        for (tipo, metodo, periodo), g in reti.items()
    ])
    colonne = ["rete", "archi", "densita", "componenti", "isolati", "correlazione_min",
               "nodi_grado_max", "archi_tra_gruppi", "archi_difesa_energia"]
    print("\nRiepilogo (Pearson):")
    print(riepilogo.loc[riepilogo["metodo"] == "pearson", colonne].to_string(index=False))
    print("\nMST (Pearson): lunghezza, vicini del Brent e di Snam, archi deboli (r < 0,20):")
    mst = riepilogo[(riepilogo["tipo"] == "mst") & (riepilogo["metodo"] == "pearson")]
    print(mst[["rete", "lunghezza", "vicini_brent", "vicini_snam", "archi_deboli"]].to_string(index=False))

    gradi = pd.DataFrame({f"{t}_{m}_{p}": dict(g.degree()) for (t, m, p), g in reti.items()})
    gradi.insert(0, "nome", nodi["nome"].reindex(gradi.index))  # insert: aggiunge una colonna in posizione 0

    # --- Stabilità dell'MST ---------------------------------------------------------------
    confronti = [(("mst", "pearson", p), ("mst", "spearman", p)) for p in PERIODI] + [
        (("mst", "pearson", "prima"), ("mst", "pearson", "prima_senza_covid")),
        (("mst", "pearson", "prima"), ("mst", "pearson", "dopo_confronto")),
        (("densita", "pearson", "prima"), ("densita", "pearson", "prima_senza_covid")),
        (("densita", "pearson", "prima"), ("densita", "pearson", "dopo_confronto")),
        # controllo senza il 2026 (aggiunto per il punto 3): righe in fondo alla tabella
        (("mst", "pearson", "dopo_confronto"), ("mst", "pearson", "dopo_senza_2026")),
        (("densita", "pearson", "dopo_confronto"), ("densita", "pearson", "dopo_senza_2026")),
    ]
    stabilita = pd.DataFrame([
        {"rete_1": "_".join(a), "rete_2": "_".join(b), **archi_in_comune(reti[a], reti[b])}
        for a, b in confronti
    ])
    print("\nArchi in comune (quota = archi in comune / archi della prima rete):")
    print(stabilita.to_string(index=False))

    diagnostica = diagnostica_soglie(nodi, coppie_per_matrice)

    # --- Salvataggio -----------------------------------------------------------------------
    CARTELLA_OUT.mkdir(parents=True, exist_ok=True)
    for (tipo, metodo, periodo), g in reti.items():
        base = f"{tipo}_{metodo}_{periodo}"
        tabella_archi(g).to_csv(CARTELLA_OUT / f"{base}_archi.csv", index=False)
        nx.write_graphml(g, CARTELLA_OUT / f"{base}.graphml")
    test = pd.concat([c.assign(matrice=f"{m}_{p}") for (m, p), c in coppie_per_matrice.items()])
    test.to_csv(CARTELLA_OUT / "test_coppie.csv", index=False)
    riepilogo.to_csv(CARTELLA_OUT / "riepilogo_reti.csv", index=False)
    gradi.to_csv(CARTELLA_OUT / "gradi.csv", index_label="ticker")
    diagnostica.to_csv(CARTELLA_OUT / "diagnostica_soglie.csv", index=False)
    stabilita.to_csv(CARTELLA_OUT / "stabilita_mst.csv", index=False)
    print(f"\nscritti {2 * len(reti) + 5} file in {CARTELLA_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
