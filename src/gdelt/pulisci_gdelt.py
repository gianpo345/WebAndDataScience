"""Pulisce le serie giornaliere di GDELT e aggiunge i flag di qualità.

Legge i due file estratti da BigQuery (query in src/gdelt/) e applica la decisione 10:
- unisce difesa, energia e gas in una tabella, una riga per giorno di calendario (ora italiana);
- i giorni mancanti nella fonte (17 giorni tra il 15/06 e il 01/07/2025) restano come righe
  vuote, con flag "mancante": non vengono stimati;
- flag "copertura_bassa" per i giorni con guasti di raccolta di GDELT: n_totale minore di 0,5
  volte o maggiore di 1,8 volte la mediana mobile di 15 giorni centrata (data card, sezione 3).

Uso, dalla cartella principale del progetto:
    python src/gdelt/pulisci_gdelt.py

Risultato: data/interim/gdelt_giornaliero.csv
"""

from pathlib import Path

import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_RAW = RADICE / "data" / "raw" / "gdelt"
FILE_OUT = RADICE / "data" / "interim" / "gdelt_giornaliero.csv"

INIZIO, FINE = "2018-01-01", "2026-10-31"  # decisione 1

# Regola dei giorni con copertura bassa (data card, sezione 3)
FINESTRA_MEDIANA = 15
SOGLIA_BASSA, SOGLIA_ALTA = 0.5, 1.8


def leggi(nome):
    percorso = CARTELLA_RAW / nome
    tabella = pd.read_csv(percorso, parse_dates=["giorno"]).set_index("giorno")
    print(f"letto {percorso.relative_to(RADICE)}: {len(tabella)} giorni")
    if tabella.index.duplicated().any():
        raise ValueError(f"{nome}: giorni duplicati")
    return tabella


def main():
    difesa_energia = leggi("gdelt_difesa_energia_2018_2026.csv")
    gas = leggi("gdelt_gas_2018_2026.csv")

    # n_totale (articoli totali del giorno) deve essere identico nei due file
    if not difesa_energia["n_totale"].equals(gas["n_totale"]):
        raise ValueError("n_totale diverso nei due file")
    tabella = difesa_energia.join(gas.drop(columns="n_totale"))

    # Tutti i giorni di calendario: i giorni assenti nella fonte diventano righe vuote
    calendario = pd.date_range(INIZIO, FINE, freq="D", name="giorno")
    tabella = tabella.reindex(calendario)
    tabella["mancante"] = tabella["n_totale"].isna()

    # Copertura bassa: rapporto tra n_totale e la mediana mobile centrata dei giorni vicini
    mediana = tabella["n_totale"].rolling(FINESTRA_MEDIANA, center=True, min_periods=8).median()
    rapporto = tabella["n_totale"] / mediana
    tabella["copertura_bassa"] = (rapporto < SOGLIA_BASSA) | (rapporto > SOGLIA_ALTA)

    FILE_OUT.parent.mkdir(parents=True, exist_ok=True)
    tabella.to_csv(FILE_OUT)
    print(f"\nscritto {FILE_OUT.relative_to(RADICE)}: {len(tabella)} giorni, {tabella.shape[1]} colonne")

    giorni = lambda maschera: ", ".join(d.strftime("%d/%m/%Y") for d in tabella.index[maschera])
    print(f"giorni mancanti ({tabella['mancante'].sum()}): {giorni(tabella['mancante'])}")
    print(f"giorni con copertura bassa ({tabella['copertura_bassa'].sum()}): {giorni(tabella['copertura_bassa'])}")


if __name__ == "__main__":
    main()
