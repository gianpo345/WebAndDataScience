"""Allinea le notizie GDELT ai giorni di borsa di ogni titolo e le unisce ai rendimenti.

Serve alla parte 1 (tono delle notizie e rendimenti). Applica la decisione 13:
- ogni titolo usa il proprio calendario di borsa, lo stesso di data/processed/rendimenti_titoli.csv
  (decisione 11, opzione B);
- al giorno di borsa t di un titolo vanno le notizie della FINESTRA che va dal giorno dopo il
  suo giorno di borsa precedente fino a t compreso: il lunedì riceve sabato, domenica e lunedì;
  dopo una festività della sua borsa riceve anche i giorni di chiusura. È lo stesso periodo
  coperto dal rendimento di quel giorno;
- i giorni GDELT restano giorni di calendario in ora italiana, senza taglio all'orario di
  chiusura delle borse: il confronto con il giorno dopo si fa nell'analisi;
- nella finestra: volume relativo = articoli del tema sommati / articoli totali sommati;
  tono = media pesata per il numero di articoli; la deviazione standard del tono non si può
  ricombinare in modo esatto e non viene riportata;
- giorni mancanti: se tutta la finestra è mancante i valori restano vuoti, se una parte è
  mancante si calcolano sui giorni presenti (flag finestra_parziale); un giorno con copertura
  bassa nella finestra passa il flag copertura_bassa al giorno di borsa.

Uso, dalla cartella principale del progetto (dopo pulisci_gdelt.py e calcola_rendimenti.py):
    python src/gdelt/allinea_gdelt.py

Risultato: data/processed/notizie_rendimenti.csv, formato lungo, una riga per giorno di borsa e
titolo (28 aziende e Brent). Il rendimento dello STOXX Europe 600 dello stesso giorno è nella
colonna rend_mercato (vuota nei giorni in cui lo STOXX non quota, decisione 11 punto 3).
"""

from pathlib import Path

import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
FILE_GDELT = RADICE / "data" / "interim" / "gdelt_giornaliero.csv"
FILE_PREZZI = RADICE / "data" / "interim" / "prezzi_puliti.csv"
FILE_RENDIMENTI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_TITOLI = RADICE / "config" / "tickers.csv"
FILE_OUT = RADICE / "data" / "processed" / "notizie_rendimenti.csv"

MERCATO = "^STOXX"
TEMI = ["dif", "en", "gas"]  # difesa, energia, gas (decisione 10)
TONI = ["tono_medio", "tono_positivo", "tono_negativo"]


def prepara_giorni(gdelt):
    """Colonne da sommare nella finestra: conteggi e toni moltiplicati per il numero di articoli."""
    somme = pd.DataFrame(index=gdelt.index)
    somme["n_totale"] = gdelt["n_totale"]
    for tema in TEMI:
        n = gdelt[f"{tema}_n_articoli"]
        somme[f"{tema}_n_articoli"] = n
        for tono in TONI:
            somme[f"{tema}_{tono}_x_n"] = gdelt[f"{tema}_{tono}"] * n
    somme["mancante"] = gdelt["mancante"].astype(int)
    somme["copertura_bassa"] = gdelt["copertura_bassa"].astype(int)
    return somme


def notizie_per_titolo(somme, giorni_borsa):
    """Somma i giorni di calendario nella finestra di ogni giorno di borsa.

    searchsorted trova, per ogni giorno di calendario, il primo giorno di borsa uguale o
    successivo: è il giorno di borsa a cui vanno le notizie di quel giorno.
    """
    posizione = giorni_borsa.searchsorted(somme.index, side="left")
    dentro = posizione < len(giorni_borsa)  # i giorni dopo l'ultimo giorno di borsa non servono
    fine_finestra = giorni_borsa[posizione[dentro]]
    gruppi = somme[dentro].groupby(fine_finestra)

    # min_count=1: se tutti i giorni della finestra sono vuoti la somma resta vuota (non 0)
    tab = gruppi.sum(min_count=1)

    # Lunghezza della finestra in giorni di calendario, dal calendario di borsa: giorni tra il
    # giorno di borsa precedente (escluso) e t (compreso). I giorni della finestra che non sono
    # nella tabella GDELT (prima del 01/01/2018: il rendimento del 02/01/2018 parte dal
    # 29/12/2017) contano come mancanti, come i giorni assenti nella fonte.
    lunghezza = pd.Series(giorni_borsa, index=giorni_borsa).diff().dt.days
    tab = tab.join(lunghezza.rename("n_giorni_finestra"))
    tab["mancante"] += tab["n_giorni_finestra"] - gruppi.size()

    out = pd.DataFrame(index=tab.index)
    out["n_giorni_finestra"] = tab["n_giorni_finestra"].astype("Int64")
    out["giorni_mancanti"] = tab["mancante"].astype("Int64")
    out["finestra_parziale"] = (tab["mancante"] > 0) & (tab["mancante"] < tab["n_giorni_finestra"])
    out["copertura_bassa"] = tab["copertura_bassa"] > 0
    out["n_totale"] = tab["n_totale"]
    for tema in TEMI:
        n = tab[f"{tema}_n_articoli"]
        out[f"{tema}_n_articoli"] = n
        out[f"{tema}_volume_relativo"] = n / tab["n_totale"]
        for tono in TONI:
            out[f"{tema}_{tono}"] = tab[f"{tema}_{tono}_x_n"] / n
    return out


def main():
    gdelt = pd.read_csv(FILE_GDELT, index_col="giorno", parse_dates=True)
    prezzi = pd.read_csv(FILE_PREZZI, index_col="data", parse_dates=True)
    rendimenti = pd.read_csv(FILE_RENDIMENTI, index_col="data", parse_dates=True)
    titoli = pd.read_csv(FILE_TITOLI).set_index("ticker")
    for percorso in [FILE_GDELT, FILE_PREZZI, FILE_RENDIMENTI]:
        print(f"letto {percorso.relative_to(RADICE)}")

    somme = prepara_giorni(gdelt)
    mercato = rendimenti[MERCATO].rename("rend_mercato")

    parti = []
    for ticker in rendimenti.columns.drop(MERCATO):
        # giorni di borsa del titolo = giorni con un prezzo (senza le righe finte di Yahoo);
        # comprendono anche il primo giorno, che serve come inizio della prima finestra
        giorni_borsa = prezzi[ticker].dropna().index
        notizie = notizie_per_titolo(somme, giorni_borsa)

        rend = rendimenti[ticker].dropna().rename("rendimento")
        parte = (rend.to_frame()
                 .join(mercato)
                 .join(notizie, how="left"))
        parte.insert(0, "ticker", ticker)
        for colonna in ["nome", "settore", "sottosettore", "paese"]:
            parte.insert(parte.columns.get_loc("rendimento"), colonna, titoli.loc[ticker, colonna])
        parti.append(parte)

    tabella = pd.concat(parti)
    tabella.index.name = "data"
    tabella = tabella.reset_index().sort_values(["ticker", "data"])

    # Controlli
    if tabella["n_giorni_finestra"].isna().any():
        raise ValueError("ci sono giorni di borsa senza finestra di notizie")
    print(f"\nrighe: {len(tabella)}, titoli: {tabella['ticker'].nunique()}, "
          f"dal {tabella['data'].min().date()} al {tabella['data'].max().date()}")
    print("\ngiorni di calendario per finestra (numero di righe):")
    print(tabella["n_giorni_finestra"].value_counts().sort_index().to_string())
    print(f"\nrighe con finestra del tutto mancante: {tabella['dif_tono_medio'].isna().sum()}")
    print(f"righe con finestra parziale: {tabella['finestra_parziale'].sum()}")
    print(f"righe con copertura bassa nella finestra: {tabella['copertura_bassa'].sum()}")
    print(f"righe senza rendimento del mercato: {tabella['rend_mercato'].isna().sum()}")

    FILE_OUT.parent.mkdir(parents=True, exist_ok=True)
    tabella.to_csv(FILE_OUT, index=False)
    print(f"\nscritto {FILE_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
