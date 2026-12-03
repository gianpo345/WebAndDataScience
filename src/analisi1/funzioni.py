"""Funzioni comuni della parte 1 (notizie e rendimenti), usate dal notebook 05.

- correlazione: Pearson e Spearman con intervallo di confidenza e p-value, più un p-value
  robusto all'autocorrelazione (HAC) per la correlazione di Pearson;
- holm: correzione di Holm per i test multipli (decisione 8);
- prepara_titoli: aggiunge alla tabella per titolo (notizie_rendimenti.csv) le stesse
  variabili trasformate dei portafogli (volume anomalo, tono anomalo, flag usabile);
- punto 2: regressione con errori HAC, standardizzazione sul campione di stima, test di
  Clark e West per confrontare le previsioni con e senza notizie;
- punto 3: scelta dei ritardi con AIC e test di Granger con errori HAC.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.multitest import multipletests

RADICE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RADICE / "src" / "analisi1"))
from prepara_portafogli_notizie import scarto_dalla_media  # noqa: E402

TEMI = ["dif", "en", "gas"]


def ritardi_hac(n):
    """Numero di ritardi per gli errori HAC (Newey-West), regola usuale 4 * (n / 100)^(2/9)."""
    return int(np.floor(4 * (n / 100) ** (2 / 9)))


def p_hac(y, x):
    """p-value del coefficiente di x nella regressione y = a + b x, con errori HAC.

    La pendenza della regressione è nulla se e solo se la correlazione è nulla: è lo stesso
    test della correlazione di Pearson, ma robusto all'autocorrelazione dei giorni vicini.
    """
    modello = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": ritardi_hac(len(y))})
    return modello.pvalues.iloc[1]


def intervallo_fisher(r, n, se_extra=1.0, livello=0.95):
    """Intervallo di confidenza di una correlazione con la trasformazione z di Fisher.

    Per Spearman l'errore standard si moltiplica per circa 1,03 (se_extra), approssimazione
    usuale (Fieller, Hartley e Pearson, 1957).
    """
    z = np.arctanh(r)
    se = se_extra / np.sqrt(n - 3)
    q = stats.norm.ppf(0.5 + livello / 2)
    return np.tanh(z - q * se), np.tanh(z + q * se)


def correlazione(x, y):
    """Pearson e Spearman tra due serie, sui soli giorni in cui ci sono entrambe."""
    dati = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    n = len(dati)
    r, p = stats.pearsonr(dati["x"], dati["y"])
    rho, p_s = stats.spearmanr(dati["x"], dati["y"])
    r_lo, r_hi = intervallo_fisher(r, n)
    s_lo, s_hi = intervallo_fisher(rho, n, se_extra=1.03)
    return {
        "n": n,
        "pearson": r, "pearson_ic_basso": r_lo, "pearson_ic_alto": r_hi, "pearson_p": p,
        "pearson_p_hac": p_hac(dati["y"], dati["x"]),
        "spearman": rho, "spearman_ic_basso": s_lo, "spearman_ic_alto": s_hi, "spearman_p": p_s,
    }


def holm(p):
    """p-value corretti con il metodo di Holm (stesso ordine dei p-value in ingresso)."""
    p = pd.Series(p)
    corretti = pd.Series(np.nan, index=p.index)
    validi = p.notna()
    corretti[validi] = multipletests(p[validi], method="holm")[1]
    return corretti


def prepara_titoli(tabella):
    """Variabili trasformate per ogni titolo, calcolate sul calendario di quel titolo."""
    parti = []
    for _, parte in tabella.sort_values(["ticker", "data"]).groupby("ticker"):
        parte = parte.copy()
        parte["usabile"] = parte["dif_tono_medio"].notna() & ~parte["copertura_bassa"]
        for tema in TEMI:
            parte[f"{tema}_log_volume"] = np.log(parte[f"{tema}_volume_relativo"])
            parte[f"{tema}_volume_anomalo"] = scarto_dalla_media(parte[f"{tema}_log_volume"], parte["usabile"])
            parte[f"{tema}_tono_anomalo"] = scarto_dalla_media(parte[f"{tema}_tono_medio"], parte["usabile"])
        parti.append(parte)
    return pd.concat(parti, ignore_index=True)


def aggiungi_rendimento_dopo(tabella, gruppo):
    """Rendimento del giorno di borsa successivo (t+1) nello stesso portafoglio o titolo."""
    tabella = tabella.sort_values([gruppo, "data"]).copy()
    tabella["rendimento_dopo"] = tabella.groupby(gruppo)["rendimento"].shift(-1)
    return tabella


# --- Punto 2: previsione ------------------------------------------------------------------

def ols_hac(y, X):
    """Regressione OLS di y su X (con costante) ed errori standard HAC (Newey-West)."""
    return sm.OLS(y, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": ritardi_hac(len(y))})


def standardizza(dati, colonne, riferimento):
    """z-score delle colonne usando media e deviazione standard del solo campione di riferimento.

    Nella verifica fuori campione il riferimento è il campione di stima: usare anche i giorni
    di verifica vorrebbe dire usare informazioni del futuro.
    """
    media = riferimento[colonne].mean()
    dev = riferimento[colonne].std()
    return (dati[colonne] - media) / dev


def clark_west(y, prev_base, prev_modello):
    """Test di Clark e West (2007): il modello con le notizie prevede meglio di quello senza?

    I due modelli sono "annidati" (quello con le notizie contiene quello senza): in questo caso
    il confronto semplice degli errori al quadrato penalizza il modello più grande, perché stima
    coefficienti in più che fuori campione aggiungono rumore. Clark e West correggono questo
    effetto. Ipotesi nulla: le notizie non migliorano la previsione; test a una coda, con
    errori HAC. Restituisce la statistica t e il p-value.
    """
    e_base = y - prev_base
    e_mod = y - prev_modello
    f = e_base ** 2 - (e_mod ** 2 - (prev_base - prev_modello) ** 2)
    modello = sm.OLS(f, np.ones(len(f))).fit(cov_type="HAC", cov_kwds={"maxlags": ritardi_hac(len(f))})
    t = np.asarray(modello.tvalues)[0]
    return t, 1 - stats.norm.cdf(t)


# --- Punto 3: test di Granger -------------------------------------------------------------

def scegli_ritardi(dati, colonne, massimo=5):
    """Numero di ritardi del VAR scelto con il criterio AIC (almeno 1, al massimo `massimo`)."""
    from statsmodels.tsa.api import VAR
    # valori senza indice di date: dopo dropna le date hanno buchi e statsmodels avvisa inutilmente
    ordine = VAR(dati[colonne].dropna().to_numpy()).select_order(maxlags=massimo)
    return max(1, int(ordine.aic))


def granger_hac(dati, causa, effetto, ritardi):
    """Test di Granger: i valori passati di `causa` aiutano a prevedere `effetto`?

    Regressione di effetto(t) sui suoi `ritardi` valori passati e su quelli di causa, con errori
    HAC; test di Wald che tutti i coefficienti dei valori passati di causa siano nulli.
    I ritardi si costruiscono sul calendario completo (righe in ordine di data, valori mancanti
    compresi) e solo dopo si tolgono le righe incomplete: così un ritardo di un giorno è sempre
    il giorno di borsa precedente, anche vicino ai giorni esclusi.
    Restituisce p-value, somma dei coefficienti dei ritardi di causa (il segno dell'effetto)
    e numero di giorni usati.
    """
    passati = {f"{c}_r{k}": dati[c].shift(k) for c in [effetto, causa] for k in range(1, ritardi + 1)}
    tab = pd.concat([dati[effetto].rename("y"), pd.DataFrame(passati)], axis=1).dropna()
    modello = ols_hac(tab["y"], tab.drop(columns="y"))
    nomi = [f"{causa}_r{k}" for k in range(1, ritardi + 1)]
    test = modello.f_test(", ".join(f"{n} = 0" for n in nomi))
    return float(test.pvalue), float(modello.params[nomi].sum()), len(tab)
