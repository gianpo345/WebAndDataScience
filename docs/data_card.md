# Data card – Progetto Web & Data Science

Descrizione delle fonti di dati del progetto: cosa contengono, come sono state ottenute, quali limiti hanno.
Ultimo aggiornamento: 26/11/2026

---

## 1. Prezzi di azioni, petrolio e indice – Yahoo Finance

| Campo | Valore |
|---|---|
| Fonte | Yahoo Finance, tramite la libreria Python `yfinance` (API non ufficiale) |
| Responsabile | Gianluca |
| Script | `src/yahoo/scarica_prezzi.py` (download), `src/yahoo/calcola_rendimenti.py` (pulizia e rendimenti) |
| File grezzi | `data/raw/yahoo/<ticker>_<data>.csv` (un file per ticker; `^` e `=` diventano `_`), più `riepilogo_<data>.csv` |
| File derivati | `data/interim/prezzi_puliti.csv`; `data/processed/rendimenti_titoli.csv` e `rendimenti_comuni.csv` (decisione 11) |
| Data del download | 26/11/2026 |
| Periodo scaricato | 15/12/2017 – 30/10/2026 (il 31/10/2026 è sabato). I prezzi di dicembre 2017 servono solo per il primo rendimento: i rendimenti partono dal 02/01/2018 (decisione 1) |
| Frequenza | Giornaliera (giorni di borsa) |
| Variabili | Open, High, Low, Close (corretti per dividendi e split, `auto_adjust=True`), Volume, Dividends, Stock Splits |
| Unità | Valuta della borsa di ogni titolo (EUR, GBp = pence, SEK, NOK, PLN); Brent in USD. I rendimenti logaritmici non dipendono dalla valuta |
| Versione della libreria | `yfinance` 1.8.0 |
| Condizioni d'uso | Uso di ricerca; i file grezzi non vanno ridistribuiti |

### Verifica dello storico (16/11/2026)
- 30 ticker in `config/tickers.csv` (28 azioni, Brent, STOXX Europe 600), controllati sul periodo 01/01/2017–31/10/2026.
- Tutti partono il 2 o 3 gennaio 2017 (il 2 gennaio 2017 Londra era chiusa), tranne `HAG.DE` (25/09/2020).

### Controllo di qualità (download del 26/11/2026)
- **Completezza:** 30 ticker su 30 scaricati, nessun prezzo di chiusura mancante, nessuna data doppia, nessuna riga nel fine settimana. Le date sono salvate senza ora e fuso orario (giorno locale della borsa).
- **Regola del 90% (decisione 6):** sull'unione dei calendari dal 2018 (2.282 giorni) tutti i titoli hanno almeno il 96,6% dei giorni (minimo Orlen), tranne `HAG.DE` (68,1%), che resta solo nelle analisi del "dopo".
- **Giorni di borsa (rendimenti 2018–2026):** Parigi 2.259–2.261, Madrid 2.258, Xetra e Milano 2.242–2.243, Londra 2.231–2.232, Brent e Vienna 2.223, STOXX 2.218, Stoccolma 2.216, Oslo 2.215, Varsavia 2.205.
- **Righe finte con volume 0:** Yahoo inserisce nei giorni di chiusura righe con volume 0 e il prezzo del giorno prima. Regola (decisione 11): volume 0 e prezzo invariato = borsa chiusa. Righe tolte: 36 per `PKN.WA` (festività polacche, compreso il 02/01/2018), 7 per `OMV.VI`, da 1 a 3 per altri 15 titoli. Lo STOXX ha giorni con volume 0 ma prezzi veri (il volume degli indici spesso non è riportato): non vengono tolti.
- **STOXX Europe 600 (`^STOXX`):** mancano 44 giorni in cui Parigi è aperta, che coincidono con festività svizzere (2 gennaio, Ascensione, lunedì di Pentecoste, 1° agosto, 24 e 31 dicembre). Esclusi dalle regressioni con il mercato (decisione 11).
- **`BP.L`:** manca il 27/02/2025, presente per gli altri titoli di Londra.
- **Rendimenti oltre ±20%:** 30 casi in tutto. Quasi tutti sono eventi noti: crollo COVID (9 e 12 marzo 2020), Brent il 21/04/2020 (petrolio a prezzo negativo negli USA), Rheinmetall e Hensoldt il 28/02/2022 (riarmo tedesco), 11 casi di Uniper nel 2022–2023 (salvataggio e nazionalizzazione). Da verificare con le notizie:
  - `KOG.OL` (Kongsberg): −19% il 10/05/2022, −20% il 30/10/2025 e il 15/04/2026. Possibile scorporo di una divisione non corretto da Yahoo (Yahoo corregge dividendi e frazionamenti, non sempre gli scorpori): in quel caso il calo sarebbe finto.
  - `BAB.L` (Babcock): +28% il 13/04/2021, con volume circa 6 volte la media.
  - `QQ.L` (QinetiQ): −23% il 17/03/2025; `RHM.DE` (Rheinmetall): −21% il 24/06/2026.
  - Nell'EDA (`notebooks/04_eda_prezzi.ipynb`) nessuno di questi casi ha l'aspetto di un errore dei dati: il prezzo resta al nuovo livello e il portafoglio del settore non si muove, quindi sono probabilmente eventi delle singole aziende.
- **`SHEL.L` (Shell):** fino al 31/01/2022 esistevano due tipi di azioni (A e B). Nessun salto di prezzo intorno all'unificazione: la serie è continua. Cambia solo il livello del volume (non usato nelle analisi).
- **Uniper:** il codice `UN01.DE` non è più disponibile ("possibly delisted") dopo il raggruppamento azionario 1:20 e il cambio di ISIN (da DE000UNSE018 a DE000UNSE026) del 18/12/2023. Si usa `UN0.DE`: storico completo dal 2017, con il raggruppamento registrato da Yahoo (`Stock Splits` = 0,05) e i prezzi precedenti già corretti. Il 18/12/2023 il prezzo scende di circa il 14% durante la giornata (apertura in linea con il giorno prima), calo visibile anche alla borsa di Francoforte: da verificare con le notizie. Dal 2022 lo Stato tedesco possiede oltre il 99% delle azioni (flottante minimo).

### Limiti e osservazioni
- 16/11/2026: per `TTF=F` Yahoo dichiara come inizio il 23/10/2017, ma sito e API restituiscono un solo giorno di dati. Il TTF non viene preso da questa fonte.
- `HAG.DE` (Hensoldt): quotata solo dal 25/09/2020.
- `^STOXX` (STOXX Europe 600): disponibile dal 26/04/2004. `BZ=F` (Brent): dal 30/07/2007, contratto a scadenza più vicina.
- I prezzi corretti cambiano nel tempo (ogni nuovo dividendo li ricalcola): conta la data del download. Per questo i file grezzi si condividono su Drive e non si riscaricano.
- Calendari diversi: ogni borsa ha le sue festività, quindi unendo i titoli in una tabella si creano valori mancanti (decisione 11). Nel giorno di riapertura il rendimento copre anche i giorni di chiusura.
- Quotazioni secondarie poco scambiate: per esempio `UNPRF` (Uniper fuori borsa USA, in dollari) ha volume nullo quasi ogni giorno e prezzi fermi per giorni. Si usa sempre la borsa principale del titolo.
- I codici possono cambiare per operazioni societarie, e un codice vecchio o sbagliato restituisce una tabella vuota senza errore. Per questo `scarica_prezzi.py` segnala nel riepilogo i ticker senza dati.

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
| Script di pulizia e allineamento | `src/gdelt/pulisci_gdelt.py` → `data/interim/gdelt_giornaliero.csv` (una riga per giorno di calendario, 3.226 giorni, flag `mancante` e `copertura_bassa`); `src/gdelt/allinea_gdelt.py` → `data/processed/notizie_rendimenti.csv` (notizie sommate sui giorni di borsa di ogni titolo e unite ai rendimenti, decisione 13) |
| Notebook di esplorazione | `notebooks/04_eda_gdelt.ipynb` |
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
- 26/11/2026: **picco di marzo 2026 spiegato**: il volume relativo di energia e gas raggiunge i valori più alti dell'intero periodo (energia 10,2% il 09/03/2026, gas 2,8% il 19/03/2026), sopra anche il 2022, con tono molto negativo. Corrisponde alla guerra con l'Iran: chiusura di fatto dello stretto di Hormuz, stop della produzione di GNL in Qatar, gas TTF verso 70 €/MWh e petrolio oltre 100 dollari al barile (S&P Global Commodity Insights, 09/03/2026; Bloomberg, 03/03/2026). È un secondo shock energetico nel periodo "dopo", non legato alla Russia: da dichiarare nelle analisi prima/dopo sull'energia, con un controllo che esclude il 2026.
- 26/11/2026: **flag ricalcolati dallo script** `pulisci_gdelt.py`: la regola della copertura bassa ritrova esattamente i 10 giorni elencati sopra; i 17 giorni mancanti sono righe vuote con flag `mancante`.
- 26/11/2026: **controllo sul tono della difesa**: il 24/02/2022 è il giorno con il tono più negativo tra fine gennaio e fine marzo 2022 (−3,81); la media del mese dopo l'invasione (−3,19) è circa una deviazione standard sotto la media 2018–2021 (−2,67). Il tono era già molto negativo dal 18 al 21/02/2022, e reagisce meno del volume.
- 26/11/2026: **fine settimana**: GDELT raccoglie circa il 40% di articoli in meno; in proporzione si parla più di difesa (3,7–3,9% contro 3,3–3,5%) e meno di energia e gas.
- 26/11/2026: **distribuzioni e autocorrelazione**: il volume relativo è molto asimmetrico (asimmetria 2,5–2,9, 0,5–1,4 dopo il logaritmo) e molto persistente (correlazione con il giorno prima 0,84–0,96); il tono meno (0,70–0,78). Volume di energia e di gas correlati (Spearman 0,68).
- 19/11/2026: i nomi dei temi energetici sono stati verificati contando gli articoli del 01/03/2022.

---

## 4. Dipendenza energetica – Eurostat

| Campo | Valore |
|---|---|
| Fonte | Eurostat, API di diffusione SDMX 2.1, tramite la libreria Python `eurostat` (versione 1.1.1) |
| Responsabile | Luca (da confermare) |
| Script di download | `src/eurostat/scarica_eurostat.py` |
| Notebook di esplorazione | `notebooks/03_esplorazione_eurostat.ipynb` |
| Data del download | 25/11/2026 |
| Paesi | I 9 paesi della colonna `paese` di `config/tickers.csv` (AT, DE, ES, FR, IT, NO, PL, SE, UK; codici Eurostat, Regno Unito = UK) più la media UE (`EU27_2020`) |
| Periodo scaricato | Dal 2018 all'ultimo anno disponibile: 2024 (`nrg_cb_gas` fino al 2025, `nrg_ind_idogas` fino al 2020) |
| Frequenza | **Annuale** |
| Anno di riferimento per l'esposizione | 2021, l'ultimo anno prima dell'invasione (decisione 12); 2019 per il Regno Unito |
| Citazione | Eurostat, energy statistics (codici delle tabelle qui sotto), estrazione del 25/11/2026 |

### Tabelle e file

File in `data/raw/eurostat/<codice>_2026-11-25.csv`: una riga per combinazione di dimensioni, una colonna per anno (formato restituito dalla libreria, colonna dei paesi rinominata da `geo\TIME_PERIOD` a `geo`).

| Tabella | Contenuto | Filtri applicati | Righe | Uso |
|---|---|---|---|---|
| `nrg_ti_gas` | Importazioni di gas per paese di provenienza (`partner`) | Tutti i partner; `siec` G3000 (gas naturale) e G3200 (GNL, già incluso in G3000); unità `MIO_M3` e `TJ_GCV` | 6.672 | Gas russo (`RU`), totale (`TOTAL`), non specificato (`NSP`) |
| `nrg_cb_gas` | Bilancio del gas | `siec` G3000; voci `IPRD` (produzione), `IMP`, `EXP`, `STK_CHG` (scorte), `IC_CAL` e `IC_OBS` (consumo interno calcolato e osservato) | 120 | Consumo di gas (`IC_CAL`) in `TJ_GCV`, stessa unità delle importazioni |
| `nrg_ind_id` | Dipendenza dalle importazioni (%) = importazioni nette / energia disponibile | Tutte le 13 fonti | 130 | Dipendenza totale (`TOTAL`) e dal gas (`G3000`) |
| `nrg_bal_c` | Bilancio energetico completo | Unità `TJ`; voci `PPRD`, `IMP`, `EXP`, `GIC` (consumo interno lordo), `GAE`; 9 fonti principali (totale, carbone, petrolio, gas, rinnovabili, nucleare, elettricità, calore, rifiuti) | 447 | Peso del gas nel mix (`GIC` gas / `GIC` totale) |
| `nrg_ind_idogas` | Quota russa sulle importazioni già calcolata da Eurostat | Partner `RU` (la tabella non ha `EU27_2020`) | 9 | Solo controllo, copre 2018–2020 |

### Limiti e osservazioni
- 25/11/2026: **Regno Unito** coperto solo per il 2018–2019 in tutte le tabelle (dopo la Brexit non invia più i dati). Per l'esposizione si usa il 2019. La **Norvegia** è coperta (Spazio economico europeo).
- 25/11/2026: **unità di misura del gas diverse**. `nrg_ti_gas` e `nrg_cb_gas` usano il potere calorifico superiore (`TJ_GCV`), `nrg_bal_c` l'inferiore (`TJ`). Lo stesso gas vale tra 1,09 e 1,17 volte di più in GCV (quasi sempre circa 1,11). Le quote si calcolano sempre tra valori nella stessa unità: importazioni / consumo da `nrg_cb_gas`, gas / totale da `nrg_bal_c`.
- 25/11/2026: **Austria**: tutto il gas importato (2018–2024) è registrato come provenienza non specificata (`NSP`), quindi la quota russa risulta 0%, il che è falso. Contando il non specificato come russo si ottiene il 51% del consumo nel 2021 ma il 123% nel 2019: l'Austria è un paese di transito (hub di Baumgarten) e importa più di quanto consuma. Il motivo dello 0% è il segreto statistico: Statistik Austria non pubblica le importazioni di gas per paese di origine (§ 19, comma 2, legge federale sulla statistica).
- 25/11/2026: **valore usato per l'Austria (decisione 12): 80% del consumo di gas**, da fonte nazionale. Fonte: Ministero federale austriaco per la protezione del clima e l'energia (BMK), risposta della ministra Leonore Gewessler all'interrogazione parlamentare 9538/J, documento 9362/AB XXVII. GP del 24/03/2022, pagina 4 (https://www.parlament.gv.at/dokument/XXVII/AB/9362/imfname_1433616.pdf). Il testo stima che "über 80 Prozent des in Österreich verbrauchten Erdgases aus Russland stammen": è una quota sul **consumo**, riferita agli anni prima del 2022 (consumo medio 2016–2020 di 8,6 miliardi di m³, coperto per quasi il 90% da importazioni). È una stima basata su ipotesi del ministero, non una misura, e "oltre l'80%" è un limite inferiore. Conferma indipendente: secondo E-Control, a febbraio 2022 il gas russo era il 79% delle **importazioni** austriache (ORF, 21/11/2022, https://orf.at/stories/3294634/). Il documento del ministero "Ausstieg aus russischem Erdgas in Österreich" non è più raggiungibile (errore 404 dopo il cambio di nome del ministero, 25/11/2026).
- 25/11/2026: **Germania**: provenienza non specificata pari al 46% delle importazioni nel 2018–2019 e al 14% nel 2021. La quota russa (60% del consumo nel 2021) è un limite inferiore.
- 25/11/2026: **Norvegia**: il gas russo è l'80% delle importazioni del 2021, ma le importazioni sono minime (2% del consumo). La Norvegia è un esportatore netto (dipendenza dalle importazioni −622% in totale, −1.963% per il gas). Per questo l'indicatore si calcola sul consumo, non sulle importazioni.
- 25/11/2026: **dati rivisti**. La tabella pronta `nrg_ind_idogas` coincide quasi con la nostra quota sulle importazioni nette per Germania, Italia e Austria, ma è più alta per Polonia (69,6% contro 59,6% nel 2020) e Svezia (27,6% contro 13,9%). L'ordine dei paesi è lo stesso (Spearman 0,98). Eurostat rivede i dati: conta la data del download.
- 25/11/2026: **controllo di validità superato**. Dal 2022 le importazioni dalla Russia crollano in tutti i paesi: Germania dal 60% del consumo (2021) al 32% (2022) e a 0% dal 2023; Polonia da 47% a 0% nel 2023.
- 25/11/2026: la quota di gas russo è una caratteristica del **paese della sede**, non dell'azienda (vedi decisione 12, limiti).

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