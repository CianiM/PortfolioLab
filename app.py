from datetime import date
import io
import zipfile
from uuid import uuid4
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from engine import (VERSION, COLS, DEFAULT_ROWS, METHOD, HORIZONS, parse_portfolios,
                    align_monthly, simulate, relative_metrics, recap, build_payload, export_excel)
from data_source import yahoo_prices, csv_prices
from etf_catalog import (discover, starter_rows, valid_isin, parse_query, profile_url,
                         manual_listing, registry_record, JUSTETF_SCREENER)

APP_VERSION = "2.1.0"

st.set_page_config(page_title="ETF Portfolio Lab",page_icon="📊",layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1240px; padding-top: 2rem; padding-bottom: 4rem;}
[data-testid="stMetric"] {border:1px solid rgba(128,128,128,.25); border-radius:12px; padding: 14px;}
[data-testid="stMetricLabel"] {font-size:.88rem;}
</style>
""",unsafe_allow_html=True)

@st.cache_data(ttl=3600,show_spinner=False)
def load_yahoo(tickers,start,end):
    return yahoo_prices(tickers,start,end)

@st.cache_data(ttl=21600,show_spinner=False)
def lookup(query):
    return discover(query)

def fmt(v,kind="pct"):
    if not np.isfinite(v): return "n/d"
    if kind=="euro": return f"€ {v:,.2f}".replace(",","_").replace(".",",").replace("_",".")
    if kind=="pct": return f"{v:.2%}".replace(".",",")
    if kind=="int": return str(int(v))
    return f"{v:.2f}".replace(".",",")

METRICS = {
    "final_value":("Capitale finale","euro"),"contributed":("Versato","euro"),"profit":("Guadagno","euro"),
    "xirr":("XIRR PAC","pct"),"cagr":("CAGR TWR","pct"),"total_twr":("Rendimento TWR","pct"),
    "volatility":("Volatilità ann.","pct"),"max_drawdown":("Max drawdown mensile","pct"),
    "sharpe":("Sharpe","num"),"sortino":("Sortino","num"),"calmar":("Calmar","num"),
    "downside_deviation":("Downside deviation","pct"),"positive_months":("Mesi positivi","pct"),
    "underwater_fraction":("Mesi sotto il massimo","pct"),
    "longest_completed_recovery_months":("Recupero concluso più lungo (mesi)","int"),
    "open_recovery_months":("Drawdown aperto (mesi)","int"),"months":("Rendimenti mensili","int"),
}
REL={"cagr_difference":("Δ CAGR","pct"),"final_value_difference":("Δ capitale","euro"),
     "beta":("Beta","num"),"alpha_annual_arithmetic":("Alpha ann. aritmetico","pct"),
     "tracking_error":("Tracking error","pct"),"information_ratio":("Information ratio","num"),
     "outperformance_months":("Mesi sopra benchmark","pct")}
COLORS=["#287CBD","#D18C2F","#1B9A82","#965BC0","#D15B64","#4AA7BC","#7B8E4E","#B06C30"]

def metric_table(data,defs):
    return pd.DataFrame({name:{label:fmt(m.get(k,np.nan),kind) for k,(label,kind) in defs.items()}
                         for name,m in data.items()}).T

def chart(results,column,ytitle,multiplier=1,benchmark=None,benchmark_name=None,zero=False):
    fig=go.Figure()
    for i,(name,r) in enumerate(results.items()):
        fig.add_scatter(x=r.path.index,y=r.path[column]*multiplier,name=name,mode="lines",
                        line=dict(color=COLORS[i%len(COLORS)],width=2.2),connectgaps=False)
    if benchmark:
        fig.add_scatter(x=benchmark.path.index,y=benchmark.path[column]*multiplier,
                        name=f"Benchmark · {benchmark_name}",mode="lines",
                        line=dict(dash="dash",color="#888888",width=2))
    fig.update_layout(height=365,margin=dict(l=12,r=12,t=12,b=10),hovermode="x unified",
                      yaxis_title=ytitle,legend=dict(orientation="h",y=-.2),
                      xaxis=dict(showgrid=False),yaxis=dict(zeroline=zero))
    return fig

def zipped_csv(results,bench_name,bench,prices,metadata,params,coverage,warnings):
    out=io.BytesIO()
    all_res=list(results.items())+([(f"Benchmark · {bench_name}",bench)] if bench else [])
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        def add(name,df): z.writestr(name,df.to_csv().encode("utf-8-sig"))
        add("metriche.csv",pd.DataFrame({n:r.metrics for n,r in results.items()}).T)
        add("prezzi_EUR.csv",prices)
        add("fonti.csv",pd.DataFrame([{**v,**coverage.get(t,{}),"ticker":t} for t,v in metadata.items()]))
        add("parametri.csv",pd.Series(params).to_frame("value"))
        add("metodologia.csv",pd.Series(METHOD).to_frame("value"))
        add("avvisi.csv",pd.DataFrame({"warning":warnings}))
        add("pesi.csv",pd.DataFrame([{"series":i+1,"name":n,"role":"benchmark" if bench and i==len(all_res)-1 else "portfolio",
                                    "ticker":t,"weight":w} for i,(n,r) in enumerate(all_res) for t,w in r.weights.items()]))
        for i,(n,r) in enumerate(all_res,1):
            add(f"serie_{i:02d}.csv",r.path)
            add(f"rolling_{i:02d}.csv",pd.DataFrame(r.rolling).T)
            add(f"correlazioni_{i:02d}.csv",pd.DataFrame(r.diagnostics["correlation"]))
            add(f"annuali_{i:02d}.csv",pd.DataFrame(r.annual).T)
            add(f"rischio_{i:02d}.csv",pd.DataFrame({"weight":r.weights,"variance_contribution":r.diagnostics["target_risk_contribution"],
                                                       "asset_cagr":r.diagnostics["asset_cagr"]}))
        summary=recap(results,bench,params["risk_free"])
        add("recap.csv",pd.DataFrame([{"name":n,"type":kind,"text":v} for n,item in summary["portfolios"].items()
                         for kind,values in item.items() for v in values]+[{"name":"Confronto","type":"conclusion","text":summary["conclusion"]}]))
        if bench:
            add("benchmark.csv",pd.DataFrame({n:relative_metrics(r,bench,params["risk_free"]) for n,r in results.items()}).T)
            add("metriche_benchmark.csv",pd.DataFrame([bench.metrics],index=[bench_name]))
    return out.getvalue()

st.title("ETF Portfolio Lab")
st.caption(f"Versione {APP_VERSION} · Analisi storica in EUR · Nessuna integrazione AI o invio a ChatGPT")
with st.sidebar:
    st.header("Simulazione")
    start=st.date_input("Data iniziale",date(2017,1,1),min_value=date(1990,1,1),max_value=date.today())
    end=st.date_input("Data finale",date.today(),min_value=date(1990,1,2),max_value=date.today())
    initial=st.number_input("Capitale iniziale (€)",min_value=0.,value=3000.,step=500.)
    payment=st.number_input("Rata mensile (€)",min_value=0.,value=200.,step=25.)
    rebalance=st.selectbox("Ribilanciamento",["Annuale","Trimestrale","Mensile","Nessuno"])
    risk_free=st.number_input("Tasso privo di rischio annuo (%)",min_value=-99.,max_value=100.,
                              value=0.,step=.25,help="Usato per Sharpe, Sortino e alpha.")/100
    source=st.radio("Fonte prezzi",["Yahoo Finance","CSV in EUR"])
    upload=None
    if source=="CSV in EUR":
        upload=st.file_uploader("Prezzi adjusted (CSV)",type=["csv"],
                                help="Colonna Date (YYYY-MM-DD) e una colonna per ticker. Valori adjusted già in EUR.")
    st.caption("Si usano mesi conclusi e date di quotazione comuni. Prima rata inclusa nel mese d'ingresso.")

if "editor_base" not in st.session_state:
    st.session_state.editor_base=pd.DataFrame(DEFAULT_ROWS,columns=COLS)
    st.session_state.editor_version=0
if "bench_input" not in st.session_state: st.session_state.bench_input=""
if "instrument_registry" not in st.session_state:
    st.session_state.instrument_registry={item["ticker"]:item for item in starter_rows()}
registry=st.session_state.instrument_registry


st.subheader("Costruisci i portafogli")
st.caption("Aggiungi o elimina righe. Usa lo stesso nome per raggruppare più ETF. Le caselle della tabella servono solo per eliminare righe; per il backtest usa il selettore qui sotto.")
a,b=st.columns([3,1])
with b:
    if st.button("Ripristina esempi",use_container_width=True):
        st.session_state.editor_base=pd.DataFrame(DEFAULT_ROWS,columns=COLS)
        st.session_state.editor_version+=1
        st.rerun()
with a:
    st.markdown("**Composizione**")
edited=st.data_editor(st.session_state.editor_base,hide_index=True,num_rows="dynamic",use_container_width=True,
                    key=f"positions_{st.session_state.editor_version}",
                    column_config={"Portafoglio":st.column_config.TextColumn(required=True),
                                   "Ticker":st.column_config.TextColumn("Ticker (borsa)",required=True,help="Usa la ricerca ISIN qui sotto per individuare una quotazione, es. SWDA.MI"),
                                   "Peso (%)":st.column_config.NumberColumn(min_value=0,max_value=100,step=.1,format="%.2f",required=True)})
# Portfolio definitions and actual participation are independent. Changing
# the selector never deletes anything from the composition table.
row_names=edited["Portafoglio"].fillna("").astype(str).str.strip()
portfolio_names=list(dict.fromkeys(n for n in row_names if n))
old_names=st.session_state.get("known_portfolio_names",[])
if "active_portfolio_names" not in st.session_state:
    st.session_state.active_portfolio_names=portfolio_names
elif old_names!=portfolio_names:
    previous=st.session_state.active_portfolio_names
    st.session_state.active_portfolio_names=[n for n in portfolio_names if n in previous or n not in old_names]
st.session_state.known_portfolio_names=portfolio_names
active_names=st.multiselect("Portafogli da includere nel backtest",portfolio_names,
    key="active_portfolio_names",
    help="Seleziona solo i portafogli da confrontare. Gli altri restano memorizzati nella tabella.")
st.caption(f"{len(active_names)} selezionati su {len(portfolio_names)} configurati.")
try:
    if not active_names: raise ValueError("Seleziona almeno un portafoglio per il backtest.")
    active_rows=edited.loc[row_names.isin(active_names)]
    raw_tickers=active_rows["Ticker"].fillna("").astype(str).str.strip().str.upper()
    if any(valid_isin(t) for t in raw_tickers):
        raise ValueError("In tabella serve il ticker di quotazione. Risolvi l'ISIN con la ricerca ETF qui sotto e scegli la borsa.")
    portfolios=parse_portfolios(active_rows)
    for n,w in portfolios.items():
        ids=[registry[t]["isin"] for t in w if registry.get(t,{}).get("isin") and registry[t].get("confirmed")]
        if len(set(ids))!=len(ids):
            raise ValueError(f"{n}: stesso ISIN presente su più ticker. Mantieni una sola quotazione per ETF.")
    st.success(f"{len(portfolios)} portafogli validi selezionati · {len(set(t for w in portfolios.values() for t in w))} ticker distinti")
    valid=True
except ValueError as exc:
    st.warning(str(exc)); portfolios={}; valid=False

def fill_catalogue_query():
    st.session_state.etf_query=st.session_state.catalogue_choice

def register_item(item, user_confirmed):
    record=registry_record(item,user_confirmed)
    existing=registry.get(record["ticker"])
    if existing and existing.get("isin") and record.get("isin") and existing["isin"]!=record["isin"]:
        raise ValueError("Il ticker è già associato a un ISIN diverso. Verifica la scheda prima di continuare.")
    if not record.get("isin") and existing:
        record=existing
    registry[record["ticker"]]=record

with st.expander("Cerca ETF per ISIN, nome o link justETF",expanded=True):
    st.caption("ISIN identifica lo strumento; scegli poi la borsa/ticker per il prezzo storico. Nessuna classifica o raccomandazione di acquisto.")
    st.link_button("Apri ricerca ETF su justETF",JUSTETF_SCREENER,help="Consulta lo screener completo nel browser e incolla qui l'ISIN o il link della scheda.")
    starters=starter_rows()
    starter_by_isin={r["isin"]:r for r in starters}
    st.selectbox("Suggerimenti dal catalogo iniziale (10 schede justETF)",[""]+[r["isin"] for r in starters],
                 format_func=lambda i:f"{i} — {starter_by_isin[i]['name']}" if i else "Scegli un ETF di esempio",
                 key="catalogue_choice")
    st.button("Copia ISIN nel campo di ricerca",disabled=not st.session_state.catalogue_choice,on_click=fill_catalogue_query)
    q=st.text_input("ISIN, nome, ticker o URL justETF",placeholder="Es. IE00B4L5Y983, MSCI World o link scheda",key="etf_query")
    if st.button("Cerca ETF",disabled=not q.strip(),type="primary"):
        st.session_state.pop("discovery_result",None)
        try:
            with st.spinner("Ricerca delle quotazioni per lo strumento..."):
                candidates,notes,resolved_isin=lookup(q.strip())
            st.session_state.discovery_result={"query":q.strip(),"items":candidates,"notes":notes,"isin":resolved_isin,"id":uuid4().hex}
        except Exception as e:
            st.error(f"Ricerca non completata: {e}")
    hit=st.session_state.get("discovery_result")
    if hit and hit["query"]!=q.strip():
        st.caption("Hai modificato la ricerca: premi Cerca ETF per aggiornare i risultati.")
        hit=None
    if hit:
        for note in hit["notes"]: st.warning(note)
        if hit["isin"]:
            st.link_button(f"Scheda justETF · {hit['isin']}",profile_url(hit["isin"]))
            with st.expander("Non trovi la quotazione corretta? Aggiungi un ticker manuale"):
                st.caption("Copia il ticker Yahoo della borsa desiderata dalla scheda. L'associazione sarà dichiarata da te, non verificata dal provider.")
                manual_ticker=st.text_input("Ticker Yahoo della quotazione",placeholder="Es. VWCE.MI",key=f"manual_ticker_{hit['id']}")
                if st.button("Aggiungi candidato manuale",disabled=not manual_ticker.strip(),key=f"manual_add_{hit['id']}"):
                    try:
                        candidate=manual_listing(hit["isin"],manual_ticker)
                        if candidate["ticker"] not in [r["ticker"] for r in hit["items"]]:
                            hit["items"].append(candidate)
                            st.session_state.discovery_result=hit
                            st.rerun()
                        else: st.info("Questa quotazione è già presente nei risultati.")
                    except ValueError as exc: st.error(str(exc))
        found=hit["items"]
        if not found: st.info("Nessuna quotazione disponibile. Puoi usare la scheda justETF e indicare manualmente il ticker Yahoo.")
        if found:
            def candidate_label(item):
                tags=[item["ticker"],item.get("isin") or "ISIN non disponibile",item.get("exchange") or "borsa da verificare"]
                if item.get("currency"): tags.append(item["currency"])
                return " · ".join(tags)+" — "+item["name"]
            chosen=st.selectbox("Seleziona quotazione (preferenza Milano/Europa)",found,format_func=candidate_label,
                                key=f"listing_{hit['id']}")
            st.caption(f"{chosen.get('identity_source','')} · {chosen.get('identity_status','')} · la valuta effettiva e la disponibilità storica sono verificate dal provider durante il backtest.")
            if chosen.get("justetf_url") and chosen["isin"]!=hit["isin"]:
                st.link_button("Apri profilo ETF su justETF",chosen["justetf_url"])
            # A mapping result does not guarantee historical Yahoo coverage.
            # Verification is opt-in and shares the cached price loader used
            # by the backtest; never silently replace the chosen exchange.
            quote_check_key=(hit["id"],chosen["ticker"],str(start),str(end))
            if source=="Yahoo Finance" and st.button("Verifica disponibilità dello storico",key=f"check_{hit['id']}_{chosen['ticker']}"):
                try:
                    with st.spinner("Controllo prezzi nel periodo selezionato..."):
                        check_series,check_meta=load_yahoo((chosen["ticker"],),start,end)
                        check_prices,_,_=align_monthly(check_series,start,end)
                    st.session_state.listing_check={"key":quote_check_key,"ok":True,"first":str(check_prices.index[0].date()),
                         "last":str(check_prices.index[-1].date()),"months":len(check_prices),
                         "currency":check_meta[chosen["ticker"]].get("quote_currency") or "n/d"}
                except Exception as exc:
                    st.session_state.listing_check={"key":quote_check_key,"ok":False,"error":str(exc)}
            check=st.session_state.get("listing_check")
            failed_check=False
            if source=="Yahoo Finance" and check and check["key"]==quote_check_key:
                if check["ok"]:
                    st.success(f"Storico disponibile: {check['first']} – {check['last']} · {check['months']} chiusure mensili · valuta {check['currency']}")
                else:
                    failed_check=True
                    st.warning(f"Storico non disponibile per questa quotazione nel periodo impostato: {check['error']}. Scegli un'altra borsa per lo stesso ISIN o modifica il periodo.")
            needs_confirmation=bool(chosen.get("isin") and not chosen.get("confirmed"))
            user_confirmed=False
            if needs_confirmation:
                user_confirmed=st.checkbox("Ho confrontato la scheda e confermo che ISIN e ticker identificano lo stesso strumento e la quotazione desiderata.",
                                          key=f"confirm_{hit['id']}_{chosen['ticker']}")
            if not chosen.get("isin"):
                st.info("Il provider non ha restituito un ISIN. Puoi risalire al codice su justETF oppure continuare con il ticker.")
            action=st.radio("Destinazione",["Portafoglio","Benchmark"],horizontal=True,key=f"action_{hit['id']}")
            if action=="Portafoglio":
                new_label="➕ Crea nuovo portafoglio"
                target=st.selectbox("Nome portafoglio",portfolio_names+[new_label],key=f"target_{hit['id']}")
                if target==new_label: target=st.text_input("Nome nuovo",value=f"Portafoglio {len(portfolio_names)+1}",key=f"new_{hit['id']}")
                weight=st.number_input("Peso da assegnare (%)",0.,100.,10.,step=1.,key=f"weight_{hit['id']}")
                if st.button("Aggiungi alla composizione",disabled=failed_check or not target.strip() or (needs_confirmation and not user_confirmed),key=f"add_{hit['id']}"):
                    try:
                        if ((row_names==target.strip()) & (edited.Ticker.fillna("").astype(str).str.upper().str.strip()==chosen["ticker"])).any():
                            raise ValueError("Questo ticker è già presente nel portafoglio.")
                        register_item(chosen,user_confirmed)
                        st.session_state.editor_base=pd.concat([edited,pd.DataFrame([[target.strip(),chosen["ticker"],weight]],columns=COLS)],ignore_index=True)
                        st.session_state.editor_version+=1
                        st.rerun()
                    except ValueError as exc: st.error(str(exc))
            elif st.button("Usa come benchmark",disabled=failed_check or (needs_confirmation and not user_confirmed),key=f"benchmark_{hit['id']}"):
                try:
                    register_item(chosen,user_confirmed)
                    st.session_state.bench_input=chosen["ticker"]
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
    st.caption("Catalogo iniziale locale, non feed completo in tempo reale di justETF. Una ricerca ISIN usa OpenFIGI e Yahoo Finance; justETF viene consultato tramite i link aperti da te.")

benchmark=st.text_input("Benchmark facoltativo (ticker Yahoo)",key="bench_input",
                       placeholder="Es. SWDA.MI",help="Lascia vuoto per non confrontare un benchmark. Stesso calendario PAC e valuta.").strip().upper()
if benchmark and valid_isin(benchmark):
    st.warning("Per il benchmark cerca l'ISIN e usa «Usa come benchmark» per scegliere una quotazione."); valid=False
elif benchmark and any(c.isspace() for c in benchmark):
    st.warning("Il benchmark deve essere un ticker senza spazi."); valid=False
if benchmark and registry.get(benchmark,{}).get("isin"):
    st.caption(f"Benchmark ISIN: {registry[benchmark]['isin']} · {benchmark}")
selected_tickers=sorted(set(t for w in portfolios.values() for t in w)|({benchmark} if benchmark else set()))
identities={t:registry.get(t,{}) for t in selected_tickers}
if selected_tickers:
    with st.expander("Identità degli strumenti selezionati (ISIN e ticker)"):
        st.dataframe(pd.DataFrame([{"Ticker":t,"ISIN":identities[t].get("isin") or "non disponibile",
                                  "Nome":identities[t].get("name") or t,
                                  "Borsa":identities[t].get("exchange") or "da verificare",
                                  "Fonte identità":identities[t].get("identity_source") or "Inserimento manuale ticker",
                                  "Profilo justETF":identities[t].get("justetf_url") or ""} for t in selected_tickers]),
                     hide_index=True,use_container_width=True,
                     column_config={"Profilo justETF":st.column_config.LinkColumn("Profilo justETF",display_text="Apri scheda")})
if end<=start or initial+payment<=0:
    st.warning("Verifica date e flussi: data finale successiva a quella iniziale e almeno un flusso positivo.")
    valid=False
params={"requested_start":str(start),"requested_end":str(end),"initial":initial,"monthly_payment":payment,
        "rebalance":rebalance,"risk_free":risk_free,"currency":"EUR","price_source":source,"benchmark":benchmark or None,"app_version":APP_VERSION}
import hashlib
config_sig=repr((portfolios,params,identities,hashlib.sha256(upload.getvalue()).hexdigest() if upload else None))
# Never render an earlier calculation after the input configuration changes.
# Also invalidate sessions migrated from v2.0.0 (they have no per-run ID).
previous_run=st.session_state.get("run")
if previous_run and (not valid or previous_run.get("sig")!=config_sig or not previous_run.get("run_id")):
    st.session_state.pop("run",None)
    st.session_state.pop("json_export",None)
    st.info("Configurazione modificata: i risultati precedenti sono stati rimossi. Esegui un nuovo backtest.")
if st.button("Esegui backtest",type="primary",use_container_width=True,
             disabled=not valid or (source=="CSV in EUR" and upload is None)):
    st.session_state.pop("run",None)
    st.session_state.pop("json_export",None)
    try:
        with st.spinner("Caricamento delle quotazioni e calcolo..."):
            tickers=tuple(selected_tickers)
            if source=="Yahoo Finance":
                series,meta=load_yahoo(tickers,start,end)
            else:
                series,meta=csv_prices(upload.getvalue(),tickers)
            # Attach identity provenance without replacing Yahoo's actual
            # price currency/name metadata. Exports retain ISIN and listing.
            meta={t:{**m,"isin":identities[t].get("isin") or None,
                     "identity_source":identities[t].get("identity_source") or "Ticker inserito manualmente",
                     "identity_status":identities[t].get("identity_status") or "ISIN non disponibile",
                     "justetf_url":identities[t].get("justetf_url") or None}
                  for t,m in meta.items()}
            prices,coverage,warnings=align_monthly(series,start,end)
            if source=="CSV in EUR": warnings.append("CSV: valuta e rettifiche sono dichiarate dall'utente, non verificate.")
            if any(x.get("currency_conversion") not in (None,"none (EUR)") for x in meta.values()):
                warnings.append("Cambio EUR storico applicato alle date comuni; valuta di quotazione diversa dal rischio valutario dei sottostanti.")
            results={n:simulate(prices,w,initial,payment,rebalance,risk_free) for n,w in portfolios.items()}
            bench=simulate(prices,{benchmark:1.},initial,payment,rebalance,risk_free) if benchmark else None
            st.session_state.run={"results":results,"bench":bench,"bench_name":benchmark,"prices":prices,
                                  "metadata":meta,"coverage":coverage,"warnings":warnings,"params":params,"sig":config_sig,"run_id":uuid4().hex}
    except Exception as e:
        st.error(f"Backtest non completato: {e}")

run=st.session_state.get("run")
if not run:
    st.info("Configura uno o più portafogli, verifica i pesi e avvia il backtest. Per problemi Yahoo puoi importare un CSV.")
    st.stop()
# Defensive guard: only the current, successfully completed calculation is renderable.
if run["sig"]!=config_sig or not run.get("run_id"):
    st.stop()
run_id=run["run_id"]

def result_key(name):
    return f"backtest_{run_id}_{name}"

def render_plot(figure,name):
    # A new chart identity remounts Plotly on each backtest rather than
    # retaining traces/legend/zoom from a previous figure in the same slot.
    key=result_key(name)
    figure.update_layout(uirevision=key)
    st.plotly_chart(figure,use_container_width=True,key=key)

def render_table(frame,name,**kwargs):
    st.dataframe(frame,use_container_width=True,key=result_key(name),**kwargs)
results=run["results"]; bench=run["bench"]; bn=run["bench_name"]; prices=run["prices"]
meta=run["metadata"]; coverage=run["coverage"]; warnings=run["warnings"]; params=run["params"]; rf=params["risk_free"]
with st.container(key=result_key("results")):
    report=recap(results,bench,rf)
    st.divider()
    st.subheader("Risultati")
    st.caption(f"Periodo effettivo comune: {prices.index[0]:%d/%m/%Y} – {prices.index[-1]:%d/%m/%Y} · {len(prices)-1} rendimenti mensili · {params['price_source']}")
    for warning in warnings: st.warning(warning)
    if len(results)>1:
        best=max(results,key=lambda n:results[n].metrics["final_value"])
        low=min(results,key=lambda n:results[n].metrics["volatility"])
        ca,cb,cc=st.columns(3)
        ca.metric("Capitale versato per portafoglio",fmt(next(iter(results.values())).metrics["contributed"],"euro"))
        cb.metric("Valore finale maggiore",fmt(results[best].metrics["final_value"],"euro")); cb.caption(best)
        cc.metric("Volatilità minore",fmt(results[low].metrics["volatility"])); cc.caption(low)
    else:
        m=next(iter(results.values())).metrics
        ca,cb,cc=st.columns(3)
        ca.metric("Capitale finale",fmt(m["final_value"],"euro")); cb.metric("CAGR TWR",fmt(m["cagr"]))
        cc.metric("Drawdown mensile",fmt(m["max_drawdown"]))
    tabs=st.tabs(["Sintesi","Rendimenti e rischio","Diversificazione","Robustezza","Dati ed export"])
    with tabs[0]:
        st.markdown("#### Recap automatico")
        st.caption("Regole quantitative, non AI. Nessuna inferenza su partecipazioni o fattori in assenza dei relativi dati.")
        st.info(report["conclusion"])
        for n,item in report["portfolios"].items():
            with st.expander(n,expanded=len(results)<=3):
                c1,c2=st.columns(2)
                with c1:
                    st.markdown("**Punti di forza**")
                    for t in item["pro"]: st.write("•",t)
                    if not item["pro"]: st.caption("Nessun vantaggio specifico rilevato dalle regole.")
                with c2:
                    st.markdown("**Criticità**")
                    for t in item["contro"]: st.write("•",t)
                    if not item["contro"]: st.caption("Nessuna criticità specifica rilevata dalle regole.")
                for t in item["note"]: st.caption(t)
        st.markdown("#### Metriche")
        all_metrics={n:r.metrics for n,r in results.items()}
        if bench:
            key=f"Benchmark · {bn}"
            while key in all_metrics: key+=" (benchmark)"
            all_metrics[key]=bench.metrics
        render_table(metric_table(all_metrics,METRICS),"metrics")
        st.caption("CAGR e drawdown su indice TWR indipendente dai versamenti; XIRR considera i flussi effettivi.")
        if bench:
            st.markdown("#### Confronto con benchmark")
            render_table(metric_table({n:relative_metrics(r,bench,rf) for n,r in results.items()},REL),"benchmark_metrics")
    with tabs[1]:
        st.markdown("#### Evoluzione del capitale PAC")
        f=chart(results,"value","EUR",benchmark=bench,benchmark_name=bn)
        f.add_scatter(x=next(iter(results.values())).path.index,y=next(iter(results.values())).path.contributed,
                      mode="lines",name="Capitale versato",line=dict(color="#999999",dash="dot"))
        render_plot(f,"capital_pac")
        st.markdown("#### Indice TWR (base 100)")
        render_plot(chart(results,"index","Indice",benchmark=bench,benchmark_name=bn),"twr_index")
        st.markdown("#### Drawdown (chiusure mensili)")
        render_plot(chart(results,"drawdown","%",100,bench,bn,True),"drawdown")
        st.markdown("#### Rendimenti mensili")
        render_plot(chart(results,"twr","%",100,bench,bn,True),"monthly_returns")
        st.markdown("#### Rendimento / volatilità")
        fig=go.Figure()
        for i,(n,r) in enumerate(results.items()):
            fig.add_scatter(x=[r.metrics["volatility"]*100],y=[r.metrics["cagr"]*100],name=n,
                mode="markers",marker=dict(size=14,color=COLORS[i%len(COLORS)],symbol="diamond" if n in report["pareto"] else "circle"))
        if bench:
            fig.add_scatter(x=[bench.metrics["volatility"]*100],y=[bench.metrics["cagr"]*100],name=f"Benchmark · {bn}",
                            mode="markers",marker=dict(size=13,symbol="x",color="#999999"))
        front=sorted([results[n].metrics for n in report["pareto"]],key=lambda m:m["volatility"])
        if len(front)>1:
            fig.add_scatter(x=[m["volatility"]*100 for m in front],y=[m["cagr"]*100 for m in front],
                            mode="lines",name="Non dominati (guida)",line=dict(dash="dot",color="#888888"))
        fig.update_layout(xaxis_title="Volatilità annua (%)",yaxis_title="CAGR TWR (%)",height=380)
        render_plot(fig,"risk_return")
        st.caption("Diamanti: portafogli non dominati tra quelli inseriti. Non è una frontiera ottimizzata né una raccomandazione.")
    with tabs[2]:
        selected=st.selectbox("Portafoglio da analizzare",list(results),key=result_key("diag_selection"))
        r=results[selected]; d=r.diagnostics
        c1,c2,c3=st.columns(3)
        c1.metric("Numero ETF/strumenti",d["etf_count"]); c2.metric("Numero effettivo per pesi",fmt(d["effective_etfs"],"num"))
        c3.metric("Correlazione media ponderata",fmt(d["weighted_pairwise_correlation"],"num"))
        f=go.Figure(go.Bar(x=list(r.weights.keys()),y=[v*100 for v in r.weights.values()],marker_color="#287CBD"))
        f.update_layout(title="Allocazione obiettivo",yaxis_title="Peso (%)",height=300)
        render_plot(f,"allocation")
        st.markdown("#### Correlazioni mensili")
        corr=pd.DataFrame(d["correlation"])
        if len(corr)>1:
            fig=go.Figure(go.Heatmap(z=corr.values,x=corr.columns,y=corr.index,zmin=-1,zmax=1,
                colorscale="RdBu",reversescale=True,text=np.round(corr.values,2),texttemplate="%{text}" if len(corr)<=12 else None))
            fig.update_layout(height=min(850,max(330,len(corr)*36+100)))
            render_plot(fig,"correlation")
        else: st.caption("Non applicabile a un solo strumento.")
        rc=pd.Series(d["target_risk_contribution"],dtype=float)
        st.markdown("#### Contributi al rischio")
        if rc.notna().any():
            df=pd.DataFrame({"Peso":pd.Series(r.weights),"Quota varianza":rc,"CAGR strumento":pd.Series(d["asset_cagr"])})
            render_table(df.map(lambda v:fmt(v)),"risk_contribution")
        else: st.caption("Non definito per varianza nulla.")
        st.caption("Contributi alla varianza ai pesi obiettivo, basati sulla covarianza storica (possono essere negativi). Non sono esposizioni ai titoli sottostanti.")
    with tabs[3]:
        all_res=list(results.items())+([(f"Benchmark · {bn}",bench)] if bench else [])
        years=st.selectbox("Finestra rolling (anni)",[h//12 for h in HORIZONS],index=1,key=result_key("rolling_window"))
        h=years*12
        fig=go.Figure()
        tables=[]
        for i,(n,r) in enumerate(all_res):
            info=r.rolling[str(h)]
            tables.append({"Portafoglio":n,"Finestre":info["windows"],"Min":fmt(info["min"]),"Mediana":fmt(info["median"]),
                           "Max":fmt(info["max"]),"Positive":fmt(info["positive_fraction"])})
            rr=r.rolling_series[h]
            if len(rr): fig.add_scatter(x=rr.index,y=rr*100,name=n,mode="lines",line=dict(color=COLORS[i%len(COLORS)]))
        render_table(pd.DataFrame(tables),"rolling_table",hide_index=True)
        if fig.data:
            fig.update_layout(height=370,yaxis_title="CAGR finestra (%)",legend=dict(orientation="h",y=-.2),hovermode="x unified")
            render_plot(fig,f"rolling_{h}")
        else: st.info("Periodo insufficiente per questa finestra.")
        st.caption("Finestre sovrapposte: frequenze storiche, non probabilità future.")
        st.markdown("#### Rendimenti per anno")
        yearly={}
        for n,r in all_res:
            key=n
            while key in yearly: key+=" (benchmark)"
            yearly[key]={y:fmt(v["return"])+("" if v["complete"] else f" ({v['months']}m)") for y,v in r.annual.items()}
        render_table(pd.DataFrame(yearly),"calendar_years")
        st.caption("Gli anni parziali sono indicati con il numero di rendimenti mensili disponibili.")
    with tabs[4]:
        st.markdown("#### Esportazione")
        st.caption("I pulsanti creano file autonomi. Nessun dato viene inviato a ChatGPT o a servizi di AI.")
        detail=st.checkbox("Includi nel JSON anche valori e rendimenti mensili",value=False,key=result_key("json_detail"))
        if st.button("Genera JSON per ChatGPT",type="primary",use_container_width=True,key=result_key("json_generate")):
            payload=build_payload(results,bn,bench,params,prices,meta,coverage,warnings,detail)
            st.session_state.json_export={"run_id":run_id,"detail":detail,"payload":payload}
        generated=st.session_state.get("json_export")
        if generated and generated.get("run_id")==run_id and generated["detail"]==detail:
            payload=generated["payload"]
            st.download_button("Scarica JSON per ChatGPT",payload,"portfolio_lab_analisi.json","application/json",use_container_width=True,key=result_key("json_download"))
            st.caption(f"File JSON: {len(payload)/1024:.1f} KB. Puoi allegarlo manualmente a ChatGPT, solo se lo desideri.")
        else:
            st.caption("Il JSON viene creato soltanto quando premi Genera; il download è manuale.")
        st.download_button("Esporta CSV (ZIP)",zipped_csv(results,bn,bench,prices,meta,params,coverage,warnings),"portfolio_lab_csv.zip","application/zip",use_container_width=True,key=result_key("csv_download"))
        st.download_button("Esporta Excel",export_excel(results,bn,bench,prices,meta,params,coverage,warnings),
                           "portfolio_lab.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True,key=result_key("excel_download"))
        st.markdown("#### Qualità dei dati e fonti")
        render_table(pd.DataFrame([{"Ticker":t,**v,**coverage[t]} for t,v in meta.items()]),"quality",hide_index=True)
        with st.expander("Prezzi adjusted mensili in EUR"):
            render_table(prices,"prices")
        with st.expander("Metodologia completa"):
            for k,v in METHOD.items(): st.markdown(f"**{k.capitalize()}** — {v}")
            st.caption("Soglie recap: 0,25 pp CAGR, 1 pp volatilità, 2 pp drawdown, 0,10 Sharpe. Sono soglie descrittive, non test statistici.")
st.caption("ETF Portfolio Lab · Strumento di analisi storica, non consulenza finanziaria. Dati del provider soggetti a errori e revisioni.")
