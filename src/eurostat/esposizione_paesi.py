"""Costruisce la tabella paese -> esposizione al gas russo per la parte 3.

Legge i file grezzi di data/raw/eurostat/ (scaricati da scarica_eurostat.py) e applica
le regole della decisione 12 (docs/decisioni.md):
- anno di riferimento 2021, l'ultimo prima dell'invasione; Regno Unito 2019 (non ci sono dati dopo);
- indicatore principale: gas russo / gas consumato, entrambi in TJ_GCV (nrg_ti_gas, nrg_cb_gas);
- controllo di robustezza: gas russo / tutta l'energia consumata (usa anche nrg_bal_c);
- gruppi: alta esposizione sopra la mediana dei paesi, bassa sotto;
- Austria: Eurostat riporta tutto il gas importato come "non specificato", quindi si usa
  l'80% del consumo da fonte nazionale (ministero austriaco BMK, 9362/AB XXVII. GP del
  24/03/2022; costante AUSTRIA_QUOTA_RU_CONSUMO qui sotto). Con AUSTRIA_QUOTA_RU_CONSUMO = None
  si userebbe invece, in via provvisoria, la quota che conta come russo il gas non specificato.

Uso, dalla cartella principale del progetto:
    python src/eurostat/esposizione_paesi.py

Risultato: data/processed/esposizione_paesi.csv (una riga per paese).
"""

from pathlib import Path

import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
CARTELLA_RAW = RADICE / "data" / "raw" / "eurostat"
FILE_OUT = RADICE / "data" / "processed" / "esposizione_paesi.csv"

ANNO_RIFERIMENTO = 2021
ANNO_PER_PAESE = {"UK": 2019}  # eccezioni all'anno di riferimento

# Quota di gas russo sul consumo di gas dell'Austria (%), da fonte nazionale (data card, sezione 4):
# Ministero austriaco per il clima e l'energia (BMK), risposta all'interrogazione parlamentare
# 9538/J, n. 9362/AB XXVII. GP, 24/03/2022: "über 80 Prozent des in Österreich verbrauchten
# Erdgases" proviene dalla Russia (stima sugli anni prima del 2022). Si usa 80, limite inferiore.
# Con None si userebbe in via provvisoria la quota che conta come russo il gas non specificato.
AUSTRIA_QUOTA_RU_CONSUMO = 80.0

NOTE = {
    "DE": "limite inferiore: 14% delle importazioni 2021 di provenienza non specificata",
    "UK": "nessun dato Eurostat dopo il 2019",
    "NO": "esportatore netto: quota sulle importazioni (80%) non significativa",
    "AT": ("Eurostat: tutte le importazioni di provenienza non specificata (segreto statistico); "
           "quota sul consumo da BMK, 9362/AB XXVII. GP, 24/03/2022: oltre l'80% (limite inferiore)"),
}


def leggi(codice):
    """Legge il file più recente di una tabella e lo porta in formato lungo (una riga per anno)."""
    percorso = sorted(CARTELLA_RAW.glob(f"{codice}_2*.csv"))[-1]
    tabella = pd.read_csv(percorso)
    anni = [c for c in tabella.columns if c.isdigit()]
    lungo = tabella.melt(id_vars=[c for c in tabella.columns if c not in anni],
                         value_vars=anni, var_name="anno", value_name="valore")
    lungo["anno"] = lungo["anno"].astype(int)
    print(f"letto {percorso.relative_to(RADICE)}")
    return lungo


def calcola_indicatori():
    """Indicatori per paese e anno (tutti in %)."""
    ti, cb, iid, bal = (leggi(c) for c in ["nrg_ti_gas", "nrg_cb_gas", "nrg_ind_id", "nrg_bal_c"])

    # importazioni di gas per provenienza, in TJ al potere calorifico superiore
    imp = (ti[(ti.siec == "G3000") & (ti.unit == "TJ_GCV")]
           .pivot_table(index=["geo", "anno"], columns="partner", values="valore"))
    # consumo interno di gas nella stessa unità
    consumo = cb[(cb.unit == "TJ_GCV") & (cb.nrg_bal == "IC_CAL")].set_index(["geo", "anno"])["valore"]
    # consumo interno lordo per fonte, in TJ (potere calorifico inferiore)
    gic = bal[bal.nrg_bal == "GIC"].pivot_table(index=["geo", "anno"], columns="siec", values="valore")
    dip = iid.pivot_table(index=["geo", "anno"], columns="siec", values="valore")

    ind = pd.DataFrame({
        "quota_ru_consumo": imp["RU"] / consumo * 100,
        "quota_ru_nsp_consumo": (imp["RU"] + imp["NSP"].fillna(0)) / consumo * 100,
        "quota_ru_import": imp["RU"] / imp["TOTAL"] * 100,
        "quota_nsp_import": imp["NSP"] / imp["TOTAL"] * 100,
        "quota_gas_mix": gic["G3000"] / gic["TOTAL"] * 100,
        "dip_import_totale": dip["TOTAL"],
        "dip_import_gas": dip["G3000"],
    })
    ind.index = ind.index.set_names(["paese", "anno"])
    return ind


def main():
    ind = calcola_indicatori()
    paesi = sorted(pd.read_csv(RADICE / "config" / "tickers.csv")["paese"].dropna().unique())

    righe = []
    for paese in paesi:
        anno = ANNO_PER_PAESE.get(paese, ANNO_RIFERIMENTO)
        riga = ind.loc[(paese, anno)].to_dict()
        riga.update({"paese": paese, "anno_usato": anno, "note": NOTE.get(paese, "")})
        righe.append(riga)
    tab = pd.DataFrame(righe).set_index("paese")

    # Austria: il valore Eurostat (0%) non è utilizzabile. Senza un valore l'Austria uscirebbe
    # dalla mediana, che con 8 paesi cadrebbe tra Francia e Svezia e sposterebbe la Francia
    # nel gruppo "alta". Finché manca la fonte nazionale si usa quindi, in via provvisoria,
    # la quota che conta come russo il gas di provenienza non specificata.
    if AUSTRIA_QUOTA_RU_CONSUMO is None:
        tab.loc["AT", "quota_ru_consumo"] = tab.loc["AT", "quota_ru_nsp_consumo"]
        tab.loc["AT", "note"] += " | PROVVISORIO: usato il valore con il non specificato contato come russo"
        print("ATTENZIONE: valore dell'Austria provvisorio (manca AUSTRIA_QUOTA_RU_CONSUMO)")
    else:
        tab.loc["AT", "quota_ru_consumo"] = AUSTRIA_QUOTA_RU_CONSUMO

    tab["quota_ru_energia"] = tab["quota_ru_consumo"] * tab["quota_gas_mix"] / 100

    # gruppi alla mediana dei 9 paesi: con un numero dispari il paese mediano (oggi la Francia)
    # non è "sopra" la mediana e va nel gruppo "bassa"
    for indicatore, colonna in [("quota_ru_consumo", "gruppo"), ("quota_ru_energia", "gruppo_energia_totale")]:
        mediana = tab[indicatore].median()
        tab[colonna] = (tab[indicatore] > mediana).map({True: "alta", False: "bassa"})
        tab.loc[tab[indicatore].isna(), colonna] = pd.NA
        print(f"mediana {indicatore}: {mediana:.1f}%")

    colonne = ["anno_usato", "quota_ru_consumo", "quota_ru_energia", "quota_ru_import",
               "quota_ru_nsp_consumo", "quota_nsp_import", "quota_gas_mix",
               "dip_import_totale", "dip_import_gas", "gruppo", "gruppo_energia_totale", "note"]
    tab = tab[colonne].sort_values("quota_ru_consumo", ascending=False).round(2)

    FILE_OUT.parent.mkdir(parents=True, exist_ok=True)
    tab.to_csv(FILE_OUT)
    print(f"\nscritto {FILE_OUT.relative_to(RADICE)}\n")
    print(tab.drop(columns="note").to_string())

    if (tab["gruppo"].dropna() != tab["gruppo_energia_totale"].dropna()).any():
        print("\nATTENZIONE: i gruppi cambiano tra i due indicatori")


if __name__ == "__main__":
    main()
