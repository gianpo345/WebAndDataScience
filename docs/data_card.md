# Data card – Progetto Web & Data Science

Descrizione delle fonti di dati del progetto: cosa contengono, come sono state ottenute, quali limiti hanno.
Ultimo aggiornamento: 16/11/2026

---

## 1. Prezzi di azioni, petrolio e indice – Yahoo Finance

| Campo | Valore |
|---|---|
| Fonte | Yahoo Finance, tramite la libreria Python `yfinance` (API non ufficiale) |
| Responsabile | Gianluca |
| Script di download | `src/scarica_prezzi.py` (da scrivere) |
| File prodotti | `data/raw/yahoo/prezzi_AAAA-MM-GG.parquet` |
| Data del download | – |
| Periodo richiesto | 01/01/2018 – 31/10/2026 |
| Frequenza | Giornaliera (giorni di borsa) |
| Variabili | Open, High, Low, Close (corretti per dividendi e split), Volume, Dividends, Stock Splits |
| Unità | Valuta della borsa di ogni titolo (EUR, GBp = pence, SEK, NOK, PLN); Brent in USD |
| Versione della libreria | – |
| Condizioni d'uso | Uso di ricerca; i file grezzi non vanno ridistribuiti |

### Verifica dello storico (16/11/2026)
- 30 ticker in `config/tickers.csv` (28 azioni, Brent, STOXX Europe 600), controllati sul periodo 01/01/2017–31/10/2026.
- Tutti partono il 2 o 3 gennaio 2017 (il 2 gennaio 2017 Londra era chiusa), tranne `HAG.DE` (25/09/2020).
- Giorni di borsa per mercato: Parigi 2517, Madrid 2514, Xetra 2499, Milano e Varsavia 2497, Londra 2484, Vienna 2481, Brent 2474, Stoccolma 2471, STOXX Europe 600 2469, Oslo 2468.

### Limiti e osservazioni
- 16/11/2026: per `TTF=F` Yahoo dichiara come inizio il 23/10/2017, ma sito e API restituiscono un solo giorno di dati. Il TTF non viene preso da questa fonte.
- `HAG.DE` (Hensoldt): quotata solo dal 25/09/2020.
- `SHEL.L` (Shell): storico dal 29/08/1996, ma fino a gennaio 2022 esistevano due tipi di azioni (A e B). Da verificare nell'EDA che non ci sia un salto.
- `^STOXX` (STOXX Europe 600): disponibile dal 26/04/2004. `BZ=F` (Brent): dal 30/07/2007.
- Le date arrivano con il fuso orario della borsa: va tolto mantenendo il giorno locale.
- I prezzi corretti cambiano nel tempo (ogni nuovo dividendo li ricalcola): conta la data del download.
- Calendari diversi: ogni borsa ha le sue festività, quindi unendo i titoli in una tabella si creano valori mancanti (decisione 11).
- `BP.L` ha 2483 giorni contro i 2484 degli altri titoli di Londra: manca un giorno, da individuare.
- Uniper: il codice `UN01.DE` non è più disponibile ("possibly delisted") dopo il raggruppamento azionario 1:20 e il cambio di ISIN (da DE000UNSE018 a DE000UNSE026) del 18/12/2023. Si usa `UN0.DE`: storico completo, con i prezzi precedenti al 18/12/2023 già moltiplicati per 20. Il 18/12/2023 il prezzo scende da 78,40 a 67,58 € (circa −14%), calo visibile anche alla borsa di Francoforte: da verificare. Dal 2022 lo Stato tedesco possiede oltre il 99% delle azioni (flottante minimo).
- Quotazioni secondarie poco scambiate: per esempio `UNPRF` (Uniper fuori borsa USA, in dollari) ha volume nullo quasi ogni giorno e prezzi fermi per giorni. Si usa sempre la borsa principale del titolo.
- I codici possono cambiare per operazioni societarie, e un codice vecchio o sbagliato restituisce una tabella vuota senza errore. Va sempre controllato che ogni ticker restituisca dati.

---

## 2. Prezzo del gas TTF – Zenodo

| Campo | Valore |
|---|---|
| Fonte | Shpyrko, Lavrentiev, Rudichenko (2026), Zenodo, https://zenodo.org/records/23393004 |
| Responsabile | Gianluca |
| Origine dei dati | Pagina ufficiale dei futures Dutch TTF di ICE |
| Licenza | CC BY 4.0 (obbligo di citare gli autori) |
| File | `data/raw/ttf/TTF.xlsx` |
| Data del download | 16/11/2026|
| Periodo | 04/01/2021 - 31/03/2026 (1318 giorni di borsa) |
| Frequenza | Giornaliera |
| Variabili | `date` (data), `price_gas_ttf` (prezzo di chiusura) |
| Unità e tipo di contratto | €/MWh; contratto con la scadenza più vicina (front month) |

### Limiti e osservazioni
- Copre solo dal 2021 e si ferma al 31/03/2026: usato solo per l'analisi aggiuntiva 04/01/2021 – 31/03/2026.
- Nessun valore mancante né duplicato; unico salto oltre 4 giorni: Pasqua 2024 (mercato chiuso).
- Il prezzo sale già nella seconda metà del 2021: il 2021  non è un periodo "normale" per il gas.

---

## 3. Tono e volume delle notizie – GDELT

| Campo | Valore |
|---|---|
| Fonte | GDELT Global Knowledge Graph (GKG 2.1) tramite Google BigQuery, tabella pubblica `gdelt-bq.gdeltv2.gkg_partitioned` (modalità sandbox gratuita, 1 TB di dati elaborati al mese) |
| Motivo del cambio di fonte | L'API DOC 2.0, prevista all'inizio, rispondeva continuamente con errori di rate limit |
| Responsabile | Luca |
| Query usate | `src/gdelt/query_difesa_energia.sql`, `src/gdelt/query_gas.sql` |
| File prodotti | `data/raw/gdelt/gdelt_difesa_energia_2018_2026.csv`, `data/raw/gdelt/gdelt_gas_2018_2026.csv` |
| Data del download | 19/11/2026 |
| Periodo | 01/01/2018 – 31/10/2026 (3.209 giorni; 17 mancanti, vedi limiti) |
| Frequenza | Giornaliera, tutti i giorni di calendario compresi i weekend. Giorni in ora italiana (Europe/Rome), convertiti dall'ora UTC di GDELT |
| Colonne | `giorno`, `n_totale` e, per ogni tema (prefissi `dif_`, `en_`, `gas_`): `n_articoli`, `volume_relativo` (= articoli del tema / articoli totali del giorno), `tono_medio`, `tono_dev_std`, `tono_positivo`, `tono_negativo` |
| Definizione dei temi | Difesa: tema `ARMEDCONFLICT` o `MILITARY` **e** Russia (`RS`) o Ucraina (`UP`) tra i luoghi citati (codici paese FIPS, non ISO). Energia: tema `ENV_NATURALGAS` o `ENV_OIL`, nessun filtro geografico. Gas: tema `ENV_NATURALGAS`, nessun filtro geografico |
| Citazione | GDELT Project (gdeltproject.org) |

### Limiti e osservazioni
- 19/11/2026: **giorni mancanti** dal 15/06/2025 al 01/07/2025 (17 giorni). Mancano anche nelle partizioni della tabella BigQuery: il buco è nella fonte, non nella query. I giorni restano vuoti, non vengono stimati.
- 19/11/2026: **giorni con copertura bassa** (guasti di raccolta di GDELT): 16/10/2020, 31/10/2020, 07/11/2020, 08/11/2020, 13/11/2020, 14/11/2020, 15/11/2020, 15/08/2021, 11/11/2022, 22/03/2023. Criterio: `n_totale` minore di 0,5 volte (o maggiore di 1,8 volte) la mediana mobile di 15 giorni centrata. In quei giorni il tono è calcolato su pochi articoli (es. 14/11/2020: 14.380 articoli totali e 229 sulla difesa).
- 19/11/2026: **il numero di fonti monitorate cambia negli anni** (media di `n_totale` circa 528 mila al giorno nel 2018, 275 mila nel 2022, 362 mila nel 2023): i conteggi assoluti non sono confrontabili tra anni, per questo si usa il volume relativo.
- 19/11/2026: **la serie energia è dominata dal petrolio**: il 01/03/2022 il tema `ENV_OIL` compare in 14.719 articoli contro 4.208 di `ENV_NATURALGAS`.
- 19/11/2026: **la serie gas include notizie non europee** (non c'è filtro geografico), per esempio il 14/09/2018 (esplosioni di gasdotti in Massachusetts, USA) è tra i giorni con tono più negativo.
- 19/11/2026: **controlli di validità superati**. Gli articoli sulla difesa passano da circa 16–19 mila al giorno tra il 15 e il 21/02/2022 (13.568 domenica 20/02) a 64.501 il 24/02/2022, dopo un primo aumento il 22 e 23/02 (29.243 e 25.856). Il volume relativo massimo della difesa è il 27/02/2022 (22,7%). La serie gas ha un picco già il 22/02/2022 (5.420 articoli, blocco della certificazione del Nord Stream 2). `n_totale` è identico nei due file in tutti i 3.209 giorni.
- 19/11/2026: **da approfondire**: a marzo 2026 il volume relativo di energia e gas raggiunge i valori più alti dell'intero periodo (gas 2,8% il 19/03/2026), sopra anche il 2022. Va verificato a quale evento corrisponde.
- 19/11/2026: i nomi dei temi energetici sono stati verificati contando gli articoli del 01/03/2022.

---

## 4. Dipendenza energetica – Eurostat

| Campo | Valore |
|---|---|
| Fonte | Eurostat, tramite la libreria Python `eurostat` |
| Responsabile | Luca (da confermare) |
| Tabelle | `nrg_ti_gas`, `nrg_ind_id`, `nrg_bal_c` |
| File prodotti | – |
| Data del download | – |
| Anno di riferimento | 2021 |

### Limiti e osservazioni
- –

---

## 5. Partecipazioni degli ETF (iShares)

| Campo | Valore |
|---|---|
| Contenuto | Elenco delle aziende presenti in tre ETF settoriali iShares, con il peso di ciascuna |
| Fonte | Sito iShares UK, pagina di ciascun fondo (DFEU, EXH1, EXH9), link "Download latest fund holdings CSV data" |
| Fondi | iShares Europe Defence UCITS ETF (DFEU, indice STOXX Europe Targeted Defence); iShares STOXX Europe 600 Oil & Gas UCITS ETF (DE) (EXH1); iShares STOXX Europe 600 Utilities UCITS ETF (DE) (EXH9). Nomi presi dalle pagine dei fondi sul sito iShares |
| Data delle partecipazioni | 13/11/2026 per tutti e tre i fondi (riga "Fund Holdings as of" all'inizio di ogni file) |
| Responsabile | Gianluca |
| Data del download | 16/11/2026 |
| File | `data/raw/etf_holdings/<ETF>_2026-11-16/<ETF>_holdings.csv`, file originali non modificati |
| Formato | CSV con due righe prima della tabella (data delle partecipazioni e riga vuota). Colonne: Ticker, Name, Sector, Asset Class, Market Value, Weight (%), Notional Value, Shares, Price, Location, Exchange, Market Currency. Si leggono con la funzione `leggi_holdings` del notebook `notebooks/02_selezione_titoli.ipynb` |
| Contenuto dei file | 39 righe per file, comprese liquidità, derivati e futures. Azioni: 30 (DFEU), 27 (EXH1), 29 (EXH9) |
| Uso nel progetto | Solo per selezionare i titoli (decisione 9) |

### Limiti e osservazioni
- È una fotografia della composizione al giorno 13/11/2026, che cambia nel tempo. La lista si basa quindi sulla composizione di oggi (survivorship bias).
- Il fondo DFEU esiste solo dal 23/05/2025: la sua composizione riflette le aziende considerate 'difesa' oggi, non nel 2018 (survivorship bias).
- La colonna Ticker contiene il codice di borsa senza il suffisso di Yahoo ("BA." diventa `BA.L`, "SAAB B" diventa `SAAB-B.ST`): conversione fatta a mano.
- Alcune aziende compaiono su una borsa diversa da quella usata nel progetto (Shell: Amsterdam nel file, Londra nel progetto).
- Uniper non è in nessuno dei tre ETF: è stata aggiunta a mano (decisione 9).
- Condizioni d'uso del sito iShares da verificare: nel progetto citiamo la fonte e non ridistribuiamo i file.