"""Costruisce i portafogli settoriali giornalieri: difesa ed energia (petrolio e gas + utility).

Un portafoglio riassume un settore in una sola serie: ogni giorno il suo rendimento è la media
dei rendimenti dei titoli del settore. Serve soprattutto alla parte 1 (notizie e rendimenti dei
due settori) e all'EDA (confronto dei settori prima e dopo il 24/02/2022).

Scelte:
- pesi uguali: ogni titolo conta uguale, ogni giorno (portafoglio "ribilanciato" ogni giorno).
  Con i pesi per capitalizzazione Shell o BP peserebbero molto più di Babcock, e servirebbero
  i dati di capitalizzazione giorno per giorno, che non abbiamo;
- si fa la media dei rendimenti SEMPLICI e poi la si trasforma in logaritmo: il rendimento di
  un portafoglio è la media dei rendimenti semplici dei titoli, non dei logaritmici (la media
  dei logaritmici è solo un'approssimazione);
- si parte da rendimenti_titoli (ogni titolo con il suo calendario, decisione 11): ogni giorno
  la media è fatta sui titoli che hanno il dato. Hensoldt entra dal 2020 (decisione 6).

Portafogli (dalle colonne "settore" e "sottosettore" di config/tickers.csv):
- difesa: le 10 aziende della difesa;
- energia: le 18 aziende dell'energia;
- petrolio_gas: le 9 dell'ETF EXH1 (compresa Snam, sottosettore infrastrutture_gas);
- utility: le 8 dell'ETF EXH9 più Uniper.
Brent e STOXX Europe 600 non entrano in nessun portafoglio.

Uso, dalla cartella principale del progetto (dopo calcola_rendimenti.py):
    python src/yahoo/calcola_portafogli.py

Risultato: data/processed/portafogli.csv, una riga per giorno; per ogni portafoglio una colonna
con il rendimento logaritmico e una (n_<portafoglio>) con il numero di titoli usati quel giorno.
"""

from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
FILE_RENDIMENTI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_OUT = RADICE / "data" / "processed" / "portafogli.csv"


def composizione():
    """Restituisce un dizionario: nome del portafoglio -> lista dei suoi ticker."""
    titoli = pd.read_csv(RADICE / "config" / "tickers.csv")
    # .isin([...]) vale True se il valore è uno di quelli nella lista
    petrolio_gas = titoli["sottosettore"].isin(["petrolio_gas", "infrastrutture_gas"])
    return {
        "difesa": titoli.loc[titoli["settore"] == "difesa", "ticker"].tolist(),
        "energia": titoli.loc[titoli["settore"] == "energia", "ticker"].tolist(),
        "petrolio_gas": titoli.loc[petrolio_gas, "ticker"].tolist(),
        "utility": titoli.loc[titoli["sottosettore"] == "utility", "ticker"].tolist(),
    }


def rendimento_portafoglio(rend_log):
    """Rendimento logaritmico giornaliero di un portafoglio a pesi uguali.

    rend_log: tabella con una colonna per titolo (rendimenti logaritmici, NaN se la borsa
    era chiusa). Passaggi:
    1. da logaritmico a semplice: R = e^r - 1 (np.expm1 fa proprio e^r - 1, con più precisione);
    2. media per riga (axis=1 vuol dire "lungo le colonne", cioè una media per ogni giorno);
       mean() ignora i NaN, quindi la media è sui soli titoli aperti quel giorno;
    3. da semplice di nuovo a logaritmico: r = ln(1 + R) (np.log1p fa ln(1 + R)).
    """
    semplici = np.expm1(rend_log)
    media = semplici.mean(axis=1)
    return np.log1p(media)


def main():
    rendimenti = pd.read_csv(FILE_RENDIMENTI, index_col=0, parse_dates=True)
    print(f"letto {FILE_RENDIMENTI.relative_to(RADICE)}: {rendimenti.shape[0]} giorni")

    colonne = {}
    for nome, ticker in composizione().items():
        colonne[nome] = rendimento_portafoglio(rendimenti[ticker])
        # notna() vale True dove c'è il dato; sum(axis=1) conta i titoli con il dato ogni giorno
        colonne[f"n_{nome}"] = rendimenti[ticker].notna().sum(axis=1)
        print(f"  {nome}: {len(ticker)} titoli")

    portafogli = pd.DataFrame(colonne)
    FILE_OUT.parent.mkdir(parents=True, exist_ok=True)
    portafogli.to_csv(FILE_OUT, index_label="data")
    print(f"\nscritto {FILE_OUT.relative_to(RADICE)}")

    # Controlli: quanti giorni, e quanti giorni con pochi titoli (meno della metà del settore)
    print()
    for nome, ticker in composizione().items():
        n = portafogli[f"n_{nome}"]
        pochi = (n < len(ticker) / 2) & (n > 0)
        print(f"{nome:13s} giorni con dato: {(n > 0).sum()}, con meno della metà dei titoli: {pochi.sum()}")
    # Rendimento cumulato: la somma dei rendimenti logaritmici = ln(valore finale / iniziale)
    cumulato = np.expm1(portafogli[list(composizione())].sum())
    print("\nrendimento totale 2018-2026 (pesi uguali, ribilanciato ogni giorno):")
    print((cumulato * 100).round(1).astype(str).add("%").to_string())


if __name__ == "__main__":
    main()
