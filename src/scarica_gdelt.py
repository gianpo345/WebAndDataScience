"""
Scarica da GDELT DOC 2.0 API le serie giornaliere di volume e tono delle notizie
per le ricerche elencate in config/queries_gdelt.csv.

Per ogni ricerca e per ogni anno (2018 -> 31/10/2026) fa due richieste:
  - timelinevolraw: numero di articoli del giorno + totale articoli monitorati da GDELT
  - timelinetone:   tono medio degli articoli del giorno

Output (cartella data/raw/gdelt/<data_download>/):
  json/<id>_<modo>_<anno>.json   risposta dell'API cosi' come arriva (MAI modificata)
  <id>_<anno>.csv                tabella giornaliera: data, n_articoli, tot_monitorati, tono
  manifest.csv                   una riga per richiesta: query, URL, esito, n. punti

Uso (dalla cartella principale del progetto, con la .venv attiva):
  python src/scarica_gdelt.py --test            # prova tutte le query su feb 2022
  python src/scarica_gdelt.py                   # download completo
  python src/scarica_gdelt.py --solo mil_tema   # solo alcune ricerche
  python src/scarica_gdelt.py --anni 2022 2023  # solo alcuni anni

Lo script si puo' interrompere (Ctrl+C) e rilanciare: i file gia' scaricati
nella cartella del giorno vengono saltati.
"""

import argparse
import csv
import json
import time
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

# --------------------------------------------------------------------------
# Impostazioni
# --------------------------------------------------------------------------
URL_API = "https://api.gdeltproject.org/api/v2/doc/doc"
RADICE = Path(__file__).resolve().parents[1]          # cartella progetto-wds/
FILE_QUERY = RADICE / "config" / "queries_gdelt.csv"
CARTELLA_OUT = RADICE / "data" / "raw" / "gdelt"

INIZIO = date(2018, 1, 1)            # decisione 1
FINE = date(2026, 10, 31)
MODI = ["timelinevolraw", "timelinetone"]

PAUSA = 6            # secondi tra due richieste (GDELT: max 1 ogni 5 s)
TENTATIVI = 5        # tentativi per richiesta prima di arrendersi
TIMEOUT = 60         # secondi di attesa della risposta

SESSIONE = requests.Session()
SESSIONE.headers["User-Agent"] = "progetto-wds-polimi (ricerca universitaria)"


# --------------------------------------------------------------------------
# Costruzione della query
# --------------------------------------------------------------------------
def termine(t: str) -> str:
    """Mette tra virgolette i termini con spazi o punteggiatura (es. "armed forces")."""
    t = t.strip()
    return f'"{t}"' if not t.isalnum() else t


def costruisci_query(riga: dict) -> str:
    """Trasforma una riga di queries_gdelt.csv nella stringa di ricerca GDELT."""
    pezzi = []
    if riga.get("tema"):
        pezzi.append(f"theme:{riga['tema'].strip()}")
    if riga.get("parole_chiave"):
        parole = [termine(p) for p in riga["parole_chiave"].split("|") if p.strip()]
        # GDELT vuole gli OR sempre tra parentesi
        pezzi.append(parole[0] if len(parole) == 1 else "(" + " OR ".join(parole) + ")")
    if riga.get("lingua"):
        pezzi.append(f"sourcelang:{riga['lingua'].strip().lower()}")
    return " ".join(pezzi)


def leggi_query(file: Path) -> list[dict]:
    with open(file, newline="", encoding="utf-8") as f:
        righe = list(csv.DictReader(f))
    for r in righe:
        r["query"] = costruisci_query(r)
    return righe


# --------------------------------------------------------------------------
# Chiamata all'API
# --------------------------------------------------------------------------
def chiama_api(query: str, modo: str, inizio: datetime, fine: datetime) -> tuple[str, str]:
    """Restituisce (testo della risposta, URL). Solleva RuntimeError se fallisce."""
    parametri = {
        "query": query,
        "mode": modo,
        "format": "json",
        "startdatetime": inizio.strftime("%Y%m%d%H%M%S"),
        "enddatetime": fine.strftime("%Y%m%d%H%M%S"),
        "timelinesmooth": 0,          # nessuna media mobile: dati grezzi
    }
    attesa = 30
    for tentativo in range(1, TENTATIVI + 1):
        try:
            r = SESSIONE.get(URL_API, params=parametri, timeout=TIMEOUT)
            testo = r.text.strip()
            # GDELT segnala errori e limiti con testo semplice, non con JSON
            if r.status_code == 429 or "limit requests" in testo.lower():
                attesa = max(attesa, int(r.headers.get("Retry-After", 0) or 0))
                raise RuntimeError(f"limite di richieste (HTTP {r.status_code}): {testo[:120]!r}")
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}: {testo[:200]}")
            if not testo.startswith("{"):
                # errore della query (sintassi, parola troppo corta, ...): inutile riprovare
                raise ValueError(testo[:300])
            return testo, r.url
        except ValueError:
            raise
        except (requests.RequestException, RuntimeError) as e:
            print(f"    tentativo {tentativo}/{TENTATIVI} fallito: {e}. Attendo {attesa} s")
            time.sleep(attesa)
            attesa *= 2
    raise RuntimeError("troppi tentativi falliti")


def estrai_punti(testo: str) -> pd.DataFrame:
    """Dal JSON di una timeline ricava una tabella: date, serie, value, norm."""
    dati = json.loads(testo, strict=False)
    righe = []
    for serie in dati.get("timeline", []):
        for p in serie.get("data", []):
            righe.append({
                "date": p["date"],
                "serie": serie.get("series"),
                "value": p.get("value"),
                "norm": p.get("norm"),
            })
    df = pd.DataFrame(righe, columns=["date", "serie", "value", "norm"])
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"], format="%Y%m%dT%H%M%SZ", utc=True)
    return df


# --------------------------------------------------------------------------
# Download
# --------------------------------------------------------------------------
def periodi_annuali(anni=None):
    for anno in range(INIZIO.year, FINE.year + 1):
        if anni and anno not in anni:
            continue
        inizio = datetime(anno, 1, 1, 0, 0, 0)
        fine = datetime(anno, 12, 31, 23, 59, 59)
        if anno == FINE.year:
            fine = datetime(FINE.year, FINE.month, FINE.day, 23, 59, 59)
        yield anno, inizio, fine


def tabella_giornaliera(vol: pd.DataFrame, tono: pd.DataFrame) -> pd.DataFrame:
    """Unisce volume e tono in una riga per giorno (date in UTC)."""
    v = vol.rename(columns={"value": "n_articoli", "norm": "tot_monitorati"})
    v = v[["date", "n_articoli", "tot_monitorati"]]
    t = tono.rename(columns={"value": "tono"})[["date", "tono"]]
    df = v.merge(t, on="date", how="outer").sort_values("date")
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def controlla_risoluzione(df: pd.DataFrame, nome: str):
    if len(df) > 1:
        passo = df["date"].sort_values().diff().dropna().min()
        if passo < pd.Timedelta(days=1):
            print(f"    ATTENZIONE {nome}: risoluzione {passo}, non giornaliera")


def scarica(query_list, periodi, cartella: Path):
    (cartella / "json").mkdir(parents=True, exist_ok=True)
    manifest = cartella / "manifest.csv"
    nuovo = not manifest.exists()
    with open(manifest, "a", newline="", encoding="utf-8") as fm:
        scrivi = csv.writer(fm)
        if nuovo:
            scrivi.writerow(["id", "gruppo", "anno", "modo", "query", "esito",
                             "n_punti", "url", "ora_download_utc"])

        for q in query_list:
            print(f"\n=== {q['id']}  ->  {q['query']}")
            for anno, inizio, fine in periodi:
                tabelle = {}
                for modo in MODI:
                    f_json = cartella / "json" / f"{q['id']}_{modo}_{anno}.json"
                    if f_json.exists():
                        tabelle[modo] = estrai_punti(f_json.read_text(encoding="utf-8"))
                        continue
                    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    try:
                        testo, url = chiama_api(q["query"], modo, inizio, fine)
                    except ValueError as e:
                        print(f"  {anno} {modo}: ERRORE NELLA QUERY -> {e}")
                        scrivi.writerow([q["id"], q["gruppo"], anno, modo, q["query"],
                                         f"errore query: {e}", 0, "", ora])
                        fm.flush()
                        time.sleep(PAUSA)
                        break
                    except RuntimeError as e:
                        print(f"  {anno} {modo}: FALLITO -> {e}")
                        scrivi.writerow([q["id"], q["gruppo"], anno, modo, q["query"],
                                         f"fallito: {e}", 0, "", ora])
                        fm.flush()
                        time.sleep(PAUSA)
                        continue

                    f_json.write_text(testo, encoding="utf-8")
                    df = estrai_punti(testo)
                    tabelle[modo] = df
                    esito = "ok" if len(df) else "vuoto"
                    print(f"  {anno} {modo:15s} {len(df):4d} punti  ({esito})")
                    controlla_risoluzione(df, f"{q['id']} {modo} {anno}")
                    scrivi.writerow([q["id"], q["gruppo"], anno, modo, q["query"],
                                     esito, len(df), url, ora])
                    fm.flush()
                    time.sleep(PAUSA)

                # tabella giornaliera della ricerca per l'anno
                if all(m in tabelle and not tabelle[m].empty for m in MODI):
                    out = tabella_giornaliera(tabelle["timelinevolraw"],
                                              tabelle["timelinetone"])
                    out.to_csv(cartella / f"{q['id']}_{anno}.csv", index=False)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--test", action="store_true",
                   help="prova veloce: ogni query su febbraio 2022, in una cartella di test")
    p.add_argument("--solo", nargs="+", help="id delle ricerche da scaricare")
    p.add_argument("--anni", nargs="+", type=int, help="anni da scaricare")
    a = p.parse_args()

    query_list = leggi_query(FILE_QUERY)
    if a.solo:
        query_list = [q for q in query_list if q["id"] in a.solo]
        if not query_list:
            raise SystemExit(f"Nessuna ricerca con id {a.solo} in {FILE_QUERY}")

    if a.test:
        cartella = CARTELLA_OUT / "_test"
        periodi = [(2022, datetime(2022, 2, 1), datetime(2022, 2, 28, 23, 59, 59))]
    else:
        cartella = CARTELLA_OUT / date.today().isoformat()
        periodi = list(periodi_annuali(a.anni))

    n = len(query_list) * len(periodi) * len(MODI)
    print(f"{len(query_list)} ricerche x {len(periodi)} periodi x {len(MODI)} modi "
          f"= {n} richieste (circa {n * PAUSA // 60 + 1} minuti)")
    print(f"Output in: {cartella}")
    scarica(query_list, periodi, cartella)
    print("\nFatto. Controlla manifest.csv per eventuali errori.")


if __name__ == "__main__":
    main()