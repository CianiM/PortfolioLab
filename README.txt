PORTFOLIO LAB 4.0.0
===================
Aggiornamento della web app Streamlit esistente. Interfaccia italiana,
tema scuro, nessuna integrazione AI o invio automatico a ChatGPT.

AGGIORNAMENTO GITHUB (da 3.0.0 o precedenti)
-----------------------------------------
Estrai lo ZIP. Carica nella stessa cartella di app.py tutti questi file
in UN SOLO commit, sostituendo le versioni esistenti:
  app.py
  engine.py
  etf_catalog.py
  data_source.py
  portfolio_state.py
  benchmark_library.py    (NUOVO)
  benchmark_library.json  (NUOVO, indispensabile)
  requirements.txt
  .streamlit/config.toml  (tema scuro)

Se non vedi .streamlit, su Mac premi Cmd + Shift + punto.
In alternativa, su GitHub crea .streamlit/config.toml incollando il
contenuto di theme_config.txt. Se esiste già con tema scuro, lascialo.
README, CATALOGO_BENCHMARK.md e file test sono facoltativi per il deploy.
Non caricare lo ZIP direttamente: estrai i file e carica i contenuti.
Non serve un nuovo deploy. Attendi l'aggiornamento automatico oppure
apri Manage app > Reboot. Controlla la scritta Versione 4.0.0.
Se non si aggiorna, verifica branch e app path nella dashboard Streamlit.
Salva la configurazione JSON prima dell'aggiornamento per conservare i
portafogli. I JSON configurazione v1 (3.0.0) sono importabili.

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
  rate, capitale iniziale e frequenza di ribilanciamento per tutti.
  Non è un confronto con curve storiche copiate dai siti esterni: ricrea
  le allocazioni con strumenti disponibili e reali prezzi adjusted.
- Gli ETF USA non UCITS sono inclusi come proxy di analisi per mantenere
  lo storico e l'esposizione; non implicano acquistabilità in UE.
- Il catalogo è statico e documentato, non aggiornato automaticamente
  da Portfolio Charts / LazyPortfolioETF. Yahoo rimane la fonte prezzi.
- Il JSON analisi v3 contiene portfolio, benchmarks, confronti di tutte
  le coppie e provenienza. Il JSON di configurazione v2 è distinto.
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
   chiudere la sessione. Le bozze della vecchia UI non vengono migrate.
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
python3 -m unittest -v test_catalog test_engine test_state test_ui test_benchmarks
32 test automatici superati (Streamlit AppTest, dati sintetici per i
backtest; stato, import/export, duplicazione, equiponderazione,
regressione 3 -> 1 portafoglio + benchmark, tema grafici, motore).
Controllo prezzi reali: tutti i 33 strumenti del catalogo sono stati
scaricati da Yahoo Finance, convertiti in EUR e usati per simulare i 26
benchmark dal 2017 fino all'ultimo mese concluso (novembre 2026).
22 modelli iniziano a gennaio 2017, i quattro globali bilanciati
a novembre 2017 (EUNA.DE). Disponibilità futura non garantita.
Verifica il layout sul telefono e il deploy Streamlit dopo il commit.
