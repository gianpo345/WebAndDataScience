# Decisioni di progetto

Registro delle scelte metodologiche del progetto, con le alternative considerate e le motivazioni.
Ogni decisione ha uno stato:
- **Decisa**: confermata, si applica a tutte le analisi.
- **Proposta**: da confermare insieme.
- **In corso**: richiede ancora lavoro o informazioni.
- **Da decidere**: problema individuato, la scelta va fatta più avanti.

Ultimo aggiornamento: 09/12/2026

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
| 8 | Regole statistiche | Proposta | Alpha = 0,05; Holm per i test per titolo (parti 1 e 3), Benjamini-Hochberg per le coppie della rete (parte 2) |
| 9 | Lista dei titoli | Proposta | 28 aziende da tre ETF iShares (10 difesa, 9 petrolio e gas, 9 utility), più Brent e STOXX Europe 600 |
| 10 | Notizie GDELT: fonte, temi e costruzione delle serie | Decisa | GKG su BigQuery; difesa (Russia/Ucraina), energia e gas; volume relativo giornaliero in ora italiana |
| 11 | Allineamento dei calendari di borsa | Decisa | Righe con volume 0 e prezzo invariato = borsa chiusa; due tabelle di rendimenti: per titolo (parti 1 e 3) e sui giorni comuni (parte 2); giorni senza STOXX esclusi dalle regressioni con il mercato |
| 12 | Esposizione dei paesi al gas russo (Eurostat) | Decisa | Quota di gas russo sul consumo di gas nel 2021 (Regno Unito: 2019); due gruppi divisi alla mediana; Austria 80% da fonte nazionale (ministero austriaco); analisi sulle 18 aziende dell'energia, difesa come test placebo |
| 13 | Allineamento delle notizie ai giorni di borsa | Decisa | Notizie sommate sul calendario di ogni titolo (dal giorno dopo il giorno di borsa precedente fino a t); giorni di calendario in ora italiana, senza taglio all'orario di chiusura; tabella unica notizie + rendimenti |
| 14 | Misura di correlazione per la rete | Proposta | Pearson sui rendimenti logaritmici nell'analisi principale; Spearman come controllo di robustezza |
| 15 | Costruzione della rete di correlazioni | Proposta | MST (distanza di Mantegna) per descrivere la struttura; rete a densità fissa 0,25 (archi significativi dopo BH e positivi) come rete principale; soglia fissa 0,40 come controllo |
| 16 | Rilevamento delle comunità | Proposta | Louvain (risoluzione 1, 100 semi) sulla rete a densità 0,25 e sulla rete completa pesata; confronto con i settori tramite modularità e Adjusted Rand Index |
| 17 | Misure dei titoli ponte | Proposta | Betweenness (peso = distanza) sugli MST e sulle reti a densità 0,25, non sulla rete completa; forza verso l'altro settore; coefficiente di partecipazione; test z di Fisher sulle coppie con Benjamini-Hochberg |
| 18 | Rete con il gas TTF | Proposta | 2021 contro 03/2022–03/2026 (più controllo fino al 31/12/2025); 30 nodi con Hensoldt e TTF; giorni comuni con STOXX e TTF; stesso metodo dei punti 1–4 |
| 19 | Event study: finestre, modello e test | Proposta | Modello di mercato (STOXX 600) stimato su [−260, −40]; CAR [0, +5] principale; test di MacKinlay con Holm; confronto alta/bassa con portafogli, Welch, Mann-Whitney e regressione HC3; placebo con la difesa |
| 20 | Analisi 1: variabili e test per notizie e rendimenti | Proposta | Volume e tono anomali (scarto dalla media dei 20 giorni precedenti); righe usabili; Pearson e Spearman con p-value HAC; Holm per famiglia; previsione con controlli e verifica fuori campione 80/20 (Clark-West); Granger con errori HAC; prima/dopo con test della differenza; 5 varianti di robustezza |
| 21 | Analisi 1: giorni di notizie eccezionali ed eventi | Proposta | 5% dei giorni con il volume anomalo più alto per tema; ampiezza e direzione dei rendimenti anomali con test di permutazione; event study sull'invasione divisa in 5 fasi; 4 eventi di contorno e 1 di controllo da cronologia esterna; placebo con finestre casuali |
| 22 | Analisi 3: notizie sul gas ed esposizione (punto 4, facoltativo) | Proposta | Giorni con volume anomalo del gas nel 5% più alto e tono anomalo < 0; AR del portafoglio energia alta − bassa (modello di mercato mobile) nel giorno t e su [0, +1]; permutazione circolare, Holm sulle 2 misure; varianti e placebo con la difesa |
| 23 | Grafici finali e presentazione | Proposta | Stile unico in `src/grafici/stile.py` (colori dei notebook 04–09, prima = grigio); 7 figure rifatte da `src/grafici/grafici_finali.py` (italiano e inglese) partendo dai risultati salvati; presentazione in inglese di 6 minuti divisa 3 + 3 |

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
- **Nota (02/12/2026):** le scelte di dettaglio dell'analisi aggiuntiva (periodi, nodi, allineamento dei calendari, cambi di contratto) sono nella decisione 18.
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
- **Alternative considerate:** correzione di Bonferroni (più severa); nessuna correzione; la stessa correzione per tutte le analisi.
- **Scelta proposta:** livello di significatività alpha = 0,05, fissato prima di fare i test. Quando si fanno molti test insieme si usa una correzione che dipende dal numero di test:
  - **Holm** per i test per titolo (parti 1 e 3, circa 28 test, uno per azienda);
  - **Benjamini-Hochberg** per i test sulle coppie della rete (parte 2, centinaia di test: 378 coppie con 28 nodi).
  Si riportano sempre anche la dimensione dell'effetto e l'intervallo di confidenza.
- **Motivazione:** come indicato nelle slide di EDA, alpha va scelto prima dei test, per non adattarlo ai risultati. Con molti test, alcuni risultati "significativi" uscirebbero per puro caso: la correzione lo evita. Holm controlla la probabilità di avere anche un solo falso positivo, con la stessa garanzia di Bonferroni ma scartando meno risultati veri: va bene con una trentina di test. Benjamini-Hochberg controlla invece la quota attesa di falsi positivi tra i risultati significativi (al massimo il 5%): con centinaia di test Holm è troppo severo e la rete resterebbe quasi vuota.
- **Nota (02/12/2026):** il testo precedente indicava Holm per tutti i test; non era stato aggiornato dopo l'accordo sulle due correzioni.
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

## 10. Notizie GDELT: fonte, temi e costruzione delle serie

- **Stato:** Decisa
- **Alternative considerate:**
  - API DOC 2.0: era la scelta iniziale, abbandonata per i continui errori di rate limit anche rispettando i tempi di attesa.
  - Download dei file grezzi della GKG: scartato (troppi file e troppo spazio).
  - Difesa senza filtro geografico: scartata perché in una prova su gennaio 2021 il picco principale era l'assalto al Congresso USA (07/01/2021), non un evento europeo.
  - Gas e petrolio come due serie separate: scartato a favore di un unico tema energia più la serie gas aggiuntiva.
  - Colonne V2 della GKG: scartate per il costo (vedi punto 7).
- **Scelta:**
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
- **Allineamento con i giorni di borsa:** vedi decisione 11.
- **Deciso il / da:** 19/11/2026 – Gianluca e Luca

## 11. Allineamento dei calendari di borsa

- **Stato:** Decisa (proposta da Gianluca il 26/11/2026, confermata da Luca il 26/11/2026)
- **Problema:** le borse dei nostri titoli hanno festività diverse (9 paesi), e la serie `^STOXX` di Yahoo segue il calendario svizzero. Nei prezzi scaricati il 26/11/2026 (`data/raw/yahoo/riepilogo_2026-11-26.csv`) l'unione dei calendari ha 2.283 giorni, ma le 29 serie con storico completo (tutte tranne Hensoldt) sono aperte insieme solo in 2.046 giorni: in circa il 10% dei giorni manca almeno una serie. Nel giorno in cui una borsa riapre, il suo rendimento copre anche i giorni di chiusura, mentre quello delle borse rimaste aperte copre un solo giorno. Inoltre Yahoo inserisce righe finte nei giorni di chiusura di alcune borse (volume 0, prezzo copiato dal giorno prima): 36 per Orlen (festività polacche), 7 per OMV, da 0 a 3 per gli altri titoli.
- **Alternative considerate:**
  - **A. Solo i giorni comuni:** si tengono i giorni in cui tutte le borse sono aperte e i rendimenti si calcolano dopo aver tolto gli altri giorni (così nel giorno di riapertura il rendimento copre lo stesso periodo per tutti i titoli). Tabella completa e coerente, ma si perde circa il 10% dei giorni.
  - **B. Calendario di ogni titolo:** ogni titolo usa i propri giorni di borsa, con valore mancante nei giorni di chiusura. Non si perdono dati, ma nei giorni di riapertura i titoli coprono periodi diversi e le correlazioni tra coppie diverse sono calcolate su giorni diversi (problema per la rete di correlazioni).
  - **C. Riempire i giorni di chiusura con il prezzo del giorno prima:** scartata, crea rendimenti pari a 0 inventati che abbassano correlazioni e volatilità (lo stesso difetto delle righe finte di Yahoo).
  - Per il mercato: sostituire `^STOXX` con l'ETF iShares sullo STOXX Europe 600 quotato su Xetra. Scartata: ha comunque i buchi del calendario tedesco e cambierebbe la decisione 2.
- **Scelta:**
  1. **Righe finte:** una riga con volume 0 e prezzo di chiusura uguale a quello del giorno prima vale come borsa chiusa (valore mancante). Servono entrambe le condizioni: lo STOXX ha giorni con volume 0 (il volume degli indici spesso non è riportato) ma prezzi veri.
  2. **Due tabelle di rendimenti:**
     - `rendimenti_titoli` (opzione B), per le **parti 1 e 3**, dove si studia un titolo alla volta (notizie e rendimenti, reazione al 24/02/2022): ogni titolo tiene tutti i suoi giorni di borsa.
     - `rendimenti_comuni` (opzione A), per la **parte 2** (rete di correlazioni), dove tutte le coppie di titoli devono essere misurate sugli stessi giorni.
  3. **Giorni senza STOXX** (44 giorni di borsa aperta a Parigi, festività svizzere): esclusi dalle regressioni con il mercato. Sono circa il 2% dei giorni, quasi tutti festività poco movimentate (24 e 31 dicembre, Ascensione, Pentecoste, 1° agosto).
  4. **Notizie del fine settimana e dei giorni festivi:** assegnate al primo giorno di borsa successivo, con il calendario di ogni titolo: vedi decisione 13.
- **Motivazione:** ogni analisi usa la tabella più adatta: le analisi su un titolo alla volta non buttano via dati, la rete confronta tutte le coppie sugli stessi giorni. La perdita di giorni dell'opzione A pesa solo dove serve davvero.
- **Limiti da dichiarare:** nella tabella per titolo, i rendimenti dei giorni di riapertura coprono più di un giorno; nella tabella dei giorni comuni questo vale per tutti i titoli in circa l'11% dei giorni.
- **Da verificare nei dati:** tre movimenti molto grandi, probabilmente veri ma da confermare con le notizie: Kongsberg −19% il 10/05/2022, Babcock +28% il 13/04/2021, Uniper −14% il 18/12/2023 (giorno del raggruppamento 1:20, registrato correttamente da Yahoo). BP non ha il prezzo del 27/02/2025, presente per gli altri titoli di Londra.
- **Deciso il / da:** 26/11/2026 – Gianluca e Luca

## 12. Esposizione dei paesi al gas russo (Eurostat)

- **Stato:** Decisa (proposta da Luca il 25/11/2026, confermata da Gianluca il 26/11/2026)
- **Problema:** per la parte 3 serve un solo numero per paese che dica quanto dipendeva dal gas russo prima della guerra, per dividere le aziende in due gruppi tramite la colonna `paese` di `config/tickers.csv`. I dati Eurostat sono annuali (2018–2024) e non entrano nella tabella giornaliera. Dati e controlli in `notebooks/03_esplorazione_eurostat.ipynb` e nella data card (sezione 4).
- **Alternative considerate:**
  - Quota russa sulle **importazioni** di gas (`nrg_ti_gas`, come previsto nel piano): scartata come misura principale perché fuorviante per chi importa poco. La Norvegia risulterebbe al 79,9% (2021), ma il gas russo è il 2,2% del suo consumo.
  - Tabella già pronta `nrg_ind_idogas`: si ferma al 2020 e usa dati poi rivisti. Usata solo come controllo.
  - Misurare l'esposizione nel 2022 o dopo: scartata, perché dal 2022 le importazioni russe crollano già per effetto della guerra (variabile influenzata dal trattamento).
  - Media 2019–2021 invece del solo 2021: non necessaria, i gruppi sono identici usando il 2019 o il 2021 (Spearman 0,91 tra i due anni).
- **Scelta proposta:**
  1. **Indicatore principale:** gas importato dalla Russia / gas consumato nel paese nel **2021**, con entrambi i valori in `TJ_GCV` (`nrg_ti_gas` e `nrg_cb_gas`, voce `IC_CAL`). Non si divide per `nrg_bal_c`, che usa un'altra unità e gonfierebbe la quota di circa l'11%.
  2. **Controllo di robustezza:** gas russo / tutta l'energia consumata = indicatore principale × peso del gas nel mix (`nrg_bal_c`, `GIC` gas / `GIC` totale). Si riportano anche la dipendenza dalle importazioni (`nrg_ind_id`) e la quota sulle sole importazioni.
  3. **Gruppi:** alta esposizione se l'indicatore è sopra la mediana dei 9 paesi, bassa se è sotto. Con i valori attuali: **alta** Austria (80%, vedi punto 5), Germania (59,8%), Polonia (47,5%), Italia (38,2%); **bassa** Francia (25,9%), Svezia (11,1%), Spagna (9,5%), Regno Unito (4,0%, anno 2019), Norvegia (2,2%). La divisione è identica con l'indicatore sull'energia totale e con il 2019.
     - **Attenzione:** con 9 paesi la mediana è il valore del 5° paese, cioè la Francia, sia con l'indicatore principale (25,9%) sia con quello sull'energia totale (3,9%). La Francia è nel gruppo "bassa" solo per la regola "pari alla mediana = bassa", quindi il fatto che i gruppi coincidano tra i due indicatori non dice nulla sulla Francia.
     - **Controlli di robustezza sulla soglia:** (a) ripetere l'analisi senza la Francia (TotalEnergies, Engie); (b) usare la quota come variabile continua invece dei due gruppi (reazione di ogni azienda confrontata con la quota del suo paese), così non serve nessuna soglia.
  4. **Regno Unito:** si usa il 2019, ultimo anno disponibile su Eurostat. Il Regno Unito è il meno esposto o quasi con qualsiasi indicatore, quindi il gruppo non dipende da questa scelta.
  5. **Austria:** Eurostat riporta tutto il gas importato come di provenienza non specificata (segreto statistico). Contare il non specificato come russo dà il 50,9% nel 2021 ma il 122,7% nel 2019 (paese di transito), quindi non è affidabile. Si usa l'**80%** del consumo di gas: stima del ministero austriaco dell'energia (risposta parlamentare 9362/AB del 24/03/2022, "oltre l'80%", anni prima del 2022), coerente con il 79% delle importazioni a febbraio 2022 calcolato da E-Control. Fonte completa nella data card, sezione 4. È una stima e non un dato dello stesso tipo degli altri paesi, ma l'Austria resta nel gruppo ad alta esposizione con qualsiasi valore sopra il 25,9% della Francia. Controllo di robustezza: ripetere l'analisi senza OMV.
  6. **Germania:** si usa il valore Eurostat (59,8%), sapendo che è un limite inferiore (14% delle importazioni di provenienza non specificata).
  7. **Aziende incluse:** analisi principale sulle **18 aziende dell'energia** (8 ad alta esposizione, 10 a bassa), perché il meccanismo è il costo e la disponibilità del gas. Le 10 aziende della difesa (3 alta, 7 bassa) servono come **test placebo**: per loro il meccanismo del gas non c'è, quindi tra i due gruppi non ci si aspetta nessuna differenza. Se una differenza compare anche nella difesa, vuol dire che la differenza trovata nell'energia può dipendere dal paese o dalla borsa e non dal gas. Limite: con 3 aziende contro 7 il test ha pochissima potenza, quindi l'assenza di differenze è un indizio debole e non una prova.
- **Motivazione:** il consumo, e non le importazioni, misura quanto un paese ha bisogno del gas russo: tiene conto della produzione interna (Norvegia, Polonia) e del gas importato solo per essere rivenduto (Francia, Austria). Il 2021 è l'ultimo anno intero prima dell'invasione. Il fatto che i gruppi non cambino tra indicatori e anni diversi rende la scelta poco arbitraria.
- **Limiti da dichiarare:**
  - Il paese della sede è una semplificazione: ha senso per le utility e per Snam, che vendono soprattutto nel proprio paese, molto meno per Shell, BP, TotalEnergies ed Eni, che operano in tutto il mondo.
  - Pochi paesi (9) e poche aziende per gruppo: i test hanno poca potenza statistica.
  - Il gruppo a bassa esposizione è dominato dal Regno Unito (4 aziende dell'energia su 10).
  - Gruppi e paesi coincidono in parte con le borse (Xetra, Milano), quindi una differenza tra gruppi può dipendere anche dal mercato nazionale.
- **In sospeso:** –
- **Deciso il / da:** 26/11/2026 – Gianluca e Luca

## 13. Allineamento delle notizie ai giorni di borsa

- **Stato:** Decisa
- **Problema:** le notizie GDELT sono giornaliere su tutti i giorni di calendario (decisione 10), i rendimenti solo sui giorni di borsa, e ogni titolo ha il proprio calendario (decisione 11, tabella `rendimenti_titoli`). Bisogna decidere a quale giorno di borsa assegnare le notizie del fine settimana e delle festività, come sommarle, e se tenere conto dell'orario di chiusura delle borse.
- **Alternative considerate:**
  - Un calendario unico per tutti i titoli (dal lunedì al venerdì, oppure i giorni comuni): scartato, perché nella parte 1 ogni titolo usa il proprio calendario. Dopo una festività polacca, per esempio, il rendimento di Orlen copre più giorni di quello di Eni, e le notizie devono coprire lo stesso periodo.
  - Giorno di notizie dalle 17:30 del giorno prima alle 17:30 del giorno stesso (orario di chiusura delle borse europee): scartato. Richiede di rifare le query su BigQuery con l'ora e complica la spiegazione; l'effetto delle notizie uscite dopo la chiusura si studia già confrontando il tono di t con il rendimento di t+1.
  - Media delle quote giornaliere nel fine settimana: scartata, perché darebbe lo stesso peso a una domenica con pochi articoli e a un lunedì con molti.
  - Notizie e rendimenti in due file separati: scartato a favore di una tabella unica, più comoda per la parte 1.
- **Scelta:**
  1. **Finestra di notizie:** al giorno di borsa t di un titolo vanno le notizie dei giorni di calendario dal giorno dopo il suo giorno di borsa precedente fino a t compreso. Il lunedì riceve sabato, domenica e lunedì; dopo una festività della sua borsa riceve anche i giorni di chiusura. È lo stesso periodo coperto dal rendimento di quel giorno nella tabella `rendimenti_titoli`.
  2. **Orario:** i giorni GDELT restano giorni di calendario in ora italiana (decisione 10), senza taglio all'orario di chiusura. Tutte le nostre borse chiudono verso le 17:30 ora italiana (Londra alle 16:30 locali), quindi le notizie della sera di t possono muovere solo il rendimento di t+1: per questo nella parte 1 si confronta il tono di t sia con il rendimento di t sia con quello di t+1.
  3. **Come si sommano i valori nella finestra:** articoli sommati; volume relativo = articoli del tema sommati / articoli totali sommati; tono medio, positivo e negativo = media pesata per il numero di articoli del tema in ogni giorno. La deviazione standard del tono non si può ricombinare in modo esatto dai valori giornalieri e non viene riportata.
  4. **Giorni mancanti:** se tutti i giorni della finestra sono mancanti le notizie restano vuote; se lo è solo una parte si calcolano sui giorni presenti, con il flag `finestra_parziale`. Contano come mancanti anche i giorni prima del 01/01/2018 (il rendimento del 02/01/2018 parte dal 29/12/2017).
  5. **Copertura bassa:** se nella finestra c'è un giorno con copertura bassa, il giorno di borsa ha il flag `copertura_bassa`. Come nella decisione 10, queste righe sono escluse dalle analisi principali e incluse in un controllo di robustezza.
  6. **Tabella unica:** `data/processed/notizie_rendimenti.csv` (script `src/gdelt/allinea_gdelt.py`), una riga per giorno di borsa e titolo (28 aziende e Brent), con rendimento, rendimento dello STOXX Europe 600 dello stesso giorno (`rend_mercato`, vuoto nei giorni senza STOXX, decisione 11 punto 3), notizie della finestra e colonne `n_giorni_finestra`, `giorni_mancanti`, `finestra_parziale`, `copertura_bassa`. Il rendimento del giorno dopo non è nella tabella: lo spostamento si fa nell'analisi.
- **Motivazione:** notizie e rendimenti misurano sempre lo stesso periodo, per ogni titolo e con le festività della sua borsa. La somma come rapporto tra somme mantiene il significato del volume relativo (quota degli articoli) anche nelle finestre di più giorni.
- **Verifiche (26/11/2026, `notebooks/04_eda_gdelt.ipynb`):** 64.231 righe, 29 serie; finestre di 1 giorno nel 79% delle righe, di 3 giorni nel 19%, fino a 7 giorni (Pasqua 2019 a Oslo). Controllo a mano: per Eni il lunedì 28/02/2022 somma 26, 27 e 28 febbraio (152.654 articoli sulla difesa, volume relativo 20,1%). 316 righe con notizie vuote (buco del 2025), 57 con finestra parziale, 232 con copertura bassa, 1.029 senza rendimento dello STOXX.
- **Limiti da dichiarare:**
  - Il lunedì somma tre giorni e nel fine settimana la composizione delle notizie è diversa (più difesa, meno energia): nella parte 1 va controllato con `n_giorni_finestra` o con una variabile per il lunedì.
  - Le notizie sono uguali per tutti i titoli nello stesso giorno: titoli della stessa borsa non sono osservazioni indipendenti.
  - Le notizie della sera di t sono nella finestra di t anche se possono muovere solo t+1.
- **Deciso il / da:** 26/11/2026 – Gianluca e Luca

## 14. Misura di correlazione per la rete

- **Stato:** Proposta (Gianluca, 02/12/2026), da confermare con Luca
- **Problema:** la rete della parte 2 si costruisce dalle correlazioni tra i rendimenti giornalieri dei nodi (27 o 28 aziende e Brent). Bisogna scegliere come misurare la correlazione.
- **Alternative considerate:**
  - **Pearson:** misura quanto due serie si muovono insieme in modo lineare. È la misura standard per le reti finanziarie, e il p-value si ricava direttamente da r e dal numero di giorni n (serve per Benjamini-Hochberg, decisione 8). Limite: pochi giorni estremi pesano molto (crollo COVID, Brent il 21/04/2020, Uniper nel 2022–2023).
  - **Spearman:** è la correlazione di Pearson calcolata sulle posizioni in classifica (rank) dei rendimenti invece che sui valori, quindi un giorno estremo conta come un giorno qualsiasi in cima o in fondo alla classifica. Più robusta agli estremi, ma meno usata per le reti e misura una cosa un po' diversa (relazione monotona, non lineare).
  - Correlazioni "ripulite" dal mercato (parziali rispetto allo STOXX Europe 600): rimandate, sono una possibile analisi successiva.
- **Scelta proposta:** correlazione di **Pearson** sui rendimenti logaritmici giornalieri, sui giorni comuni (decisione 11), nell'analisi principale. **Spearman** come controllo di robustezza: le stesse matrici e le stesse medie per gruppo calcolate con Spearman. Script `src/rete/calcola_correlazioni.py`, risultati in `data/processed/correlazioni/`, confronto in `notebooks/05_correlazioni.ipynb`.
- **Motivazione:** Pearson è la scelta più comune e più semplice da spiegare e da testare. Se le conclusioni con Spearman sono le stesse, i risultati non dipendono da pochi giorni estremi.
- **Verifica (02/12/2026):** le medie per gruppo con Pearson e con Spearman vanno sempre nella stessa direzione tra prima e dopo (vedi notebook 05). Difesa-energia: Pearson da 0,335 a 0,101, Spearman da 0,263 a 0,110.
- **Deciso il / da:** –

## 15. Costruzione della rete di correlazioni

- **Stato:** Proposta (Gianluca, 02/12/2026), da confermare con Luca
- **Problema:** dalle matrici di correlazione (decisione 14) bisogna decidere quali coppie di nodi diventano archi. Il test "la correlazione è diversa da 0" con Benjamini-Hochberg (decisione 8) da solo non basta: con circa 1.000 giorni è significativa già una correlazione di 0,06–0,09, e restano significative dall'85% (dopo) al 99% (prima) delle coppie. La rete sarebbe quasi completa (densità 0,85–0,99) e senza struttura leggibile.
- **Alternative considerate:**
  - Tutte le coppie significative: scartata (rete quasi completa, vedi sopra).
  - **Soglia fissa** sulla correlazione (provate da 0,20 a 0,60): semplice, ma con la stessa soglia il prima ha molti più archi del dopo (a 0,40: 156 contro 95), perché nel prima tutte le correlazioni erano più alte. Le misure di rete (gradi, percorsi, comunità) dipendono dalla densità, quindi il confronto mescolerebbe "più archi" e "struttura diversa".
  - **Densità fissa** (le K coppie più correlate in ogni periodo): stesso numero di archi prima e dopo, si confronta solo dove stanno i legami. Provate densità 0,15, 0,20, 0,25, 0,30.
  - Distanza 1 − ρ invece di √(2(1 − ρ)): scartata, non è una metrica (non rispetta la disuguaglianza triangolare); l'MST non cambia, ma cambiano lunghezze e percorsi più brevi.
- **Scelta proposta:**
  1. **MST** (minimum spanning tree, Mantegna 1999) sulla distanza d = √(2(1 − ρ)), per Pearson e Spearman nei quattro periodi, per descrivere la struttura. Gli archi dell'MST con correlazione sotto 0,20 vanno segnalati e non interpretati come legami veri (l'albero collega per forza tutti i nodi).
  2. **Rete principale (punti 3 e 4): densità fissa 0,25**, K = 95 archi con 28 nodi (prima, dopo_confronto, prima_senza_covid) e K = 102 con 29 nodi (dopo_completa). Un arco esiste solo se la coppia è significativa dopo BH (alpha = 0,05) ed è positiva. Nel dopo la soglia implicita è 0,40, nel prima 0,48.
  3. **Controllo di robustezza: soglia fissa 0,40**, con le stesse regole su significatività e segno. Nel dopo coincide con la rete principale.
  4. Attributi degli archi: `correlazione` (peso per Louvain) e `distanza` (lunghezza per i percorsi più brevi della betweenness). Le correlazioni negative non diventano archi (nel dopo sono 10, tutte tra −0,089 e −0,005).
- **Motivazione:** la densità 0,25 è il valore in cui il dopo ha solo legami almeno moderati (r ≥ 0,40) e un solo nodo isolato (Uniper); con densità più basse nel prima si isolano 5 o più titoli, con densità più alte il dopo dovrebbe includere legami deboli (fino a r = 0,26). La soglia fissa 0,40 mostra invece l'effetto "tutto più correlato" del prima.
- **Verifica (02/12/2026, `notebooks/06_rete.ipynb`):** archi difesa–energia nella rete principale da 22 a 0, archi dentro la difesa da 9 a 34. Nel dopo tre componenti separate (difesa; petrolio e gas + Brent; utility + Snam) più Uniper isolato. MST: tra Pearson e Spearman restano uguali dal 67% al 75% degli archi, tra prima e prima senza COVID il 74%, tra prima e dopo il 41%.
- **Limiti da dichiarare:** il test sulle correlazioni assume giorni indipendenti (i p-value veri sono un po' più grandi); la scelta della densità resta in parte arbitraria; nel prima la rete principale ha 4 nodi isolati (Kongsberg, Babcock, QinetiQ, Orlen) e nel dopo uno (Uniper).
- **Deciso il / da:** –

## 16. Rilevamento delle comunità

- **Stato:** Proposta (Gianluca, 02/12/2026), da confermare con Luca
- **Problema:** per rispondere a "i settori restano separati?" serve un metodo che divida i nodi in gruppi guardando solo la rete, da confrontare poi con i settori (gli "attributi noti dei nodi" delle slide di Network Science).
- **Alternative considerate:**
  - Solo la rete a densità 0,25 (decisione 15): nel dopo è già divisa in componenti separate, quindi Louvain le ritrova per forza e la modularità è alta per costruzione.
  - Solo la rete completa pesata: nessuna soglia decide al posto di Louvain, ma tutte le correlazioni sono positive (le azioni seguono il mercato) e la modularità è bassa.
  - Altri algoritmi delle slide (rimozione dei ponti, label propagation, stochastic block model): non usati; Louvain è quello presentato a lezione per la massimizzazione della modularità.
- **Scelta proposta:**
  1. **Louvain** (`networkx.community.louvain_communities`, peso = correlazione, risoluzione 1) su tre reti: A) densità 0,25 (principale), B) rete completa pesata con tutte le correlazioni positive (Pearson in tutti i periodi, Spearman per prima e dopo_confronto), C) soglia fissa 0,40 (controllo). Periodi: prima, dopo_confronto, dopo_completa, prima_senza_covid, dopo_senza_2026.
  2. **100 semi** per ogni rete: si tiene la partizione con la modularità più alta (calcolata con la stessa risoluzione usata da Louvain) e si misura la stabilità (partizioni distinte, matrice di co-assegnazione). La modularità nei risultati è sempre calcolata con risoluzione 1.
  3. **Sensibilità alla risoluzione** 0,8 e 1,2 sulle reti A e B di prima e dopo_confronto.
  4. **Confronto con i settori:** modularità della partizione per settore (difesa / petrolio e gas con il Brent / utility) e della variante con Snam tra le utility; Adjusted Rand Index (scritto a mano, senza scikit-learn); tabella comunità × settore; nodi fuori settore. I nodi isolati sono comunità di un solo nodo.
  5. Si confrontano modularità di partizioni diverse sulla stessa rete, e prima/dopo solo con lo stesso tipo di rete; non tra tipi di rete diversi.
- **Motivazione:** A e B hanno difetti opposti; se danno la stessa risposta, la conclusione non dipende dalla soglia. 100 semi e due risoluzioni in più verificano che il risultato non sia dovuto al caso o alla scelta del parametro.
- **Verifica (02/12/2026, `notebooks/07_comunita.ipynb`):** nel dopo Louvain ritrova i tre settori con Snam tra le utility in tutte le varianti (ARI 0,94–1,00; modularità della rete completa 0,345, uguale a quella dei settori con Snam utility). Nel prima la difesa grande sta con i petroliferi (rete A) o in una comunità mista difesa + petrolio (rete B), ma il risultato cambia con Spearman, senza COVID e con risoluzione 1,2: la separazione nel prima è debole. Modularità della rete completa da 0,087 a 0,345. Con risoluzione 1 i 100 semi danno sempre la stessa partizione.
- **Limiti da dichiarare:** la modularità della rete A nel dopo è alta anche per costruzione (componenti separate); con 28 nodi le comunità sono poche e grandi; Snam è classificata tra petrolio e gas ma si comporta come una utility.
- **Deciso il / da:** –

## 17. Misure dei titoli ponte

- **Stato:** Proposta (Gianluca, 02/12/2026), da confermare con Luca
- **Problema:** per rispondere a "ci sono titoli che collegano difesa ed energia?" servono misure di "ponte" che funzionino sia con le reti a soglia (dove nel dopo i settori sono in componenti separate) sia senza soglie.
- **Alternative considerate:**
  - **Betweenness sulla rete completa pesata:** scartata. La distanza √(2(1 − ρ)) rispetta la disuguaglianza triangolare, quindi su una rete con tutte le coppie il percorso più breve è sempre l'arco diretto e la betweenness è zero per tutti (verificato: margine minimo della disuguaglianza 0,36 nel prima e 0,53 nel dopo, betweenness massima 0).
  - Betweenness con la correlazione come peso: scartata, networkx tratta il peso come una lunghezza e i percorsi "più brevi" passerebbero per i legami più deboli.
  - Solo la betweenness sulla rete a densità 0,25: nel dopo difesa ed energia sono in componenti separate e non esistono percorsi tra loro; da sola direbbe solo "nessun ponte".
- **Scelta proposta:**
  1. **Betweenness** normalizzata con peso = distanza sugli **MST** (Pearson e Spearman, tutti i periodi: caso principale, l'albero è sempre connesso) e sulle reti a densità 0,25. Negli MST si segnalano gli archi tra settori con correlazione sotto 0,20 (collegamenti forzati, non legami veri).
  2. **Forza verso l'altro settore:** correlazione media di ogni titolo della difesa con le 18 aziende dell'energia e viceversa (il Brent con entrambi). Non dipende da soglie né da reti: è la misura più semplice e leggibile.
  3. **Coefficiente di partecipazione** (Guimerà e Amaral, 2005) sulla rete completa pesata, rispetto ai settori (confronto prima/dopo, sempre 3 gruppi) e alle comunità di Louvain del punto 3 (il massimo dipende dal numero di comunità, quindi non confrontabile tra prima e dopo).
  4. **Test sulle coppie:** z di Fisher per due campioni indipendenti (n da `n_giorni.csv`), Benjamini-Hochberg sulle 378 coppie (decisione 8), prima vs dopo_confronto e, come controllo, prima_senza_covid vs dopo_confronto.
- **Motivazione:** MST e reti a soglia dicono dove passano i collegamenti, la forza verso l'altro settore e la partecipazione misurano lo stesso concetto senza soglie; se tutte vanno nella stessa direzione la conclusione non dipende dalla costruzione della rete.
- **Verifica (02/12/2026, `notebooks/08_titoli_ponte.ipynb`):** prima il ponte dell'MST è Leonardo–Eni (r = 0,63; betweenness Eni 0,74, Leonardo 0,47); dopo è un arco forzato (Dassault–Engie 0,20 con Pearson, Leonardo–Eni 0,19 con Spearman, Babcock–Shell 0,26 senza 2026). Forza verso l'energia di Leonardo da 0,44 a 0,13. 333 coppie su 378 cambiano in modo significativo (298 in calo, 35 in aumento); difesa–energia 153 su 162 in calo, difesa–difesa 31 su 36 in aumento.
- **Limiti da dichiarare:** il test di Fisher assume giorni indipendenti e rendimenti circa normali (volatilità a ondate e code pesanti rendono i p-value troppo piccoli); sulla rete completa la partecipazione resta lontana da 0 anche con correlazioni piccole, perché si sommano su molti titoli.
- **Deciso il / da:** –

## 18. Rete con il gas TTF

- **Stato:** Proposta (Gianluca, 02/12/2026), da confermare con Luca
- **Problema:** la decisione 4 prevede un'analisi aggiuntiva con il TTF dal 2021, ma non fissa come costruire la rete: periodi esatti, nodi, allineamento dei calendari, trattamento dei cambi di contratto dei future.
- **Alternative considerate:**
  - Tenere gli stessi 28 nodi della rete principale senza Hensoldt: non necessario, Hensoldt supera il 90% dei giorni anche nel 2021.
  - Correggere i salti dei cambi di contratto ("roll") con una serie continua aggiustata: non possibile, il dataset non indica il contratto usato ogni giorno; e i controlli non trovano salti finti rilevanti (vedi sotto).
  - Escludere marzo 2026 dall'analisi principale con il TTF: scartato, resta nel dopo come nella rete principale, con un controllo che lo esclude.
- **Scelta proposta:**
  1. **Periodi:** prima_ttf = 04/01/2021 – 31/12/2021 (primo rendimento il 05/01/2021, perché il TTF parte il 04/01/2021); dopo_ttf = 01/03/2022 – 31/03/2026; controllo dopo_ttf_senza_2026 = 01/03/2022 – 31/12/2025 (shock iraniano di marzo 2026, data card).
  2. **Nodi:** 28 aziende (Hensoldt compresa: 98% dei giorni nel 2021), Brent e TTF = 30 nodi, gli stessi nei due periodi (decisione 6 applicata a questa analisi). Lo STOXX non è un nodo.
  3. **Allineamento (decisione 11):** giorni in cui hanno il prezzo tutti i 30 nodi, lo STOXX e il TTF; rendimenti logaritmici calcolati dopo. Il TTF non fa perdere nessun giorno (234 giorni nel 2021, 952 nel dopo, 893 senza 2026).
  4. **Pasqua 2024** (unico buco del TTF, 5 giorni): nessun trattamento, il rendimento del 02/04/2024 copre i giorni di chiusura come per le festività di borsa.
  5. **Cambi di contratto:** date stimate dal calendario (TTF circa l'ultimo giorno di borsa del mese, Brent circa il primo); si controlla se i rendimenti più grandi cadono in quei giorni.
  6. **Metodo:** come i punti 1–4 (Pearson, Spearman come controllo; MST; rete a densità 0,25; rete completa; Louvain con 100 semi; betweenness; forza verso i settori), con le funzioni importate dagli script di `src/rete/`. Correlazioni con il TTF con intervallo di confidenza al 95% (z di Fisher).
- **Motivazione:** stessi nodi nei due periodi (confronto pulito); stesse regole e stesso codice della rete principale, così le differenze dipendono dal TTF e dal periodo, non dal metodo.
- **Verifica (02/12/2026, `notebooks/09_rete_ttf.ipynb`):** TTF: 2 dei 10 rendimenti più grandi vicino a un cambio di contratto (1,4 attesi per caso), entrambi legati a notizie; rendimento medio uguale nei giorni di cambio e negli altri. Brent: rendimento medio più alto nei giorni di cambio stimati (2,4% contro 1,6%), ma togliendo quei giorni la correlazione media Brent–petroliferi della rete principale cambia di circa 0,01. Il TTF è una foglia di Equinor nell'MST (r = 0,36 nel 2021, 0,40 nel dopo), betweenness 0, nella comunità di petrolio e gas; correlazione con le utility da circa 0 a negativa nel dopo. Conclusioni uguali senza il 2026.
- **Limiti da dichiarare:** il prima è solo il 2021 (prezzo del gas già in salita, 234 giorni, intervalli di confidenza larghi circa ±0,13); marzo 2026 contiene uno shock non russo; contratti front month con possibili salti ai cambi di contratto; il dataset va citato (Shpyrko, Lavrentiev, Rudichenko, Zenodo, CC BY 4.0).
- **Deciso il / da:** –

## 19. Event study: finestre, modello e test

- **Stato:** Proposta (Gianluca, 03/12/2026), da confermare con Luca
- **Problema:** per la parte 3 serve misurare la reazione di ogni azienda all'invasione del 24/02/2022 (decisione 5) e confrontare le aziende dell'energia dei paesi più e meno esposti al gas russo (decisione 12). Le funzioni servono anche all'Analisi 1 per altri eventi.
- **Alternative considerate:**
  - Finestra di stima [−250, −30]: scartata, finisce il 13/01/2022 e contiene i primi giorni di gennaio 2022, quando i mercati anticipavano già la guerra (decisione 5).
  - Solo il modello del rendimento medio: più semplice, ma attribuisce all'evento anche il crollo del mercato; usato come controllo.
  - Test tra aziende come analisi principale (Welch, Mann-Whitney): scartato, tutte le aziende hanno lo stesso giorno dell'evento e i loro rendimenti anomali sono correlati, quindi i test sono troppo ottimisti; usati come controllo.
  - Solo i due gruppi divisi alla mediana: affiancati da una regressione sulla quota continua, che non dipende dalla soglia (decisione 12, controllo b).
- **Scelta proposta:**
  1. **Tempo dell'evento:** giorni di borsa del calendario di ogni titolo (`rendimenti_titoli.csv`), t = 0 il 24/02/2022.
  2. **Modello di mercato** R = α + β · R_STOXX, stimato su **[−260, −40]** (dal 12/02/2021 al 30/12/2021, da 212 a 219 giorni per azienda). Esclusi dalla stima i giorni senza STOXX (decisione 11) e i giorni "sfasati", in cui il giorno di borsa precedente del titolo e dello STOXX è diverso (dopo una festività di una sola delle due borse i due rendimenti coprono periodi diversi): da 2 a 9 giorni per azienda. Regola del 90% applicata alla finestra di stima: tutte la superano (Hensoldt 98%). Controllo: modello del rendimento medio.
  3. **Finestre:** principale CAR [0, +5] (comprende il 28/02/2022, primo giorno di borsa dopo il discorso di Scholz del 27/02); controlli [0, 0], [−1, +1], [0, +10], [0, +20]; prima dell'evento [−10, −1].
  4. **Test per azienda:** t-test sul CAR con la varianza di MacKinlay (1997), che include l'errore di stima di α e β; correzione di Holm sulle 28 aziende (decisione 8).
  5. **Confronto tra gruppi:** analisi principale di portafoglio (portafogli a pesi uguali alta e bassa e portafoglio differenza alta − bassa, modello di mercato stimato sul portafoglio); controlli tra aziende con t-test di Welch e Mann-Whitney; regressione CAR = a + b · quota russa + c · utility con errori HC3 sulle 18 aziende dell'energia; analisi sulle sole utility; robustezza senza Francia, senza OMV, senza Uniper e con Snam tra le utility; placebo con la difesa.
  6. **Funzioni generiche** in `src/analisi3/event_study.py`, senza date nel codice, con avvisi quando le finestre di più eventi si sovrappongono o la finestra di stima di un evento contiene un altro evento; verificate con un ricalcolo indipendente (`verifica_event_study.py`: differenze dell'ordine di 10⁻¹⁵).
- **Motivazione:** il modello di mercato toglie il movimento comune delle borse (decisione 2); la finestra di stima chiusa a fine 2021 evita i mesi di anticipazione; l'approccio di portafoglio tiene conto della correlazione tra aziende colpite dallo stesso evento; regressione continua e varianti mostrano se il risultato dipende dalla soglia o da singole aziende.
- **Verifica (03/12/2026, `notebooks/10_analisi3_event_study.ipynb`):** β da 0,21 (National Grid) a 1,24 (OMV). CAR [0, +5] del portafoglio differenza energia alta − bassa −5,3% (p = 0,0002), ma +0,4% senza Uniper (p = 0,80); test tra aziende non significativi (Welch p = 0,46, Mann-Whitney p = 0,41); regressione −2,3 punti di CAR per 10 punti di gas russo (p = 0,10). Il placebo con la difesa non passa: differenza alta − bassa +22% (p < 0,001), per il riarmo tedesco.
- **Limiti da dichiarare:** rendimenti in valuta locale contro uno STOXX in euro (il controllo con i prezzi convertiti in euro è fattibile ma non è stato fatto); esposizione del paese e non dell'azienda (Engie); Uniper domina il risultato; il paese porta con sé effetti diversi dal gas (placebo); poche aziende per gruppo; il test di portafoglio è sensibile a una singola azienda con un movimento estremo.
- **Deciso il / da:** –

## 20. Analisi 1: variabili e test per notizie e rendimenti

- **Stato:** Proposta (Luca, 03/12/2026), da confermare con Gianluca
- **Problema:** la parte 1 confronta le notizie GDELT (decisioni 10 e 13) con i rendimenti dei portafogli di settore e dei titoli. Bisogna fissare come trasformare le notizie, quali righe usare, quali test fare e come correggere per i test multipli.
- **Alternative considerate:**
  - Volume relativo così com'è: scartato, è molto asimmetrico e cambia lentamente (autocorrelazione a un giorno 0,84–0,96, `notebooks/04_eda_gdelt.ipynb`), quindi non si confronta bene con rendimenti giornalieri.
  - p-value classici: scartati, le notizie sono autocorrelate e i p-value classici sono troppo ottimisti (7 correlazioni su 36 sotto 0,05 contro 1 con gli errori HAC).
  - Una sola correzione di Holm su tutti i test della parte: troppo severa e mescola domande diverse; si usa una famiglia per ogni domanda.
  - Test di Granger standard (F classico): sostituito con un test di Wald con errori HAC, per lo stesso motivo dei p-value.
- **Scelta proposta:**
  1. **Variabili delle notizie** (`src/analisi1/prepara_portafogli_notizie.py`, per i portafogli; `funzioni.prepara_titoli`, per i titoli): per ogni tema `tono_medio`; `volume_anomalo` = log del volume relativo meno la media dei 20 giorni di borsa precedenti; `tono_anomalo` = tono meno la media dei 20 giorni precedenti. La media usa solo i giorni usabili e richiede almeno 15 giorni validi.
  2. **Righe usate:** `usabile` = notizie presenti e nessun giorno con copertura bassa nella finestra (decisioni 10 e 13). Portafogli a pesi uguali di Gianluca (`src/yahoo/calcola_portafogli.py`), con le notizie sommate sul calendario del portafoglio.
  3. **Correlazioni (punto 1):** Pearson e Spearman, intervallo di confidenza al 95% con la z di Fisher (errore di Spearman × 1,03), p-value HAC (regressione con errori di Newey-West, ritardi = parte intera di 4 · (n/100)^(2/9), 7 con circa 2.200 giorni). Stesso giorno (t) e giorno dopo (t+1).
  4. **Previsione (punto 2):** rendimento di t+1 = notizie di t + rendimento di t + STOXX di t, errori HAC, notizie standardizzate sul campione di stima; variante con lo STOXX di t+1. Verifica fuori campione: stima sul primo 80% dei giorni, previsione del 20% finale, R² fuori campione e test di Clark e West (modelli annidati).
  5. **Granger (punto 3):** test ADF di stazionarietà; numero di ritardi da 1 a 5 scelto con l'AIC di un VAR; test di Wald con errori HAC nelle due direzioni; i ritardi sono costruiti sul calendario completo del portafoglio (righe non usabili = valori mancanti), così un ritardo di un giorno è sempre il giorno di borsa precedente.
  6. **Prima e dopo (punto 4):** periodi della decisione 5; stessi test in ogni periodo; test della differenza con una regressione con il termine notizie × dopo (variabili standardizzate dentro ogni periodo, errori HAC); per i titoli si applica la decisione 6 (Hensoldt fuori dal "prima").
  7. **Robustezza (punto 5):** senza febbraio–maggio 2020 (decisione 7), con i giorni a copertura bassa, solo finestre di 1 giorno, senza 2026, portafoglio energia senza Uniper.
  8. **Correzione di Holm** (decisione 8, alpha = 0,05), una famiglia per domanda: portafogli principali (difesa ed energia: 2 × 9 variabili × 2 ritardi = 36 test); sotto-portafogli; titoli (28 test per variabile, ritardo e periodo); previsione (18 test); Granger (18 test per direzione); prima/dopo (36 per periodo e 36 per la differenza); stesse famiglie dentro ogni variante di robustezza.
- **Motivazione:** le variabili anomale tolgono la parte lenta delle notizie e misurano la sorpresa del giorno; gli errori HAC tengono conto dell'autocorrelazione; le famiglie di Holm corrispondono alle domande del progetto; la verifica fuori campione è il test più onesto per la previsione.
- **Verifica (03/12/2026, `notebooks/05_analisi1_notizie_rendimenti.ipynb`):** nessuna correlazione dei portafogli significativa dopo Holm (la più forte: volume anomalo delle notizie sulla difesa e portafoglio difesa nello stesso giorno, r = 0,115, p HAC = 0,014, Holm 0,52); nessun coefficiente di previsione significativo e R² fuori campione rispetto al modello senza notizie tra −1,7% e +0,14%; nessun test di Granger significativo dopo Holm (36 test); nessuna differenza prima/dopo significativa; titoli: Equinor con il volume delle notizie sul gas (tutto il periodo) e Equinor e BP con le notizie sul gas e sulla difesa dopo il 2022; Equinor ~ tono delle notizie sulla difesa robusto a tutte le varianti.
- **Limiti da dichiarare:** associazione e non causalità (nello stesso giorno notizie e prezzi possono reagire allo stesso fatto); notizie della sera di t nella finestra di t (decisione 13); temi GDELT larghi e fonti generaliste; molti test, quindi i risultati singoli sotto 0,05 senza Holm sono indicazioni e non conclusioni.
- **Deciso il / da:** –

## 21. Analisi 1: giorni di notizie eccezionali ed eventi

- **Stato:** Proposta (Luca, 03/12/2026), da confermare con Gianluca
- **Problema:** su tutto il periodo le notizie non spiegano i rendimenti giorno per giorno (decisione 20), ma nei grandi eventi i titoli si muovono molto. Serve un modo per studiare i giorni di notizie eccezionali e gli eventi senza scegliere giorni e finestre dopo aver visto i rendimenti (risultato circolare) e senza provare molte finestre finché qualcosa risulta significativo.
- **Alternative considerate:**
  - Correlazioni su finestre brevi attorno agli eventi: scartate, con 10–60 giorni sono molto instabili.
  - Eventi scelti guardando i giorni in cui la difesa è salita di più: scartati, il risultato sarebbe circolare. Per questo restano fuori la Conferenza di Monaco e il vertice di Londra del 2025, individuati guardando i rendimenti: se sono rilevanti emergono dalla regola sulle notizie (punto A).
  - COVID (nessun tema GDELT lo misura, e le nuove query su BigQuery non sono possibili per il budget), guerra Israele–Iran di giugno 2025 (cade nel buco di GDELT dal 15/06 al 01/07/2025), taglio del Nord Stream di giugno 2022 (quasi invisibile nel volume del gas): esclusi.
  - Codice nuovo per l'event study: scartato, si usano le funzioni di Gianluca (`src/analisi3/event_study.py`, decisione 19).
- **Scelta proposta:**
  - **A. Giorni di notizie eccezionali (tutto il periodo, punto 6 del notebook 05)**
    1. Per ogni tema (difesa, energia, gas) e portafoglio sono eccezionali i giorni usabili con il volume anomalo nel 5% più alto. La regola usa solo le notizie.
    2. Rendimento anomalo (AR) di ogni giorno con un modello di mercato mobile: α e β stimati sui giorni di borsa da t−260 a t−21 del portafoglio (almeno 200 giorni con lo STOXX). Giorni senza STOXX esclusi (decisione 11).
    3. Due misure: ampiezza |AR| e direzione AR. Differenza tra la media dei giorni eccezionali e quella degli altri, con p-value HAC e, come p-value principale, un test di permutazione circolare: l'indicatore dei giorni eccezionali si sposta in blocco di una quantità casuale (2.000 volte, spostamento di almeno 60 giorni), così resta il raggruppamento dei giorni di notizie.
    4. Holm sulla famiglia principale (difesa ed energia × 3 temi × 2 misure = 12 test); famiglia separata per petrolio e gas e utility.
    5. Robustezza: soglia 1% e 10%; senza febbraio–maggio 2020; senza 2026; solo finestre di 1 giorno.
  - **B. Invasione dell'Ucraina divisa in fasi (evento principale, notebook 11)**
    1. Fasi (date di calendario, convertite nei giorni di borsa di ogni serie): preavviso dell'intelligence 03/12/2021 – 26/01/2022 (primo avvertimento pubblico: rapporto dell'intelligence USA su un'offensiva con fino a 175.000 soldati, Washington Post del 03/12/2021); preavviso nei media 27/01 – 18/02/2022 (dal primo giorno in cui il volume delle notizie sulla difesa supera il doppio della sua mediana dei 180 giorni precedenti); escalation finale 21/02 – 23/02/2022; evento 24/02 – 25/02/2022; dopo 28/02 – 10/03/2022.
    2. Modello di mercato (STOXX 600) stimato su 250 giorni di borsa che finiscono 5 giorni prima dell'inizio del preavviso (circa da fine novembre 2020 a fine novembre 2021); controllo con il modello del rendimento medio.
    3. Serie: portafogli difesa, energia, petrolio e gas, utility (principali); singoli titoli come descrizione.
    4. Test di MacKinlay per fase (decisione 19), Holm sulle 20 combinazioni fase × portafoglio; placebo: CAR delle stesse lunghezze su 2.000 finestre casuali del 2018–2026 (rendimenti anomali del punto A, escluse le finestre a meno di 30 giorni dagli eventi della decisione), percentile del CAR osservato.
  - **C. Eventi di contorno (cronologia esterna, notebook 11)**
    1. Eventi (t = 0 il primo giorno di borsa dall'evento) e settori attesi, fissati prima: attacco agli impianti sauditi di Abqaiq (14/09/2019, t = 0 il 16/09: petrolio e gas); sabotaggio del Nord Stream (26/09/2022: gas e utility); ammutinamento di Prigozhin (24/06/2023, t = 0 il 26/06: difesa); guerra in Iran (28/02/2026, t = 0 il 02/03: petrolio e gas, energia); controllo: attacco USA al Venezuela (03/01/2026, t = 0 il 05/01: molte notizie sul petrolio, reazione attesa debole).
    2. Finestre: prima [−5, −1], evento [0, +1] (principale), dopo [+2, +10].
    3. Stima su [−270, −50]; per il Nord Stream su [−130, −15], per non stimare il modello sui giorni dell'invasione. Controllo delle sovrapposizioni con `controlla_eventi`.
    4. Holm sulle 16 combinazioni evento × portafoglio della finestra principale (controllo escluso); stesso placebo con finestre casuali.
  - Per ogni fase ed evento si riportano anche volume e tono delle notizie dei tre temi.
- **Motivazione:** la regola A non sceglie nessun evento e risponde alla domanda generale; B guarda in dettaglio l'evento del progetto e chiede se i mercati anticipano l'invasione; C verifica che la reazione si veda in eventi diversi e nei settori attesi; il controllo mostra che molte notizie da sole non bastano. Eventi, fasi, finestre e test sono fissati qui prima di calcolare i rendimenti anomali.
- **Verifica (03/12/2026, `notebooks/05_analisi1_notizie_rendimenti.ipynb` punto 6 e `notebooks/11_analisi1_eventi_notizie.ipynb`):**
  - A: nei giorni di notizie eccezionali sul proprio tema |AR| è ×1,98 per la difesa e ×1,65 per l'energia (Holm 0,006), significativi in tutte le varianti; la difesa sale (+0,81% al giorno), le utility scendono nei giorni di notizie sull'energia (−0,27%); nessun effetto delle notizie sulla difesa sull'energia.
  - B: preavviso dell'intelligence +8,2% per la difesa ma uguale negli altri settori (+7–9%) e non significativo; preavviso nei media +2,3% (p 0,49); evento +7,9% (p < 0,001, placebo 0,004); dopo +25,0% (placebo 0,001). Stima: 242 giorni dal 07/12/2020 al 25/11/2021.
  - C: Iran, petrolio e gas +5,6% su [0, +1] (unico significativo dopo Holm su 16) e +9,1% su [+2, +10]; Abqaiq e Nord Stream nella direzione attesa ma non significativi; Prigozhin e Venezuela senza reazione nei settori attesi.
  - Il 05/01/2026 (Venezuela, t = 0) è un giorno sfasato (STOXX chiuso il 31/12 e il 02/01): l'AR si ricalcola sul periodo dal 30/12/2025 al 06/01/2026 (energia +0,9%, petrolio e gas 0,0%).
  - `controlla_eventi` segnala che la stima di Prigozhin contiene il Nord Stream e la seconda metà del 2022 (limite dichiarato).
- **Limiti da dichiarare:** associazione e non causalità; pochi eventi, quindi i risultati di C sono casi studio; negli stessi giorni del Nord Stream ci sono il mini-budget britannico (23/09/2022) e le elezioni italiane (25/09/2022); la data del 27/01/2022 viene dai dati GDELT (non dai rendimenti); il tema difesa copre solo Russia e Ucraina (Prigozhin sì, Iran no: l'Iran si vede nei temi energia e gas); nel 2022 il volume "normale" delle notizie era già alto, quindi i picchi relativi sono più bassi; il modello di mercato mobile di A usa giorni che possono contenere altri eventi.
- **Deciso il / da:** –

## 22. Analisi 3: notizie sul gas ed esposizione (punto 4, facoltativo)

- **Stato:** Proposta (Gianluca, 09/12/2026), da confermare con Luca
- **Problema:** l'event study della decisione 19 guarda un solo evento (24/02/2022) e il risultato dipende da Uniper. Il punto 4 della fase 6 chiede se le aziende dei paesi più dipendenti dal gas russo reagiscono di più anche nei giorni con notizie sul gas più negative, cioè in altri momenti sparsi su tutto il periodo. Si fa una versione ridotta, con regole e codice già esistenti.
- **Alternative considerate:**
  - Event study su una lista di giorni scelti a mano (taglio del Nord Stream, tetto al prezzo, ecc.): scartato, la scelta sarebbe arbitraria; il Nord Stream è già nella decisione 21.
  - Giorni scelti solo con il tono (i più negativi in assoluto): scartati, nei giorni con pochi articoli il tono è rumoroso; si parte dal volume come nella decisione 21 e si filtra per tono.
  - Notizie per paese: non disponibili, le serie GDELT sono europee (decisione 10) e le nuove query non sono possibili per il budget.
- **Scelta proposta** (`src/analisi3/notizie_gas.py`):
  1. **Serie:** portafoglio differenza energia alta − bassa (gruppi della decisione 12, portafogli della decisione 19), sul suo calendario (giorni con entrambi i gruppi).
  2. **Notizie:** sommate sullo stesso calendario con le regole della decisione 13; volume e tono anomali del gas come nella decisione 20 (scarto dalla media dei 20 giorni precedenti), solo giorni usabili.
  3. **Giorni di notizie negative:** volume anomalo del gas nel 5% più alto dei giorni usabili (regola della decisione 21, punto A) e tono anomalo del gas < 0. La regola usa solo le notizie.
  4. **Rendimento anomalo:** modello di mercato mobile della decisione 21 (α e β da t−260 a t−21, STOXX 600); misure AR del giorno t e CAR [0, +1] (le notizie della sera muovono t+1, decisione 13).
  5. **Test:** differenza tra la media nei giorni di notizie negative e negli altri giorni; p-value principale con la permutazione circolare della decisione 21 (2.000 spostamenti di almeno 60 giorni); Holm sulle 2 misure dell'energia.
  6. **Varianti:** senza Uniper; senza il periodo dell'invasione (24/02–10/03/2022); soglia 10%; tutti i giorni di molte notizie sul gas (anche con tono positivo); solo utility. **Placebo:** stesso confronto per la difesa alta − bassa.
  7. **Misura continua:** per ogni azienda dell'energia, AR medio (modello mobile, calendario del titolo) nei giorni di notizie negative meno negli altri, regredito sulla quota di gas russo e sulla variabile utility (errori HC3, come nella decisione 19).
- **Motivazione:** molti giorni invece di uno solo danno più osservazioni del canale del gas; regole e funzioni sono quelle già decise (decisioni 12, 13, 19, 20, 21), quindi nessuna scelta è fatta guardando i rendimenti.
- **Verifica (09/12/2026, output di `notizie_gas.py`, tabelle `risultati/analisi3/notizie_gas_*.csv`):**
  - 94 giorni di notizie negative sul gas dal 2018 al 2026 (17 nel 2022, 16 nel 2026); 84 con l'AR (il modello mobile richiede 200 giorni di stima, quindi manca il 2018 fino all'autunno).
  - Energia alta − bassa: AR −0,13% al giorno contro +0,01% negli altri giorni (differenza −0,13%, p = 0,13, Holm 0,25); CAR [0, +1] −0,22% (p = 0,13, Holm 0,25). Direzione attesa, non significativa.
  - Varianti nella stessa direzione: senza Uniper −0,14% (p = 0,05); senza invasione −0,11% (p = 0,23); soglia 10% −0,13% (p = 0,049, 161 giorni); tutti i giorni gas −0,14% (p = 0,08). Solo utility: nessuna differenza (−0,02%, p = 0,86).
  - Placebo difesa: alta − bassa +0,24% (p = 0,12), segno opposto; come nella decisione 19 la difesa tedesca sale negli stessi giorni.
  - Per azienda: nei giorni di notizie negative le utility vanno peggio dei produttori di petrolio e gas (−0,46 punti al giorno, p < 0,001); a parità di sottosettore −0,03 punti per 10 punti di gas russo (p = 0,11; p = 0,05 senza Uniper).
- **Limiti da dichiarare:** le notizie sono europee e uguali per tutti i paesi, quindi l'esposizione varia solo tra aziende e non tra notizie; nei giorni di notizie sul gas si muove anche il prezzo del gas (TTF), quindi non si separa la notizia dal prezzo; la quota di utility è uguale nei due gruppi (4 su 8 e 5 su 10), ma la differenza alta − bassa contiene anche le borse nazionali e le aziende specifiche (dentro le sole utility non c'è differenza); molti giorni sono raggruppati in pochi episodi (2021–2022, marzo 2026); analisi esplorativa, i p-value delle varianti non sono corretti per i test multipli.
- **Deciso il / da:** –

## 23. Grafici finali e presentazione

- **Stato:** Proposta (Gianluca, 09/12/2026), da confermare con Luca
- **Problema:** la fase 7 chiede i grafici finali di tutte le analisi con lo stesso stile e le slide per una presentazione di 6 minuti (3 a testa) più 2 minuti di domande. I grafici dei notebook hanno stili un po' diversi e "prima/dopo" usava il blu e l'arancione, gli stessi colori di difesa ed energia.
- **Alternative considerate:**
  - Usare i PNG dei notebook così come sono: scartato, stili diversi e colori con due significati.
  - Grafici nativi di PowerPoint: scartati, non hanno la rete, gli intervalli e le annotazioni; i PNG da Python servono anche per la relazione.
- **Scelta proposta:**
  1. **Stile unico** (`src/grafici/stile.py`): colori dei settori uguali ai notebook 04–09 (difesa `#257de0`, energia `#f47230`, petrolio e gas `#00b894`, utility `#f2a600`, Brent grigio scuro), verificati per il daltonismo; "prima" sempre grigio e "dopo" con il colore del settore; etichette scritte accanto ai dati invece delle legende; nessuna torta, nessun doppio asse, nessuna palette arcobaleno (slide "Data visualization" del corso).
  2. **Figure** (`src/grafici/grafici_finali.py` → `risultati/grafici_finali/`): 01 prezzi dal 2018 (base 100); 02 giorni eccezionali alle tre soglie (da `punto6_robustezza.csv`); 03 invasione: notizie e CAR giornaliero; 04 rete a densità fissa prima/dopo; 05 correlazioni medie tra gruppi; 06 CAR [0, +5] per azienda contro la quota di gas russo, energia e placebo difesa; 07 (riserva) portafogli alta/bassa con e senza Uniper. Le figure leggono i risultati già salvati, tranne la 03.
  3. **Figura 03:** CAR giornaliero di difesa ed energia con le funzioni di `src/analisi3/event_study.py` e le scelte della decisione 21, punto B (stima su 250 giorni che finiscono 5 giorni prima del 03/12/2021). Il volume delle notizie è la quota di articoli sulla difesa divisa per la sua mediana di gennaio–novembre 2021 (1 = giorno normale). Nella slide i numeri citati (+7,9% e +25%) sono quelli di `eventi_ucraina_portafogli.csv`.
  4. **Rete (figura 04):** layout di Kamada-Kawai senza pesi, una componente alla volta; archi difesa–energia in nero.
  5. **Presentazione in inglese** (`presentazione/Final_presentation_WDS.pptx`, figure da `grafici_finali.py en` in `risultati/grafici_finali/en/`): Luca slide 1–5 (domanda, dati, analisi 1), Gianluca slide 6–10 (analisi 2 e 3, conclusioni e limiti, ringraziamento); slide di riserva per le domande. Le figure in italiano restano in `risultati/grafici_finali/` per la relazione.
- **Motivazione:** un colore = un significato in tutte le figure; i numeri nelle slide coincidono con quelli dei notebook perché le figure partono dai file dei risultati.
- **Verifica (09/12/2026):** figura 03 confrontata con `eventi_ucraina_portafogli.csv`: i CAR delle quattro fasi coincidono per difesa ed energia (difesa: preavviso intelligence 8,17%, preavviso media 2,30%, evento 7,89%, dopo 25,03%); figura 07 confrontata con `car_portafogli.csv`: alta −5,5%, bassa −0,2%, differenza −5,3 punti.
- **Limiti da dichiarare:** la figura 04 mostra la rete a densità fissa, ma la modularità citata è quella della rete completa (decisione 16).
- **Deciso il / da:** –
