ETF PORTFOLIO LAB — APP WEB

Questa cartella contiene una piccola applicazione web Streamlit per confrontare PAC su ETF.

AVVIO LOCALE
1. Installa Python 3.10+.
2. Apri un terminale nella cartella del progetto.
3. Esegui:
   pip install -r requirements.txt
   streamlit run app.py
4. Il browser aprirà l'applicazione in locale.

PUBBLICAZIONE ONLINE (per usarla da iPhone come un sito)
1. Crea un account GitHub e un repository nuovo, ad esempio etf-portfolio-lab.
2. Carica app.py e requirements.txt nel repository.
3. Crea un account su https://share.streamlit.io/ (puoi accedere con GitHub).
4. Seleziona il repository, branch main e file app.py.
5. Premi Deploy. Streamlit assegnerà un URL pubblico apribile da Safari.
6. In Safari: Condividi -> Aggiungi alla schermata Home, per avere un'icona.

NOTA DATI E MODELLO
- Scarica prezzi storici giornalieri Yahoo Finance per SWDA.MI, EIMI.MI, IWMO.MI, MVOL.MI.
- Usa auto_adjust=True e campiona l'ultima quotazione disponibile di ogni mese.
- Le quotazioni .MI sono espresse in EUR; la valuta di negoziazione non elimina il rischio valutario sottostante.
- Il PAC è modellato con capitale iniziale investito alla prima osservazione mensile comune e versamenti mensili a fine mese.
- Ribilanciamento annuale a fine dicembre, dopo il versamento di dicembre.
- Quote frazionarie consentite; imposte, commissioni, spread e slippage esclusi.
- I risultati dipendono dalla disponibilità e qualità dei dati di Yahoo Finance.
- Metriche di rischio basate su rendimenti time-weighted mensili, al netto dell'effetto dei nuovi versamenti; XIRR misura il rendimento ponderato per i flussi.
- Non è una piattaforma di consulenza finanziaria.
