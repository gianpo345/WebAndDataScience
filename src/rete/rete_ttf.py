"""Analisi aggiuntiva: la rete di correlazioni con il prezzo del gas TTF come nodo (punto 5).

Domande: quali titoli sono legati al gas? Il gas fa da ponte tra difesa ed energia? Come cambia la
sua posizione nella rete dopo l'invasione? Scelte nella decisione 18 (e decisione 4 per il TTF).

Dati: TTF giornaliero dal dataset Zenodo di Shpyrko, Lavrentiev, Rudichenko (2026), CC BY 4.0,
file data/raw/ttf/TTF.xlsx (contratto front month, 04/01/2021 – 31/03/2026), più i prezzi puliti
dei titoli (data/interim/prezzi_puliti.csv).

Periodi:
- prima_ttf            04/01/2021 – 31/12/2021 (il primo rendimento è il 05/01/2021: il TTF parte il 04/01)
- dopo_ttf             01/03/2022 – 31/03/2026
- dopo_ttf_senza_2026  01/03/2022 – 31/12/2025 (controllo: marzo 2026 contiene lo shock iraniano sul gas)

Nodi: 28 aziende (Hensoldt compresa, se supera il 90% dei giorni in tutti i periodi: decisione 6),
Brent e TTF = 30 nodi. Lo STOXX non è un nodo ma deve essere aperto (decisione 11).

Il metodo è quello dei punti 1–4, con le funzioni importate dagli altri script di src/rete/.

Uso, dalla cartella principale del progetto (dopo calcola_rendimenti.py):
    python src/rete/rete_ttf.py

Risultato, in data/processed/rete_ttf/:
- controlli_ttf.csv          rendimenti più grandi di TTF e Brent, con il controllo sui cambi di contratto
- copertura.csv, n_giorni.csv
- pearson_<periodo>.csv, spearman_<periodo>.csv     matrici (TTF in fondo)
- correlazioni_ttf.csv       correlazione di ogni nodo con il TTF, con intervallo di confidenza al 95%
- <tipo>_<periodo>_archi.csv e .graphml             MST, rete a densità 0,25, rete completa
- partizione_<tipo>_<periodo>.csv                   comunità di Louvain
- betweenness.csv, forza.csv, riepilogo.csv
"""

from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

from calcola_correlazioni import (ORDINE_GRUPPI, controlla_matrice, copertura, leggi_nodi,
                                  matrice_correlazione, rendimenti_comuni_da_prezzi)
from costruisci_rete import (aggiungi_archi, coppie_da_matrice, costruisci_mst, costruisci_soglia,
                             descrivi_rete, grafo_vuoto, tabella_archi)
from titoli_ponte import betweenness, forza_altro_settore
from trova_comunita import analizza

RADICE = Path(__file__).resolve().parents[2]
FILE_TTF = RADICE / "data" / "raw" / "ttf" / "TTF.xlsx"
FILE_PREZZI = RADICE / "data" / "interim" / "prezzi_puliti.csv"
CARTELLA_OUT = RADICE / "data" / "processed" / "rete_ttf"

TTF = "TTF"        # "ticker" del nodo del gas
MERCATO = "^STOXX"
PERIODI = {
    "prima_ttf": ("2021-01-05", "2021-12-31"),
    "dopo_ttf": ("2022-03-01", "2026-03-31"),
    "dopo_ttf_senza_2026": ("2022-03-01", "2025-12-31"),
}
SOGLIA_COPERTURA = 0.90
DENSITA = 0.25
METODI = ["pearson", "spearman"]
GRUPPI = ORDINE_GRUPPI + ["gas"]
Z_95 = 1.959964  # quantile della normale per un intervallo al 95%


# --- Dati ---------------------------------------------------------------------------------------

def leggi_ttf():
    """Prezzo del TTF come serie con indice = data."""
    ttf = pd.read_excel(FILE_TTF)  # openpyxl legge il file .xlsx
    return ttf.set_index("date")["price_gas_ttf"].rename(TTF)


def giorni_di_roll(indice, regola):
    """Date approssimate dei cambi di contratto ("roll") di un future front month.

    Un future ha una scadenza: la serie "front month" segue sempre il contratto più vicino, e quando
    questo scade passa al successivo. Il prezzo del nuovo contratto può essere diverso da quello
    vecchio anche se il mercato non si è mosso: nel giorno del cambio compare un salto finto.
    Il dataset non dice quale contratto è usato ogni giorno, quindi le date si stimano dal calendario:
    - TTF (ICE Endex): il contratto smette di essere scambiato due giorni lavorativi prima dell'inizio
      del mese di consegna, quindi la serie cambia contratto circa l'ULTIMO giorno di borsa del mese;
    - Brent (BZ=F): il contratto scade l'ultimo giorno lavorativo del secondo mese prima della
      consegna, quindi la serie cambia contratto circa il PRIMO giorno di borsa del mese.
    """
    giorni = pd.Series(indice, index=indice)
    mese = giorni.dt.to_period("M")  # anno-mese di ogni giorno
    if regola == "ultimo":
        return set(giorni.groupby(mese).max())
    return set(giorni.groupby(mese).min())


def controlla_serie(prezzo, regola, nome):
    """Rendimenti più grandi e confronto con i giorni di roll (+-1 giorno di borsa)."""
    prezzo = prezzo.dropna()
    rend = np.log(prezzo).diff().dropna()
    indice = list(rend.index)
    roll = giorni_di_roll(rend.index, regola)
    # "vicino a un roll": il giorno stesso, quello prima o quello dopo
    vicini = set()
    for g in roll:
        i = indice.index(g)
        vicini.update(indice[max(i - 1, 0): i + 2])
    grandi = rend.abs().sort_values(ascending=False).head(10)
    tab = pd.DataFrame({"serie": nome, "data": grandi.index.date, "rendimento": rend.loc[grandi.index].round(4),
                        "vicino_a_roll": [d in vicini for d in grandi.index]})
    quota_attesa = len(vicini) / len(rend)
    media_roll = rend.abs()[rend.index.isin(list(roll))].mean()
    media_altri = rend.abs()[~rend.index.isin(list(roll))].mean()
    print(f"  {nome}: {tab['vicino_a_roll'].sum()} dei 10 rendimenti più grandi vicini a un roll "
          f"(atteso per caso: {quota_attesa:.0%} = {10 * quota_attesa:.1f}); |rendimento| medio nei giorni di "
          f"roll {media_roll:.4f} contro {media_altri:.4f} negli altri")
    return tab


def leggi_nodi_ttf():
    """I nodi del punto 1 (aziende + Brent) più il TTF, con gruppo "gas", in fondo."""
    nodi = leggi_nodi()
    nodi["gruppo"] = nodi["gruppo"].astype(str)  # da categoria a testo, per poter aggiungere "gas"
    nodi.loc[TTF] = {"nome": "Gas TTF (front month)", "gruppo": "gas"}
    return nodi


# --- Analisi di un periodo -----------------------------------------------------------------------------

def correlazioni_con_ttf(m_pearson, m_spearman, n):
    """Correlazione di ogni nodo con il TTF e intervallo di confidenza al 95% (z di Fisher).

    z = artanh(r) è circa normale con errore standard 1/sqrt(n-3): l'intervallo si calcola su z e
    si riporta sulla scala di r con tanh. Con pochi giorni (prima: circa 235) l'intervallo è largo.
    """
    r = m_pearson[TTF].drop(TTF)
    z = np.arctanh(r)
    se = 1 / np.sqrt(n - 3)
    return pd.DataFrame({"r": r, "ci_basso": np.tanh(z - Z_95 * se), "ci_alto": np.tanh(z + Z_95 * se),
                         "r_spearman": m_spearman[TTF].drop(TTF), "n": n})


def quota_percorsi_via(mst, nodi, via=TTF):
    """Quota delle coppie (difesa, energia) il cui percorso nell'MST passa per il nodo `via`.

    Nell'albero il percorso tra due nodi è unico: se passa per il TTF, il gas "sta in mezzo"
    tra quel titolo della difesa e quel titolo dell'energia.
    """
    difesa = [n for n in mst if nodi.loc[n, "gruppo"] == "difesa"]
    energia = [n for n in mst if nodi.loc[n, "gruppo"] in ("petrolio_gas", "utility")]
    passano = sum(via in nx.shortest_path(mst, d, e)[1:-1] for d in difesa for e in energia)
    return passano / (len(difesa) * len(energia))


def comunita_del_ttf(partizione):
    """Nomi dei nodi che stanno nella stessa comunità del TTF."""
    c = partizione.set_index("ticker").loc[TTF, "comunita"]
    altri = partizione[(partizione["comunita"] == c) & (partizione["ticker"] != TTF)]
    return ", ".join(altri["nome"]) if len(altri) else "(da solo)"


def main():
    CARTELLA_OUT.mkdir(parents=True, exist_ok=True)
    nodi = leggi_nodi_ttf()
    ttf = leggi_ttf()
    prezzi = pd.read_csv(FILE_PREZZI, index_col=0, parse_dates=True)

    # --- Controlli sul TTF ----------------------------------------------------------------------
    print(f"TTF: {len(ttf)} giorni, dal {ttf.index.min().date()} al {ttf.index.max().date()}, "
          f"date duplicate: {ttf.index.duplicated().sum()}, valori mancanti: {ttf.isna().sum()}")
    salti = ttf.index.to_series().diff().dt.days
    print(f"  buchi di più di 4 giorni: {[(d.date(), int(s)) for d, s in salti[salti > 4].items()]}")
    pasqua = np.log(ttf).diff().loc["2024-04-02"]
    print(f"  Pasqua 2024: rendimento del 02/04/2024 (dopo 5 giorni di chiusura) = {pasqua:.3f}")
    print("Cambi di contratto (roll):")
    controlli = pd.concat([
        controlla_serie(ttf, "ultimo", "TTF"),
        controlla_serie(prezzi["BZ=F"].loc["2021-01-01":"2026-03-31"], "primo", "Brent"),
    ])
    print(controlli.to_string(index=False))

    # --- Allineamento (decisione 11) -------------------------------------------------------------
    prezzi = prezzi.join(ttf, how="left")  # aggiunge la colonna del TTF sui giorni dei titoli
    colonne = list(nodi.index) + [MERCATO]
    print("\nGiorni comuni (tutti i nodi + STOXX), senza e con il TTF:")
    rendimenti, giorni = {}, {}
    for periodo, (inizio, fine) in PERIODI.items():
        senza = prezzi.loc[inizio:fine, [c for c in colonne if c != TTF]].dropna()
        con = prezzi.loc[inizio:fine, colonne].dropna()
        r, partenza = rendimenti_comuni_da_prezzi(prezzi, colonne, (inizio, fine))
        rendimenti[periodo] = r[list(nodi.index)]
        giorni[periodo] = {"n_giorni": len(r), "dal": r.index.min().date(), "al": r.index.max().date(),
                           "giorni_comuni_senza_ttf": len(senza), "giorni_comuni_con_ttf": len(con),
                           "giorni_persi_per_ttf": len(senza) - len(con)}
        print(f"  {periodo:20s} senza TTF {len(senza)}, con TTF {len(con)} (persi {len(senza) - len(con)}); "
              f"rendimenti: {len(r)} dal {r.index.min().date()} (partenza {partenza.date()})")

    # --- Decisione 6: copertura -------------------------------------------------------------------
    cop = pd.DataFrame({p: copertura(prezzi[list(nodi.index)], periodo) for p, periodo in PERIODI.items()})
    print(f"\nCopertura minima per periodo: {cop.min().round(3).to_dict()}; Hensoldt: {cop.loc['HAG.DE'].round(3).to_dict()}")
    assert (cop >= SOGLIA_COPERTURA).all().all(), "un nodo sotto il 90%: rivedere i nodi"

    # --- Matrici, reti, comunità, ponti per ogni periodo -----------------------------------------------
    righe, tabelle_ttf, colonne_bet, forze = [], [], {}, []
    for periodo, r in rendimenti.items():
        n = len(r)
        matrici = {}
        for metodo in METODI:
            m = matrice_correlazione(r, list(nodi.index), metodo)
            controlla_matrice(f"{metodo}_{periodo}", m)
            m.to_csv(CARTELLA_OUT / f"{metodo}_{periodo}.csv", index_label="ticker")
            matrici[metodo] = m
        tabelle_ttf.append(correlazioni_con_ttf(matrici["pearson"], matrici["spearman"], n).assign(periodo=periodo))

        coppie = coppie_da_matrice(matrici["pearson"], n)
        reti = {
            "mst": costruisci_mst(nodi, coppie),
            "densita": costruisci_soglia(nodi, coppie, densita=DENSITA),
            "completa": aggiungi_archi(grafo_vuoto(nodi, coppie), coppie[coppie["correlazione"] > 0]),
        }
        for tipo, g in reti.items():
            tabella_archi(g).to_csv(CARTELLA_OUT / f"{tipo}_{periodo}_archi.csv", index=False)
            nx.write_graphml(g, CARTELLA_OUT / f"{tipo}_{periodo}.graphml")

        descr_mst = descrivi_rete(reti["mst"], "mst", gruppi=GRUPPI,
                                  vicini_di={"ttf": TTF, "brent": "BZ=F", "snam": "SRG.MI"})
        descr_den = descrivi_rete(reti["densita"], "densita", gruppi=GRUPPI)
        bet_mst = betweenness(reti["mst"])
        colonne_bet[f"mst_{periodo}"] = bet_mst

        riga = {"periodo": periodo, "n_giorni": n,
                "ttf_vicini_mst": descr_mst["vicini_ttf"], "brent_vicini_mst": descr_mst["vicini_brent"],
                "ttf_betweenness_mst": round(bet_mst[TTF], 3),
                "ttf_quota_percorsi_difesa_energia_mst": round(quota_percorsi_via(reti["mst"], nodi), 3),
                "mst_archi_deboli": descr_mst["archi_deboli"],
                "ttf_grado_densita": reti["densita"].degree(TTF),
                "ttf_vicini_densita": ", ".join(nodi.loc[v, "nome"] for v in reti["densita"].neighbors(TTF)),
                "densita_archi": descr_den["archi"], "densita_correlazione_min": descr_den["correlazione_min"],
                "densita_componenti": descr_den["componenti"], "densita_isolati": descr_den["isolati"],
                "densita_archi_difesa_energia": descr_den["archi_difesa_energia"]}
        for tipo in ["densita", "completa"]:
            riepilogo_comunita, partizione, _, _, _ = analizza(f"{tipo}_{periodo}", reti[tipo], nodi)
            partizione.to_csv(CARTELLA_OUT / f"partizione_{tipo}_{periodo}.csv", index=False)
            riga.update({f"{tipo}_n_comunita": riepilogo_comunita["n_comunita"],
                         f"{tipo}_modularita": riepilogo_comunita["modularita_louvain"],
                         f"{tipo}_partizioni_distinte": riepilogo_comunita["partizioni_distinte"],
                         f"{tipo}_comunita_ttf": comunita_del_ttf(partizione)})
        # Forza verso i settori: per tutti i nodi (come nel punto 4) e, per il TTF, settore per settore
        forze += [dict(f, periodo=periodo) for f in forza_altro_settore(matrici["pearson"], nodi)]
        for gruppo in ["difesa", "petrolio_gas", "utility"]:
            membri = nodi.index[nodi["gruppo"] == gruppo]
            riga[f"ttf_forza_{gruppo}"] = round(matrici["pearson"].loc[TTF, membri].mean(), 3)
        riga["ttf_r_brent"] = round(matrici["pearson"].loc[TTF, "BZ=F"], 3)
        righe.append(riga)

    # --- Salvataggio ------------------------------------------------------------------------------
    riepilogo = pd.DataFrame(righe).set_index("periodo")
    corr_ttf = pd.concat(tabelle_ttf).reset_index(names="ticker")
    corr_ttf.insert(1, "nome", nodi["nome"].reindex(corr_ttf["ticker"]).to_numpy())
    corr_ttf.insert(2, "gruppo", nodi["gruppo"].reindex(corr_ttf["ticker"]).to_numpy())
    bet = pd.DataFrame(colonne_bet)
    bet.insert(0, "nome", nodi["nome"].reindex(bet.index))
    bet.insert(1, "gruppo", nodi["gruppo"].reindex(bet.index))

    controlli.to_csv(CARTELLA_OUT / "controlli_ttf.csv", index=False)
    cop.to_csv(CARTELLA_OUT / "copertura.csv", index_label="ticker")
    pd.DataFrame(giorni).T.to_csv(CARTELLA_OUT / "n_giorni.csv", index_label="periodo")
    corr_ttf.to_csv(CARTELLA_OUT / "correlazioni_ttf.csv", index=False)
    bet.to_csv(CARTELLA_OUT / "betweenness.csv", index_label="ticker")
    pd.DataFrame(forze).to_csv(CARTELLA_OUT / "forza.csv", index=False)
    riepilogo.to_csv(CARTELLA_OUT / "riepilogo.csv")

    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 120)
    print("\nRiepilogo:")
    print(riepilogo.T.to_string())
    print("\nCorrelazioni con il TTF (Pearson), le 8 più alte nel dopo:")
    tab = corr_ttf.pivot_table(index="nome", columns="periodo", values="r")[list(PERIODI)]
    print(tab.sort_values("dopo_ttf", ascending=False).head(8).round(3).to_string())
    print(f"\nfile scritti in {CARTELLA_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
