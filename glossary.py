"""Static explanations aligned with exact engine formulas. No AI or online service."""
import streamlit as st

DETAILS = {
"Sintesi": [
("Capitale finale, versato e guadagno", "Il capitale finale è il valore di mercato alla fine del periodo. Versato = capitale iniziale + somma rate. Guadagno = finale − versato. Un guadagno negativo indica una perdita in euro; con importi o date diversi non si confronta equamente la performance. In Sintesi, il guadagno percentuale sul versato è guadagno / totale versato: non è il TWR né un rendimento annualizzato.", None),
("TWR (Time-Weighted Return)", "Misura il rendimento composto neutralizzando l'impatto contabile dei versamenti. Ogni mese si confronta il valore prima della nuova rata con il valore post-rata del mese precedente. Il TWR può comunque differire tra PAC e PIC della stessa composizione se la deriva dei pesi e gli acquisti cambiano l'esposizione.", r"r_t=\frac{V_t-C_t}{V_{t-1}}-1,\qquad TWR=\prod_{t=1}^{n}(1+r_t)-1"),
("CAGR TWR", "Crescita annualizzata equivalente dell'indice TWR su n rendimenti mensili. Positivo indica crescita composta; negativo contrazione. Non è il rendimento futuro atteso né la media aritmetica annuale.", r"CAGR=(1+TWR)^{12/n}-1"),
("XIRR (rendimento monetario)", "Tasso annuo che azzera il valore attuale netto dei flussi alle date effettive, assumendo liquidazione finale teorica. Considera importi e tempi, con anno di 365 giorni. Per il PIC è la crescita annualizzata sulla durata effettiva; può differire leggermente dal CAGR mensile.", r"\sum_i\frac{F_i}{(1+x)^{(d_i-d_0)/365}}=0"),
("PAC vs PIC", "PAC: capitale iniziale (facoltativo) più prima rata alla prima chiusura comune, poi una rata per mese. PIC: tutto il capitale alla prima chiusura comune, nessuna rata successiva. Parità di capitale totale non implica parità di tempi di esposizione al mercato.", None),
("Recap automatico", "Regole descrittive: soglie di 0,25 punti percentuali per CAGR, 1 per volatilità, 2 per drawdown e 0,10 per Sharpe. Non sono test statistici. Il recap evita graduatorie di capitale quando i flussi differiscono.", None),
],
"Confronto con benchmark": [
("Delta CAGR e delta XIRR", "Differenza portafoglio − benchmark in punti percentuali (es. 8% − 6% = +2 punti). Il CAGR usa TWR; l'XIRR tiene conto delle date e degli importi effettivi. Una differenza positiva non prova superiorità futura.", r"\Delta CAGR=CAGR_P-CAGR_B"),
("Delta capitale, versato, guadagno", "Differenze in euro, portafoglio meno benchmark. Delta capitale positivo può dipendere da un capitale versato maggiore, non da migliore performance. Anche il delta guadagno dipende da capitale e durata di esposizione.", r"\Delta V=\Delta C+\Delta G"),
("Beta", "Sensibilità lineare dei rendimenti mensili al benchmark. Beta 1: sensibilità simile; 0: nessuna relazione lineare stimata; negativo: relazione inversa. Se la varianza del benchmark è nulla, non è definito.", r"\beta=\frac{\operatorname{Cov}(r_P,r_B)}{\operatorname{Var}(r_B)}"),
("Alpha annuo aritmetico", "Intercetta annualizzata di una regressione dei rendimenti in eccesso rispetto al tasso privo di rischio. Positivo indica extra-rendimento stimato dopo l'aggiustamento per beta, non prova abilità gestionale.", r"\alpha=12[(\bar r_P-r_{f,m})-\beta(\bar r_B-r_{f,m})]"),
("Tracking error", "Dispersione annualizzata dei rendimenti mensili relativi. Più basso significa maggiore aderenza al benchmark, non necessariamente migliore risultato.", r"TE=\sqrt{12}\,s(r_P-r_B)"),
("Information ratio", "Extra-rendimento medio aritmetico annualizzato per unità di tracking error. È non definito se il tracking error è nullo.", r"IR=\frac{12\,\overline{(r_P-r_B)}}{TE}"),
("Mesi sopra benchmark", "Quota di mesi in cui il rendimento TWR supera strettamente quello del riferimento. Non considera l'ampiezza dei vantaggi o degli svantaggi.", None),
],
"Rendimenti e rischio": [
("Indice TWR e capitale", "Indice iniziale 100, aggiornato con i rendimenti mensili; la curva capitale (EUR) include i flussi. La linea puntinata mostra il capitale cumulato versato di ciascuno schema distinto.", r"I_t=I_{t-1}(1+r_t)"),
("Volatilità annualizzata", "Deviazione standard campionaria dei rendimenti mensili moltiplicata per radice di 12. Misura oscillazioni sia positive sia negative; non tutta la nozione di rischio.", r"\sigma_{ann}=s(r_t)\sqrt{12}"),
("Max drawdown mensile", "Massima perdita dell'indice rispetto a un precedente massimo osservato, sulle chiusure mensili. È negativa o zero; non rileva perdite inframese.", r"MDD=\min_t\left(\frac{I_t}{\max_{u\le t}I_u}-1\right)"),
("Sharpe", "Rendimento medio aritmetico in eccesso rispetto al tasso privo di rischio, annualizzato e diviso per la volatilità. Il tasso annuo viene convertito nel tasso mensile equivalente. Non definito con volatilità nulla.", r"S=\frac{12(\bar r-r_{f,m})}{\sigma_{ann}},\quad r_{f,m}=(1+r_f)^{1/12}-1"),
("Downside deviation e Sortino", "La downside deviation annualizzata è la radice della media dei quadrati degli scarti negativi dal tasso privo di rischio; Sortino divide il rendimento in eccesso annualizzato per questa misura. Non definito se downside nulla.", r"DD=\sqrt{12\,\overline{\min(r_t-r_{f,m},0)^2}},\quad So=\frac{12(\bar r-r_{f,m})}{DD}"),
("Calmar", "CAGR diviso per il valore assoluto del massimo drawdown storico. Utile per rapportare crescita e perdita massima; non definito se il drawdown è nullo.", r"Calmar=\frac{CAGR}{|MDD|}"),
("Frontiera osservata", "Un punto è non dominato se nessun altro portafoglio inserito ha CAGR almeno pari e volatilità non maggiore, con almeno un miglioramento stretto. Non ottimizza o costruisce nuove allocazioni.", None),
],
"Diversificazione": [
("Pesi e numero effettivo", "Numero strumenti non equivale a numero di titoli sottostanti. L'indice HHI è somma dei quadrati dei pesi; il suo inverso è il numero effettivo di strumenti equiponderati. Misura la concentrazione dei pesi, non l'overlap dei titoli.", r"HHI=\sum_i w_i^2,\quad N_{eff}=1/HHI"),
("Correlazione", "Correlazione di Pearson dei rendimenti mensili tra strumenti, tra −1 e +1; positiva significa tendenza a muoversi insieme. La media ponderata considera le coppie distinte con pesi prodotto (esclude correlazioni non definite).", r"\rho_{ij}=\frac{\operatorname{Cov}(r_i,r_j)}{\sigma_i\sigma_j}"),
("Contributo al rischio", "Con i pesi obiettivo e la matrice di covarianza annualizzata, quota di varianza attribuita a ogni strumento. Può essere negativa per effetti di diversificazione; la somma è 100% se la varianza è positiva. Non è una quota dei titoli detenuti.", r"RC_i=\frac{w_i(\Sigma w)_i}{w^T\Sigma w}"),
("CAGR strumento", "Crescita annualizzata dei prezzi rettificati in EUR dello strumento, sul periodo comune; non è il contributo monetario al guadagno del portafoglio.", None),
],
"Robustezza": [
("Rolling returns", "CAGR su ogni finestra mobile di h rendimenti mensili (1, 3, 5 o 10 anni). Il numero di finestre dipende dallo storico. Minimo, mediana, massimo e quota positiva descrivono il campione, non probabilità indipendenti.", r"CAGR_h=\left(\prod_{t=1}^{h}(1+r_t)\right)^{12/h}-1"),
("Rendimenti annuali", "Composizione dei rendimenti mensili raggruppati per anno solare. Un anno parziale indica il numero di mesi osservati; non è annualizzato.", r"R_{anno}=\prod_{t\,\in\,anno}(1+r_t)-1"),
("Mesi positivi e underwater", "Mesi con rendimento strettamente positivo e quota di chiusure con indice sotto il massimo precedente. Una frequenza elevata di mesi positivi non garantisce un rendimento complessivo positivo.", None),
("Tempi di recupero", "Mesi dal massimo precedente al ritorno a quel livello o oltre. Recupero concluso più lungo: massimo tra gli episodi terminati; drawdown aperto: mesi dal picco non ancora recuperato alla fine.", None),
],
"Dati ed export": [
("Prezzi adjusted e cambio EUR", "I prezzi adjusted includono rettifiche del provider per split e distribuzioni. Le quotazioni non EUR sono convertite al cambio storico delle date comuni (incluse quote in subunità). Valuta di negoziazione e rischio valutario sono concetti diversi.", None),
("Calendario comune", "Ultima data di quotazione comune per ciascun mese completo; il primo mese è il momento d'ingresso. ETF con storico corto possono abbreviare il periodo di tutti. Non si inventano prezzi mancanti.", None),
("Ribilanciamento e costi", "Le nuove rate sono allocate ai pesi obiettivo, poi ribilanciamento alle date scelte. Senza ribilanciamento i pesi possono divergere. Acquisti frazionari teorici; commissioni, imposte e spread esclusi.", None),
("Configurazione e JSON di analisi", "Configurazione: composizioni e flussi salvabili, nessun prezzo. JSON di analisi: metriche, fonti, parametri, confronto e opzionalmente serie mensili. CSV e Excel contengono anche flussi effettivi. Nessun invio automatico a ChatGPT.", None),
],
}

def render_details(section,label=None):
    with st.expander(f"Dettagli e metodologia · {label or section}"):
        for title,description,formula in DETAILS[section]:
            st.markdown("**"+title+"**")
            st.write(description)
            if formula: st.latex(formula)
