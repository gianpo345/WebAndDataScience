"""Pulisce i prezzi scaricati da Yahoo Finance e calcola i rendimenti logaritmici giornalieri.

Legge i file grezzi di data/raw/yahoo/ (scaricati da scarica_prezzi.py) e applica:
- decisione 1: i rendimenti partono dal 01/01/2018 (i prezzi di dicembre 2017 servono solo
  per calcolare il primo rendimento);
- decisione 3: rendimenti logaritmici, r_t = ln(P_t / P_t-1), su prezzi già corretti
  per dividendi e frazionamenti;
- decisione 11: le righe con volume 0 e prezzo uguale al giorno prima sono giorni di borsa
  chiusa (righe finte di Yahoo); si producono due tabelle di rendimenti:
    * rendimenti_titoli: ogni titolo con il proprio calendario (parti 1 e 3);
    * rendimenti_comuni: solo i giorni in cui tutte le serie sono aperte (parte 2, la rete).

Uso, dalla cartella principale del progetto:
    python src/yahoo/calcola_rendimenti.py

Risultato (formato "largo": una riga per giorno, una colonna per ticker):
- data/interim/prezzi_puliti.csv      prezzi di chiusura senza le righe finte
- data/processed/rendimenti_titoli.csv
- data/processed/rendimenti_comuni.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_RAW = RADICE / "data" / "raw" / "yahoo"
FILE_PREZZI = RADICE / "data" / "interim" / "prezzi_puliti.csv"
FILE_TITOLI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_COMUNI = RADICE / "data" / "processed" / "rendimenti_comuni.csv"

INIZIO_ANALISI = "2018-01-01"  # primo giorno del periodo di analisi (decisione 1)


def leggi_prezzi():
    """Legge i prezzi di chiusura di tutti i titoli e toglie le righe finte.

    Il riepilogo più recente (scritto da scarica_prezzi.py) dice per ogni ticker il nome del
    suo file e se ha lo storico completo. Restituisce:
    - una tabella con una colonna per ticker (prezzi di chiusura, NaN nei giorni di chiusura);
    - la lista dei ticker con storico completo.
    """
    # sorted(...)[-1] prende l'ultimo file in ordine alfabetico: siccome nel nome c'è la data
    # in formato anno-mese-giorno, l'ultimo in ordine alfabetico è anche il più recente.
    file_riepilogo = sorted(CARTELLA_RAW.glob("riepilogo_*.csv"))[-1]
    riepilogo = pd.read_csv(file_riepilogo)
    print(f"letto {file_riepilogo.relative_to(RADICE)}")

    prezzi = {}  # dizionario ticker -> serie dei prezzi (come una Map<String, Serie> in Java)
    for _, riga in riepilogo.iterrows():  # iterrows() scorre la tabella una riga alla volta
        # index_col=0: la prima colonna (la data) diventa l'indice;
        # parse_dates=True: le date vengono lette come date e non come testo.
        grezzo = pd.read_csv(CARTELLA_RAW / riga["file"], index_col=0, parse_dates=True)

        # Riga finta = volume 0 E prezzo uguale al giorno prima (decisione 11, punto 1).
        # diff() calcola la differenza con la riga precedente; & è "e" tra due condizioni
        # (con le tabelle pandas si usa & e non "and").
        finta = (grezzo["Volume"] == 0) & (grezzo["Close"].diff() == 0)
        # ~ significa "non": teniamo solo le righe NON finte.
        prezzi[riga["ticker"]] = grezzo.loc[~finta, "Close"]
        if finta.sum() > 0:
            print(f"  {riga['ticker']}: tolte {finta.sum()} righe finte")

    # Unendo le serie in una tabella, pandas allinea le date: l'indice diventa l'unione di
    # tutti i giorni, e dove un titolo non ha il prezzo mette NaN.
    tabella = pd.DataFrame(prezzi).sort_index()
    completi = riepilogo.loc[riepilogo["storico_completo"], "ticker"].tolist()
    return tabella, completi


def rendimenti_per_titolo(prezzi):
    """Opzione B: ogni titolo con il proprio calendario.

    Per ogni colonna si tolgono prima i giorni senza prezzo (dropna) e poi si calcola il
    rendimento. Così, nel giorno in cui una borsa riapre, il rendimento va dall'ultimo prezzo
    prima della chiusura al prezzo di riapertura (copre anche i giorni di chiusura).
    Se invece si calcolasse il rendimento con i NaN dentro, il giorno di riapertura
    risulterebbe NaN e il movimento di quei giorni andrebbe perso.
    """
    colonne = {}
    for ticker in prezzi.columns:
        serie = prezzi[ticker].dropna()
        # np.log(serie) è il logaritmo di ogni prezzo; diff() fa ln(P_t) - ln(P_t-1),
        # che è uguale a ln(P_t / P_t-1): il rendimento logaritmico.
        colonne[ticker] = np.log(serie).diff()
    # Ricostruisce la tabella sull'unione dei giorni (NaN dove la borsa era chiusa)
    # e toglie le righe in cui non c'è nessun rendimento (il primo giorno).
    return pd.DataFrame(colonne).reindex(prezzi.index).dropna(how="all")


def rendimenti_giorni_comuni(prezzi, completi):
    """Opzione A: solo i giorni in cui tutte le serie con storico completo sono aperte.

    Prima si tengono solo i giorni comuni (dropna sulle righe), POI si calcolano i rendimenti:
    in questo ordine, dopo un giorno tolto il rendimento copre lo stesso periodo per tutti.
    Hensoldt (storico dal 2020) è esclusa, altrimenti i giorni comuni partirebbero dal 2020.
    """
    comuni = prezzi[completi].dropna()  # dropna() senza argomenti toglie le righe con almeno un NaN
    return np.log(comuni).diff().dropna()


def controlla(nome, tabella):
    """Stampa alcuni controlli su una tabella di rendimenti."""
    print(f"\n--- {nome}: {len(tabella)} giorni, {tabella.shape[1]} serie, "
          f"dal {tabella.index.min().date()} al {tabella.index.max().date()}")
    # abs() = valore assoluto; max() = massimo per colonna; idxmax() = in che giorno.
    controllo = pd.DataFrame({
        "giorni_con_dato": tabella.notna().sum(),
        "rend_max_assoluto": tabella.abs().max().round(3),
        "giorno_max": tabella.abs().idxmax().dt.date,
    }).sort_values("rend_max_assoluto", ascending=False)
    print(controllo.head(8).to_string())


def main():
    prezzi, completi = leggi_prezzi()
    print(f"\nprezzi: {len(prezzi)} giorni (unione dei calendari), {prezzi.shape[1]} serie")

    # I rendimenti si calcolano sui prezzi da dicembre 2017 e solo DOPO si tagliano al periodo
    # di analisi: così il rendimento del 2 gennaio 2018 esiste (usa il prezzo di fine 2017).
    # .loc[INIZIO_ANALISI:] tiene le righe dalla data indicata in poi.
    titoli = rendimenti_per_titolo(prezzi).loc[INIZIO_ANALISI:]
    comuni = rendimenti_giorni_comuni(prezzi, completi).loc[INIZIO_ANALISI:]

    for percorso, tabella in [(FILE_PREZZI, prezzi), (FILE_TITOLI, titoli), (FILE_COMUNI, comuni)]:
        percorso.parent.mkdir(parents=True, exist_ok=True)
        tabella.to_csv(percorso, index_label="data")
        print(f"scritto {percorso.relative_to(RADICE)}")

    controlla("rendimenti_titoli", titoli)
    controlla("rendimenti_comuni", comuni)
    persi = len(titoli) - len(comuni)
    print(f"\ngiorni comuni persi rispetto all'unione dei calendari: {persi} ({persi / len(titoli):.1%})")


if __name__ == "__main__":
    main()
