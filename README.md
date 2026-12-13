# Notizie geopolitiche e titoli europei di difesa ed energia

Progetto del corso *Web & Data Science* (Politecnico) di Luca e Gianluca.

**Domanda di ricerca:** le notizie geopolitiche muovono i titoli europei della difesa e dell'energia?
L'invasione dell'Ucraina (24/02/2022) fa da esperimento naturale: confrontiamo il periodo prima e dopo.

Periodo: 01/01/2018 – 31/10/2026. Titoli: 28 aziende europee (10 difesa, 9 petrolio e gas, 9 utility), più il
petrolio Brent e l'indice STOXX Europe 600 come mercato (`config/tickers.csv`).

---

## Le tre analisi

| Parte | Domanda | Metodo | Notebook |
|---|---|---|---|
| 1. Notizie e rendimenti (Luca) | Il volume e il tono delle notizie GDELT spiegano o prevedono i rendimenti? | Correlazioni con errori HAC, regressione con verifica fuori campione, Granger, confronto prima/dopo; giorni di notizie eccezionali; event study sulle fasi dell'invasione e su 5 eventi di contorno | 05, 11 |
| 2. Rete di correlazioni (Gianluca) | Difesa ed energia si muovono insieme? Cosa cambia dopo il 2022? | Reti di correlazione (MST e densità fissa), comunità Louvain, titoli ponte, test di Fisher sulle coppie; rete con il gas TTF | 05_correlazioni, 06–09 |
| 3. Dipendenza dal gas russo (Gianluca) | Le aziende dei paesi più dipendenti dal gas russo hanno reagito di più all'invasione? | Event study (modello di mercato), confronto tra gruppi ad alta e bassa esposizione (Eurostat), placebo con la difesa | 10 |

## Risultati principali

1. **Giorno per giorno le notizie non prevedono i rendimenti**: nessuna correlazione o test di Granger resta
   significativo dopo la correzione di Holm.
2. **Nei giorni di notizie eccezionali** (5% dei giorni con più notizie) la difesa si muove circa il doppio rispetto al
   mercato (e in media sale), l'energia circa il 65% in più. Ogni settore reagisce al proprio tema.
3. **Invasione dell'Ucraina:** la difesa non anticipa la guerra nelle settimane di allarme, ma guadagna +7,9% sul mercato
   nei due giorni dell'invasione e +25% nelle due settimane dopo (riarmo tedesco). Uniper −39%, Engie −21%.
4. **Eventi di contorno:** l'attacco all'Iran (2026) muove petrolio e gas (+5,6% in due giorni); Venezuela e Prigozhin,
   pur con molte notizie, no.
5. **Rete:** prima del 2022 la difesa "grande" era legata ai petroliferi (Leonardo ed Eni facevano da ponte); dopo il 2022
   i settori si separano (modularità della rete completa da 0,09 a 0,34) e la difesa diventa più compatta.
6. **Gas russo:** il portafoglio energia dei paesi più esposti perde 5,3 punti in più nei 6 giorni dopo l'invasione, ma
   quasi solo per Uniper; anche la difesa dei paesi esposti reagisce di più, quindi è un'associazione, non un effetto
   causale.

Tutti i risultati sono associazioni, non effetti causali. Dettagli e limiti nei notebook e in `docs/decisioni.md`.

---

## Struttura del repository

```
config/         elenco dei titoli (tickers.csv) e parole chiave e temi GDELT (queries_gdelt.csv)
docs/           data_card.md (fonti e controlli dei dati), decisioni.md (tutte le scelte di metodo, 1–22)
src/            script di download, pulizia e analisi (yahoo, gdelt, eurostat, rete, analisi1, analisi3)
notebooks/      esplorazione (00–04) e analisi (05–11), già eseguiti con i risultati visibili
risultati/      tabelle e figure finali delle parti 1 e 3
data/           NON incluso (vedi sotto): raw/ → interim/ → processed/
```

---

## Dati

**I dati non sono nel repository**, per prudenza sulle condizioni d'uso delle fonti (in particolare Yahoo Finance).
Qui sotto: da dove vengono, come ottenerli e come li abbiamo trattati. Descrizione completa in `docs/data_card.md`.

| Fonte | Cosa | Come ottenerla | Dove va |
|---|---|---|---|
| **Yahoo Finance** (libreria `yfinance` 1.8.0) | Prezzi giornalieri corretti per dividendi e split di 28 azioni, Brent (`BZ=F`) e STOXX Europe 600 (`^STOXX`), 15/12/2017 – 31/10/2026 | `python src/yahoo/scarica_prezzi.py` | `data/raw/yahoo/` |
| **GDELT** GKG 2.1, Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`) | Numero di articoli, volume relativo e tono medio giornalieri per tre temi: difesa (conflitto armato e Russia/Ucraina), energia (petrolio o gas), gas | Eseguire `src/gdelt/query_difesa_energia.sql` e `query_gas.sql` nella console BigQuery (basta la sandbox gratuita) ed esportare i risultati in CSV | `data/raw/gdelt/gdelt_difesa_energia_2018_2026.csv`, `gdelt_gas_2018_2026.csv` |
| **Eurostat** (libreria `eurostat`) | Importazioni di gas per paese di origine e bilanci energetici (`nrg_ti_gas`, `nrg_cb_gas`, `nrg_ind_id`, `nrg_bal_c`, `nrg_ind_idogas`) | `python src/eurostat/scarica_eurostat.py` | `data/raw/eurostat/` |
| **Prezzo del gas TTF**, Zenodo (Shpyrko, Lavrentiev, Rudichenko 2026, CC BY 4.0) | Future TTF front month, 04/01/2021 – 31/03/2026 | Download manuale da https://zenodo.org/records/23393004 | `data/raw/ttf/TTF.xlsx` |
| **iShares** (ETF DFEU, EXH1, EXH9) | Composizione dei fondi, usata solo per scegliere i titoli | "Download holdings" dalla pagina di ogni fondo sul sito iShares | `data/raw/etf_holdings/` |

Citazioni richieste: GDELT Project (https://www.gdeltproject.org), Eurostat (codici delle tabelle sopra),
Shpyrko, Lavrentiev, Rudichenko (2026) per il TTF.

**Nota sulla riproducibilità.** Yahoo ricalcola i prezzi corretti a ogni nuovo dividendo, Eurostat rivede i dati e la
composizione degli ETF cambia: riscaricando oggi i numeri possono differire leggermente. I nostri download sono del
26/11/2026 (Yahoo), 19/11/2026 (GDELT), 25/11/2026 (Eurostat), 16/11/2026 (TTF ed ETF). I notebook sono salvati già
eseguiti, quindi i risultati originali restano consultabili.

### Come li abbiamo trattati

- **Prezzi → rendimenti** (`calcola_rendimenti.py`, decisioni 3, 6, 11): tolte le righe finte dei giorni di chiusura
  (volume 0 e prezzo invariato); rendimenti logaritmici giornalieri; due tabelle, una per titolo sul suo calendario di borsa
  (parti 1 e 3) e una sui soli giorni comuni a tutte le borse (parte 2). Titoli tenuti solo con almeno il 90% dei giorni
  (Hensoldt, quotata dal 2020, solo dopo il 2022).
- **Portafogli** (`calcola_portafogli.py`): media equipesata dei rendimenti per settore (difesa, energia, petrolio e gas,
  utility).
- **Notizie** (`pulisci_gdelt.py`, `allinea_gdelt.py`, decisioni 10 e 13): giorni in ora italiana; segnalati i 17 giorni
  mancanti (giugno 2025) e 10 giorni con raccolta anomala; notizie sommate dal giorno dopo l'ultima seduta fino al giorno
  di borsa, così il lunedì contiene anche il weekend; unite ai rendimenti.
- **Esposizione al gas russo** (`esposizione_paesi.py`, decisione 12): quota di gas russo sul consumo di gas di ogni
  paese nel 2021 (Regno Unito 2019; Austria 80% da fonte ministeriale, perché Eurostat non riporta l'origine).

---

## Come riprodurre il lavoro

Python 3.14. Dalla cartella del progetto:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Poi, dopo aver messo in `data/raw/` i file di GDELT, TTF ed ETF (vedi tabella sopra), lanciare gli script in quest'ordine:

```bash
# 1. dati
python src/yahoo/scarica_prezzi.py
python src/yahoo/calcola_rendimenti.py
python src/yahoo/calcola_portafogli.py
python src/gdelt/pulisci_gdelt.py
python src/gdelt/allinea_gdelt.py
python src/analisi1/prepara_portafogli_notizie.py
python src/eurostat/scarica_eurostat.py
python src/eurostat/esposizione_paesi.py

# 2. parte 2: rete
python src/rete/calcola_correlazioni.py
python src/rete/costruisci_rete.py
python src/rete/trova_comunita.py
python src/rete/titoli_ponte.py
python src/rete/rete_ttf.py

# 3. parte 3: gas russo
python src/analisi3/confronto_gruppi.py
python src/analisi3/notizie_gas.py
python src/analisi3/verifica_event_study.py
```

Infine aprire i notebook in ordine di numero (`jupyter lab`). Le analisi della parte 1 sono calcolate direttamente nei
notebook 05 e 11, con le funzioni di `src/analisi1/funzioni.py` e `src/analisi3/event_study.py`.

---

## Documentazione

- `docs/decisioni.md`: ogni scelta di metodo con alternative, motivazione, verifica e limiti (decisioni 1–22).
- `docs/data_card.md`: per ogni fonte, contenuto, date di download, controlli di qualità e limiti.
- Ogni notebook si apre con la domanda a cui risponde e si chiude con conclusioni e limiti.
