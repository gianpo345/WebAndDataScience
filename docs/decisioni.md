# Decisioni di progetto

Registro delle scelte metodologiche del progetto, con le alternative considerate e le motivazioni.
Ogni decisione ha uno stato:
- **Decisa**: confermata, si applica a tutte le analisi.
- **Proposta**: da confermare insieme.
- **In corso**: richiede ancora lavoro o informazioni.
- **Da decidere**: problema individuato, la scelta va fatta più avanti.

Ultimo aggiornamento: 16/11/2026

## Riepilogo

| # | Decisione | Stato | Scelta in breve |
|---|---|---|---|
| 1 | Periodo di analisi | Decisa | 01/01/2018 – 31/10/2026 |
| 2 | Indice di controllo per il mercato | Decisa | STOXX Europe 600 (`^STOXX`) |
| 3 | Prezzi e rendimenti | Decisa | Prezzi corretti per dividendi e split; rendimenti logaritmici giornalieri |
| 4 | Prezzo del gas TTF | Decisa | Escluso dall'analisi principale; analisi aggiuntiva 2021–2026 con dati Zenodo |
| 5 | Data spartiacque e finestra di transizione | Proposta | 24/02/2022; esclusi gennaio e febbraio 2022 dal confronto prima/dopo |
| 6 | Titoli con storico incompleto | Proposta | Almeno il 90% dei giorni di borsa nel periodo considerato |
| 7 | Shock COVID | Proposta | Controllo di robustezza escludendo febbraio–maggio 2020 |
| 8 | Regole statistiche | Proposta | Alpha = 0,05; correzione di Holm per i test multipli |
| 9 | Lista dei titoli | Proposta | 28 aziende da tre ETF iShares (10 difesa, 9 petrolio e gas, 9 utility), più Brent e STOXX Europe 600 |
| 10 | Ricerche GDELT ("militare", "energia") | In corso | Da definire dopo i controlli sulla DOC API |
| 11 | Allineamento dei calendari di borsa | Da decidere | Da scegliere in fase di pulizia |
| 12 | Notizie GDELT: fonte, temi e costruzione delle serie | Proposta | GKG su BigQuery; difesa (Russia/Ucraina), energia e gas; volume relativo giornaliero in ora italiana |

---

## 1. Periodo di analisi

- **Stato:** Decisa
- **Alternative considerate:** iniziare nel 2017 (primo anno disponibile per le serie GDELT); iniziare quando inizia lo storico del gas TTF.
- **Scelta:** dal 01/01/2018 al 31/10/2026.
- **Motivazione:** circa 4 anni prima e 4,5 anni dopo l'invasione, quindi due periodi di lunghezza simile. Tutte le serie dell'analisi principale coprono il periodo: Brent dal 30/07/2007, STOXX Europe 600 dal 26/04/2004, serie GDELT dal 01/01/2017. La fine è l'ultimo mese completo prima del download: il giorno del download i prezzi non sono ancora definitivi.
- **Deciso il / da:** 16/11/2026 – Gianluca e Luca

## 2. Indice di controllo per il mercato

- **Stato:** Decisa
- **Alternative considerate:** Euro Stoxx 50 (`^STOXX50E`, disponibile dal 30/03/2007).
- **Scelta:** STOXX Europe 600 (`^STOXX`, disponibile dal 26/04/2004).
- **Motivazione:** l'Euro Stoxx 50 comprende solo i Paesi dell'euro, mentre tra i nostri titoli ci sono aziende inglesi, svedesi, norvegesi e polacche. Lo STOXX Europe 600 rappresenta meglio il mercato europeo nel suo complesso. Serve a separare i movimenti dei due settori da quelli dell'intero mercato (variabile confondente).
- **Deciso il / da:** 16/11/2026 – Gianluca e Luca

## 3. Prezzi e rendimenti

- **Stato:** Decisa
- **Alternative considerate:** prezzi grezzi di chiusura; rendimenti percentuali semplici.
- **Scelta:** prezzi di chiusura corretti per dividendi e frazionamenti (`auto_adjust=True` in yfinance); rendimenti logaritmici giornalieri, ln(P_t / P_t-1).
- **Motivazione:** con i prezzi grezzi, nel giorno di stacco di un dividendo comparirebbe un calo che per l'azionista non esiste. Le aziende energetiche pagano dividendi alti più volte l'anno, quindi questi falsi cali aggiungerebbero rumore alle correlazioni e alle regressioni. I rendimenti logaritmici si possono sommare nel tempo e sono confrontabili tra titoli con prezzi e valute diverse.
- **Deciso il / da:** 16/11/2026 – Gianluca e Luca

## 4. Prezzo del gas TTF

- **Stato:** Decisa
- **Problema:** il 16/11/2026 Yahoo Finance dichiara per `TTF=F` una data di inizio del 23/10/2017, ma sia il sito sia l'API restituiscono un solo giorno di dati. La ricerca di simboli alternativi su Yahoo trova solo singoli contratti mensili in scadenza (per esempio `TTFZ26.NYM`), senza storico.
- **Alternative considerate:**
  - Barchart: storico giornaliero, ma a pagamento.
  - Investing.com: richiederebbe lo scraping, limitato dalle condizioni d'uso.
  - DBnomics (futures ICE): gratuito, ma un contratto per ogni mese e dati solo da fine 2020; la serie continua andrebbe costruita a mano.
  - Serie mensile del FMI (FRED `PNGASEUUSDM`): gratuita ma mensile.
  - Gas americano Henry Hub (`NG=F`): non è un sostituto, la crisi del 2022 è stata solo europea.
  - Dataset Zenodo di Shpyrko, Lavrentiev, Rudichenko (2026), licenza CC BY 4.0, dati ICE.
- **Scelta:**
  - **Analisi principale (2018–2026):** senza TTF.
  - **Analisi aggiuntiva con il gas:** dal 04/01/2021 al 31/03/2026 con il dataset Zenodo. "Prima" = 04/01/2021 – 31/12/2021; "dopo" = 01/03/2022 – 31/03/2026.
- **Motivazione:** nessuna fonte gratuita fornisce il TTF giornaliero dal 2018. Il dataset Zenodo ha superato i controlli di qualità: 1.318 giorni di borsa, nessun valore mancante o duplicato, unico salto anomalo a Pasqua 2024 (mercato chiuso), massimo di 339,20 €/MWh il 26/08/2022, coincidente con il massimo storico noto.
- **Limite da dichiarare:** il prezzo del gas sale già nella seconda metà del 2021, quindi il "prima" dell'analisi aggiuntiva non è un periodo tranquillo, e il confronto potrebbe sottostimare il cambiamento.
- **In sospeso:** chiedere ai docenti alla revisione del 18/11 se il Politecnico ha accesso a una fonte professionale per i prezzi del TTF.
- **Deciso il / da:** 16/11/2026 – Gianluca e Luca

## 5. Data spartiacque e finestra di transizione

- **Stato:** Proposta, da confermare con Luca
- **Alternative considerate:** taglio netto al 24/02/2022, senza escludere nulla.
- **Scelta proposta:** il 24/02/2022 è la data dell'evento. Per il confronto prima/dopo (rete di correlazioni) si escludono gennaio e febbraio 2022: "prima" = 01/01/2018 – 31/12/2021, "dopo" = 01/03/2022 – 31/10/2026. Per l'event study (parte 3) la data dell'evento resta il 24/02/2022.
- **Motivazione:** i mercati hanno reagito prima dell'invasione: truppe russe al confine da fine 2021, riconoscimento delle repubbliche separatiste il 21/02/2022, prezzo del gas già in forte crescita nella seconda metà del 2021. Quei mesi non sono né un "prima" pulito né il "dopo".
- **Deciso il / da:** –

## 6. Titoli con storico incompleto

- **Stato:** Proposta, da confermare con Luca
- **Alternative considerate:** escludere del tutto i titoli con storico incompleto; includerli ovunque.
- **Scelta proposta:** un titolo entra in un'analisi solo se ha dati per almeno il 90% dei giorni di borsa del periodo considerato. Hensoldt (`HAG.DE`, quotata dal 25/09/2020) resta fuori dal confronto prima/dopo della rete ed entra nelle analisi che riguardano solo il periodo successivo all'invasione.
- **Motivazione:** per confrontare la rete prima e dopo, le due reti devono avere gli stessi nodi. Altrimenti una differenza di struttura potrebbe dipendere dai titoli aggiunti e non dalla guerra.
- **Verifica (16/11/2026):** tutti i titoli della lista superano la soglia tranne Hensoldt (`HAG.DE`, circa il 69% dei giorni del periodo), che resta solo nelle analisi del "dopo".
- **Deciso il / da:** –

## 7. Shock COVID

- **Stato:** Proposta, da confermare con Luca
- **Alternative considerate:** iniziare il periodo dopo il 2020; ignorare il problema.
- **Scelta proposta:** analisi principale su tutto il periodo, più un controllo di robustezza che esclude i mesi da febbraio a maggio 2020.
- **Motivazione:** nel crollo COVID tutti i titoli scendono insieme e le correlazioni del periodo "prima" risultano gonfiate. Se i risultati non cambiano escludendo quei mesi, sono più solidi.
- **Deciso il / da:** –

## 8. Regole statistiche

- **Stato:** Proposta, da confermare con Luca
- **Alternative considerate:** correzione di Bonferroni (più severa); nessuna correzione.
- **Scelta proposta:** livello di significatività alpha = 0,05, fissato prima di fare i test. Correzione di Holm quando si fanno molti test insieme (molti titoli e molte ricerche). Si riportano sempre anche la dimensione dell'effetto e l'intervallo di confidenza.
- **Motivazione:** come indicato nelle slide di EDA, alpha va scelto prima dei test, per non adattarlo ai risultati. Con molti test, alcuni risultati "significativi" uscirebbero per puro caso: la correzione lo evita. Holm offre la stessa garanzia di Bonferroni scartando meno risultati veri.
- **Deciso il / da:** –

## 9. Lista dei titoli

- **Stato:** Proposta (Gianluca, 16/11/2026), da confermare con Luca e alla revisione del 18/11
- **File:** `config/tickers.csv` (30 righe: 28 aziende, il Brent e lo STOXX Europe 600)

**Decisione.** Analizziamo 28 aziende europee: 10 della difesa, 9 di petrolio e gas (compresa Snam, rete dei gasdotti) e 9 utility (compresa Uniper). A queste si aggiungono il petrolio Brent (`BZ=F`) come materia prima e lo STOXX Europe 600 (`^STOXX`) come indice di mercato (decisione 2).

**Perché partire dagli ETF.** Invece di scegliere i titoli a sensazione, partiamo dalle partecipazioni di tre ETF settoriali iShares. La loro composizione segue classificazioni di settore decise da un soggetto esterno: la scelta è oggettiva, riproducibile e riduce il rischio di selection bias.

| Gruppo | ETF di partenza | File in `data/raw/etf_holdings/` |
|---|---|---|
| Difesa | iShares Europe Defence UCITS ETF (DFEU) | `DFEU_2026-11-16/DFEU_holdings.csv` |
| Petrolio e gas | iShares STOXX Europe 600 Oil & Gas UCITS ETF (DE) (EXH1) | `EXH1_2026-11-16/EXH1_holdings.csv` |
| Utility | iShares STOXX Europe 600 Utilities UCITS ETF (DE) (EXH9) | `EXH9_2026-11-16/EXH9_holdings.csv` |

Partecipazioni scaricate il 16/11/2026 dal sito iShares UK ("Download latest fund holdings CSV data"); la composizione è quella al 13/11/2026 (riga "Fund Holdings as of" dei file). Tenendo solo le azioni: 30 titoli difesa, 27 petrolio e gas, 29 utility (86 in totale).

**Criteri, applicati in ordine.**
1. Solo azioni (`Asset Class = Equity`): esclusi liquidità e futures.
2. Sede in Europa (UE, Regno Unito, Norvegia).
3. Attività principale coerente con il gruppo. Difesa: produzione militare prevalente. Energia: produzione, vendita o trasporto di petrolio, gas ed elettricità. Esclusi servizi e attrezzature per l'industria petrolifera, costruttori di turbine, acqua e rifiuti, operatori della sola rete elettrica, aziende solo rinnovabili.
4. Storico sufficiente (decisione 6): quotate prima del 2018. Eccezione: Hensoldt, solo nelle analisi del "dopo".
5. Peso nell'ETF: tra i titoli rimasti teniamo i più pesanti, circa 9–10 per gruppo, per avere gruppi di dimensione simile nella rete di correlazioni.

**Esclusi e motivo.**
- Difesa: Rolls-Royce, Airbus, Safran, Melrose (aerospazio soprattutto civile); Aselsan, Otokar (sede in Turchia); Serco (servizi pubblici in generale); Renk, CSG, TKMS (quotate da troppo poco); Exail, Bittium, MilDef, Avon, Indra, Cohort, Colt CZ, Kitron, Fincantieri, Chemring (peso sotto l'1%).
- Petrolio e gas: Siemens Energy (impianti e turbine, quotata dal 2020); Vestas, Nordex (turbine eoliche); Tenaris, Vallourec, Saipem, Subsea7, Technip Energies, SBM Offshore, TGS, GTT (servizi e attrezzature); Neste (carburanti rinnovabili); Vår Energi (quotata dal 2022); Aker BP, Galp, Enagás, Motor Oil, Vopak (peso sotto l'1,2%).
- Utility: Veolia, United Utilities, Severn Trent, Pennon (acqua e rifiuti); Terna, Redeia, Elia (solo rete elettrica, ricavi regolati); Orsted, EDP Renewables (solo rinnovabili); EDP, Endesa, Fortum, Centrica, PPC, Italgas, Verbund, Metlen, A2A, Drax, Hera, BKW (peso sotto il 2,3%).

**Aggiunte motivate.**
- Uniper: non è nell'ETF, ma era il principale importatore di gas russo in Germania ed è stata salvata e nazionalizzata nel 2022. È il caso più diretto della crisi del gas.
- Brent e STOXX Europe 600: vedi decisioni 2 e 4.

**Codici Yahoo.** Al codice del titolo si aggiunge il suffisso della borsa: Londra `.L`, Xetra `.DE`, Parigi `.PA`, Oslo `.OL`, Milano `.MI`, Stoccolma `.ST`, Madrid `.MC`, Varsavia `.WA`, Vienna `.VI`. Casi particolari:
- Shell: nell'ETF è quotata ad Amsterdam, usiamo Londra (`SHEL.L`).
- Saab: "SAAB B" diventa `SAAB-B.ST`.
- Uniper: `UN01.DE` non funziona più dopo il raggruppamento 1:20 e il cambio di ISIN del 18/12/2023. Usiamo `UN0.DE`, con storico completo e raggruppamento già rettificato. Scartati `UN0.F` (meno scambi) e `UNPRF` (fuori borsa USA, volume quasi sempre nullo).

**Verifica dello storico (16/11/2026, periodo 01/01/2017–31/10/2026).**
- Tutti i 30 ticker rispondono e partono il 2 o 3 gennaio 2017, tranne Hensoldt (25/09/2020, circa il 69% dei giorni del periodo di analisi).
- Il numero di giorni varia per le festività delle diverse borse (da 2468 a Oslo a 2517 a Parigi): vedi decisione 11.
- A BP.L manca un giorno rispetto agli altri titoli di Londra: da trovare in fase di pulizia.

**Limiti.**
- Survivorship bias: la lista si basa sulla composizione degli ETF di oggi. Aziende importanti nel 2018 ma poi uscite dagli indici (fallite, acquisite, ridimensionate) non ci sono.
- Uniper: dal 2022 lo Stato tedesco possiede oltre il 99% delle azioni. Il flottante è minimo, quindi il prezzo dopo il 2022 è poco informativo. Il 18/12/2023 il prezzo scende del 14% in un giorno: da verificare.
- Quota di ricavi dalla difesa da verificare nelle relazioni annuali per Thales, Kongsberg, Babcock e Dassault Aviation.

- **Deciso il / da:** –

## 10. Ricerche GDELT ("militare", "energia")

- **Stato:** In corso (responsabile: Luca)
- **Metodo:** provare 2–3 varianti per ciascun gruppo (temi GKG, parole chiave, filtro sulla stampa europea). Verificare che ogni variante mostri un picco attorno al 24/02/2022. Scegliere una variante principale e tenere le altre come controlli di robustezza. Registrare qui le query esatte.
- **Deciso il / da:** –

## 11. Allineamento dei calendari di borsa

- **Stato:** Da decidere (fase 3, pulizia), Gianluca e Luca

Le borse europee hanno festività diverse: in una tabella unica ci saranno giorni in cui alcuni titoli hanno il prezzo e altri no. Opzioni da valutare: tenere solo i giorni in cui tutte le borse sono aperte, oppure calcolare i rendimenti titolo per titolo e allinearli dopo. Da decidere insieme all'allineamento con le notizie GDELT.

- **Deciso il / da:** –

## 12. Notizie GDELT: fonte, temi e costruzione delle serie

- **Stato:** Proposta (19/11/2026), da confermare con Luca
- **Alternative considerate:**
  - API DOC 2.0 con pause tra le richieste; download dei file grezzi della GKG (troppi file e troppo spazio).
  - Difesa senza filtro geografico: scartata perché in una prova su gennaio 2021 il picco principale era l'assalto al Congresso USA (07/01/2021), non un evento europeo.
  - Gas e petrolio come due serie separate nella query principale: scartato a favore di un unico tema energia più la serie gas aggiuntiva.
  - Colonne V2 della GKG: scartate per il costo (vedi punto 7).
- **Scelta proposta:**
  1. **Fonte:** Global Knowledge Graph (GKG) su Google BigQuery invece dell'API DOC 2.0, che rispondeva continuamente con errori di rate limit. Query in `src/gdelt/`, dettagli nella data card (sezione 3).
  2. **Difesa:** temi `ARMEDCONFLICT`/`MILITARY`, limitati agli articoli che citano Russia o Ucraina.
  3. **Energia:** un unico tema gas + petrolio (`ENV_NATURALGAS`/`ENV_OIL`), senza filtro geografico, perché interessano anche le notizie sui prezzi che non citano il conflitto.
  4. **Gas:** serie aggiuntiva solo `ENV_NATURALGAS`. Il TTF manca per il 2018–2020 (decisione 4), quindi nell'analisi principale questa serie è l'unico segnale specifico sul gas. Nell'analisi aggiuntiva 2021–2026 permette di confrontare le notizie sul gas con il prezzo del TTF.
  5. **Variabili:** tono medio, deviazione standard, punteggio positivo e negativo, numero di articoli e volume relativo. Nelle analisi si usa il volume relativo.
  6. **Giorni in ora italiana** (Europe/Rome), per allinearli alle borse europee.
  7. **Colonne V1 (`Themes`, `Locations`) invece delle V2:** le V2 ripetono ogni menzione con la sua posizione nel testo e portavano la query oltre il terabyte gratuito (1,11 TB già sul solo 2019–2024). Per sapere se un articolo tratta un tema o cita un luogo le V1 sono sufficienti.
  8. **Confronto esatto sui nomi dei temi** nella regex, per non includere temi più lunghi che contengono la stessa parola.
  9. **Dati mancanti e copertura bassa:** i 17 giorni mancanti restano vuoti (non interpolati); i giorni con copertura bassa vengono segnalati con un flag ed esclusi dalle analisi principali, con un controllo di robustezza che li include.
- **Motivazione:** la GKG su BigQuery permette di scaricare l'intero periodo con due query, senza limiti di richieste e restando nella quota gratuita. Il filtro geografico rende la serie difesa legata al conflitto in Ucraina; energia e gas restano senza filtro perché anche le notizie sui prezzi possono muovere i titoli. Il volume relativo corregge il cambiamento nel numero di fonti monitorate da GDELT negli anni (data card, sezione 3).
- **Ancora da decidere:**
  - come unire le notizie del weekend al primo giorno di borsa successivo (proposta: media pesata per numero di articoli);
  - usare le notizie del giorno t-1 per prevedere il rendimento del giorno t, dato che con dati giornalieri non si possono separare le notizie uscite dopo la chiusura delle 17:30.
- **Deciso il / da:** –