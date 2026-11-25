"""Scarica da Eurostat le tabelle sulla dipendenza energetica dei paesi dei nostri titoli.

Serve alla parte 3 (dipendenza dal gas russo). I dati Eurostat sono ANNUALI:
si scarica tutto il periodo 2018 -> ultimo anno disponibile, ma per misurare
l'esposizione dei paesi si usera' il 2021, l'ultimo anno prima della guerra
(vedi docs/data_card.md, sezione 4).

Tabelle scaricate:
- nrg_ti_gas     importazioni di gas per paese di provenienza (quota russa)
- nrg_cb_gas     bilancio del gas (consumo interno in TJ_GCV, stessa unita' di nrg_ti_gas)
- nrg_ind_id     dipendenza dalle importazioni (%), totale e per fonte
- nrg_bal_c      bilancio energetico completo (peso del gas nel mix)
- nrg_ind_idogas quota russa gia' calcolata da Eurostat (solo fino al 2020): controllo

Uso, dalla cartella principale del progetto:
    python src/eurostat/scarica_eurostat.py

Risultato: data/raw/eurostat/<codice>_<data del download>.csv, file da non modificare.
"""

import time
from datetime import date
from importlib.metadata import version
from pathlib import Path

import eurostat
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
CARTELLA = RADICE / "data" / "raw" / "eurostat"
OGGI = date.today().isoformat()

ANNO_INIZIO = 2018  # primo anno del periodo di analisi (decisione 1)
PAUSA_SECONDI = 2   # pausa tra una richiesta e l'altra

# Paesi della colonna "paese" di config/tickers.csv (codici Eurostat: Regno Unito = UK),
# piu' la media UE come riferimento.
PAESI = sorted(pd.read_csv(RADICE / "config" / "tickers.csv")["paese"].dropna().unique())
GEO = PAESI + ["EU27_2020"]

# Fonti del mix energetico tenute da nrg_bal_c (la tabella completa ha 72 voci)
FONTI_MIX = [
    "TOTAL",             # totale
    "C0000X0350-0370",   # combustibili fossili solidi (carbone)
    "O4000XBIO",         # petrolio e prodotti petroliferi
    "G3000",             # gas naturale
    "RA000",             # rinnovabili e biocarburanti
    "N900H",             # nucleare
    "E7000",             # elettricita' (scambi con l'estero)
    "H8000",             # calore
    "W6100_6220",        # rifiuti non rinnovabili
]

RICHIESTE = {
    "nrg_ti_gas": {"geo": GEO},  # tutti i paesi di provenienza, entrambe le unita'
    "nrg_cb_gas": {
        "geo": GEO,
        "siec": "G3000",
        "nrg_bal": ["IPRD", "IMP", "EXP", "STK_CHG", "IC_CAL", "IC_OBS"],
    },
    "nrg_ind_id": {"geo": GEO},
    "nrg_bal_c": {
        "geo": GEO,
        "unit": "TJ",
        "siec": FONTI_MIX,
        "nrg_bal": ["PPRD", "IMP", "EXP", "GIC", "GAE"],
    },
    "nrg_ind_idogas": {"geo": GEO, "partner": "RU"},
}


def scarica(codice, filtri):
    """Scarica una tabella filtrata dal 2018 all'ultimo anno disponibile."""
    filtri = {"startPeriod": ANNO_INIZIO, **filtri}
    # una tabella può non conoscere un codice paese (nrg_ind_idogas non ha EU27_2020):
    # chiederlo fa fallire tutta la richiesta, quindi si tengono solo i codici previsti
    filtri["geo"] = [g for g in filtri["geo"] if g in eurostat.get_par_values(codice, "geo")]
    tabella = eurostat.get_data_df(codice, filter_pars=filtri)
    if tabella is None or tabella.empty:
        raise ValueError(f"{codice}: nessun dato restituito")
    # la libreria chiama la colonna dei paesi "geo\TIME_PERIOD"
    return tabella.rename(columns={"geo\\TIME_PERIOD": "geo"})


def main():
    CARTELLA.mkdir(parents=True, exist_ok=True)
    print(f"Libreria eurostat {version('eurostat')}, download del {OGGI}")
    print(f"Paesi: {', '.join(GEO)}\n")

    riepilogo = []
    for codice, filtri in RICHIESTE.items():
        tabella = scarica(codice, filtri)
        percorso = CARTELLA / f"{codice}_{OGGI}.csv"
        tabella.to_csv(percorso, index=False)

        anni = [c for c in tabella.columns if c.isdigit()]
        paesi_trovati = set(tabella["geo"])
        riepilogo.append({
            "tabella": codice,
            "righe": len(tabella),
            "primo_anno": min(anni),
            "ultimo_anno": max(anni),
            "paesi_mancanti": ", ".join(sorted(set(GEO) - paesi_trovati)) or "-",
            "file": percorso.relative_to(RADICE),
        })
        print(f"{codice}: {len(tabella)} righe -> {percorso.name}")
        time.sleep(PAUSA_SECONDI)

    print("\nRiepilogo")
    print(pd.DataFrame(riepilogo).to_string(index=False))


if __name__ == "__main__":
    main()
