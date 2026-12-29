# Catalogo benchmark — Portfolio Lab 4.0.0

Verifica prezzi: 29 dicembre 2026. Allocazioni statiche, non un ranking di popolarità o consigli di investimento. Fonti dei modelli e strumenti di replica indicati per ogni voce. I modelli globali 80/20, 60/40, 40/60, 20/80 sono declinazioni di Portfolio Lab, non ricette storiche di un autore. Il ribilanciamento è quello scelto per l’intero test. I modelli esterni sono esempi diffusi selezionati editorialmente, senza metrica di diffusione verificata.

Tutti i 33 ticker hanno dati giornalieri Yahoo nel periodo richiesto dal 2017 (EUNA.DE dal 21 novembre 2017). Test effettivo in EUR, con cambio storico sulle date comuni, 22 modelli da gennaio 2017 e quattro da novembre 2017, fino al 30 novembre 2026. Il periodo disponibile può cambiare e viene verificato ad ogni simulazione. Nessuna estensione artificiale dello storico.

**Struttura USA** = ETF quotato negli Stati Uniti non UCITS, utilizzato a scopo di backtest; non implica disponibilità per investitori retail europei. **ETC** = strumento negoziato non UCITS, con struttura diversa da un ETF. Tutti i risultati sono nominali in EUR; la valuta di quotazione non equivale alla copertura del rischio valutario.

## Storici e classici

### MSCI ACWI IMI - 100% azionario

Azioni globali incl. small cap. Benchmark indicizzato.

Replica indicizzata con lo strumento rappresentativo selezionato.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 100% | SPDR MSCI ACWI IMI UCITS ETF | SPYI.DE | IE00B3YLTY66 | UCITS |

### MSCI ACWI - 100% azionario

Azioni globali large/mid. Benchmark indicizzato.

Replica indicizzata con lo strumento rappresentativo selezionato.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B6R52259) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 100% | iShares MSCI ACWI UCITS ETF | IUSQ.DE | IE00B6R52259 | UCITS |

### MSCI World - 100% azionario

Azioni sviluppate large/mid. Benchmark indicizzato.

Replica indicizzata con lo strumento rappresentativo selezionato.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B4L5Y983) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 100% | iShares Core MSCI World UCITS ETF | SWDA.MI | IE00B4L5Y983 | UCITS |

### USA Total Market - 100% azionario

Azioni USA all cap. Benchmark indicizzato.

Replica indicizzata con lo strumento rappresentativo selezionato.

[Fonte del modello](https://investor.vanguard.com/investment-products/etfs/profile/vti) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 100% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |

### S&P 500 - 100% azionario

USA large cap. Benchmark indicizzato.

Replica indicizzata con lo strumento rappresentativo selezionato.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B5BMR087) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 100% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |

### Globale 80/20

Azioni globali + obbligazioni globali investment grade. Allocazione classica, declinazione globale.

Declinazione globale definita per Portfolio Lab; obbligazioni coperte in EUR. Non attribuita a un autore storico.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) — prima chiusura del test isolato: 2017-11-30.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 80% | SPDR MSCI ACWI IMI UCITS ETF | SPYI.DE | IE00B3YLTY66 | UCITS |
| 20% | iShares Core Global Aggregate Bond EUR Hedged UCITS ETF | EUNA.DE | IE00BDBRDM35 | UCITS |

### Globale 60/40

Azioni globali + obbligazioni globali investment grade. Allocazione classica, declinazione globale.

Declinazione globale definita per Portfolio Lab; obbligazioni coperte in EUR. Non attribuita a un autore storico.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) — prima chiusura del test isolato: 2017-11-30.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 60% | SPDR MSCI ACWI IMI UCITS ETF | SPYI.DE | IE00B3YLTY66 | UCITS |
| 40% | iShares Core Global Aggregate Bond EUR Hedged UCITS ETF | EUNA.DE | IE00BDBRDM35 | UCITS |

### Globale 40/60

Azioni globali + obbligazioni globali investment grade. Allocazione classica, declinazione globale.

Declinazione globale definita per Portfolio Lab; obbligazioni coperte in EUR. Non attribuita a un autore storico.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) — prima chiusura del test isolato: 2017-11-30.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 40% | SPDR MSCI ACWI IMI UCITS ETF | SPYI.DE | IE00B3YLTY66 | UCITS |
| 60% | iShares Core Global Aggregate Bond EUR Hedged UCITS ETF | EUNA.DE | IE00BDBRDM35 | UCITS |

### Globale 20/80

Azioni globali + obbligazioni globali investment grade. Allocazione classica, declinazione globale.

Declinazione globale definita per Portfolio Lab; obbligazioni coperte in EUR. Non attribuita a un autore storico.

[Fonte del modello](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) — prima chiusura del test isolato: 2017-11-30.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 20% | SPDR MSCI ACWI IMI UCITS ETF | SPYI.DE | IE00B3YLTY66 | UCITS |
| 80% | iShares Core Global Aggregate Bond EUR Hedged UCITS ETF | EUNA.DE | IE00BDBRDM35 | UCITS |

### Buffett 90/10

90% S&P 500 e 10% governativi USA a breve. Replica con strumenti rappresentativi.

Istruzioni del 2013; Treasury 1-3 anni come approssimazione della componente a breve.

[Fonte del modello](https://www.berkshirehathaway.com/letters/2013ltr.pdf) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 90% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 10% | iShares 1-3 Year Treasury Bond ETF | SHY | US4642874576 | USA |

### Bogleheads Three-Fund 40/20/40

Azioni USA, azioni non USA, bond USA. Replica con strumenti rappresentativi.

Three-Fund non ha pesi unici; questa è una declinazione 40/20/40, non una prescrizione ufficiale.

[Fonte del modello](https://www.bogleheads.org/wiki/How_to_build_a_lazy_portfolio) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 40% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |
| 20% | Vanguard Total International Stock ETF | VXUS | US9219097683 | USA |
| 40% | Vanguard Total Bond Market ETF | BND | US9219378356 | USA |

### Harry Browne Permanent Portfolio

Quattro componenti equiponderate. Replica con strumenti rappresentativi.

Versione USA. T-bill rappresentano liquidità USA; oro tramite ETC; Treasury 20+ anni.

[Fonte del modello](https://portfoliocharts.com/portfolios/permanent-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 25% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |
| 25% | iShares USD Treasury Bond 20+yr UCITS ETF | IS04.DE | IE00BSKRJZ44 | UCITS |
| 25% | SPDR Bloomberg 1-3 Month T-Bill ETF | BIL | US78468R6633 | USA |
| 25% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |

### Dalio / Robbins All Seasons

Azioni USA, Treasury lunghi e intermedi, oro e commodity. Replica con strumenti rappresentativi.

Versione pubblica statica di Tony Robbins; non replica il fondo All Weather istituzionale né la parità di rischio.

[Fonte del modello](https://portfoliocharts.com/portfolios/all-seasons-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 30% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |
| 40% | iShares USD Treasury Bond 20+yr UCITS ETF | IS04.DE | IE00BSKRJZ44 | UCITS |
| 15% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |
| 7.5% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |
| 7.5% | WisdomTree Broad Commodities | AIGC.MI | GB00B15KY989 | ETC |

### David Swensen

Azioni USA e internazionali, REIT, Treasury e TIPS. Replica con strumenti rappresentativi.

Allocazione divulgativa per investitori individuali (non il fondo Yale); governativi USA intermedi come proxy.

[Fonte del modello](https://trusteepro.com/wp-content/uploads/2012/09/Keep-It-Simple-Says-Yales-Top-Investor.pdf) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 30% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |
| 15% | Vanguard FTSE Developed Markets ETF | VEA | US9219438580 | USA |
| 5% | iShares Core MSCI EM IMI UCITS ETF | EIMI.MI | IE00BKM4GZ66 | UCITS |
| 20% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |
| 15% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |
| 15% | iShares USD TIPS UCITS ETF | IUST.DE | IE00B1FZSC47 | UCITS |

### Meb Faber Ivy Portfolio - statico

Cinque componenti equiponderate. Replica con strumenti rappresentativi.

Asset allocation statica; nessun filtro di trend following.

[Fonte del modello](https://mebfaber.com/2013/07/31/asset-allocation-strategies-2/) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 20% | Vanguard Total Stock Market ETF | VTI | US9229087690 | USA |
| 20% | Vanguard FTSE Developed Markets ETF | VEA | US9219438580 | USA |
| 20% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |
| 20% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |
| 20% | WisdomTree Broad Commodities | AIGC.MI | GB00B15KY989 | ETC |

### Classico USA 60/40

60% azioni USA, 40% obbligazioni governative USA intermedie. Replica con strumenti rappresentativi.

Variante statica USA; distinta dal Globale 60/40.

[Fonte del modello](https://portfoliocharts.com/portfolios/classic-60-40-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 60% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 40% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |

## Modelli esterni

### Golden Butterfly

Cinque componenti equiponderate. Replica con strumenti rappresentativi.

Portfolio Charts, versione USA; S&P 500 proxy large cap, small cap value weighted, oro ETC.

[Fonte del modello](https://portfoliocharts.com/portfolios/golden-butterfly-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 20% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 20% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |
| 20% | iShares USD Treasury Bond 20+yr UCITS ETF | IS04.DE | IE00BSKRJZ44 | UCITS |
| 20% | iShares 1-3 Year Treasury Bond ETF | SHY | US4642874576 | USA |
| 20% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |

### Golden Ratio - variante Portfolio Charts

Large growth, small value, Treasury lunghi e brevi, oro e commodity. Replica con strumenti rappresentativi.

Variante pubblicata da Portfolio Charts: commodity al posto dei managed futures del modello originale.

[Fonte del modello](https://portfoliocharts.com/portfolios/golden-ratio-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 21% | Vanguard Growth ETF | VUG | US9229087369 | USA |
| 21% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |
| 26% | iShares USD Treasury Bond 20+yr UCITS ETF | IS04.DE | IE00BSKRJZ44 | UCITS |
| 6% | SPDR Bloomberg 1-3 Month T-Bill ETF | BIL | US78468R6633 | USA |
| 16% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |
| 10% | WisdomTree Broad Commodities | AIGC.MI | GB00B15KY989 | ETC |

### Pinwheel - variante Europa

Azioni regionali e small value, bond EUR, REIT USA e oro. Replica con strumenti rappresentativi.

Adattamento alla prospettiva Italia di Portfolio Charts: Europa anziché singolo paese; governativi EUR intermedi 3-7 anni.

[Fonte del modello](https://portfoliocharts.com/portfolios/pinwheel-portfolio/?home=ita) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 15% | Vanguard FTSE Developed Europe UCITS ETF | VEUR.AS | IE00B945VV12 | UCITS |
| 10% | SPDR MSCI Europe Small Cap Value Weighted UCITS ETF | ZPRX.DE | IE00BSPLC298 | UCITS |
| 15% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 10% | iShares Core MSCI EM IMI UCITS ETF | EIMI.MI | IE00BKM4GZ66 | UCITS |
| 15% | iShares Euro Government Bond 3-7yr UCITS ETF | SXRP.DE | IE00B3VTML14 | UCITS |
| 10% | Amundi Euro Government Bond 0-6M UCITS ETF | C3M.PA | FR0010754200 | UCITS |
| 15% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |
| 10% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |

### Weird Portfolio

Small cap, Treasury lunghi, REIT USA e internazionali, oro. Replica con strumenti rappresentativi.

Mantiene la ripartizione 10/10 dei REIT USA/internazionali del modello; Portfolio Charts li aggrega. SCZ esclude Canada.

[Fonte del modello](https://portfoliocharts.com/portfolios/weird-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 20% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |
| 20% | iShares MSCI EAFE Small-Cap ETF | SCZ | US4642882736 | USA |
| 20% | iShares USD Treasury Bond 20+yr UCITS ETF | IS04.DE | IE00BSKRJZ44 | UCITS |
| 10% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |
| 10% | Vanguard Global ex-U.S. Real Estate ETF | VNQI | US9220426764 | USA |
| 20% | WisdomTree Physical Gold | PHAU.MI | JE00B1VS3770 | ETC |

### Core Four - Classic

Azioni USA, sviluppate non USA, Treasury intermedi e REIT. Replica con strumenti rappresentativi.

Variante Classic esposta da Portfolio Charts; proxy S&P 500 e governativi USA.

[Fonte del modello](https://portfoliocharts.com/portfolios/core-four-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 48% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 24% | Vanguard FTSE Developed Markets ETF | VEA | US9219438580 | USA |
| 20% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |
| 8% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |

### Coffeehouse Portfolio

Tilt value e small cap; 40% obbligazioni USA intermedie. Replica con strumenti rappresentativi.

Proxy Treasury per obbligazioni intermedie; ETF sviluppati ex USA per azioni internazionali.

[Fonte del modello](https://portfoliocharts.com/portfolios/coffeehouse-portfolio/?home=usa) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 10% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 10% | Vanguard Value ETF | VTV | US9229087443 | USA |
| 10% | iShares S&P SmallCap 600 UCITS ETF | IUS3.DE | IE00B2QWCY14 | UCITS |
| 10% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |
| 10% | Vanguard FTSE Developed Markets ETF | VEA | US9219438580 | USA |
| 10% | Vanguard Real Estate ETF | VNQ | US9229085538 | USA |
| 40% | iShares USD Treasury Bond 7-10yr UCITS ETF | SXRM.DE | IE00B3VWN518 | UCITS |

### Bernstein No-Brainer

Quattro classi equiponderate. Replica con strumenti rappresentativi.

Variante LazyPortfolioETF; S&P 500 per large cap USA, VXUS all-cap per azioni non USA, anziché VEU large/mid.

[Fonte del modello](https://www.lazyportfolioetf.com/allocation/bill-bernstein-no-brainer/) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 25% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 25% | iShares S&P SmallCap 600 UCITS ETF | IUS3.DE | IE00B2QWCY14 | UCITS |
| 25% | Vanguard Total International Stock ETF | VXUS | US9219097683 | USA |
| 25% | iShares 1-3 Year Treasury Bond ETF | SHY | US4642874576 | USA |

### Merriman Worldwide Four Fund

Quattro blocchi azionari, tilt value e small cap. Replica con strumenti rappresentativi.

Versione worldwide, ETF EAFE (esclude Canada); small cap value weighted USA.

[Fonte del modello](https://www.paulmerriman.com/sound-investing-posts/small-cap-value-still-the-best-bonds-and-2-funds-for-life-qanda) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 25% | iShares Core S&P 500 UCITS ETF | CSSPX.MI | IE00B5BMR087 | UCITS |
| 25% | iShares MSCI EAFE Value ETF | EFV | US4642888774 | USA |
| 25% | iShares MSCI EAFE Small-Cap ETF | SCZ | US4642882736 | USA |
| 25% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |

### Larry Swedroe - Simple

Tilt value/small cap ed obbligazioni inflation-linked a breve. Replica con strumenti rappresentativi.

Versione Simple del sito, diversa dal Larry Portfolio 30/70.

[Fonte del modello](https://portfolioeinstein.com/larry-swedroe-portfolio/) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 15% | Vanguard Value ETF | VTV | US9229087443 | USA |
| 15% | SPDR MSCI USA Small Cap Value Weighted UCITS ETF | ZPRV.DE | IE00BSPLC413 | UCITS |
| 13% | iShares S&P SmallCap 600 UCITS ETF | IUS3.DE | IE00B2QWCY14 | UCITS |
| 4% | iShares Core MSCI EM IMI UCITS ETF | EIMI.MI | IE00BKM4GZ66 | UCITS |
| 13% | iShares MSCI EAFE Value ETF | EFV | US4642888774 | USA |
| 40% | Vanguard Short-Term Inflation-Protected Securities ETF | VTIP | US9220208055 | USA |

### All Country World 80/20 - LazyPortfolioETF

Azioni globali, bond USA, internazionali e emergenti. Replica con strumenti rappresentativi.

Composizione del modello USD; BNDX copre verso USD, non verso EUR. Strumenti USA non UCITS.

[Fonte del modello](https://www.lazyportfolioetf.com/comparison/all-country-world-80-20-vs-gold/) — prima chiusura del test isolato: 2017-01-31.

| Peso | Strumento | Ticker Yahoo | ISIN | Struttura |
|---:|---|---|---|---|
| 80% | Vanguard Total World Stock ETF | VT | US9220427424 | USA |
| 10% | Vanguard Total Bond Market ETF | BND | US9219378356 | USA |
| 7% | Vanguard Total International Bond ETF | BNDX | US92203J4076 | USA |
| 3% | iShares J.P. Morgan USD Emerging Markets Bond ETF | EMB | US4642882819 | USA |

## Strumenti e fonte prezzi

| Ticker | ISIN | Valuta Yahoo | Prima data osservata dal 2017 | Fonte identificativa |
|---|---|---|---|---|
| SPYI.DE | IE00B3YLTY66 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B3YLTY66) |
| IUSQ.DE | IE00B6R52259 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B6R52259) |
| SWDA.MI | IE00B4L5Y983 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B4L5Y983) |
| CSSPX.MI | IE00B5BMR087 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B5BMR087) |
| EUNA.DE | IE00BDBRDM35 | EUR | 2017-11-21 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00BDBRDM35) |
| VTI | US9229087690 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vti) |
| BIL | US78468R6633 | USD | 2017-01-03 | [Scheda](https://www.ssga.com/us/en/intermediary/etfs/spdr-bloomberg-1-3-month-t-bill-etf-bil) |
| VXUS | US9219097683 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vxus) |
| BND | US9219378356 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/bnd) |
| IS04.DE | IE00BSKRJZ44 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00BSKRJZ44) |
| SXRM.DE | IE00B3VWN518 | USD | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B3VWN518) |
| IUST.DE | IE00B1FZSC47 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B1FZSC47) |
| VEA | US9219438580 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vea) |
| VNQ | US9229085538 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vnq) |
| PHAU.MI | JE00B1VS3770 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=JE00B1VS3770) |
| AIGC.MI | GB00B15KY989 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=GB00B15KY989) |
| ZPRV.DE | IE00BSPLC413 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00BSPLC413) |
| SHY | US4642874576 | USD | 2017-01-03 | [Scheda](https://www.ishares.com/us/products/etf-investments) |
| VUG | US9229087369 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vug) |
| SCZ | US4642882736 | USD | 2017-01-03 | [Scheda](https://www.ishares.com/us/products/etf-investments) |
| VNQI | US9220426764 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vnqi) |
| VTV | US9229087443 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vtv) |
| IUS3.DE | IE00B2QWCY14 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B2QWCY14) |
| EFV | US4642888774 | USD | 2017-01-03 | [Scheda](https://www.ishares.com/us/products/etf-investments) |
| VTIP | US9220208055 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vtip) |
| VT | US9220427424 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/vt) |
| BNDX | US92203J4076 | USD | 2017-01-03 | [Scheda](https://investor.vanguard.com/investment-products/etfs/profile/bndx) |
| EMB | US4642882819 | USD | 2017-01-03 | [Scheda](https://www.ishares.com/us/products/etf-investments) |
| EIMI.MI | IE00BKM4GZ66 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00BKM4GZ66) |
| VEUR.AS | IE00B945VV12 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B945VV12) |
| ZPRX.DE | IE00BSPLC298 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00BSPLC298) |
| SXRP.DE | IE00B3VTML14 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=IE00B3VTML14) |
| C3M.PA | FR0010754200 | EUR | 2017-01-02 | [Scheda](https://www.justetf.com/it/etf-profile.html?isin=FR0010754200) |
