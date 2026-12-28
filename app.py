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
from data_source import yahoo_prices, yahoo_search, csv_prices

APP_VERSION = "2.0.1"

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

@st.cache_data(ttl=3600,show_spinner=False)
def lookup(query):
    return yahoo_search(query)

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

st.subheader("Costruisci i portafogli")
st.caption("Aggiungi o elimina righe. Usa lo stesso nome per raggruppare più ETF; ogni portafoglio deve totalizzare 100%.")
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
                                   "Ticker":st.column_config.TextColumn(required=True,help="Es. SWDA.MI, ticker Yahoo Finance"),
                                   "Peso (%)":st.column_config.NumberColumn(min_value=0,max_value=100,step=.1,format="%.2f",required=True)})
try:
    portfolios=parse_portfolios(edited)
    st.success(f"{len(portfolios)} portafogli validi · {len(set(t for w in portfolios.values() for t in w))} ticker distinti")
    valid=True
except ValueError as exc:
    st.warning(str(exc)); portfolios={}; valid=False

with st.expander("Cerca ETF / strumento per ticker o nome"):
    q=st.text_input("Ticker o nome",placeholder="Es. SWDA.MI oppure MSCI World")
    if st.button("Cerca su Yahoo Finance",disabled=not q.strip()):
        try:
            with st.spinner("Ricerca..."):
                st.session_state.search_result=lookup(q.strip())
            if not st.session_state.search_result: st.warning("Nessun risultato. Puoi digitare un ticker direttamente.")
        except Exception as e:
            st.session_state.search_result=[]
            st.error(f"Ricerca non disponibile: {e}. Puoi digitare un ticker direttamente.")
    found=st.session_state.get("search_result",[])
    if found:
        for i,item in enumerate(found):
            st.caption(f"{item['ticker']} · {item['name']} · {item['exchange']} · {item['type']}")
        item=st.selectbox("Strumento da aggiungere",found,format_func=lambda x:f"{x['ticker']} — {x['name']}")
        names=list(dict.fromkeys(str(x).strip() for x in edited.Portafoglio.dropna() if str(x).strip()))
        action=st.radio("Destinazione",["Portafoglio","Benchmark"],horizontal=True)
        if action=="Portafoglio":
            target=st.selectbox("Nome portafoglio",names+["Nuovo portafoglio"])
            if target=="Nuovo portafoglio": target=st.text_input("Nome nuovo",value=f"Portafoglio {len(names)+1}")
            weight=st.number_input("Peso da assegnare (%)",0.,100.,10.,step=1.)
            if st.button("Aggiungi alla composizione",disabled=not target.strip()):
                st.session_state.editor_base=pd.concat([edited,pd.DataFrame([[target.strip(),item["ticker"],weight]],columns=COLS)],ignore_index=True)
                st.session_state.editor_version+=1
                st.rerun()
        elif st.button("Usa come benchmark"):
            st.session_state.bench_input=item["ticker"]
            st.rerun()

benchmark=st.text_input("Benchmark facoltativo (ticker Yahoo)",key="bench_input",
                       placeholder="Es. SWDA.MI",help="Lascia vuoto per non confrontare un benchmark. Stesso calendario PAC e valuta.").strip().upper()
if benchmark and any(c.isspace() for c in benchmark):
    st.warning("Il benchmark deve essere un ticker senza spazi."); valid=False
if end<=start or initial+payment<=0:
    st.warning("Verifica date e flussi: data finale successiva a quella iniziale e almeno un flusso positivo.")
    valid=False
params={"requested_start":str(start),"requested_end":str(end),"initial":initial,"monthly_payment":payment,
        "rebalance":rebalance,"risk_free":risk_free,"currency":"EUR","price_source":source,"benchmark":benchmark or None}
import hashlib
config_sig=repr((portfolios,params,hashlib.sha256(upload.getvalue()).hexdigest() if upload else None))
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
            tickers=tuple(sorted(set(t for w in portfolios.values() for t in w)|({benchmark} if benchmark else set())))
            if source=="Yahoo Finance":
                series,meta=load_yahoo(tickers,start,end)
            else:
                series,meta=csv_prices(upload.getvalue(),tickers)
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
