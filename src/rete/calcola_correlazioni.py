"""Calcola le matrici di correlazione tra i nodi della rete prima e dopo l'invasione dell'Ucraina.

È il punto 1 della parte 2 (rete di correlazioni): qui si calcolano solo le matrici e alcuni
riepiloghi. La rete, le comunità e le centralità vengono dopo.

Nodi: le aziende di config/tickers.csv più il Brent. Lo STOXX Europe 600 NON è un nodo (è il
mercato di riferimento, decisione 2), ma i giorni usati sono quelli in cui è aperto anche lo
STOXX, come in rendimenti_comuni.csv (decisione 11).

Scelte applicate:
- decisione 5: prima = 01/01/2018 – 31/12/2021, dopo = 01/03/2022 – 31/10/2026
  (gennaio e febbraio 2022 esclusi, finestra di transizione);
- decisione 6: un titolo entra solo se ha il prezzo in almeno il 90% dei giorni di borsa del
  periodo; Hensoldt è quindi fuori dal prima e dentro il dopo;
- decisione 7: controllo di robustezza senza febbraio–maggio 2020 (COVID);
- controllo senza il 2026 (data card, nota del 26/11/2026): a marzo 2026 c'è un secondo shock
  energetico (guerra con l'Iran) non legato alla Russia, quindi il dopo si ripete fino al 31/12/2025;
- decisione 11: giorni comuni (tutte le serie aperte), rendimenti calcolati DOPO aver tolto
  gli altri giorni;
- decisione 14: correlazione di Pearson nell'analisi principale, Spearman come controllo.

Matrici (per ognuna una versione Pearson e una Spearman):
- prima               27 aziende + Brent, 2018–2021
- dopo_confronto      gli STESSI 28 nodi del prima, 03/2022–10/2026 (per il confronto prima/dopo)
- dopo_completa       28 aziende (con Hensoldt) + Brent, stesso periodo e stessi giorni
- prima_senza_covid   come prima, senza i giorni dal 01/02/2020 al 31/05/2020
- dopo_senza_2026     come dopo_confronto, ma dal 01/03/2022 al 31/12/2025

Uso, dalla cartella principale del progetto (dopo src/yahoo/calcola_rendimenti.py):
    python src/rete/calcola_correlazioni.py

Risultato, in data/processed/correlazioni/:
- pearson_<matrice>.csv, spearman_<matrice>.csv   le matrici (righe e colonne ordinate per gruppo)
- differenza_pearson.csv                          dopo_confronto − prima
- n_giorni.csv                                    giorni usati da ogni matrice (servono per i
                                                  p-value e Benjamini-Hochberg nel punto 4)
- medie_gruppi.csv                                correlazione media dentro e tra i gruppi
- coppie_variazione.csv                           le 10 coppie che salgono e le 10 che scendono di più
"""

from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
FILE_TICKERS = RADICE / "config" / "tickers.csv"
FILE_COMUNI = RADICE / "data" / "processed" / "rendimenti_comuni.csv"
FILE_PREZZI = RADICE / "data" / "interim" / "prezzi_puliti.csv"
CARTELLA_OUT = RADICE / "data" / "processed" / "correlazioni"

# Periodi (decisioni 5 e 7). Sono stringhe "anno-mese-giorno": pandas le confronta con le date.
PRIMA = ("2018-01-01", "2021-12-31")
DOPO = ("2022-03-01", "2026-10-31")
COVID = ("2020-02-01", "2020-05-31")
FINE_SENZA_2026 = "2025-12-31"  # controllo senza lo shock iraniano di marzo 2026
SOGLIA_COPERTURA = 0.90  # decisione 6
MERCATO = "^STOXX"       # non è un nodo, ma deve essere aperto nei giorni usati
METODI = ["pearson", "spearman"]

# Ordine dei gruppi nelle matrici: così le heatmap mostrano i blocchi uno dopo l'altro.
# Snam (infrastrutture_gas) sta con petrolio e gas, come nel portafoglio dell'EDA.
ORDINE_GRUPPI = ["difesa", "petrolio_gas", "utility", "brent"]

# Coppie di gruppi per le medie. "energia" = petrolio_gas + utility (le 18 aziende dell'energia).
COPPIE_GRUPPI = [
    ("difesa", "difesa"),
    ("petrolio_gas", "petrolio_gas"),
    ("utility", "utility"),
    ("petrolio_gas", "utility"),
    ("difesa", "energia"),
    ("difesa", "brent"),
    ("energia", "brent"),
]


def leggi_nodi():
    """Legge config/tickers.csv e restituisce i nodi della rete, ordinati per gruppo.

    Restituisce una tabella con indice = ticker e colonne nome e gruppo
    (difesa, petrolio_gas, utility, brent). Lo STOXX viene tolto.
    """
    tickers = pd.read_csv(FILE_TICKERS)
    tickers = tickers[tickers["ticker"] != MERCATO].copy()

    def gruppo(riga):
        # Una piccola funzione dentro la funzione: dice in che gruppo va una riga del file.
        if riga["settore"] == "difesa":
            return "difesa"
        if riga["settore"] == "materia_prima":
            return "brent"
        return "utility" if riga["sottosettore"] == "utility" else "petrolio_gas"

    # apply(..., axis=1) chiama la funzione su ogni riga (come un ciclo for sulle righe).
    tickers["gruppo"] = tickers.apply(gruppo, axis=1)
    # Ordine: prima per gruppo (secondo ORDINE_GRUPPI), poi l'ordine del file dentro il gruppo.
    # pd.Categorical dice a pandas che "difesa" < "petrolio_gas" < ... come in un enum Java.
    tickers["gruppo"] = pd.Categorical(tickers["gruppo"], categories=ORDINE_GRUPPI, ordered=True)
    tickers["posizione"] = range(len(tickers))
    tickers = tickers.sort_values(["gruppo", "posizione"])
    return tickers.set_index("ticker")[["nome", "gruppo"]]


def copertura(prezzi, periodo):
    """Quota dei giorni di borsa del periodo in cui ogni serie ha il prezzo (decisione 6).

    Come denominatore si usa l'unione dei calendari di tutte le borse nel periodo: è il più
    severo possibile (ogni borsa ha qualche giorno di chiusura in più), quindi se un titolo
    supera il 90% così, lo supera anche rispetto al calendario della sua borsa.
    """
    tratto = prezzi.loc[periodo[0]:periodo[1]]
    # notna() è True dove c'è il prezzo; mean() su True/False dà la quota di True.
    return tratto.notna().mean()


def rendimenti_comuni_da_prezzi(prezzi, colonne, periodo):
    """Rendimenti logaritmici sui giorni comuni di `colonne`, nel periodo (decisione 11).

    1. si tengono solo i giorni in cui TUTTE le colonne hanno il prezzo;
    2. si parte dall'ultimo giorno comune PRIMA dell'inizio del periodo, così anche il primo
       giorno del periodo ha il suo rendimento (che parte da quel prezzo);
    3. solo a questo punto si calcolano i rendimenti, ln(P_t / P_t-1).
    """
    comuni = prezzi[colonne].dropna()  # tiene le righe senza nessun NaN
    prima_dell_inizio = comuni.loc[:periodo[0]].index
    prima_dell_inizio = prima_dell_inizio[prima_dell_inizio < pd.Timestamp(periodo[0])]
    partenza = prima_dell_inizio.max()  # ultimo giorno comune prima del periodo
    tratto = comuni.loc[partenza:periodo[1]]
    rendimenti = np.log(tratto).diff().dropna()  # la prima riga (partenza) non ha rendimento
    return rendimenti.loc[periodo[0]:periodo[1]], partenza


def matrice_correlazione(rendimenti, nodi, metodo):
    """Matrice di correlazione con righe e colonne nell'ordine dei nodi."""
    # corr() calcola la correlazione per ogni coppia di colonne. Tutte le coppie usano gli
    # stessi giorni perché la tabella non ha NaN (giorni comuni).
    return rendimenti[nodi].corr(method=metodo)


def controlla_matrice(nome, m):
    """Controlli obbligatori su una matrice di correlazione. Ferma lo script se uno fallisce.

    Autovalori: una matrice di correlazione calcolata su una tabella completa (stessi giorni per
    tutte le coppie) è "semidefinita positiva": nessuna combinazione dei titoli può avere
    varianza negativa, e questo equivale ad avere tutti gli autovalori >= 0.
    """
    valori = m.to_numpy()  # da tabella pandas a matrice numpy (come un double[][] in Java)
    simmetrica = np.allclose(valori, valori.T)          # .T è la trasposta
    diagonale = np.allclose(np.diag(valori), 1.0)
    senza_nan = not np.isnan(valori).any()
    tra_meno1_e_1 = (np.abs(valori) <= 1 + 1e-12).all()  # 1e-12: tolleranza di arrotondamento
    # eigvalsh: autovalori di una matrice simmetrica (più preciso e veloce di eigvals).
    autovalori = np.linalg.eigvalsh(valori)
    autovalori_ok = autovalori.min() > -1e-10
    print(f"  {nome:28s} simmetrica={simmetrica} diagonale=1:{diagonale} senza NaN={senza_nan} "
          f"in [-1,1]={tra_meno1_e_1} autovalore min={autovalori.min():.4f} "
          f"max={autovalori.max():.2f}")
    # assert: se la condizione è falsa lo script si ferma con un errore (come assert in Java,
    # ma in Python è sempre attivo).
    assert simmetrica and diagonale and senza_nan and tra_meno1_e_1 and autovalori_ok, nome


def medie_per_gruppo(m, nodi):
    """Correlazione media dentro ogni gruppo e tra gruppi.

    Dentro un gruppo si usano solo le coppie sopra la diagonale: la diagonale vale sempre 1 e
    ogni coppia compare due volte (A-B e B-A), quindi la si conta una volta sola.
    Tra due gruppi diversi si usano tutte le coppie del blocco (ogni coppia compare una volta).
    """
    membri = {g: nodi.index[nodi["gruppo"] == g].tolist() for g in ORDINE_GRUPPI}
    membri["energia"] = membri["petrolio_gas"] + membri["utility"]

    medie = {}
    for g1, g2 in COPPIE_GRUPPI:
        blocco = m.loc[membri[g1], membri[g2]].to_numpy()
        if g1 == g2:
            # np.triu_indices(n, k=1): posizioni sopra la diagonale di una matrice n x n
            sopra = np.triu_indices(len(blocco), k=1)
            valori = blocco[sopra]
        else:
            valori = blocco.ravel()  # ravel() "srotola" la matrice in un vettore
        medie[f"{g1}-{g2}"] = valori.mean()
    return pd.Series(medie)


def coppie_che_cambiano(differenza, nodi, prima, dopo, quante=10):
    """Le coppie con l'aumento e la diminuzione di correlazione più grandi."""
    sopra = np.triu_indices(len(differenza), k=1)  # ogni coppia una volta sola
    righe = []
    for i, j in zip(*sopra):  # zip(*sopra) dà le coppie (i, j) una alla volta
        a, b = differenza.index[i], differenza.columns[j]
        righe.append({
            "ticker_1": a, "nome_1": nodi.loc[a, "nome"], "gruppo_1": nodi.loc[a, "gruppo"],
            "ticker_2": b, "nome_2": nodi.loc[b, "nome"], "gruppo_2": nodi.loc[b, "gruppo"],
            "corr_prima": prima.loc[a, b], "corr_dopo": dopo.loc[a, b],
            "differenza": differenza.loc[a, b],
        })
    tutte = pd.DataFrame(righe).sort_values("differenza")
    aumenti = tutte.tail(quante).iloc[::-1].assign(direzione="aumento")  # iloc[::-1] inverte
    cali = tutte.head(quante).assign(direzione="diminuzione")
    return pd.concat([aumenti, cali], ignore_index=True)


def main():
    nodi_tutti = leggi_nodi()
    comuni = pd.read_csv(FILE_COMUNI, index_col=0, parse_dates=True)
    prezzi = pd.read_csv(FILE_PREZZI, index_col=0, parse_dates=True)

    # --- Decisione 6: chi supera il 90% in ogni periodo -----------------------------------
    print("Copertura (quota di giorni con il prezzo, sull'unione dei calendari):")
    cop_prima = copertura(prezzi[nodi_tutti.index], PRIMA)
    cop_dopo = copertura(prezzi[nodi_tutti.index], DOPO)
    print(f"  minimo prima: {cop_prima.min():.1%} ({cop_prima.idxmin()}); "
          f"minimo dopo: {cop_dopo.min():.1%} ({cop_dopo.idxmin()})")
    print(f"  Hensoldt (HAG.DE): prima {cop_prima['HAG.DE']:.1%}, dopo {cop_dopo['HAG.DE']:.1%}")
    nodi_prima = cop_prima.index[cop_prima >= SOGLIA_COPERTURA].tolist()
    nodi_dopo = cop_dopo.index[cop_dopo >= SOGLIA_COPERTURA].tolist()
    assert "HAG.DE" not in nodi_prima and "HAG.DE" in nodi_dopo
    assert set(nodi_dopo) - set(nodi_prima) == {"HAG.DE"}
    print(f"  nodi prima: {len(nodi_prima)}, nodi dopo: {len(nodi_dopo)} "
          f"-> Hensoldt esclusa dal prima e inclusa nel dopo")

    # --- Rendimenti dei quattro periodi --------------------------------------------------
    # I nodi del prima devono essere esattamente le colonne di rendimenti_comuni (senza STOXX).
    assert set(nodi_prima) == set(comuni.columns) - {MERCATO}
    r_prima = comuni.loc[PRIMA[0]:PRIMA[1], nodi_prima]
    r_dopo_confronto = comuni.loc[DOPO[0]:DOPO[1], nodi_prima]
    # covid è un vettore di True/False: True per le date dentro febbraio–maggio 2020.
    # ~ = "non": teniamo le date fuori da quel periodo.
    covid = (r_prima.index >= COVID[0]) & (r_prima.index <= COVID[1])
    r_prima_senza_covid = r_prima.loc[~covid]

    # dopo_completa: ricostruita dai prezzi con Hensoldt, richiedendo lo STOXX aperto.
    r_dopo_completa, partenza = rendimenti_comuni_da_prezzi(prezzi, nodi_dopo + [MERCATO], DOPO)
    r_dopo_completa = r_dopo_completa[nodi_dopo]
    print(f"\ndopo_completa: primo rendimento calcolato dal prezzo del {partenza.date()} "
          f"(ultimo giorno comune prima del {DOPO[0]})")

    # Controllo: sugli stessi giorni, i 28 nodi comuni devono avere gli stessi rendimenti del file.
    stessi_giorni = r_dopo_completa.index.equals(r_dopo_confronto.index)
    stessi_valori = np.allclose(r_dopo_completa[nodi_prima], r_dopo_confronto)
    print(f"dopo_completa vs rendimenti_comuni.csv: stessi giorni={stessi_giorni}, "
          f"stessi rendimenti per i {len(nodi_prima)} nodi comuni={stessi_valori}")
    assert stessi_giorni and stessi_valori

    periodi = {
        "prima": r_prima,
        "dopo_confronto": r_dopo_confronto,
        "dopo_completa": r_dopo_completa,
        "prima_senza_covid": r_prima_senza_covid,
        # stessi giorni e nodi di dopo_confronto, tagliati al 31/12/2025
        "dopo_senza_2026": r_dopo_confronto.loc[:FINE_SENZA_2026],
    }

    # --- Giorni usati e controllo che prima e dopo non si sovrappongano ------------------
    print("\nGiorni usati:")
    n_giorni = pd.DataFrame({
        nome: {"n_giorni": len(r), "n_nodi": r.shape[1],
               "dal": r.index.min().date(), "al": r.index.max().date()}
        for nome, r in periodi.items()
    }).T  # .T: una riga per matrice
    print(n_giorni.to_string())
    # intersection: i giorni presenti in entrambe le tabelle (deve essere vuota)
    sovrapposti = r_prima.index.intersection(r_dopo_confronto.index)
    print(f"giorni in comune tra prima e dopo: {len(sovrapposti)}")
    assert len(sovrapposti) == 0
    assert r_prima_senza_covid.index.isin(r_prima.index).all()
    assert periodi["dopo_senza_2026"].index.isin(r_dopo_confronto.index).all()

    # --- Matrici e controlli --------------------------------------------------------------
    print("\nControlli sulle matrici:")
    matrici = {}
    for metodo in METODI:
        for nome, r in periodi.items():
            ordine = [t for t in nodi_tutti.index if t in r.columns]  # ordine per gruppo
            m = matrice_correlazione(r, ordine, metodo)
            controlla_matrice(f"{metodo}_{nome}", m)
            matrici[(metodo, nome)] = m

    # --- Riepiloghi ----------------------------------------------------------------------
    medie = pd.DataFrame({
        f"{metodo}_{nome}": medie_per_gruppo(matrici[(metodo, nome)], nodi_tutti.loc[matrici[(metodo, nome)].index])
        for metodo in METODI
        for nome in periodi
    })
    print("\nCorrelazione media per gruppo (Pearson):")
    print(medie[[f"pearson_{n}" for n in periodi]].round(3).to_string())

    prima, dopo = matrici[("pearson", "prima")], matrici[("pearson", "dopo_confronto")]
    differenza = dopo - prima
    variazioni = coppie_che_cambiano(differenza, nodi_tutti, prima, dopo)
    print("\nCoppie che cambiano di più (Pearson, dopo_confronto − prima):")
    print(variazioni[["direzione", "nome_1", "nome_2", "corr_prima", "corr_dopo", "differenza"]]
          .round(3).to_string(index=False))

    # --- Salvataggio ---------------------------------------------------------------------
    CARTELLA_OUT.mkdir(parents=True, exist_ok=True)
    for (metodo, nome), m in matrici.items():
        m.to_csv(CARTELLA_OUT / f"{metodo}_{nome}.csv", index_label="ticker")
    differenza.to_csv(CARTELLA_OUT / "differenza_pearson.csv", index_label="ticker")
    n_giorni.to_csv(CARTELLA_OUT / "n_giorni.csv", index_label="matrice")
    medie.to_csv(CARTELLA_OUT / "medie_gruppi.csv", index_label="coppia_gruppi")
    variazioni.to_csv(CARTELLA_OUT / "coppie_variazione.csv", index=False)
    print(f"\nscritti {len(matrici) + 4} file in {CARTELLA_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
