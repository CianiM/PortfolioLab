PORTFOLIO LAB 4.2.0
===================
Aggiornamento della web app Streamlit esistente. Interfaccia italiana,
tema scuro, nessuna integrazione AI o invio automatico a ChatGPT.

NOVITÀ 4.2.0 — GRAFICI TOUCH
---------------------------
Motore 4.1.0, dati storici, formule, recap, flussi ed export invariati.
Nuovo renderer locale per evoluzione capitale, indice TWR, drawdown,
rendimenti mensili e rolling: TradingView Lightweight Charts™ 5.2.0.
Correlazioni, allocazione e rendimento/volatilità rimangono in Plotly.
La voce Grafici temporali in Risultati consente di scegliere Touch
(predefinito) o Plotly classico. Nessun servizio AI o feed TradingView.
I dati restano quelli del backtest ed il rendering è nel browser.

GESTURE
- Trascina orizzontalmente con un dito per esplorare il periodo.
- Pizzica con due dita per regolare lo zoom dell'asse temporale.
- Scorri verticalmente per proseguire nella pagina.
- Premi a lungo sul grafico per leggere data e valori (overlay e legenda).
- Tocca le serie nella legenda per nasconderle/mostrarle; almeno una resta.
- Seleziona 1M / 6M / 1A / 3A / 5A / Tutto; i periodi decorrono dall'ultima
  chiusura disponibile, con almeno due osservazioni se possibili.
- Espandi usa il fullscreen laddove permesso, altrimenti amplia il grafico
  nella pagina. Riduci torna alla dimensione normale.
- Il nuovo backtest ricrea i grafici con un'identità diversa. I normali
  aggiornamenti (es. export) non sostituiscono le serie nella stessa analisi.

AGGIORNAMENTO DA 4.1.3 (tre elementi indispensabili)
-----------------------------------------------------
Estrai lo ZIP. Nella stessa cartella GitHub in cui si trova app.py:
  1. Sostituisci app.py.
  2. Aggiungi touch_charts.py.
  3. Aggiungi la CARTELLA intera touch_chart_frontend/ senza appiattirla.
     Al suo interno devono esserci:
       index.html
       chart.js
       chart.css
       lightweight-charts.standalone.production.js
       LICENSE.txt
       NOTICE.txt
Il file JS ufficiale è già incluso e servito dalla stessa app: non occorre
installare Node, npm, aggiungere dipendenze Python o utilizzare CDN.
Carica tutti questi elementi nello stesso commit su main e fai Reboot.
Controlla Versione 4.2.0 · Motore 4.1.0, avvia un nuovo backtest e scegli Touch.
Se il componente o i suoi file non sono disponibili, l'app segnala il
problema ed usa Plotly classico, senza interrompere i risultati.
I test e documenti sono facoltativi per il deploy.

CREDITI E LICENZA
TradingView Lightweight Charts™ 5.2.0, © TradingView, Inc.
https://www.tradingview.com/ — Apache License 2.0.
Il bundle ufficiale npm è non modificato. Licenza ed effettivo NOTICE del
rilascio sono inclusi nella cartella del componente; attribuzione nel grafico.
Non è integrato alcun feed market data o widget TradingView.

VERIFICA BROWSER FACOLTATIVA (solo locale, non necessaria al deploy)
python -m pip install playwright
python -m playwright install chromium
python verify_touch_browser.py
Il test avvia temporaneamente Streamlit con prezzi sintetici ed emula
un telefono 390 x 844, poi una finestra più ampia. Si possono impostare
CHROMIUM_PATH e TOUCH_SCREENSHOT come variabili di ambiente.
Non è un test su un iPhone fisico/Safari iOS.

NOVITÀ 4.1.3 (configurazione compatta e versamenti)
--------------------------------------------------
- Ogni portafoglio e l'intera sezione benchmark sono pannelli espandibili.
  Dopo un backtest completato con successo, si richiudono automaticamente
  senza modificare strumenti, pesi, flussi o risultati. Il titolo mostra
  nome del portafoglio e quantità degli strumenti, oppure i benchmark attivi.
  Riapri i pannelli per modificare la configurazione; le modifiche invalidano
  il risultato precedente come prima. Una nuova esecuzione li richiude.
- I benchmark effettivamente attivi precedono il catalogo. Il menu dei modelli
  non preseleziona più un modello; dopo Aggiungi benchmark o un nuovo backtest
  la selezione del catalogo viene azzerata. L'aggiunta rimane esplicita.
- Slider sincronizzati con i campi di capitale iniziale, rata mensile e
  versamento unico; anche nei budget indipendenti (quando il valore è
  modificabile). Intervallo iniziale 0–50.000 EUR per capitale/PIC e
  0–2.000 EUR per la rata. Il campo numerico resta modificabile al centesimo
  fino al limite tecnico precedente (1.000 miliardi EUR). Se si digita
  un importo più grande, l'intervallo dello slider si amplia; la digitazione
  di un valore più basso ripristina un intervallo proporzionato.
  Un testo non valido blocca il calcolo e non cambia l'ultimo valore valido.
  In modalità Euro con budget indipendente, il valore derivato dalla somma
  degli strumenti non viene duplicato in un cursore indipendente.
- L'inserimento manuale del ticker si apre in un popover per evitare pannelli
  espandibili annidati; scorciatoia ETF di esempio e ricerca libera invariate.
- Da 4.1.2 basta sostituire app.py, commit e Reboot. Controlla intestazione
  Versione 4.1.3, Motore 4.1.0; la configurazione JSON è invariata.

NOVITÀ 4.1.2 (usabilità)
------------------------
- In Cerca uno strumento, seleziona un ETF di esempio: la quotazione
  già catalogata è mostrata direttamente, senza chiamate di ricerca.
  Inserisci peso/importo e premi Aggiungi al portafoglio o al benchmark.
  Il controllo storico resta facoltativo; la verifica dello storico durante
  il backtest resta obbligatoria. Per altri strumenti premi Cerca invece
  per ISIN, nome o ticker.
- Le cinque schede dei risultati hanno pulsanti ben delimitati; su schermi
  fino a 700 px si dispongono su due colonne (una fino a 340 px).
  Tutte le schede e i rispettivi dati/export sono invariati.
- Da 4.1.1 basta sostituire app.py, effettuare un commit e il Reboot su Streamlit;
  intestazione: Versione 4.1.2, Motore 4.1.0.

HOTFIX 4.1.1 (da 4.1.0)
------------------------
Il motore finanziario non cambia: engine.py deve dichiarare VERSION = "4.1.0".
L'interfaccia controlla la compatibilita dei moduli al caricamento e verifica
le righe benchmark prima di salvare il backtest. Nessuna metrica viene inventata
o sostituita da zero se mancante. Se i file 4.1.0 sono gia tutti presenti su
GitHub, sostituisci solo app.py. Se non sei sicuro delle versioni dei moduli,
ricarica tutti i file applicativi elencati sotto nello stesso commit.
Riavvia Streamlit (Manage app > Reboot), aggiorna la pagina, controlla
Versione 4.2.0 / Motore 4.1.0 ed esegui un nuovo backtest.

AGGIORNAMENTO GITHUB (da 4.0.0 o precedenti)
-----------------------------------------
Estrai lo ZIP. Carica nella stessa cartella di app.py tutti questi file
in UN SOLO commit, sostituendo le versioni esistenti:
  app.py                   (aggiornato)
  engine.py                (aggiornato)
  portfolio_state.py       (aggiornato)
  cashflows.py             (NUOVO, indispensabile)
  glossary.py              (NUOVO, indispensabile)
  etf_catalog.py
  data_source.py
  benchmark_library.py
  benchmark_library.json
  requirements.txt
  touch_charts.py          (NUOVO, indispensabile per Touch)
  touch_chart_frontend/    (NUOVA cartella, indispensabile per Touch)
  .streamlit/config.toml  (tema scuro)

Se non vedi .streamlit, su Mac premi Cmd + Shift + punto.
In alternativa, su GitHub crea .streamlit/config.toml incollando il
contenuto di theme_config.txt. Se esiste già con tema scuro, lascialo.
README, CATALOGO_BENCHMARK.md e file test sono facoltativi per il deploy.
Non caricare lo ZIP direttamente: estrai i file e carica i contenuti.
Non serve un nuovo deploy. Attendi l'aggiornamento automatico oppure
apri Manage app > Reboot. Controlla la scritta Versione 4.2.0 e Motore 4.1.0.
Se non si aggiorna, verifica branch e app path nella dashboard Streamlit.
Salva la configurazione JSON prima dell'aggiornamento per conservare i
portafogli. I JSON configurazione v1 (3.0.0) e v2 (4.0.0) sono importabili.
Se avevi impostazioni numeriche con precisione superiore a 2 decimali,
correggile prima di importarle (input ora a centesimi).

NOVITÀ 4.1.0
------------
Budget dei confronti (sidebar):
- Comune: flussi identici per tutti i portafogli e benchmark. Rata mensile
  zero e capitale iniziale positivo = PIC. Con rata positiva = PAC.
- Indipendente: ogni scheda (anche un benchmark di catalogo) ha un
  selettore PAC/PIC e i propri valori. I valori nella sidebar diventano
  soltanto predefiniti per le nuove schede; non sovrascrivono quelli
  individuali già configurati.
- PAC: capitale iniziale facoltativo + rata mensile positiva.
- PIC: un solo versamento iniziale positivo, rata zero.
- Prima chiusura mensile comune = ingresso: PAC investe subito anche
  la prima rata; PIC investe tutta la somma. Non cambiano le regole del
  ribilanciamento e della finestra storica comune.

Composizione per Percentuale o Euro (in ciascun portafoglio o benchmark
personalizzato):
- Percentuale: inserisci i pesi, totale 100%; l'app mostra l'importo
  teorico corrispondente al budget pertinente. Ripartizione al centesimo
  con distribuzione deterministica dei residui quando il totale è 100%.
- Euro: inserisci gli importi dei singoli strumenti. Nel PAC gli importi
  sono riferiti a ogni rata e i pesi così ricavati valgono anche per il
  capitale iniziale. Nel PIC gli importi costituiscono l'unico versamento.
  In budget comune la somma deve coincidere con il budget; i pulsanti
  permettono di riscalare la composizione o utilizzare il totale come
  nuovo budget comune. Gli altri portafogli in euro possono richiedere
  un adeguamento. In budget indipendente la somma determina il versamento.
  I pesi effettivi vengono calcolati dagli importi senza arrotondamento
  al centesimo di percentuale; passando a Percentuale si arrotondano i
  pesi a 2 decimali, distribuendo i residui per raggiungere 100%.
- I benchmark predefiniti mantengono i pesi fissi; si possono duplicare
  per modificarli. Salva / aggiorna salva solo i pesi del modello,
  arrotondati a 2 decimali, non il suo schema di versamento. La
  configurazione JSON completa salva invece le schede e i loro flussi.

Interpretazione:
- Con flussi diversi, il valore finale non è un confronto omogeneo di
  performance. Delta capitale = delta versato + delta guadagno; XIRR
  considera i flussi effettivi, mentre TWR li neutralizza contabilmente.
  I flussi possono comunque cambiare la composizione reale se i pesi
  divergono tra ribilanciamenti.
- La scheda Sintesi mostra i flussi, e il grafico capitale include una
  linea puntinata per ogni schema distinto. Recap ed export riportano
  i confronti, senza graduatorie di capitale nel caso di flussi diversi.
- In tutte le cinque schede (più confronto benchmark) è presente una
  sezione espandibile Dettagli e metodologia con definizioni, formule,
  interpretazione e limiti. Nessuna AI.

VALIDAZIONE NUMERICA
--------------------
Campi liberi numerici: capitale, rata, PIC e importi da 0 a
1.000.000.000.000 EUR; pesi da 0 a 100%; tasso privo di rischio annuo
da -99% a +100%. Limiti inclusivi, massimo due decimali, punto o virgola
come separatore decimale. Niente migliaia, lettere, simboli, notazione
scientifica, valori non finiti o valori fuori intervallo.
Per poter scrivere e vedere errori espliciti, i campi usano input di testo
controllati invece di number_input. Un dato non valido genera un preciso
avviso, mantiene l'ultimo valore valido nello stato e blocca l'esecuzione
finché non è corretto. Anche il pulsante di aggiunta di un candidato
viene disabilitato se il relativo peso/importo è invalido. Una composizione
o un budget complessivamente non valido (es. tutti zero, importi oltre il
limite) viene rifiutato separatamente. La configurazione esportata non
contiene il testo numerico invalido.
Il numero portafogli e la finestra rolling sono menu a opzioni finite;
le date sono controlli calendario con limiti. Non sono campi numerici
liberi. L'importazione JSON è verificata separatamente.
Usa i test automatici inclusi (test_cashflows.py e gli altri).

BENCHMARK
---------
- 0-3 benchmark attivi oltre a 1-5 portafogli.
- Storici e classici: 16. Modelli esterni: 10. CATALOGO_BENCHMARK.md
  contiene le composizioni, singoli ISIN, fonti, limiti e copertura.
  I modelli esterni sono esempi noti, non un ranking verificato di popolarità.
- Scegli un modello, controlla la composizione e premi Aggiungi benchmark.
  Un modello predefinito è immutabile: duplicalo per modificare pesi e asset.
- Personalizzati: crea un modello vuoto, aggiungi strumenti tramite ISIN,
  nome, ticker o URL justETF. Gli indici sono ammessi solo da soli al 100%.
  Salva / aggiorna memorizza il modello con quel nome nella sessione
  (fino a 50), anche quando lo rimuovi dal confronto. Scarica il JSON
  configurazione e importalo in una sessione futura per conservarli.
- Il salvataggio di un modello non lo aggiunge automaticamente al test.
  Solo i benchmark attivi e i portafogli visibili partecipano al calcolo.
- La simulazione usa gli stessi prezzi, valuta EUR, calendario comune,
  frequenza di ribilanciamento per tutti; i flussi possono essere individuali.
  Non è un confronto con curve storiche copiate dai siti esterni: ricrea
  le allocazioni con strumenti disponibili e reali prezzi adjusted.
- Gli ETF USA non UCITS sono inclusi come proxy di analisi per mantenere
  lo storico e l'esposizione; non implicano acquistabilità in UE.
- Il catalogo è statico e documentato, non aggiornato automaticamente
  da Portfolio Charts / LazyPortfolioETF. Yahoo rimane la fonte prezzi.
- Il JSON analisi v4 contiene portafogli, benchmark, flussi individuali,
  confronti di tutte le coppie e provenienza. Il JSON di configurazione
  v3 è distinto e retrocompatibile con i precedenti.
- Il recap e gli export non chiamano ChatGPT: il JSON analisi si crea
  solo al clic di Genera JSON per ChatGPT, poi si scarica manualmente.

COMPOSIZIONE E CONFIGURAZIONI
----------------------------
1. Seleziona un numero di portafogli da 1 a 5. All'avvio c'e' una scheda
   vuota, non le tre composizioni di esempio.
2. Assegna un nome a ogni scheda e premi Aggiungi strumento. La ricerca
   appartiene a quella scheda: non devi piu' scegliere la destinazione.
3. Seleziona la quotazione, assegna il peso e conferma l'aggiunta.
   I pesi sono modificabili in ogni scheda, la X elimina lo strumento.
   Equipondera divide 100% in parti uguali al centesimo, distribuendo
   eventuali centesimi residui. Duplica crea una copia indipendente in
   una scheda vuota (anche nascosta, che viene resa visibile); se non
   esiste una scheda vuota, non sovrascrive alcuna composizione.
4. Le schede attive devono avere un nome distinto, almeno uno strumento
   e somma dei pesi pari a 100%. Riducendo il numero, le schede eccedenti
   restano in sessione, senza partecipare a risultati e download prezzi.
5. I benchmark possono essere predefiniti o personalizzati. Gli indici
   possono servire solo come benchmark teorici e potrebbero non includere
   dividendi; per un benchmark investibile ricerca un ETF.
6. In Configurazioni e portafogli di esempio puoi esportare/importare
   un JSON con tutte le schede (incluse quelle nascoste), identita',
   benchmark attivi e salvati e impostazioni. Non e' il JSON per ChatGPT, non contiene
   i prezzi storici o i risultati. Un CSV prezzi va ricaricato a parte.
   I dati importati non locali vengono marcati come dichiarati e non
   verificati. Non c'e' un database persistente; salva il JSON prima di
   chiudere la sessione. Le bozze della vecchia UI non vengono migrate tra sessioni; salva il JSON.
7. Il pulsante Carica esempi A/B/C sostituisce le composizioni previa
   conferma. Dopo una modifica attiva, risultati e JSON analisi vecchi
   vengono invalidati. Ogni calcolo nuovo riceve ID grafici univoci.

RICERCA
-------
ISIN, nome, ticker o URL di profilo justETF. Verifica checksum ISIN,
mapping con OpenFIGI (Italia, Xetra, Amsterdam, Parigi, Londra, USA),
ricerca Yahoo Finance, catalogo locale iniziale e 33 strumenti benchmark. Conferma l'identita'
se il provider non la verifica; ogni ticker derivato e' un candidato,
la disponibilita' dei prezzi e' controllabile prima dell'aggiunta.
Si supportano ETF (anche obbligazionari), ETC, ETN e azioni con prezzi
adjusted disponibili. Non sono supportate obbligazioni singole,
fondi non negoziati, derivati o criptovalute. I tipi dichiarati sono
controllati rispetto al metadata Yahoo quando disponibile. Con CSV
i dati e i tipi sono dichiarati dall'utente, non verificati.
Una singola obbligazione richiederebbe cedole, ratei, rimborso, prezzo
clean/dirty e scadenza, non il semplice motore di prezzi adjusted.
Per titoli senza ISIN disponibile, e' possibile usare il ticker.
Non vengono inviate le composizioni o i flussi ai servizi di ricerca.
Il limite e' 100 strumenti per scheda, con sole posizioni long-only.

JUSTETF: LIMITI E FONTI
----------------------
Non è stato individuato un servizio API pubblico ufficiale documentato per
replicare in tempo reale l'intero screener justETF. Si evita lo scraping
automatico delle pagine e delle quotazioni. Il catalogo iniziale di 10 profili
è un elenco statico controllato sulle singole schede pubbliche; i link
si possono aprire per approfondire costi, caratteristiche e altri ETF.
I risultati live vengono dal mapping OpenFIGI e dalla ricerca Yahoo, non
rappresentano l'intero universo justETF. L'utente può cercare sul sito
justETF e incollare qualsiasi link scheda o ISIN valido; saranno proposte
le quotazioni che il servizio di mapping riesce a trovare.
OpenFIGI documentazione: https://www.openfigi.com/api/documentation
justETF screener: https://www.justetf.com/it/search.html?search=ETFS
justETF condizioni: https://www.justetf.com/documents/justETF_Termini_e_Condizioni_Generali.pdf
Quote storiche: Yahoo Finance tramite yfinance (come versione precedente).
Profili di riferimento del catalogo:
IE00B4L5Y983 SWDA.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00B4L5Y983
IE00BKM4GZ66 EIMI.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00BKM4GZ66
IE00BP3QZ825 IWMO.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00BP3QZ825
IE00B8FHGS14 MVOL.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00B8FHGS14
IE00BK5BQT80 VWCE.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00BK5BQT80
IE00BF4RFH31 IUSN.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00BF4RFH31
IE00BDBRDM35 AGGH.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00BDBRDM35
IE00B5BMR087 CSSPX.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00B5BMR087
IE00B3XXRP09 VUSA.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00B3XXRP09
IE00B53SZB19 CSNDX.MI: https://www.justetf.com/it/etf-profile.html?isin=IE00B53SZB19

CONVENZIONI IMPORTANTI (cambiate rispetto alla versione 1)
----------------------------------------------------------
- Il mese corrente non concluso viene escluso. Il periodo comune usa
  l'ultimo giorno di quotazione comune di ogni mese e le date effettive.
  Il primo mese d'ingresso può dipendere dalla disponibilità degli strumenti;
  non si inventano prezzi mancanti. Una quotazione a oltre 7 giorni dalla fine
  del mese è rifiutata, o esclusa se ultimo mese. Se un ETF/benchmark è più
  recente, TUTTI i portafogli sono confrontati sul periodo comune ridotto.
- Al primo mese si investono capitale iniziale + prima rata; poi una rata
  al termine di ogni mese successivo. Questa scelta esplicita vale anche
  con capitale iniziale zero. Il versato può quindi differire dalla v1.
  Le nuove rate vanno ai pesi obiettivo, non al recupero del sottopeso.
- Portafogli long-only, pesi positivi, unità frazionarie. Ribilanciamento
  mensile/trimestrale/annuale dopo la rata oppure nessuno.
- I prezzi adjusted Yahoo rappresentano i rendimenti con distribuzioni
  reinvestite secondo il provider. La valuta di quotazione viene verificata.
  Se non EUR, la conversione usa il cambio storico Yahoo sulle date comuni;
  è gestita anche la quotazione in pence (GBp/GBX). Se valuta o cambio
  non disponibile il calcolo si interrompe con errore. Nessuna conversione
  implicita USD=EUR. La valuta di quotazione non equivale all'esposizione FX.
- CAGR = crescita annualizzata dell'indice TWR su n/12 anni. Drawdown
  calcolato sul medesimo indice, non sul capitale del PAC. Volatilità e
  Sharpe/Sortino su rendimenti mensili TWR; XIRR sui flussi datati (365 giorni).
  Il drawdown mensile non include perdite inframese. Alpha aritmetico,
  beta, tracking error e information ratio sono stimati rispetto al benchmark.
- Costi interni ETF normalmente riflessi nei prezzi; commissioni, imposte,
  spread e costi FX esclusi. Non è una simulazione fiscale italiana.
- Correlazione e contributi alla varianza riguardano strumenti e rendimenti
  storici, non i titoli sottostanti. HHI per pesi ETF: un ETF globale può essere
  internamente ben diversificato. Non è disponibile il look-through holdings.
- Frontiera: non dominati tra portafogli inseriti su CAGR/volatilità,
  non frontiera efficiente ottimizzata. Rolling: finestre sovrapposte,
  non indipendenti. Il recap usa soglie descrittive, non significatività,
  e non emette consigli automatici di acquisto/vendita.
- I risultati non sono previsioni. Dipendono dal provider, dal campione
  e dalla scelta ex post degli strumenti. Nessun test elimina questi limiti.

CSV ALTERNATIVO SE YAHOO NON FUNZIONA
-------------------------------------
Carica un singolo CSV largo, con colonna Date o Data (YYYY-MM-DD) e una
colonna per ciascun ticker (incluso benchmark se scelto). Prezzi adjusted
positivi già convertiti in EUR; una riga per data, giornalieri o mensili,
senza date duplicate. Esempio schematico (dati inventati, non per investimento):
Date,SWDA.MI,EIMI.MI
2020-01-31,100,100
2020-02-28,95,96
2020-03-31,80,82

AVVIO LOCALE FACOLTATIVO
-----------------------
Python 3.12 consigliato.
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py


TEST
----
python3 -m pip install -r requirements.txt
python3 -m pip install openpyxl
python3 -m unittest -v test_catalog test_engine test_state test_ui test_benchmarks test_cashflows test_deployment test_usability test_mobile_controls test_touch_charts
61 test automatici (inclusi subtest per limiti numerici, testo, NaN, Inf,
decimali e import configurazione; Streamlit AppTest con dati sintetici).
Controllo prezzi reali del catalogo 4.0.0 (invariato nella 4.1.0):
33 strumenti scaricati e 26 benchmark simulati dal 2017 al 30/11/2026.
22 modelli iniziano a gennaio 2017, 4 globali bilanciati a novembre 2017.
I prezzi reali non sono stati riscaricati per la 4.1.0. La disponibilità
del provider va verificata in esecuzione. Verifica il layout sul telefono
e il deploy Streamlit dopo il commit.
