"""Prepara la tabella della parte 1: notizie GDELT allineate ai portafogli di settore.

È l'equivalente di data/processed/notizie_rendimenti.csv (decisione 13), ma per i portafogli
di src/yahoo/calcola_portafogli.py invece che per i singoli titoli.

Passaggi:
1. Calendario del portafoglio: i giorni in cui almeno uno dei suoi titoli ha un prezzo
   (data/interim/prezzi_puliti.csv). Il rendimento del portafoglio in un giorno copre il
   periodo dal giorno precedente di questo calendario, quindi le notizie si sommano sulla
   stessa finestra, con le stesse regole e la stessa funzione di allinea_gdelt.py.
2. Variabili trasformate per l'analisi (l'EDA, notebooks/04_eda_gdelt.ipynb, mostra che il
   volume relativo è molto asimmetrico e molto persistente):
   - <tema>_log_volume = logaritmo del volume relativo;
   - <tema>_volume_anomalo = log del volume di oggi meno la media dei 20 giorni di borsa
     precedenti: "oggi se ne parla più o meno del solito";
   - <tema>_tono_anomalo = tono di oggi meno la media dei 20 giorni di borsa precedenti.
   Le medie dei giorni precedenti non usano i giorni con copertura bassa o senza notizie
   (servono almeno 15 giorni validi su 20). La standardizzazione z si fa nell'analisi,
   perché dipende dal periodo usato.
3. Flag per scegliere le righe nell'analisi:
   - usabile: notizie presenti e senza giorni con copertura bassa nella finestra
     (analisi principale, decisioni 10 e 13);
   - pochi_titoli: meno della metà dei titoli del portafoglio ha il rendimento quel giorno.

Uso, dalla cartella principale del progetto (dopo pulisci_gdelt.py, calcola_rendimenti.py e
calcola_portafogli.py):
    python src/analisi1/prepara_portafogli_notizie.py

Risultato: data/processed/notizie_portafogli.csv, formato lungo, una riga per giorno e
portafoglio (difesa, energia, petrolio_gas, utility).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RADICE = Path(__file__).resolve().parents[2]
# riuso delle funzioni di allineamento della decisione 13
sys.path.insert(0, str(RADICE / "src" / "gdelt"))
sys.path.insert(0, str(RADICE / "src" / "yahoo"))
from allinea_gdelt import TEMI, notizie_per_titolo, prepara_giorni  # noqa: E402
from calcola_portafogli import composizione  # noqa: E402

FILE_GDELT = RADICE / "data" / "interim" / "gdelt_giornaliero.csv"
FILE_PREZZI = RADICE / "data" / "interim" / "prezzi_puliti.csv"
FILE_PORTAFOGLI = RADICE / "data" / "processed" / "portafogli.csv"
FILE_RENDIMENTI = RADICE / "data" / "processed" / "rendimenti_titoli.csv"
FILE_OUT = RADICE / "data" / "processed" / "notizie_portafogli.csv"

MERCATO = "^STOXX"
GIORNI_MEDIA = 20      # giorni di borsa precedenti per la media di riferimento
GIORNI_MINIMI = 15     # giorni validi richiesti per calcolare la media


def scarto_dalla_media(serie, valido):
    """Valore di oggi meno la media dei GIORNI_MEDIA giorni precedenti (solo giorni validi)."""
    base = serie.where(valido)
    media = base.shift(1).rolling(GIORNI_MEDIA, min_periods=GIORNI_MINIMI).mean()
    return serie - media


def main():
    gdelt = pd.read_csv(FILE_GDELT, index_col="giorno", parse_dates=True)
    prezzi = pd.read_csv(FILE_PREZZI, index_col="data", parse_dates=True)
    portafogli = pd.read_csv(FILE_PORTAFOGLI, index_col="data", parse_dates=True)
    mercato = pd.read_csv(FILE_RENDIMENTI, index_col="data", parse_dates=True)[MERCATO].rename("rend_mercato")
    for percorso in [FILE_GDELT, FILE_PREZZI, FILE_PORTAFOGLI, FILE_RENDIMENTI]:
        print(f"letto {percorso.relative_to(RADICE)}")

    somme = prepara_giorni(gdelt)
    parti = []
    for nome, titoli in composizione().items():
        # calendario: giorni in cui almeno un titolo del portafoglio ha il prezzo
        giorni_borsa = prezzi[titoli].dropna(how="all").index
        notizie = notizie_per_titolo(somme, giorni_borsa)

        rend = portafogli[[nome, f"n_{nome}"]].rename(columns={nome: "rendimento", f"n_{nome}": "n_titoli"})
        rend = rend[rend["rendimento"].notna()]
        parte = rend.join(mercato).join(notizie, how="left")
        parte["pochi_titoli"] = parte["n_titoli"] < len(titoli) / 2

        parte["usabile"] = parte["dif_tono_medio"].notna() & ~parte["copertura_bassa"]
        for tema in TEMI:
            parte[f"{tema}_log_volume"] = np.log(parte[f"{tema}_volume_relativo"])
            parte[f"{tema}_volume_anomalo"] = scarto_dalla_media(parte[f"{tema}_log_volume"], parte["usabile"])
            parte[f"{tema}_tono_anomalo"] = scarto_dalla_media(parte[f"{tema}_tono_medio"], parte["usabile"])

        parte.insert(0, "portafoglio", nome)
        parti.append(parte)

    tabella = pd.concat(parti)
    tabella.index.name = "data"
    tabella = tabella.reset_index()

    if tabella["n_giorni_finestra"].isna().any():
        raise ValueError("ci sono giorni senza finestra di notizie")

    print(f"\nrighe: {len(tabella)}, dal {tabella['data'].min().date()} al {tabella['data'].max().date()}")
    riepilogo = tabella.groupby("portafoglio").agg(
        giorni=("data", "size"),
        usabili=("usabile", "sum"),
        senza_mercato=("rend_mercato", lambda s: s.isna().sum()),
        pochi_titoli=("pochi_titoli", "sum"),
        volume_anomalo_mancante=("dif_volume_anomalo", lambda s: s.isna().sum()),
    )
    print(riepilogo.to_string())
    print("\ngiorni di calendario per finestra:")
    print(tabella.groupby("portafoglio")["n_giorni_finestra"].value_counts().unstack(fill_value=0).to_string())

    FILE_OUT.parent.mkdir(parents=True, exist_ok=True)
    tabella.to_csv(FILE_OUT, index=False)
    print(f"\nscritto {FILE_OUT.relative_to(RADICE)}")


if __name__ == "__main__":
    main()
