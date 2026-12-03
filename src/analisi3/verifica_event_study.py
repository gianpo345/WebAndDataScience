"""Verifica indipendente delle funzioni generiche di event_study.py (punto 4 della fase 6).

L'analisi della fase 6 (confronto_gruppi.py) usa già le funzioni generiche con il 24/02/2022, quindi
"ottenere gli stessi risultati" va controllato con un calcolo fatto in un altro modo:
1. per ogni azienda e ogni finestra si ricalcolano alpha, beta, sigma, CAR, errore standard, t e p:
   - la regressione con statsmodels (invece delle formule scritte a mano);
   - la varianza del CAR con la formula in forma di matrici di MacKinlay (1997), invece di quella
     semplificata: Var(CAR) = 1' V 1, con V = sigma^2 * (I + X2 (X1' X1)^-1 X2'), dove X1 contiene
     costante e mercato nei giorni di stima e X2 gli stessi nei giorni della finestra;
   - i giorni usabili con un controllo dei calendari scritto in modo diverso;
2. si ricostruiscono i portafogli alta, bassa e differenza dell'energia e si confrontano i loro CAR;
3. si controlla che controlla_eventi() avvisi quando due finestre si sovrappongono e quando la finestra
   di stima di un evento contiene un altro evento. Le date usate qui sono solo di prova (spostamenti in
   giorni di borsa dal 24/02/2022), non eventi da analizzare.

Uso, dalla cartella principale del progetto (dopo confronto_gruppi.py):
    python src/analisi3/verifica_event_study.py

Risultato: risultati/analisi3/verifica_funzioni.csv (differenza massima per ogni grandezza).
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "src" / "analisi3"))
from confronto_gruppi import (DATA_EVENTO, FILE_RENDIMENTI, FINESTRA_STIMA, FINESTRE, MERCATO,  # noqa: E402
                              membri, tabella_esposizione)
from event_study import controlla_eventi  # noqa: E402

CARTELLA_RISULTATI = RADICE / "risultati" / "analisi3"
TOLLERANZA = 1e-10


def giorni_usabili(r, m):
    """Giorni del titolo usabili per il modello di mercato, calcolati senza allinea_mercato().

    Per ogni giorno del titolo si cerca con searchsorted il giorno di borsa precedente del mercato e si
    confronta con quello del titolo; il giorno è usabile se il mercato ha il dato e i due coincidono.
    """
    giorni_m = m.index
    usabili = []
    for i, giorno in enumerate(r.index):
        if i == 0 or giorno not in giorni_m:
            usabili.append(False)
            continue
        pos = giorni_m.get_loc(giorno)
        usabili.append(pos > 0 and giorni_m[pos - 1] == r.index[i - 1])
    return pd.Series(usabili, index=r.index)


def ricalcola(r, m, modello):
    """Ricalcola parametri e test per una serie con un metodo indipendente."""
    r = r.dropna()
    m = m.dropna()
    t = pd.Series(np.arange(len(r)) - list(r.index).index(pd.Timestamp(DATA_EVENTO)), index=r.index)
    usabile = giorni_usabili(r, m)
    stima = r.index[(t >= FINESTRA_STIMA[0]) & (t <= FINESTRA_STIMA[1]) & usabile]
    y1 = r.loc[stima]
    if modello == "mercato":
        X1 = sm.add_constant(m.loc[stima].to_numpy())
        ols = sm.OLS(y1.to_numpy(), X1).fit()
        alpha, beta, sigma2, gradi = ols.params[0], ols.params[1], ols.scale, ols.df_resid
    else:
        X1 = np.ones((len(stima), 1))
        alpha, beta, sigma2, gradi = y1.mean(), 0.0, y1.var(ddof=1), len(stima) - 1
    risultati = {"parametri": {"alpha": alpha, "beta": beta, "sigma": np.sqrt(sigma2), "n": len(stima)}}
    for nome, (inizio, fine) in FINESTRE.items():
        giorni = r.index[(t >= inizio) & (t <= fine)]
        if modello == "mercato":
            giorni = giorni[usabile.loc[giorni].to_numpy()]
            X2 = sm.add_constant(m.loc[giorni].to_numpy(), has_constant="add")
            ar = r.loc[giorni].to_numpy() - X2 @ np.array([alpha, beta])
        else:
            X2 = np.ones((len(giorni), 1))
            ar = r.loc[giorni].to_numpy() - alpha
        # Formula di MacKinlay in forma di matrici: V = sigma^2 (I + X2 (X1'X1)^-1 X2')
        V = sigma2 * (np.eye(len(giorni)) + X2 @ np.linalg.inv(X1.T @ X1) @ X2.T)
        uno = np.ones(len(giorni))
        car, se = ar.sum(), np.sqrt(uno @ V @ uno)
        risultati[nome] = {"car": car, "se": se, "t": car / se, "p": 2 * stats.t.sf(abs(car / se), df=gradi)}
    return risultati


def confronta(calcolati, salvati, colonne):
    """Differenza assoluta massima tra i valori ricalcolati e quelli salvati, colonna per colonna."""
    return {c: float(np.max(np.abs(np.asarray(calcolati[c]) - np.asarray(salvati[c])))) for c in colonne}


def main():
    rendimenti = pd.read_csv(FILE_RENDIMENTI, index_col=0, parse_dates=True)
    esp = tabella_esposizione()
    car_salvati = pd.read_csv(CARTELLA_RISULTATI / "car_aziende.csv")
    par_salvati = pd.read_csv(CARTELLA_RISULTATI / "parametri_modello.csv")
    car_port = pd.read_csv(CARTELLA_RISULTATI / "car_portafogli.csv")
    righe = []

    # --- 1. Aziende, due modelli, tutte le finestre ------------------------------------------------
    for modello in ["mercato", "media"]:
        calc_par, calc_car = [], []
        for ticker in esp.index:
            ris = ricalcola(rendimenti[ticker], rendimenti[MERCATO], modello)
            calc_par.append({"serie": ticker, **ris["parametri"]})
            calc_car += [{"serie": ticker, "finestra": f, **ris[f]} for f in FINESTRE]
        calc_par = pd.DataFrame(calc_par).set_index("serie").sort_index()
        calc_car = pd.DataFrame(calc_car).set_index(["serie", "finestra"]).sort_index()
        sal_par = par_salvati[par_salvati["modello"] == modello].set_index("serie").sort_index()
        sal_car = car_salvati[car_salvati["modello"] == modello].set_index(["serie", "finestra"]).sort_index()
        diff = {**confronta(calc_par, sal_par, ["alpha", "beta", "sigma", "n"]),
                **confronta(calc_car, sal_car, ["car", "se", "t", "p"])}
        righe += [{"controllo": f"aziende, modello {modello}", "grandezza": k, "differenza_massima": v}
                  for k, v in diff.items()]

    # --- 2. Portafogli dell'energia ricostruiti a mano --------------------------------------------
    alta, bassa = membri(esp, "energia")
    semplici = np.expm1(rendimenti)  # da logaritmici a semplici
    p_alta = np.log1p(semplici[alta].mean(axis=1, skipna=True)).where(rendimenti[alta].notna().any(axis=1))
    p_bassa = np.log1p(semplici[bassa].mean(axis=1, skipna=True)).where(rendimenti[bassa].notna().any(axis=1))
    portafogli = {"alta": p_alta, "bassa": p_bassa, "differenza": p_alta - p_bassa}
    sal = car_port[car_port["variante"] == "energia"].set_index(["serie", "finestra"])
    calc = pd.DataFrame([{"serie": nome, "finestra": f, **ricalcola(serie.rename(nome), rendimenti[MERCATO], "mercato")[f]}
                         for nome, serie in portafogli.items() for f in FINESTRE]).set_index(["serie", "finestra"])
    diff = confronta(calc.sort_index(), sal.loc[calc.index].sort_index(), ["car", "se", "t", "p"])
    righe += [{"controllo": "portafogli energia", "grandezza": k, "differenza_massima": v} for k, v in diff.items()]

    tabella = pd.DataFrame(righe)
    print(tabella.to_string(index=False))
    assert (tabella["differenza_massima"] < TOLLERANZA).all(), "le funzioni generiche non riproducono il calcolo indipendente"
    print(f"\nOK: tutte le differenze sono sotto {TOLLERANZA} (solo arrotondamenti)")

    # --- 3. Avvisi tra eventi (date di prova, non eventi da analizzare) ---------------------------------
    calendario = rendimenti[MERCATO].dropna().index
    zero = calendario.searchsorted(pd.Timestamp(DATA_EVENTO))
    prova = [calendario[zero], calendario[zero + 3], calendario[zero + 150], calendario[zero + 600]]
    with warnings.catch_warnings(record=True) as avvisi:
        warnings.simplefilter("always")
        problemi = controlla_eventi(prova, calendario, FINESTRE, FINESTRA_STIMA)
    print("\nProva degli avvisi con date fittizie (evento, +3, +150, +600 giorni di borsa):")
    print(problemi.to_string(index=False))
    attesi = {("finestre dell'evento sovrapposte", 0, 1), ("stima", 0, 2), ("stima", 1, 2)}
    trovati = {("finestre dell'evento sovrapposte" if "sovrapposte" in p else "stima",
                prova.index(pd.Timestamp(e1)), prova.index(pd.Timestamp(e2)))
               for e1, e2, p in problemi.itertuples(index=False)}
    assert trovati == attesi and len(avvisi) == len(attesi), trovati
    print(f"OK: {len(avvisi)} avvisi, quelli attesi (nessun problema per l'evento a +600 giorni)")

    tabella.to_csv(CARTELLA_RISULTATI / "verifica_funzioni.csv", index=False)


if __name__ == "__main__":
    main()
