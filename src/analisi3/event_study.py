"""Funzioni generiche per un event study (MacKinlay, 1997, "Event Studies in Economics and Finance").

Le funzioni non contengono date: funzionano con qualsiasi data di evento e qualsiasi elenco di
titoli o portafogli. Le usa la fase 6 (src/analisi3/confronto_gruppi.py, evento del 24/02/2022)
e le può usare l'Analisi 1 per gli eventi scelti da Luca.

Idea in breve:
- si stima un modello del rendimento "normale" di un titolo in un periodo prima dell'evento
  (finestra di stima): il modello di mercato R_it = alpha_i + beta_i * R_mt + e_it, oppure il
  modello del rendimento medio (R_it = mu_i + e_it);
- nei giorni attorno all'evento il RENDIMENTO ANOMALO è AR_it = R_it - rendimento atteso dal modello;
- il CAR (cumulative abnormal return) è la somma degli AR in una finestra, per esempio [0, +5];
- il test confronta il CAR con la sua deviazione standard, calcolata dalla varianza dei residui
  della finestra di stima e corretta per l'errore con cui sono stimati alpha e beta.

Il tempo è misurato in GIORNI DI BORSA del calendario di ogni serie: t = 0 è il giorno
dell'evento (o il primo giorno di borsa dopo, se quel giorno la borsa era chiusa), t = 1 il giorno
di borsa successivo, t = -1 quello precedente.

Uso tipico (da un altro script o da un notebook):
    import sys; sys.path.insert(0, "src/analisi3")
    from event_study import event_study
    parametri, ar, car = event_study(rendimenti[["ENI.MI", "RWE.DE"]], rendimenti["^STOXX"],
                                     "2022-02-24", {"[0,+5]": (0, 5)})
"""

import warnings

import numpy as np
import pandas as pd
from scipy import stats

FINESTRA_STIMA = (-260, -40)   # default: circa un anno di borsa, finisce 40 giorni prima dell'evento
SOGLIA_COPERTURA = 0.90        # decisione 6: almeno il 90% dei giorni della finestra di stima


def tempo_evento(serie, data_evento):
    """Numera i giorni di borsa di una serie rispetto all'evento (t = 0 il giorno dell'evento).

    serie: rendimenti con indice di date (NaN = borsa chiusa); si usano solo i giorni con il dato.
    Se il giorno dell'evento non è un giorno di borsa della serie, t = 0 è il primo giorno di borsa
    successivo (con un avviso).
    Restituisce una Serie: indice = date dei giorni di borsa, valori = t (numeri interi).

    Esempio:
        t = tempo_evento(rendimenti["ENI.MI"], "2022-02-24")
        t.loc["2022-02-28"]   # -> 2 (24/02 giovedì = 0, 25/02 venerdì = 1, 28/02 lunedì = 2)
    """
    giorni = serie.dropna().index
    data_evento = pd.Timestamp(data_evento)
    # searchsorted: posizione del primo giorno >= data_evento (come una ricerca binaria in Java)
    zero = giorni.searchsorted(data_evento)
    if zero == len(giorni):
        raise ValueError(f"la serie {serie.name} finisce prima dell'evento del {data_evento.date()}")
    if giorni[zero] != data_evento:
        warnings.warn(f"{serie.name}: il {data_evento.date()} non è un giorno di borsa, "
                      f"t = 0 diventa il {giorni[zero].date()}")
    return pd.Series(np.arange(len(giorni)) - zero, index=giorni, name="t")


def allinea_mercato(rendimento, mercato):
    """Mette accanto al rendimento di un titolo quello del mercato e segnala i giorni non usabili.

    Un giorno NON è usabile per il modello di mercato se:
    - il mercato non ha il rendimento quel giorno (per esempio una festività svizzera per lo STOXX,
      decisione 11), oppure
    - il giorno precedente del titolo e quello del mercato sono diversi ("giorno sfasato"): dopo una
      festività di una sola delle due borse, un rendimento copre due giorni e l'altro uno solo.
    Restituisce una tabella sui giorni di borsa del titolo con colonne r, rm, usabile.

    Esempio:
        dati = allinea_mercato(rendimenti["BP.L"], rendimenti["^STOXX"])
        dati["usabile"].sum()   # giorni usabili per la regressione
    """
    r = rendimento.dropna()
    m = mercato.dropna()
    # shift(1) sposta di una riga: per ogni giorno, il giorno di borsa precedente della stessa serie
    prec_titolo = pd.Series(r.index, index=r.index).shift(1)
    prec_mercato = pd.Series(m.index, index=m.index).shift(1).reindex(r.index)
    dati = pd.DataFrame({"r": r, "rm": m.reindex(r.index)})
    dati["usabile"] = dati["rm"].notna() & (prec_titolo == prec_mercato)
    return dati


def stima_modello(dati, t, finestra_stima=FINESTRA_STIMA, modello="mercato", soglia=SOGLIA_COPERTURA):
    """Stima il modello del rendimento normale nella finestra di stima.

    dati: tabella di allinea_mercato (colonne r, rm, usabile); t: tempo_evento della stessa serie.
    modello="mercato": R = alpha + beta * Rm (minimi quadrati); modello="media": R = mu.
    Si usano solo i giorni usabili; se sono meno di `soglia` dei giorni della finestra arriva un avviso.
    Restituisce un dizionario con alpha, beta, sigma (deviazione standard dei residui), r2, gradi di
    libertà, giorni usati e le grandezze del mercato che servono al test (media e somma dei quadrati).

    Esempio:
        dati = allinea_mercato(rendimenti["ENI.MI"], rendimenti["^STOXX"])
        t = tempo_evento(rendimenti["ENI.MI"], "2022-02-24")
        p = stima_modello(dati, t, (-260, -40))
        p["beta"], p["n"]
    """
    a, b = finestra_stima
    nella_finestra = dati[(t >= a) & (t <= b)]
    stima = nella_finestra[nella_finestra["usabile"]]
    n, lunghezza = len(stima), b - a + 1
    if n < soglia * lunghezza:
        warnings.warn(f"finestra di stima con {n} giorni usabili su {lunghezza} (sotto il {soglia:.0%})")
    r, rm = stima["r"].to_numpy(), stima["rm"].to_numpy()
    if modello == "mercato":
        rm_media = rm.mean()
        ss_rm = ((rm - rm_media) ** 2).sum()       # somma dei quadrati degli scarti del mercato
        beta = ((rm - rm_media) * (r - r.mean())).sum() / ss_rm
        alpha = r.mean() - beta * rm_media
        residui = r - (alpha + beta * rm)
        gradi = n - 2                                  # due parametri stimati
    elif modello == "media":
        alpha, beta, rm_media, ss_rm = r.mean(), 0.0, np.nan, np.nan
        residui = r - alpha
        gradi = n - 1
    else:
        raise ValueError("modello deve essere 'mercato' o 'media'")
    sigma2 = (residui ** 2).sum() / gradi
    r2 = 1 - (residui ** 2).sum() / ((r - r.mean()) ** 2).sum()
    return {"modello": modello, "alpha": alpha, "beta": beta, "sigma": np.sqrt(sigma2), "r2": r2,
            "gradi": gradi, "n": n, "giorni_finestra": lunghezza, "copertura": n / lunghezza,
            "giorni_esclusi": len(nella_finestra) - n,
            "dal": stima.index.min(), "al": stima.index.max(), "rm_media": rm_media, "ss_rm": ss_rm}


def rendimenti_anomali(dati, t, parametri, inizio, fine):
    """Rendimenti anomali giorno per giorno da t = inizio a t = fine.

    AR = r - (alpha + beta * rm) con il modello di mercato, AR = r - mu con quello del rendimento medio.
    Nei giorni senza rendimento del mercato (o sfasati) l'AR del modello di mercato è NaN, con un avviso.
    Restituisce una tabella con colonne t, data, r, rm, atteso, ar.

    Esempio:
        ar = rendimenti_anomali(dati, t, p, -10, 20)
        ar.set_index("t")["ar"].cumsum()   # CAR giorno per giorno da t = -10
    """
    finestra = dati[(t >= inizio) & (t <= fine)].copy()
    finestra.insert(0, "t", t[finestra.index])
    if parametri["modello"] == "mercato":
        finestra["atteso"] = parametri["alpha"] + parametri["beta"] * finestra["rm"]
        finestra.loc[~finestra["usabile"], "atteso"] = np.nan
        if (~finestra["usabile"]).any():
            warnings.warn(f"{(~finestra['usabile']).sum()} giorni della finestra [{inizio},{fine}] "
                          "senza rendimento del mercato o sfasati: AR mancante")
    else:
        finestra["atteso"] = parametri["alpha"]
    finestra["ar"] = finestra["r"] - finestra["atteso"]
    return finestra.reset_index(names="data").drop(columns="usabile")


def car_e_test(ar, parametri, inizio, fine):
    """CAR nella finestra [inizio, fine] e test "CAR = 0" (MacKinlay, 1997).

    Varianza del CAR su L2 giorni, con L1 giorni di stima e sigma^2 = varianza dei residui:
    - modello di mercato: sigma^2 * [L2 + L2^2 / L1 + (somma_t (rm_t - media_rm))^2 / ss_rm]
      dove media_rm e ss_rm sono media e somma dei quadrati degli scarti del mercato nella stima;
    - modello del rendimento medio: sigma^2 * [L2 + L2^2 / L1].
    Il primo termine è la varianza "vera" degli AR; gli altri sono l'errore di stima di alpha e beta
    (o di mu), che pesa di più quando la finestra di stima è corta o il mercato si muove molto.
    t = CAR / radice(varianza), confrontato con una t di Student con i gradi di libertà della stima.
    Restituisce un dizionario: car, se, t, p (due code), giorni.

    Esempio:
        car_e_test(ar, p, 0, 5)["car"]
    """
    parte = ar[(ar["t"] >= inizio) & (ar["t"] <= fine)].dropna(subset=["ar"])
    l1, l2 = parametri["n"], len(parte)
    car = parte["ar"].sum()
    if parametri["modello"] == "mercato":
        scarti = (parte["rm"] - parametri["rm_media"]).sum()
        fattore = l2 + l2 ** 2 / l1 + scarti ** 2 / parametri["ss_rm"]
    else:
        fattore = l2 + l2 ** 2 / l1
    se = parametri["sigma"] * np.sqrt(fattore)
    t_stat = car / se
    p = 2 * stats.t.sf(abs(t_stat), df=parametri["gradi"])  # sf = 1 - funzione di ripartizione
    return {"car": car, "se": se, "t": t_stat, "p": p, "giorni": l2}


def event_study(rendimenti, mercato, data_evento, finestre, finestra_stima=FINESTRA_STIMA,
                modello="mercato", soglia=SOGLIA_COPERTURA):
    """Event study completo per più titoli o portafogli e più finestre.

    rendimenti: tabella con una colonna per titolo o portafoglio (rendimenti logaritmici, NaN = chiuso);
    mercato: serie dei rendimenti del mercato; data_evento: data (testo o Timestamp);
    finestre: dizionario nome -> (inizio, fine) in giorni di borsa, per esempio {"[0,+5]": (0, 5)}.
    Controlla che nessuna finestra dell'evento si sovrapponga alla finestra di stima.
    Restituisce tre tabelle:
    - parametri: una riga per serie (alpha, beta, sigma, r2, giorni usati, ...);
    - ar: AR giornalieri dal primo all'ultimo giorno delle finestre (formato lungo, colonna "serie");
    - car: una riga per serie e finestra (car, se, t, p, giorni, date reali di inizio e fine).

    Esempio:
        finestre = {"[0,+5]": (0, 5), "[-1,+1]": (-1, 1)}
        parametri, ar, car = event_study(rendimenti[["ENI.MI", "RWE.DE"]], rendimenti["^STOXX"],
                                         "2022-02-24", finestre)
        car.pivot(index="serie", columns="finestra", values="car")
    """
    a, b = finestra_stima
    for nome, (inizio, fine) in finestre.items():
        if inizio <= b and fine >= a:  # due intervalli si sovrappongono se uno non finisce prima dell'altro
            raise ValueError(f"la finestra {nome} si sovrappone alla finestra di stima {finestra_stima}")
    primo = min(i for i, _ in finestre.values())
    ultimo = max(f for _, f in finestre.values())
    righe_par, tabelle_ar, righe_car = [], [], []
    for nome_serie in rendimenti.columns:
        serie = rendimenti[nome_serie].rename(nome_serie)
        dati = allinea_mercato(serie, mercato)
        t = tempo_evento(serie, data_evento)
        with warnings.catch_warnings():
            warnings.simplefilter("always")
            par = stima_modello(dati, t, finestra_stima, modello, soglia)
        righe_par.append({"serie": nome_serie, **par})
        ar = rendimenti_anomali(dati, t, par, primo, ultimo)
        tabelle_ar.append(ar.assign(serie=nome_serie, modello=modello))
        for nome, (inizio, fine) in finestre.items():
            test = car_e_test(ar, par, inizio, fine)
            date = ar.loc[ar["t"].between(inizio, fine), "data"]
            righe_car.append({"serie": nome_serie, "modello": modello, "finestra": nome, "inizio": inizio,
                              "fine": fine, "data_inizio": date.min(), "data_fine": date.max(), **test})
    return pd.DataFrame(righe_par), pd.concat(tabelle_ar, ignore_index=True), pd.DataFrame(righe_car)


def controlla_eventi(date_eventi, calendario, finestre, finestra_stima=FINESTRA_STIMA):
    """Segnala i problemi tra più eventi analizzati sullo stesso calendario.

    Due problemi:
    1. le finestre dell'evento di due eventi si sovrappongono: lo stesso giorno conta per entrambi,
       quindi i due CAR non sono indipendenti e la reazione a un evento può essere attribuita all'altro;
    2. la finestra di stima di un evento contiene un altro evento (o la sua finestra): il modello del
       rendimento "normale" verrebbe stimato su giorni anomali, con beta distorto e varianza gonfiata,
       e gli AR del primo evento ne risulterebbero falsati.
    calendario: indice di date dei giorni di borsa (per esempio rendimenti["^STOXX"].dropna().index).
    Restituisce una tabella dei problemi trovati (vuota se non ce ne sono) e dà un avviso per ognuno.

    Esempio:
        controlla_eventi(["2022-02-24", "2022-03-08"], rendimenti["^STOXX"].dropna().index,
                         {"[0,+5]": (0, 5)})
    """
    calendario = pd.DatetimeIndex(calendario).sort_values()
    posizioni = {pd.Timestamp(d): calendario.searchsorted(pd.Timestamp(d)) for d in date_eventi}
    primo = min(i for i, _ in finestre.values())
    ultimo = max(f for _, f in finestre.values())
    problemi = []
    for e1, p1 in posizioni.items():
        for e2, p2 in posizioni.items():
            if e1 >= e2:
                continue
            # 1. finestre dell'evento sovrapposte (in giorni di borsa del calendario)
            if p1 + ultimo >= p2 + primo:
                problemi.append({"evento_1": e1.date(), "evento_2": e2.date(), "problema": "finestre dell'evento sovrapposte"})
            # 2. la finestra di stima di e2 contiene la finestra dell'evento di e1 (e1 viene prima)
            if p1 + ultimo >= p2 + finestra_stima[0] and p1 + primo <= p2 + finestra_stima[1]:
                problemi.append({"evento_1": e1.date(), "evento_2": e2.date(),
                                 "problema": f"la finestra di stima dell'evento del {e2.date()} contiene l'evento del {e1.date()}"})
    for p in problemi:
        warnings.warn(f"{p['evento_1']} / {p['evento_2']}: {p['problema']}")
    return pd.DataFrame(problemi, columns=["evento_1", "evento_2", "problema"])


def event_study_eventi(rendimenti, mercato, date_eventi, finestre, finestra_stima=FINESTRA_STIMA,
                       modello="mercato", soglia=SOGLIA_COPERTURA):
    """Event study per più eventi: prima controlla gli eventi, poi applica event_study a ognuno.

    Restituisce le stesse tre tabelle di event_study, con una colonna "evento" in più, e la tabella
    dei problemi di controlla_eventi (calcolata sul calendario del mercato).

    Esempio:
        parametri, ar, car, problemi = event_study_eventi(rendimenti[["ENI.MI"]], rendimenti["^STOXX"],
                                                           ["2022-02-24"], {"[0,+5]": (0, 5)})
    """
    problemi = controlla_eventi(date_eventi, mercato.dropna().index, finestre, finestra_stima)
    risultati = [event_study(rendimenti, mercato, d, finestre, finestra_stima, modello, soglia)
                 for d in date_eventi]
    unisci = lambda k: pd.concat([r[k].assign(evento=pd.Timestamp(d).date())
                                  for r, d in zip(risultati, date_eventi)], ignore_index=True)
    return unisci(0), unisci(1), unisci(2), problemi
