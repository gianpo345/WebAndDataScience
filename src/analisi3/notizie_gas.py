"""Analisi 3, punto 4 (facoltativo, versione ridotta): nei giorni di notizie sul gas molto negative le
aziende dell'energia dei paesi più dipendenti dal gas russo vanno peggio di quelle dei paesi meno dipendenti?

L'event study sul 24/02/2022 (confronto_gruppi.py, decisione 19) guarda un solo evento, e il risultato
dipende da Uniper. Qui si cercano altri momenti, sparsi su tutto il periodo, in cui il canale del gas
dovrebbe lavorare: i giorni con molte notizie sul gas e tono più negativo del solito. Scelte nella
decisione 22.

Passi:
1. portafoglio differenza "alta - bassa" dell'energia (gruppi della decisione 12, stessa funzione di
   confronto_gruppi.py) e, come placebo, della difesa;
2. notizie GDELT sommate sul calendario del portafoglio differenza (stesse regole della decisione 13) e
   variabili anomale (scarto dalla media dei 20 giorni precedenti, decisione 20);
3. giorni di notizie sul gas negative: volume anomalo del gas nel 5% più alto dei giorni usabili
   (regola della decisione 21, punto A) e tono anomalo del gas < 0;
4. rendimento anomalo del portafoglio differenza con il modello di mercato mobile della decisione 21
   (alpha e beta stimati da t-260 a t-21); misure: AR del giorno t e CAR [0, +1] (le notizie della
   sera di t muovono t+1, decisione 13);
5. differenza tra la media nei giorni di notizie negative e negli altri giorni; p-value principale
   con il test di permutazione circolare (decisione 21), Holm sulle due misure dell'energia;
6. varianti: senza Uniper, senza il periodo dell'invasione (24/02-10/03/2022), soglia 10%, tutti i
   giorni di molte notizie sul gas (anche con tono positivo), solo utility; placebo con la difesa;
   misura continua: per ogni azienda dell'energia, differenza di AR medio nei giorni di notizie
   negative contro la quota di gas russo (regressione HC3 di confronto_gruppi.py).

Uso, dalla cartella principale del progetto:
    python src/analisi3/notizie_gas.py

Risultati in risultati/analisi3/notizie_gas_*.csv.
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "src" / "analisi3"))
sys.path.insert(0, str(RADICE / "src" / "analisi1"))
sys.path.insert(0, str(RADICE / "src" / "gdelt"))
from confronto_gruppi import membri, regressione, rendimenti_portafogli, tabella_esposizione  # noqa: E402
from funzioni import ar_mobile, holm, permutazione_circolare  # noqa: E402
from allinea_gdelt import notizie_per_titolo, prepara_giorni  # noqa: E402
from prepara_portafogli_notizie import scarto_dalla_media  # noqa: E402

FILE_RENDIMENTI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_GDELT = RADICE / "data" / "interim" / "gdelt_giornaliero.csv"
CARTELLA_RISULTATI = RADICE / "risultati" / "analisi3"

MERCATO = "^STOXX"
QUANTILE = 0.95                              # 5% dei giorni con il volume anomalo più alto (decisione 21)
INVASIONE = ("2022-02-24", "2022-03-10")     # evento e "dopo" della decisione 21, punto B
N_PERMUTAZIONI = 2000
MISURE = ["ar_t", "car_0_1"]

# Varianti: nome -> (settore, ticker esclusi, quantile, solo tono negativo?, escludi invasione?)
VARIANTI = {
    "energia": ("energia", [], QUANTILE, True, False),
    "energia_senza_uniper": ("energia", ["UN0.DE"], QUANTILE, True, False),
    "energia_senza_invasione": ("energia", [], QUANTILE, True, True),
    "energia_soglia_10": ("energia", [], 0.90, True, False),
    "energia_tutti_i_giorni_gas": ("energia", [], QUANTILE, False, False),
    "utility": ("utility", [], QUANTILE, True, False),
    "difesa_placebo": ("difesa", [], QUANTILE, True, False),
}


def notizie_gas(somme, calendario):
    """Volume e tono anomali del gas sul calendario dato (decisioni 13 e 20).

    Restituisce una tabella con colonne usabile, gas_volume_anomalo, gas_tono_anomalo.
    """
    n = notizie_per_titolo(somme, calendario)
    tab = pd.DataFrame(index=n.index)
    tab["usabile"] = n["gas_tono_medio"].notna() & ~n["copertura_bassa"].astype(bool)
    tab["gas_volume_anomalo"] = scarto_dalla_media(np.log(n["gas_volume_relativo"]), tab["usabile"])
    tab["gas_tono_anomalo"] = scarto_dalla_media(n["gas_tono_medio"], tab["usabile"])
    return tab


def giorni_negativi(notizie, quantile, solo_negativi):
    """Indicatore dei giorni di notizie sul gas eccezionali (e con tono negativo, se richiesto)."""
    ok = notizie["usabile"] & notizie["gas_volume_anomalo"].notna()
    soglia = notizie.loc[ok, "gas_volume_anomalo"].quantile(quantile)
    indicatore = ok & (notizie["gas_volume_anomalo"] >= soglia)
    if solo_negativi:
        indicatore &= notizie["gas_tono_anomalo"] < 0
    return indicatore


def misure_ar(rendimento, mercato):
    """AR del giorno t e CAR [0, +1] (AR di t più AR del giorno di borsa successivo della serie)."""
    ar = ar_mobile(rendimento, mercato)["ar"].dropna()
    return pd.DataFrame({"ar_t": ar, "car_0_1": ar + ar.shift(-1)})


def confronta(misure, indicatore, escludi_invasione=False):
    """Media delle misure nei giorni indicati e negli altri, differenza e permutazione circolare.

    Si usano solo i giorni con la misura e con le notizie utilizzabili (indicatore definito).
    """
    dati = misure.join(indicatore.rename("negativo"), how="inner")
    if escludi_invasione:
        dentro = (dati.index >= INVASIONE[0]) & (dati.index <= INVASIONE[1])
        dati = dati[~dentro]
    righe = []
    for m in MISURE:
        d = dati[[m, "negativo"]].dropna()
        diff, p = permutazione_circolare(d[m].to_numpy(), d["negativo"].to_numpy(), n=N_PERMUTAZIONI)
        righe.append({"misura": m, "giorni_negativi": int(d["negativo"].sum()), "giorni_altri": int((~d["negativo"]).sum()),
                      "media_negativi": d.loc[d["negativo"], m].mean(), "media_altri": d.loc[~d["negativo"], m].mean(),
                      "differenza": diff, "p_permutazione": p})
    return righe


def main():
    warnings.simplefilter("ignore", RuntimeWarning)
    pd.set_option("display.width", 250)
    CARTELLA_RISULTATI.mkdir(parents=True, exist_ok=True)

    rendimenti = pd.read_csv(FILE_RENDIMENTI, index_col=0, parse_dates=True)
    somme = prepara_giorni(pd.read_csv(FILE_GDELT, index_col="giorno", parse_dates=True))
    mercato = rendimenti[MERCATO]
    esp = tabella_esposizione()

    righe, giorni_salvati = [], []
    for nome, (settore, escludi, quantile, solo_negativi, senza_invasione) in VARIANTI.items():
        alta, bassa = membri(esp, settore, escludi)
        differenza = rendimenti_portafogli(rendimenti, alta, bassa)["differenza"].dropna()
        notizie = notizie_gas(somme, differenza.index)
        indicatore = giorni_negativi(notizie, quantile, solo_negativi)
        misure = misure_ar(differenza, mercato.reindex(differenza.index))
        for r in confronta(misure, indicatore, senza_invasione):
            righe.append({"variante": nome, "n_alta": len(alta), "n_bassa": len(bassa), **r})
        if nome == "energia":
            giorni = notizie[indicatore].join(misure)
            giorni_salvati.append(giorni)

    tab = pd.DataFrame(righe)
    principale = tab["variante"] == "energia"
    tab.loc[principale, "p_holm"] = holm(tab.loc[principale, "p_permutazione"].to_numpy()).to_numpy()

    # Misura continua: una riga per azienda dell'energia, AR medio nei giorni negativi meno negli altri
    alta, bassa = membri(esp, "energia")
    calendario = rendimenti_portafogli(rendimenti, alta, bassa)["differenza"].dropna().index
    indicatore = giorni_negativi(notizie_gas(somme, calendario), QUANTILE, True)
    per_azienda = {}
    for ticker in alta + bassa:
        r = rendimenti[ticker].dropna()
        ar = ar_mobile(r, mercato.reindex(r.index))["ar"].dropna()
        # giorni negativi sul calendario comune, portati sul calendario del titolo (stessa data)
        neg = indicatore.reindex(ar.index).fillna(False).astype(bool)
        per_azienda[ticker] = ar[neg].mean() - ar[~neg].mean()
    per_azienda = pd.Series(per_azienda, name="diff_ar")
    reg = pd.DataFrame([{"campione": "energia", **regressione(per_azienda, esp)},
                        {"campione": "energia_senza_uniper", **regressione(per_azienda.drop("UN0.DE"), esp)}])

    print("Giorni di notizie sul gas negative: rendimento anomalo del portafoglio alta - bassa")
    print(tab.round(5).to_string(index=False))
    giorni = giorni_salvati[0]
    print(f"\nGiorni negativi (energia): {len(giorni)}, dal {giorni.index.min().date()} al {giorni.index.max().date()}")
    print("per anno:", giorni.index.year.value_counts().sort_index().to_dict())
    print("\n10 giorni con l'AR del portafoglio differenza più basso:")
    print(giorni.sort_values("ar_t").head(10).round(4).to_string())
    print("\nPer azienda: AR medio nei giorni negativi meno negli altri, contro la quota di gas russo")
    print(per_azienda.to_frame().join(esp[["nome", "gruppo", "quota_ru_consumo"]])
          .sort_values("diff_ar").round(5).to_string())
    print(reg.round(5).to_string(index=False))

    tab.to_csv(CARTELLA_RISULTATI / "notizie_gas_confronto.csv", index=False)
    giorni.to_csv(CARTELLA_RISULTATI / "notizie_gas_giorni.csv", index_label="data")
    per_azienda.to_frame().join(esp[["nome", "gruppo", "quota_ru_consumo", "utility"]]).to_csv(
        CARTELLA_RISULTATI / "notizie_gas_aziende.csv", index_label="ticker")
    reg.to_csv(CARTELLA_RISULTATI / "notizie_gas_regressione.csv", index=False)
    print(f"\nscritti i risultati in {CARTELLA_RISULTATI.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
