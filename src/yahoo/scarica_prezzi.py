"""Scarica da Yahoo Finance i prezzi giornalieri di tutti i titoli di config/tickers.csv.

Serve a tutte e tre le parti dell'analisi: dai prezzi si calcoleranno poi i rendimenti
logaritmici (decisione 3), in uno script separato di pulizia.

Regole applicate (docs/decisioni.md):
- periodo dal 01/01/2018 al 31/10/2026 (decisione 1); il download parte dal 15/12/2017 per
  avere il prezzo del giorno prima del primo giorno di borsa del 2018 (serve per il primo rendimento);
- prezzi corretti per dividendi e frazionamenti, auto_adjust=True (decisione 3);
- un file per titolo, senza nessuna modifica ai dati: la pulizia (calendari, valori mancanti)
  si fa dopo (decisione 11), così il file grezzo resta sempre uguale a quello scaricato.

Uso, dalla cartella principale del progetto:
    python src/yahoo/scarica_prezzi.py

Risultato:
- data/raw/yahoo/<ticker>_<data del download>.csv, un file per titolo, da non modificare;
- data/raw/yahoo/riepilogo_<data del download>.csv, una riga per titolo con prima e ultima
  data, numero di giorni e valori mancanti (da riportare nella data card).
"""

# --- Librerie -------------------------------------------------------------------------
# time: serve per le pause tra una richiesta e l'altra (time.sleep).
# date: serve per sapere la data di oggi, che finisce nel nome dei file.
# Path: rappresenta un percorso di file o cartella; con "/" si uniscono i pezzi del percorso
#       e funziona uguale su Windows, Mac e Linux.
# re: espressioni regolari, servono per togliere dal nome del file i caratteri strani.
import re
import time
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

# --- Costanti -------------------------------------------------------------------------
# Per convenzione in Python le costanti (valori che non cambiano mai) si scrivono in MAIUSCOLO.

# __file__ è il percorso di questo script. resolve() lo rende assoluto; parents[2] sale di due
# cartelle: src/yahoo/scarica_prezzi.py -> src/yahoo -> src -> cartella principale del progetto.
# Così lo script trova i file giusti da qualunque cartella venga lanciato.
RADICE = Path(__file__).resolve().parents[2]
CARTELLA = RADICE / "data" / "raw" / "yahoo"
OGGI = date.today().isoformat()  # per esempio "2026-11-26"

# Il periodo di analisi parte il 01/01/2018 (decisione 1), ma scarichiamo da metà dicembre 2017:
# per calcolare il rendimento del 2 gennaio 2018 serve il prezzo dell'ultimo giorno di borsa
# del 2017. Qualche giorno in più copre anche le borse chiuse a fine dicembre.
# I rendimenti prima del 2018 vengono poi tolti in calcola_rendimenti.py.
INIZIO = "2017-12-15"
# In yfinance la data "end" è ESCLUSA: per avere anche il 31/10/2026 bisogna scrivere il 1° novembre.
FINE_ESCLUSA = "2026-11-01"

PAUSA_SECONDI = 2  # pausa tra due richieste, per non farsi bloccare da Yahoo
TENTATIVI = 3      # quante volte riprovare un titolo se Yahoo non risponde

# Un titolo ha lo "storico completo" se il primo giorno scaricato cade entro questa data
# (cioè se ha prezzi da prima dell'inizio del periodo di analisi).
LIMITE_INIZIO_COMPLETO = date(2018, 1, 10)


def nome_file(ticker):
    """Trasforma il ticker in un nome di file sicuro: "^STOXX" -> "_STOXX", "BZ=F" -> "BZ_F".

    re.sub(schema, sostituto, testo) sostituisce ogni carattere che corrisponde allo schema.
    Lo schema [^A-Za-z0-9.-] significa "qualunque carattere che NON sia (^ dentro le
    parentesi quadre vuol dire 'non') una lettera, una cifra, un punto o un trattino".
    """
    return re.sub(r"[^A-Za-z0-9.-]", "_", ticker)


def scarica(ticker):
    """Scarica lo storico di un titolo. Restituisce una tabella (DataFrame), vuota se fallisce.

    A volte Yahoo risponde con una tabella vuota o con un errore anche se il titolo esiste
    (troppe richieste ravvicinate). Per questo si riprova fino a TENTATIVI volte, aspettando
    sempre di più tra un tentativo e l'altro (2, 4, 6 secondi).
    """
    for tentativo in range(1, TENTATIVI + 1):
        try:
            storico = yf.Ticker(ticker).history(start=INIZIO, end=FINE_ESCLUSA, auto_adjust=True)
            if not storico.empty:
                return storico
            print(f"  {ticker}: risposta vuota (tentativo {tentativo})")
        except Exception as errore:  # qualunque errore di rete o di Yahoo
            print(f"  {ticker}: errore {errore!r} (tentativo {tentativo})")
        time.sleep(PAUSA_SECONDI * tentativo)
    return pd.DataFrame()  # tabella vuota: il titolo verrà segnalato nel riepilogo


def sistema_date(storico):
    """Sostituisce l'indice con la sola data del giorno, senza ora e fuso orario.

    yfinance restituisce come indice data + ora + fuso orario della borsa, per esempio
    "2022-02-24 00:00:00+01:00" per Milano e "2022-02-24 00:00:00+00:00" per Londra.
    Sono lo stesso giorno, ma pandas li considererebbe istanti diversi e, quando più avanti
    uniremo i titoli in una sola tabella, le righe non si allineerebbero. Tenere solo la data
    (.date) risolve il problema. Questa NON è una modifica dei dati: è solo il formato della data.
    """
    storico = storico.copy()
    storico.index = storico.index.date
    storico.index.name = "data"
    return storico


def main():
    # Legge la lista dei titoli: 28 aziende, il Brent e lo STOXX Europe 600 (decisione 9).
    titoli = pd.read_csv(RADICE / "config" / "tickers.csv")
    # mkdir crea la cartella; parents=True crea anche quelle intermedie mancanti,
    # exist_ok=True evita l'errore se la cartella esiste già.
    CARTELLA.mkdir(parents=True, exist_ok=True)

    riepilogo = []  # qui raccogliamo una riga (un dizionario) per ogni titolo
    for numero, ticker in enumerate(titoli["ticker"], start=1):
        print(f"[{numero}/{len(titoli)}] {ticker}")
        storico = scarica(ticker)

        if storico.empty:
            riepilogo.append({"ticker": ticker, "righe": 0, "file": "", "storico_completo": False})
        else:
            storico = sistema_date(storico)
            percorso = CARTELLA / f"{nome_file(ticker)}_{OGGI}.csv"
            storico.to_csv(percorso)
            riepilogo.append({
                "ticker": ticker,
                "prima_data": storico.index.min(),
                "ultima_data": storico.index.max(),
                "righe": len(storico),
                # isna() segna True dove manca il valore; sum() conta i True
                "close_mancanti": int(storico["Close"].isna().sum()),
                "storico_completo": storico.index.min() <= LIMITE_INIZIO_COMPLETO,
                "file": percorso.name,
            })
        time.sleep(PAUSA_SECONDI)

    # Trasforma la lista di dizionari in una tabella e la salva accanto ai file dei prezzi.
    riepilogo = pd.DataFrame(riepilogo)
    file_riepilogo = CARTELLA / f"riepilogo_{OGGI}.csv"
    riepilogo.to_csv(file_riepilogo, index=False)

    print(f"\nscritto {file_riepilogo.relative_to(RADICE)}\n")
    print(riepilogo.to_string(index=False))

    # Avvisi finali: titoli non scaricati e titoli con storico che parte dopo il 2018.
    falliti = riepilogo.loc[riepilogo["righe"] == 0, "ticker"].tolist()
    incompleti = riepilogo.loc[(riepilogo["righe"] > 0) & ~riepilogo["storico_completo"], "ticker"].tolist()
    if falliti:
        print(f"\nATTENZIONE: nessun dato per {falliti}: rilanciare lo script più tardi")
    if incompleti:
        # Atteso: HAG.DE (quotata dal 25/09/2020, decisione 6). Altri titoli qui vanno controllati.
        print(f"\nStorico che inizia dopo il {LIMITE_INIZIO_COMPLETO}: {incompleti}")


# Questo blocco fa partire main() solo quando il file viene lanciato direttamente
# ("python src/yahoo/scarica_prezzi.py"), non quando viene importato da un altro script.
if __name__ == "__main__":
    main()
