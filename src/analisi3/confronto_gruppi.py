"""Analisi 3 (fase 6): le aziende dei paesi più dipendenti dal gas russo hanno reagito di più all'invasione?

Event study sul 24/02/2022 (decisione 5) con le funzioni generiche di event_study.py, poi confronto
tra le aziende dell'energia ad alta e a bassa esposizione (decisione 12) e, come placebo, la difesa.
Scelte nella decisione 19.

Passi:
1. tabella aziende -> paese -> quota di gas russo -> gruppo (controllo della decisione 12);
2. rendimenti anomali (AR) e CAR per azienda, modello di mercato (STOXX Europe 600, decisione 2) e,
   come controllo, modello del rendimento medio; test per azienda con correzione di Holm (decisione 8);
3. confronto tra gruppi:
   - analisi principale di portafoglio: portafogli a pesi uguali dei gruppi e portafoglio differenza
     "alta - bassa", con il modello stimato sul portafoglio (la correlazione tra aziende è dentro la
     varianza dei residui del portafoglio);
   - controlli tra aziende: t-test di Welch e test di Mann-Whitney sui CAR;
   - misura continua: regressione CAR = a + b * quota russa + c * utility, errori robusti HC3;
   - solo utility; robustezza senza Francia, senza OMV, senza Uniper; placebo con la difesa.

Uso, dalla cartella principale del progetto:
    python src/analisi3/confronto_gruppi.py

Risultati (tabelle) in risultati/analisi3/, AR giornalieri in data/processed/analisi3/.
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "src" / "analisi1"))   # holm() di Luca (decisione 8)
sys.path.insert(0, str(RADICE / "src" / "yahoo"))      # portafogli a pesi uguali (come nell'EDA)
from calcola_portafogli import rendimento_portafoglio  # noqa: E402
from event_study import event_study                    # noqa: E402
from funzioni import holm                              # noqa: E402

FILE_RENDIMENTI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_TICKERS = RADICE / "config" / "tickers.csv"
FILE_ESPOSIZIONE = RADICE / "data" / "processed" / "esposizione_paesi.csv"
CARTELLA_RISULTATI = RADICE / "risultati" / "analisi3"
CARTELLA_DATI = RADICE / "data" / "processed" / "analisi3"

MERCATO = "^STOXX"
DATA_EVENTO = "2022-02-24"          # decisione 5
FINESTRA_STIMA = (-260, -40)        # circa fine febbraio 2021 - fine dicembre 2021
PRINCIPALE = "[0,+5]"
FINESTRE = {                         # nome -> (inizio, fine) in giorni di borsa
    "[0,+5]": (0, 5), "[0,0]": (0, 0), "[-1,+1]": (-1, 1), "[0,+10]": (0, 10), "[0,+20]": (0, 20),
    "[-10,-1]": (-10, -1),
}
MODELLI = ["mercato", "media"]
ALPHA = 0.05

# Varianti del confronto alta - bassa: nome -> (settore, ticker esclusi, Snam tra le utility?)
VARIANTI = {
    "energia": ("energia", [], False),
    "energia_senza_francia": ("energia", ["TTE.PA", "ENGI.PA"], False),
    "energia_senza_omv": ("energia", ["OMV.VI"], False),
    "energia_senza_uniper": ("energia", ["UN0.DE"], False),
    "utility": ("utility", [], False),
    "utility_con_snam": ("utility", [], True),
    "difesa_placebo": ("difesa", [], False),
}


def tabella_esposizione():
    """Aziende -> paese -> quota di gas russo sul consumo (2021) -> gruppo (decisione 12)."""
    titoli = pd.read_csv(FILE_TICKERS)
    titoli = titoli[titoli["settore"].isin(["difesa", "energia"])]
    esposizione = pd.read_csv(FILE_ESPOSIZIONE)
    tab = titoli.merge(esposizione[["paese", "quota_ru_consumo", "quota_ru_energia", "gruppo"]],
                       on="paese", how="left")   # merge = "join" tra due tabelle sulla colonna paese
    tab["utility"] = (tab["sottosettore"] == "utility").astype(int)  # 1 se utility, 0 altrimenti
    return tab.set_index("ticker")[["nome", "settore", "sottosettore", "utility", "paese",
                                    "quota_ru_consumo", "quota_ru_energia", "gruppo"]]


def membri(esposizione, settore, escludi=(), snam_utility=False):
    """Ticker del gruppo alta e del gruppo bassa per un settore ("energia", "difesa" o "utility")."""
    tab = esposizione.drop(index=list(escludi))
    if settore == "utility":
        tab = tab[(tab["sottosettore"] == "utility") | ((tab.index == "SRG.MI") & snam_utility)]
    else:
        tab = tab[tab["settore"] == settore]
    return (tab.index[tab["gruppo"] == "alta"].tolist(), tab.index[tab["gruppo"] == "bassa"].tolist())


def rendimenti_portafogli(rendimenti, alta, bassa):
    """Portafogli a pesi uguali alta e bassa e portafoglio differenza alta - bassa.

    Il portafoglio differenza "compra" il gruppo alta e "vende" il gruppo bassa: il suo rendimento è la
    differenza dei due rendimenti, nei giorni in cui li hanno entrambi. Il suo CAR è la differenza dei
    CAR dei due gruppi, e la deviazione standard dei suoi residui contiene già la correlazione tra le
    aziende (se le aziende si muovono insieme, la differenza oscilla poco).
    """
    p_alta = rendimento_portafoglio(rendimenti[alta]).where(rendimenti[alta].notna().any(axis=1))
    p_bassa = rendimento_portafoglio(rendimenti[bassa]).where(rendimenti[bassa].notna().any(axis=1))
    return pd.DataFrame({"alta": p_alta, "bassa": p_bassa, "differenza": p_alta - p_bassa})


def test_tra_aziende(car, alta, bassa):
    """Welch e Mann-Whitney sui CAR delle aziende (le aziende trattate come indipendenti)."""
    a, b = car.reindex(alta).dropna(), car.reindex(bassa).dropna()
    welch = stats.ttest_ind(a, b, equal_var=False)          # varianze diverse nei due gruppi
    mw = stats.mannwhitneyu(a, b, alternative="two-sided")   # confronta i ranghi, non le medie
    return {"car_medio_alta": a.mean(), "car_medio_bassa": b.mean(), "differenza_medie": a.mean() - b.mean(),
            "n_alta": len(a), "n_bassa": len(b), "welch_t": welch.statistic, "welch_p": welch.pvalue,
            "mw_u": mw.statistic, "mw_p": mw.pvalue}


def regressione(car, esposizione, con_utility=True):
    """CAR_i = a + b * quota russa_i (+ c * utility_i), errori standard robusti HC3.

    La quota è in punti percentuali divisi per 10: b è la variazione del CAR per 10 punti in più di
    gas russo sul consumo. HC3 corregge gli errori standard per varianze diverse tra aziende ed è la
    versione più prudente con pochi dati.
    """
    dati = esposizione.loc[car.index].assign(car=car, quota_10=lambda d: d["quota_ru_consumo"] / 10)
    colonne = ["quota_10", "utility"] if con_utility else ["quota_10"]
    modello = sm.OLS(dati["car"], sm.add_constant(dati[colonne])).fit(cov_type="HC3")
    riga = {"n": int(modello.nobs), "r2": modello.rsquared}
    for c in ["const"] + colonne:
        riga.update({f"{c}_coef": modello.params[c], f"{c}_se": modello.bse[c], f"{c}_p": modello.pvalues[c]})
    return riga


def main():
    warnings.simplefilter("always")  # mostra ogni avviso delle funzioni generiche
    CARTELLA_RISULTATI.mkdir(parents=True, exist_ok=True)
    CARTELLA_DATI.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 250)

    # --- Punto 1: esposizione ---------------------------------------------------------------
    esp = tabella_esposizione()
    conteggio = esp.groupby(["settore", "gruppo", "sottosettore"]).size().unstack(fill_value=0)
    print("Aziende per settore, gruppo e sottosettore:\n", conteggio.to_string())
    attese = {("energia", "alta"): {"OMV.VI", "PKN.WA", "ENI.MI", "SRG.MI", "ENEL.MI", "EOAN.DE", "RWE.DE", "UN0.DE"},
              ("difesa", "alta"): {"RHM.DE", "HAG.DE", "LDO.MI"}}
    for (settore, gruppo), insieme in attese.items():
        trovati = set(esp.index[(esp["settore"] == settore) & (esp["gruppo"] == gruppo)])
        assert trovati == insieme, (settore, gruppo, trovati)
    assert (esp["settore"] == "energia").sum() - len(attese[("energia", "alta")]) == 10
    assert (esp["settore"] == "difesa").sum() - len(attese[("difesa", "alta")]) == 7
    print("controllo decisione 12 superato: energia 8 alta / 10 bassa, difesa 3 alta / 7 bassa")

    # --- Punto 2: event study per azienda ------------------------------------------------------
    rendimenti = pd.read_csv(FILE_RENDIMENTI, index_col=0, parse_dates=True)
    aziende = list(esp.index)
    parametri, ar, car = [], [], []
    for modello in MODELLI:
        p, a, c = event_study(rendimenti[aziende], rendimenti[MERCATO], DATA_EVENTO, FINESTRE,
                              FINESTRA_STIMA, modello)
        parametri.append(p); ar.append(a); car.append(c)
    parametri, ar, car = pd.concat(parametri), pd.concat(ar), pd.concat(car)
    # Holm su tutte le 28 aziende, per ogni modello e finestra (quella principale è [0,+5])
    car["p_holm"] = car.groupby(["modello", "finestra"])["p"].transform(holm)
    car = car.merge(esp[["nome", "settore", "sottosettore", "gruppo"]], left_on="serie", right_index=True)

    pm = parametri[parametri["modello"] == "mercato"].set_index("serie")
    print(f"\nFinestra di stima: giorni usati da {pm['n'].min()} a {pm['n'].max()} "
          f"(esclusi per STOXX mancante o giorni sfasati: da {pm['giorni_esclusi'].min()} a {pm['giorni_esclusi'].max()}); "
          f"dal {pm['dal'].min().date()} al {pm['al'].max().date()}")
    print(f"beta da {pm['beta'].min():.2f} ({esp.loc[pm['beta'].idxmin(), 'nome']}) a "
          f"{pm['beta'].max():.2f} ({esp.loc[pm['beta'].idxmax(), 'nome']}); R2 da {pm['r2'].min():.2f} a {pm['r2'].max():.2f}")
    date = car[car["modello"] == "mercato"].groupby("finestra")[["data_inizio", "data_fine"]].agg(["min", "max"])
    print("date reali delle finestre (uguali per tutte le aziende se min = max):\n", date.to_string())
    print("ultimo giorno di stima < primo giorno delle finestre dell'evento:",
          pm["al"].max() < car["data_inizio"].min())

    principale = car[(car["finestra"] == PRINCIPALE) & (car["modello"] == "mercato")].set_index("serie")
    print(f"\nCAR {PRINCIPALE} per azienda (modello di mercato):")
    print(principale.sort_values("car")[["nome", "settore", "gruppo", "car", "t", "p", "p_holm"]]
          .round(4).to_string())

    # CAR medio giorno per giorno (da t = -10) per gruppo
    ar_m = ar[ar["modello"] == "mercato"].copy()
    ar_m["car_cumulato"] = ar_m.sort_values("t").groupby("serie")["ar"].cumsum()
    ar_m["gruppo_analisi"] = ar_m["serie"].map(esp["settore"] + "_" + esp["gruppo"])
    car_medio = ar_m.groupby(["gruppo_analisi", "t"])["car_cumulato"].mean().unstack(0)

    # --- Punto 3: confronto tra gruppi -------------------------------------------------------------
    righe_port, righe_test, righe_reg, ar_port = [], [], [], []
    for nome, (settore, escludi, snam_utility) in VARIANTI.items():
        alta, bassa = membri(esp, settore, escludi, snam_utility)
        port = rendimenti_portafogli(rendimenti, alta, bassa)
        p, a, c = event_study(port, rendimenti[MERCATO], DATA_EVENTO, FINESTRE, FINESTRA_STIMA, "mercato")
        righe_port.append(c.assign(variante=nome, n_alta=len(alta), n_bassa=len(bassa)))
        ar_port.append(a.assign(variante=nome))
        for finestra in FINESTRE:
            car_f = car[(car["finestra"] == finestra) & (car["modello"] == "mercato")].set_index("serie")["car"]
            righe_test.append({"variante": nome, "finestra": finestra, **test_tra_aziende(car_f, alta, bassa)})
        car_p = principale["car"].reindex(alta + bassa)
        esp_v = esp.copy()
        if snam_utility:
            esp_v.loc["SRG.MI", "utility"] = 1
        righe_reg.append({"variante": nome, "utility_inclusa": settore == "energia",
                          **regressione(car_p, esp_v, con_utility=(settore == "energia"))})
    # Variante della regressione con Snam codificata come utility (tutte le 18 aziende dell'energia)
    esp_snam = esp.copy()
    esp_snam.loc["SRG.MI", "utility"] = 1
    alta, bassa = membri(esp, "energia")
    righe_reg.append({"variante": "energia_snam_utility", "utility_inclusa": True,
                      **regressione(principale["car"].reindex(alta + bassa), esp_snam)})

    car_port = pd.concat(righe_port)
    test = pd.DataFrame(righe_test)
    reg = pd.DataFrame(righe_reg)

    print("\nApproccio di portafoglio, CAR [0,+5] (modello di mercato sul portafoglio):")
    print(car_port[car_port["finestra"] == PRINCIPALE].pivot(index="variante", columns="serie", values=["car", "p"])
          .reindex(VARIANTI).round(4).to_string())
    print("\nPortafoglio differenza alta - bassa, energia, tutte le finestre:")
    print(car_port[(car_port["variante"] == "energia") & (car_port["serie"] == "differenza")]
          [["finestra", "car", "t", "p", "data_inizio", "data_fine"]].round({"car": 4, "t": 4, "p": 4})
          .to_string(index=False))
    print("\nTest tra aziende, CAR [0,+5]:")
    print(test[test["finestra"] == PRINCIPALE].drop(columns="finestra").round(4).to_string(index=False))
    print("\nRegressione CAR[0,+5] = a + b * quota/10 (+ c * utility), HC3:")
    print(reg.round(4).to_string(index=False))

    # --- Salvataggio ----------------------------------------------------------------------------------
    esp.to_csv(CARTELLA_RISULTATI / "esposizione_aziende.csv", index_label="ticker")
    parametri.merge(esp[["nome", "settore", "gruppo"]], left_on="serie", right_index=True).to_csv(
        CARTELLA_RISULTATI / "parametri_modello.csv", index=False)
    car.to_csv(CARTELLA_RISULTATI / "car_aziende.csv", index=False)
    car_port.to_csv(CARTELLA_RISULTATI / "car_portafogli.csv", index=False)
    test.to_csv(CARTELLA_RISULTATI / "test_tra_aziende.csv", index=False)
    reg.to_csv(CARTELLA_RISULTATI / "regressione_esposizione.csv", index=False)
    car_medio.to_csv(CARTELLA_RISULTATI / "car_medio_gruppi.csv", index_label="t")
    ar.to_csv(CARTELLA_DATI / "ar_aziende.csv", index=False)
    pd.concat(ar_port).to_csv(CARTELLA_DATI / "ar_portafogli.csv", index=False)
    print(f"\nscritti i risultati in {CARTELLA_RISULTATI.relative_to(RADICE)} e {CARTELLA_DATI.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
