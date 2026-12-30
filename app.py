from datetime import date
import io
import inspect
import zipfile
from uuid import uuid4
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
APP_VERSION = "4.2.3"
EXPECTED_ENGINE_VERSION = "4.1.0"
EXPECTED_CONFIG_SCHEMA = "portfolio_lab_config/v3"

st.set_page_config(page_title="ETF Portfolio Lab",page_icon="📊",layout="wide")

def stop_incompatible(message):
    st.session_state.pop("run",None)
    st.session_state.pop("json_export",None)
    st.error(f"Moduli incompatibili (Portfolio Lab {APP_VERSION}): {message} "
             "Verifica che i file del rilascio siano nella stessa cartella e nello stesso branch su GitHub, "
             "poi riavvia l'app (Manage app > Reboot).")
    st.stop()

try:
    import engine
    if getattr(engine,"VERSION",None)!=EXPECTED_ENGINE_VERSION:
        stop_incompatible(f"engine.py: versione caricata {getattr(engine,'VERSION','non dichiarata')}; "
                          f"attesa {EXPECTED_ENGINE_VERSION}.")
    import portfolio_state
    if getattr(portfolio_state,"SCHEMA",None)!=EXPECTED_CONFIG_SCHEMA:
        stop_incompatible(f"portfolio_state.py: schema caricato {getattr(portfolio_state,'SCHEMA','non dichiarato')}; "
                          f"atteso {EXPECTED_CONFIG_SCHEMA}.")
    from engine import (VERSION, COLS, DEFAULT_ROWS, METHOD, HORIZONS, parse_portfolios,
                        align_monthly, simulate, relative_metrics, recap_many, build_payload_many, export_excel_many, comparisons, export_frames)
    from data_source import yahoo_prices, csv_prices
    from etf_catalog import (discover, starter_rows, valid_isin, parse_query, profile_url,
                             manual_listing, registry_record, JUSTETF_SCREENER)

    from portfolio_state import (new_workspace, new_item, default_settings, materialize, duplicate, equalize, add_item,
                                 dump_config, load_config, validate_instrument, item_kind, REBALANCES, SOURCES,
                                 materialize_benchmarks, default_registry, migrate_workspace)
    from benchmark_library import (MODELS, INSTRUMENTS, CATEGORIES, MAX_BENCHMARKS, MAX_SAVED, model_slot, custom_slot, clone_custom, unique_name, provenance)

    from cashflows import (MAX_EUR, BUDGET_MODES, STRATEGIES, ALLOCATION_MODES, parse_numeric, numeric_text,
                           slot_mode, amount_total, sync_weights, ensure_funding, terms, target_budget,
                           switch_mode, distribute_euros, copy_options, funding_maps, apportion, cents)
    from glossary import render_details
    from table_styles import ranked_table
except ImportError as exc:
    stop_incompatible(f"Importazione non riuscita ({exc.name or 'modulo o funzione mancante'}).")

try:
    import touch_charts
except ImportError:
    touch_charts=None

st.markdown("""
<style>
.block-container {max-width: 1240px; padding-top: 2rem; padding-bottom: 4rem;}
[data-testid="stMetric"] {border:1px solid rgba(128,128,128,.25); border-radius:12px; padding: 14px;}
[data-testid="stMetricLabel"] {font-size:.88rem;}

/* All five result destinations remain visible, without horizontal scrolling.
   Native Streamlit tabs retain keyboard navigation and selection semantics. */
.st-key-result_navigation [role="tablist"] {
    display:grid !important;
    grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));
    gap:.5rem;
    width:100%;
    overflow:visible !important;
    padding:.25rem .125rem .5rem;
    align-items:stretch;
    box-sizing:border-box;
}
.st-key-result_navigation [role="tab"] {
    min-width:0 !important;
    width:100%;
    box-sizing:border-box;
    min-height:48px;
    height:auto !important;
    padding:.55rem .65rem !important;
    border:1px solid #485568 !important;
    border-radius:.6rem;
    background:#182333;
    color:#e4ebf6 !important;
    white-space:normal !important;
    text-align:center;
    justify-content:center;
}
.st-key-result_navigation [role="tab"] [data-testid="stMarkdownContainer"] {
    min-width:0;
    max-width:100%;
}
.st-key-result_navigation [role="tab"] p {
    white-space:normal !important;
    overflow-wrap:anywhere;
    line-height:1.28;
    margin:0;
    font-weight:600;
}
.st-key-result_navigation [role="tab"][aria-selected="true"] {
    background:#16435a;
    border:2px solid #38bdf8 !important;
    color:#fff !important;
}
.st-key-result_navigation [role="tab"]:focus-visible {
    outline:2px solid #f6bd60;
    outline-offset:2px;
}
.st-key-result_navigation [role="tablist"]::after,
.st-key-result_navigation .react-aria-SelectionIndicator,
.st-key-result_navigation [data-baseweb="tab-highlight"],
.st-key-result_navigation [data-baseweb="tab-border"] {
    display:none !important;
}
@media (max-width: 700px) {
    .st-key-result_navigation [role="tablist"] {
        grid-template-columns:repeat(2,minmax(0,1fr));
    }
    .st-key-result_navigation [role="tab"]:nth-child(5) {
        grid-column:1 / -1;
    }
}
@media (max-width: 340px) {
    .st-key-result_navigation [role="tablist"] {
        grid-template-columns:minmax(0,1fr);
    }
}

/* Summary is deliberately independent of Streamlit's column breakpoints. */
.lab-summary-grid {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.65rem;}
.lab-summary-box {border:1px solid #485568;border-radius:.75rem;min-width:0;padding:1rem;background:#162233;color:#E8EFF8;}
.lab-summary-name {font-size:.875rem;line-height:1.35;color:#C0CBD9;font-weight:600;}
.lab-summary-value {font-size:clamp(1.05rem,2.1vw,1.65rem);font-weight:650;line-height:1.3;margin-top:.4rem;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;}
.lab-summary-pct {font-size:.9rem;font-weight:600;margin-top:.35rem;overflow-wrap:anywhere;}
.lab-summary-positive {background:#14362A;border-color:#487B61;}
.lab-summary-positive .lab-summary-value,.lab-summary-positive .lab-summary-pct {color:#BDEBC9;}
.lab-summary-negative {background:#3B2028;border-color:#92545D;}
.lab-summary-negative .lab-summary-value,.lab-summary-negative .lab-summary-pct {color:#F5B7BE;}
.lab-summary-bar {height:13px;border-radius:20px;overflow:hidden;display:flex;background:#53677F;margin-top:.8rem;}
.lab-summary-bar span {display:block;height:100%;flex-shrink:0;}
.lab-summary-bar-base {background:#7186A2;}
.lab-summary-bar-positive {background:#49D6A4;}
.lab-summary-bar-negative {background:#E9949F;}
.lab-summary-bar-legend {display:flex;justify-content:space-between;gap:.45rem;flex-wrap:wrap;font-size:.78rem;color:#AEBCCC;margin-top:.2rem;}
@media (max-width:700px) { .lab-summary-grid {grid-template-columns:repeat(2,minmax(0,1fr));} .lab-summary-box:last-child {grid-column:1/-1;} .lab-summary-box {padding:.8rem;} .lab-summary-value {font-size:1.15rem;} }
@media (max-width:340px) { .lab-summary-grid {grid-template-columns:minmax(0,1fr);} }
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
    if kind=="pp": return f"{v*100:.2f} pp".replace(".",",")
    if kind=="int": return str(int(v))
    return f"{v:.2f}".replace(".",",")

def render_summary_cards(metrics):
    invested=float(metrics["contributed"])
    final=float(metrics["final_value"])
    profit=float(metrics["profit"])
    ratio=profit/invested if np.isfinite(invested) and invested>0 else np.nan
    def signed(value,kind):
        if not np.isfinite(value): return "n/d"
        if round(value*(100 if kind=="pct" else 1),2)==0: return fmt(0,kind)
        return ("+" if value>0 else "−" if value<0 else "")+fmt(abs(value),kind)
    outcome="positive" if round(profit,2)>0 else "negative" if round(profit,2)<0 else "neutral"
    cards=(f'<div class="lab-summary-grid">'
           f'<div class="lab-summary-box"><div class="lab-summary-name">Capitale investito</div><div class="lab-summary-value">{fmt(invested,"euro")}</div></div>'
           f'<div class="lab-summary-box"><div class="lab-summary-name">Capitale finale</div><div class="lab-summary-value">{fmt(final,"euro")}</div></div>'
           f'<div class="lab-summary-box lab-summary-{outcome}"><div class="lab-summary-name">Guadagno / Perdita</div><div class="lab-summary-value">{signed(profit,"euro")}</div><div class="lab-summary-pct">{signed(ratio,"pct")} sul capitale investito</div></div></div>')
    if np.isfinite(invested) and np.isfinite(final) and invested>0 and final>=0:
        # In a gain scenario the bar sums to final capital; in a loss
        # scenario it sums to contributions, with the lost part in red.
        base=min(invested,final); total=max(invested,final)
        width=min(100.,max(0.,100.*(base/total)))
        labels=("Capitale investito","Guadagno") if outcome!="negative" else ("Capitale residuo","Perdita")
        cards+=(f'<div class="lab-summary-bar" aria-hidden="true"><span class="lab-summary-bar-base" style="width:{width:.6f}%"></span>'
                f'<span class="lab-summary-bar-{outcome}" style="width:{100.-width:.6f}%"></span></div>'
                f'<div class="lab-summary-bar-legend"><span>{labels[0]}</span><span>{labels[1]}</span></div>')
    st.markdown(cards,unsafe_allow_html=True)
    st.caption("Capitale investito = totale versato. La percentuale è il guadagno/perdita sul versato; non è il TWR né un rendimento annualizzato.")


METRICS = {
    "final_value":("Capitale finale","euro"),"contributed":("Versato","euro"),"profit":("Guadagno","euro"),
    "xirr":("XIRR","pct"),"cagr":("CAGR TWR","pct"),"total_twr":("Rendimento TWR","pct"),
    "volatility":("Volatilità ann.","pct"),"max_drawdown":("Max drawdown mensile","pct"),
    "sharpe":("Sharpe","num"),"sortino":("Sortino","num"),"calmar":("Calmar","num"),
    "downside_deviation":("Downside deviation","pct"),"positive_months":("Mesi positivi","pct"),
    "underwater_fraction":("Mesi sotto il massimo","pct"),
    "longest_completed_recovery_months":("Recupero concluso più lungo (mesi)","int"),
    "open_recovery_months":("Drawdown aperto (mesi)","int"),"months":("Rendimenti mensili","int"),
}
REL={"cagr_difference":("Δ CAGR","pp"),"final_value_difference":("Δ capitale","euro"),
     "contribution_difference":("Δ versato","euro"),"profit_difference":("Δ guadagno","euro"),"xirr_difference":("Δ XIRR","pp"),
     "beta":("Beta","num"),"alpha_annual_arithmetic":("Alpha ann. aritmetico","pct"),
     "tracking_error":("Tracking error","pct"),"information_ratio":("Information ratio","num"),
     "outperformance_months":("Mesi sopra benchmark","pct")}
METRIC_DIRECTIONS={
    "xirr":"max","cagr":"max","total_twr":"max","volatility":"min",
    "max_drawdown":"max","sharpe":"max","sortino":"max","calmar":"max",
    "downside_deviation":"min","positive_months":"max","underwater_fraction":"min",
    "longest_completed_recovery_months":"min","open_recovery_months":"min",
}
REL_DIRECTIONS={"cagr_difference":"max","xirr_difference":"max",
                "alpha_annual_arithmetic":"max","information_ratio":"max","outperformance_months":"max",
                "final_value_difference":"max","profit_difference":"max"}
RANK_LEGEND="Verde chiaro: migliore valore confrontabile · Rosso chiaro: peggiore valore confrontabile. Parità agli estremi: stesso colore; colonne tutte uguali, dati mancanti o non ordinabili restano neutri."

def validate_comparison_rows(rows,results,benchmarks):
    """Reject incomplete or incompatible engine output before publishing a run."""
    required={"Portafoglio","Benchmark","same_cashflows",*REL}
    expected={(n,b) for n in results for b in benchmarks}
    found=set()
    if not isinstance(rows,list):
        raise ValueError("Risposta benchmark non valida: attesa una lista di confronti.")
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Risposta benchmark non valida: attesa una riga di metriche.")
        missing=required-row.keys()
        if missing:
            raise ValueError("Risposta benchmark incompatibile: campi mancanti "
                             +", ".join(sorted(missing))+
                             f". Verifica engine.py ({EXPECTED_ENGINE_VERSION}) e riavvia Streamlit.")
        pair=(row["Portafoglio"],row["Benchmark"])
        if pair not in expected or pair in found:
            raise ValueError("Risposta benchmark incoerente con i portafogli selezionati.")
        found.add(pair)
        if not isinstance(row["same_cashflows"],(bool,np.bool_)):
            raise ValueError("Risposta benchmark non valida: indicatore flussi identici.")
        for k in REL:
            if not isinstance(row[k],(int,float,np.integer,np.floating)) or isinstance(row[k],(bool,np.bool_)):
                raise ValueError(f"Risposta benchmark non valida: metrica {k}.")
    if found!=expected:
        raise ValueError("Risposta benchmark incompleta: mancano alcuni confronti.")
    return rows

COLORS=["#38BDF8","#F6BD60","#49D6A4","#B89CF5","#F687A0","#4AA7BC","#A3C36A","#E19B70"]

def metric_table(data,defs):
    return pd.DataFrame({name:{label:fmt(m.get(k,np.nan),kind) for k,(label,kind) in defs.items()}
                         for name,m in data.items()}).T

def metric_numbers(data,defs):
    return pd.DataFrame({name:{label:m.get(k,np.nan) for k,(label,_) in defs.items()}
                         for name,m in data.items()}).T

BENCH_COLORS=["#C8D4E8","#EF9CDA","#E2D485"]

def chart(results,column,ytitle,multiplier=1,benchmarks=None,zero=False):
    fig=go.Figure()
    for i,(name,r) in enumerate(results.items()):
        fig.add_scatter(x=r.path.index,y=r.path[column]*multiplier,name=name,mode="lines",
                        line=dict(color=COLORS[i%len(COLORS)],width=2.2),connectgaps=False)
    for i,(name,r) in enumerate((benchmarks or {}).items()):
        fig.add_scatter(x=r.path.index,y=r.path[column]*multiplier,
                        name=f"Benchmark · {name}",mode="lines",
                        line=dict(dash=["dash","dashdot","longdash"][i],color=BENCH_COLORS[i],width=2))
    fig.update_layout(height=365,margin=dict(l=12,r=12,t=12,b=10),hovermode="x unified",
                      yaxis_title=ytitle,legend=dict(orientation="h",y=-.2),
                      xaxis=dict(showgrid=False),yaxis=dict(zeroline=zero))
    return fig

def zipped_csv(results,benchmarks,prices,metadata,params,coverage,warnings):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for name,frame,index in export_frames(results,benchmarks,prices,metadata,params,coverage,warnings):
            # Prevent spreadsheet formula injection from user-provided text.
            def safe(v):
                return "'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v
            frame=frame.map(safe)
            if index: frame.index=frame.index.map(safe)
            frame.columns=frame.columns.map(safe)
            z.writestr(name.replace(" ","_")+".csv",frame.to_csv(index=index).encode("utf-8-sig"))
    return out.getvalue()

st.title("Portfolio Lab")
st.caption(f"Versione {APP_VERSION} · Motore {VERSION} · Backtest storico in EUR · Nessuna chiamata AI")
ss=st.session_state
if "lab_workspace" not in ss:
    ss.lab_workspace=new_workspace()
    ss.lab_settings=default_settings()
    ss.instrument_registry=default_registry()
    ss.lab_revision=0
    ss.settings_revision=0
    ss.search_target=None
if "benchmarks" not in ss.lab_workspace:
    migrate_workspace(ss.lab_workspace)
    ss.instrument_registry={**default_registry(),**ss.instrument_registry}
    ss.lab_revision+=1
    ss.search_target=None
    ss.pop("run",None); ss.pop("json_export",None)
workspace=ss.lab_workspace
registry=ss.instrument_registry
settings=ss.lab_settings
settings.setdefault("budget_mode","Comune")
if "numeric_drafts" not in ss: ss.numeric_drafts={}
if "common_input_revision" not in ss: ss.common_input_revision=0
# Change this identity only after a completed calculation, not on normal
# interactions with the results or when opening a configuration panel.
if "editor_epoch" not in ss: ss.editor_epoch=0
if "editor_compact" not in ss: ss.editor_compact=False
if "money_slider_revisions" not in ss: ss.money_slider_revisions={}
if "money_slider_ranges" not in ss: ss.money_slider_ranges={}
if "money_text_revisions" not in ss: ss.money_text_revisions={}
if "funding_revisions" not in ss: ss.funding_revisions={}
if "mode_editor_errors" not in ss: ss.mode_editor_errors={}
INITIAL_SLIDER_MAX=50_000.
PAYMENT_SLIDER_MAX=2_000.
EXPANDER_HAS_KEY="key" in inspect.signature(st.expander).parameters
rev=ss.lab_revision
numeric_errors=[]

def clear_inputs(slot):
    # Explicit allocation reset (equalize, rescale, mode switch) discards drafts on that slot only.
    for k in list(ss.numeric_drafts):
        if k.startswith(f"alloc_{slot['id']}_"): ss.numeric_drafts.pop(k,None)

def numeric_field(label,value,key,kind,target=None,field=None,blocking=True,help=None,logical=None,container=None,slider_max=None):
    """Text allows validation of alphabetic and out-of-range values before they reach the engine."""
    ui=container or st
    logical=logical or key
    raw_key=f"num_{key}" if slider_max is None else f"num_{key}_{ss.money_text_revisions.get(key,0)}"
    def update():
        raw=ss[raw_key]
        try:
            v=parse_numeric(raw,kind)
        except ValueError:
            ss.numeric_drafts[logical]=raw
        else:
            ss.numeric_drafts.pop(logical,None)
            if target is not None: target[field]=v
            if slider_max is not None:
                # A new slider instance picks up the exact typed value,
                # including cents and values outside the initial quick range.
                ss.money_slider_revisions[key]=ss.money_slider_revisions.get(key,0)+1
                ss.money_slider_ranges.pop(key,None)
    raw=ui.text_input(label,value=ss.numeric_drafts.get(logical,numeric_text(value)),key=raw_key,max_chars=40,
                      help=help,on_change=update)
    try:
        parsed=parse_numeric(raw,kind)
    except ValueError as exc:
        ui.warning(f"{label}: {exc}")
        if blocking: numeric_errors.append(label)
        parsed=None
    if slider_max is not None:
        # Keep the text field authoritative, with no silent rounding or caps.
        # Grow the convenient slider range if a larger valid amount is typed.
        current=float(parsed if parsed is not None else value)
        upper=ss.money_slider_ranges.get(key,float(slider_max))
        while current>upper and upper<MAX_EUR:
            upper=min(float(MAX_EUR),upper*2)
        ss.money_slider_ranges[key]=upper
        slider_key=f"slider_{key}_{ss.money_slider_revisions.get(key,0)}"
        def slide():
            try:
                v=float(ss[slider_key])
                if not np.isfinite(v) or not 0<=v<=upper:
                    raise ValueError("Slider fuori intervallo.")
                v=parse_numeric(numeric_text(v),"money")
            except (TypeError,ValueError,OverflowError):
                invalid="Valore slider non valido"
                ss.numeric_drafts[logical]=invalid
                ss.money_text_revisions[key]=ss.money_text_revisions.get(key,0)+1
                ss.money_slider_revisions[key]=ss.money_slider_revisions.get(key,0)+1
                return
            target[field]=v
            ss.numeric_drafts.pop(logical,None)
            # Recreate the text widget from the canonical value instead of
            # leaving a manually assigned widget-state value after it is hidden.
            ss.money_text_revisions[key]=ss.money_text_revisions.get(key,0)+1
        ui.slider(f"{label} · regolazione rapida",0.,upper,value=current,step=.01,
                  format="%.2f €",key=slider_key,on_change=slide,
                  help="Sposta il cursore oppure digita l'importo esatto nel campo sopra. Il campo accetta valori oltre l'intervallo iniziale.")
    return parsed

def cash_editor(slot,preset=False,benchmark=False):
    """Independent flows per active card; presets keep weights immutable."""
    sid=slot["id"]
    if settings["budget_mode"]=="Indipendente":
        f=ensure_funding(slot,settings)
        sk=f"strategy_{sid}_{rev}"
        def choose(slot=slot,sk=sk):
            slot["funding"]["strategy"]=ss[sk]
            # PIC and PAC share the same initial value: discard old widget
            # instances and drafts when switching between their editors.
            ss.funding_revisions[sid]=ss.funding_revisions.get(sid,0)+1
            for field in ("initial","payment","pic"):
                ss.numeric_drafts.pop(f"{field}_{sid}",None)
        fr=ss.funding_revisions.get(sid,0)
        st.radio("Tipo investimento",STRATEGIES,index=STRATEGIES.index(f["strategy"]),key=sk,
                 horizontal=True,on_change=choose,help="PAC: rate mensili con capitale iniziale facoltativo. PIC: un solo versamento iniziale.")
        euro=slot_mode(slot)=="Euro" and not preset
        if f["strategy"]=="PAC":
            numeric_field("Capitale iniziale portafoglio (€)" if not benchmark else "Capitale iniziale benchmark (€)",f["initial"],f"initial_{sid}_{rev}_{fr}","money",f,"initial",logical=f"initial_{sid}",slider_max=INITIAL_SLIDER_MAX)
            if not euro:
                numeric_field("Rata mensile portafoglio (€)" if not benchmark else "Rata mensile benchmark (€)",f["payment"],f"payment_{sid}_{rev}_{fr}","money",f,"payment",logical=f"payment_{sid}",slider_max=PAYMENT_SLIDER_MAX)
            else: st.caption("La rata mensile è determinata dalla somma degli importi degli strumenti.")
        elif not euro:
            numeric_field("Versamento unico (€)",f["initial"],f"pic_{sid}_{rev}_{fr}","money",f,"initial",logical=f"pic_{sid}",slider_max=INITIAL_SLIDER_MAX)
        else: st.caption("Il versamento unico è determinato dalla somma degli importi degli strumenti.")
    f=terms(slot,settings,False)
    st.caption(f"{f['strategy']} · Capitale iniziale: {fmt(f['initial'],'euro')} · Rata mensile: {fmt(f['payment'],'euro')}")
    return f

def mode_editor(slot):
    sid=slot["id"]
    key=f"allocation_{sid}_{rev}"
    def choose():
        picked=ss[key]
        # Single-select segmented controls can be deselected; keep the
        # canonical allocation mode rather than constructing an empty mode.
        if picked not in ALLOCATION_MODES or picked==slot_mode(slot):
            ss[key]=slot_mode(slot)
            return
        try:
            switch_mode(slot,picked,settings)
        except ValueError as exc:
            ss[key]=slot_mode(slot)
            ss.mode_editor_errors[sid]=str(exc)
        else:
            ss.mode_editor_errors.pop(sid,None)
            clear_inputs(slot)
            structural_change(rerun=False)
    st.segmented_control("Composizione",ALLOCATION_MODES,default=slot_mode(slot),selection_mode="single",
                         format_func=lambda mode:"%" if mode=="Percentuale" else "€",key=key,on_change=choose,
                         help="%: pesi percentuali. €: importi in euro per rata PAC o versamento PIC.")
    if sid in ss.mode_editor_errors:
        st.warning(f"Impossibile cambiare modalità: {ss.mode_editor_errors.pop(sid)}. Correggi gli importi e riprova.")
    if slot_mode(slot)=="Euro":
        f=terms(slot,settings,False)
        st.caption("Importi per il versamento unico (PIC)." if f["strategy"]=="PIC" else "Importi per ogni rata mensile (PAC). Il capitale iniziale segue gli stessi pesi.")
    else: st.caption("Pesi obiettivo; importi in euro mostrati al centesimo. Passando da euro a percentuale, i pesi si arrotondano al centesimo di percentuale.")

def allocation_values(slot):
    f=terms(slot,settings,False)
    base=target_budget(f)
    if slot_mode(slot)=="Euro":
        sync_weights(slot)
        return [i["amount"] for i in slot["items"]]
    ws=[i["weight"] for i in slot["items"]]
    if abs(sum(ws)-100)<.001:
        return [u/100 for u in apportion(cents(base),ws)]
    return [base*w/100 for w in ws]

def edit_allocation(slot,item,benchmark=False):
    sid,iid=slot["id"],item["id"]
    if slot_mode(slot)=="Euro":
        numeric_field("Importo benchmark (€)" if benchmark else "Importo (€)",item.get("amount",0.),f"amount_{iid}_{rev}","money",item,"amount",logical=f"alloc_{sid}_{iid}_eur")
    else:
        numeric_field("Peso benchmark (%)" if benchmark else "Peso (%)",item["weight"],f"weight_{iid}_{rev}","weight",item,"weight",logical=f"alloc_{sid}_{iid}_pct")

def allocation_summary(slot):
    sync_weights(slot)
    suffix="eur" if slot_mode(slot)=="Euro" else "pct"
    if any(f"alloc_{slot['id']}_{i['id']}_{suffix}" in ss.numeric_drafts for i in slot["items"]):
        st.caption("Correggi i campi indicati. La composizione conserva gli ultimi valori validi.")
        return
    if slot_mode(slot)=="Euro":
        total=amount_total(slot)
        st.write(f"**Totale importi: {fmt(total,'euro')}**")
        if total<=0 or total>MAX_EUR: st.warning("Somma importi non valida: deve essere positiva e nei limiti.")
        elif settings["budget_mode"]=="Comune":
            base=target_budget(terms(slot,settings,False))
            if abs(total-base)>.001:
                st.warning(f"Somma importi diversa dal budget comune ({fmt(base,'euro')}).")
                a,b=st.columns(2)
                if a.button("Adegua al budget comune",key=f"rescale_{slot['id']}_{rev}",disabled=base<=0):
                    distribute_euros(slot,base,[i["amount"] for i in slot["items"]])
                    clear_inputs(slot); structural_change()
                if b.button("Usa totale come budget comune",key=f"use_total_{slot['id']}_{rev}"):
                    k="initial" if settings["payment"]==0 else "payment"
                    settings[k]=total
                    ss.numeric_drafts.pop(f"common_{k}",None)
                    ss.common_input_revision+=1
                    structural_change()
            else: st.success("Importi validi")
        else: st.success("Importi validi")
    else:
        total=sum(x["weight"] for x in slot["items"])
        st.progress(min(max(total/100,0.),1.),text=f"Peso totale: {total:.2f}% / 100%")
        if slot["items"] and abs(total-100)<.001: st.success("Pesi validi")
        elif slot["items"]: st.warning(f"Da {'aggiungere' if total<100 else 'rimuovere'}: {abs(100-total):.2f}%")

def equalize_allocation(slot):
    if slot_mode(slot)=="Euro":
        distribute_euros(slot,target_budget(terms(slot,settings,False)),[1]*len(slot["items"]))
    else: equalize(slot)
    clear_inputs(slot)


def structural_change(rerun=True):
    ss.lab_revision+=1
    ss.search_target=None
    ss.pop("search_hit",None)
    ss.pop("listing_check",None)
    if rerun: st.rerun()

def set_count():
    workspace["count"]=ss[f"count_{rev}"]
    # A deliberate change of composition brings the editors back into view.
    ss.editor_compact=False
    ss.editor_epoch+=1
    if ss.search_target not in [s["id"] for s in workspace["slots"][:workspace["count"]]]+[s["id"] for s in workspace["benchmarks"]]:
        ss.search_target=None
        ss.pop("search_hit",None)

def save_setting(field,key):
    v=ss[key]
    settings[field]=v.isoformat() if isinstance(v,date) else v
    if field=="budget_mode" and v=="Indipendente" and ss.editor_compact:
        # The individual PAC/PIC fields live inside the portfolio cards.
        # Reopen them on this explicit mode change to make the new fields discoverable.
        ss.editor_compact=False
        ss.editor_epoch+=1

sr=ss.settings_revision

def date_setting(field,label,min_date):
    key=f"setting_{field}_{sr}"
    return st.date_input(label,date.fromisoformat(settings[field]),min_value=min_date,max_value=date.today(),
                         key=key,on_change=save_setting,args=(field,key))

def choice_setting(widget,field,label,options):
    key=f"setting_{field}_{sr}"
    return widget(label,options,index=options.index(settings[field]),key=key,on_change=save_setting,args=(field,key))

with st.sidebar:
    st.header("Dati e impostazioni avanzate")
    source=choice_setting(st.radio,"source","Fonte prezzi",SOURCES)
    upload=None
    if source=="CSV in EUR":
        upload=st.file_uploader("Prezzi adjusted (CSV)",type=["csv"],key=f"prices_{sr}",
                               help="Colonna Date (YYYY-MM-DD) e una colonna per ticker. Valori adjusted già in EUR.")
    st.divider()
    rf_input=numeric_field("Tasso privo di rischio annuo (%)",settings["risk_free_pct"],f"setting_rf_{sr}","risk_free",settings,"risk_free_pct",
                           logical="risk_free",help="Usato per Sharpe, Sortino e alpha.")
    risk_free=(settings["risk_free_pct"] if rf_input is None else rf_input)/100
    st.caption("Periodo, versamenti e ribilanciamento sono nel pannello Simulazione, sotto portafogli e benchmark.")
    st.divider()
    st.header("Visualizzazione")
    touch_ready=bool(touch_charts is not None and getattr(touch_charts,"SCHEMA",None)=="portfolio_lab_touch/v1" and touch_charts.available())
    if touch_ready:
        chart_mode=st.radio("Grafici temporali",["Touch","Plotly classico"],key="time_chart_mode",
                            help="Touch: trascina, pizzica e usa Tutto per ripristinare il periodo. Plotly classico mantiene il layout precedente.")
    else:
        chart_mode="Plotly classico"
        st.radio("Grafici temporali",["Plotly classico"],disabled=True,key="time_chart_fallback")
        st.caption("Modalità Touch non disponibile.")

st.subheader("Composizione")
st.selectbox("Numero di portafogli da confrontare",[1,2,3,4,5],index=workspace["count"]-1,key=f"count_{rev}",on_change=set_count)
st.caption("Configura solo le schede visibili. Riducendo il numero, le altre composizioni restano nella sessione ma non partecipano al backtest.")
with st.expander("Configurazioni e portafogli di esempio"):
    st.download_button("Scarica configurazione JSON",dump_config(workspace,registry,settings),
                       file_name="portfolio_lab_config.json",mime="application/json",key=f"config_download_{rev}")
    config_upload=st.file_uploader("Importa configurazione JSON",type=["json"],key=f"config_upload_{sr}")
    if st.button("Carica configurazione",disabled=config_upload is None,key=f"config_import_{sr}"):
        try:
            w,r,s=load_config(config_upload.getvalue())
            ss.lab_workspace=w; ss.instrument_registry=r; ss.lab_settings=s
            ss.settings_revision+=1
            ss.numeric_drafts={}
            ss.pop("run",None); ss.pop("json_export",None)
            ss.editor_compact=False
            ss.editor_epoch+=1
            structural_change()
        except (ValueError,TypeError) as exc: st.error(f"Importazione non riuscita: {exc}")
    st.caption("Il JSON configurazione include le cinque schede, anche quelle nascoste, benchmark attivi e salvati, e parametri PAC; non include prezzi né risultati. Per fonte CSV, ricarica il CSV dei prezzi dopo l'importazione. Gli input numerici non validi non vengono salvati (resta l’ultimo valore valido).")
    replace=st.checkbox("Confermo di sostituire le composizioni con gli esempi",key=f"example_confirm_{rev}")
    if st.button("Carica esempi A/B/C",disabled=not replace,key=f"examples_{rev}"):
        example=new_workspace(); example["count"]=3
        names=list(dict.fromkeys(x[0] for x in DEFAULT_ROWS))
        for slot,name in zip(example["slots"],names):
            slot["name"]=name
            slot["items"]=[new_item(t,w) for n,t,w in DEFAULT_ROWS if n==name]
        example["benchmarks"]=[model_slot("world")]
        example["saved_benchmarks"]=workspace["saved_benchmarks"]
        registry.update(default_registry())
        ss.lab_workspace=example
        ss.editor_compact=False
        ss.editor_epoch+=1
        ss.numeric_drafts={k:v for k,v in ss.numeric_drafts.items() if k.startswith("common_") or k=="risk_free"}
        structural_change()

def open_search(target):
    ss.search_target=target if ss.search_target!=target else None
    ss.search_epoch=uuid4().hex
    ss.pop("search_hit",None); ss.pop("listing_check",None)

def register_item(item,user_confirmed):
    record=registry_record(item,user_confirmed)
    existing=registry.get(record["ticker"])
    if existing:
        if existing.get("isin") and record.get("isin") and existing["isin"]!=record["isin"]:
            raise ValueError("Il ticker è già associato a un ISIN diverso.")
        if item_kind(existing)!=item_kind(record): raise ValueError("Tipo di strumento in conflitto con il catalogo.")
        if not record.get("isin") or existing.get("confirmed"): record=existing
    return record

def candidate_label(item):
    return " · ".join([item["ticker"],item.get("isin") or "ISIN n/d",item.get("exchange") or "borsa da verificare",
                        item.get("currency") or "valuta da verificare",item.get("name") or item["ticker"]])

def render_search(target,slot,is_benchmark=False):
    if ss.search_target!=target: return
    epoch=ss.search_epoch
    with st.container(border=True):
        st.markdown("**Cerca uno strumento**")
        starters={r["isin"]:r for r in starter_rows()}
        starter_key=f"starter_{epoch}"
        query_key=f"query_{epoch}"

        def select_starter():
            picked=ss[starter_key]
            ss[query_key]=""
            ss.pop("search_hit",None)
            ss.pop("listing_check",None)
            if picked:
                # A starter is already an identified ISIN/listing. Reuse
                # the ordinary candidate/validation/add path, without I/O.
                ss.search_hit={"query":"","items":[dict(starters[picked])],"notes":[],
                               "isin":picked,"id":uuid4().hex,"origin":"catalogo"}

        def change_query():
            # Typing a new query must not leave the previous ETF addable.
            ss[starter_key]=""
            ss.pop("search_hit",None)
            ss.pop("listing_check",None)

        picked=st.selectbox("ETF di esempio",[""]+list(starters),
                            format_func=lambda i:f"{starters[i]['ticker']} · {starters[i]['name']}" if i else "Scegli un ETF già catalogato",
                            key=starter_key,on_change=select_starter)
        if picked:
            st.caption("Quotazione già catalogata: scegli il peso o l'importo e aggiungila direttamente.")
            def back_to_search():
                ss[starter_key]=""
                ss[query_key]=""
                ss.pop("search_hit",None)
                ss.pop("listing_check",None)
            st.button("Cerca invece per ISIN, nome o ticker",key=f"other_{epoch}",on_click=back_to_search)
            query=""
            # Upgrade an already open search dialog, or restore a missing hit,
            # without accidentally reusing another selection's result.
            hit=ss.get("search_hit")
            if not hit or hit.get("origin")!="catalogo" or hit.get("isin")!=picked:
                ss.search_hit={"query":"","items":[dict(starters[picked])],"notes":[],
                               "isin":picked,"id":uuid4().hex,"origin":"catalogo"}
        else:
            st.caption("Per altri strumenti o quotazioni, cerca per ISIN, nome, ticker o URL justETF.")
            query=st.text_input("ISIN, nome, ticker o URL justETF",placeholder="Es. IE00B4L5Y983, AAPL o MSCI World",
                                key=query_key,max_chars=300,on_change=change_query)
            st.link_button("Catalogo justETF",JUSTETF_SCREENER)
            if st.button("Cerca strumento",disabled=not query.strip(),type="primary",key=f"search_{epoch}"):
                ss.pop("search_hit",None)
                try:
                    with st.spinner("Ricerca delle quotazioni..."):
                        candidates,notes,isin=lookup(query.strip())
                        # The verified static catalog supplements live discovery.
                        mode,q=parse_query(query.strip())
                        local=[r for r in INSTRUMENTS.values() if (r["isin"]==q if mode=="isin" else all(term in f"{r['name']} {r['ticker']} {r['isin']}".casefold() for term in q.casefold().split()))]
                        merged={r["ticker"]:r for r in candidates}
                        for r in local:
                            older=merged.get(r["ticker"])
                            if older and older.get("isin") and older["isin"]!=r["isin"]:
                                notes.append(f"{r['ticker']}: conflitto tra catalogo locale e ricerca esterna. Verifica prima di utilizzare la quotazione.")
                                merged[r["ticker"]]={**r,"confirmed":False,"identity_status":"Conflitto tra fonti: conferma necessaria"}
                            else:
                                merged[r["ticker"]]=r
                        candidates=list(merged.values())
                    ss.search_hit={"query":query.strip(),"items":candidates,"notes":notes,"isin":isin,"id":uuid4().hex}
                except Exception as exc: st.error(f"Ricerca non completata: {exc}")
        hit=ss.get("search_hit")
        if hit and hit["query"]!=query.strip(): hit=None
        if not (hit and hit.get("origin")=="catalogo"):
            with st.popover("Inserimento manuale del ticker",use_container_width=True):
                st.caption("Usa solo ticker della quotazione desiderata. L'identità inserita manualmente non è verificata dal provider.")
                manual_isin=st.text_input("ISIN (facoltativo)",value=hit["isin"] if hit else "",key=f"manual_isin_{epoch}_{hit['id'] if hit else 'new'}",max_chars=12)
                mt=st.text_input("Ticker Yahoo",key=f"manual_ticker_{epoch}",placeholder="SWDA.MI o AAPL")
                kinds=["ETP","STOCK"]+(["INDEX"] if is_benchmark else [])
                kind=st.selectbox("Tipo",kinds,format_func=lambda x:{"ETP":"ETF / ETC / ETN","STOCK":"Azione","INDEX":"Indice (solo benchmark)"}[x],key=f"manual_kind_{epoch}")
                if st.button("Aggiungi candidato manuale",disabled=not mt.strip(),key=f"manual_add_{epoch}"):
                    try:
                        candidate=manual_listing(manual_isin,mt,kind)
                        if hit is None: hit={"query":query.strip(),"items":[],"notes":[],"isin":manual_isin.strip().upper(),"id":uuid4().hex}
                        if candidate["ticker"] not in [r["ticker"] for r in hit["items"]]:
                            hit["items"].append(candidate)
                        ss.search_hit=hit
                        st.rerun()
                    except ValueError as exc: st.error(str(exc))
        if not hit: return
        for note in hit["notes"]: st.warning(note)
        candidates=[r for r in hit["items"] if item_kind(r) in ({"ETP","STOCK","INDEX"} if is_benchmark else {"ETP","STOCK"})]
        if not candidates:
            st.info("Nessuna quotazione supportata trovata. Verifica l'ISIN o inserisci manualmente il ticker. Le obbligazioni singole non sono supportate.")
            return
        if hit.get("origin")=="catalogo":
            chosen=candidates[0]
            st.markdown(f"**{chosen['name']}**")
            st.caption(" · ".join([chosen["ticker"],chosen["isin"],chosen["exchange"],chosen["currency"]]))
        else:
            chosen=st.selectbox("Seleziona quotazione",candidates,format_func=candidate_label,key=f"listing_{hit['id']}")
        st.caption(f"{chosen.get('identity_source','')} · {chosen.get('identity_status','')}")
        if chosen.get("justetf_url"): st.link_button("Apri scheda justETF",chosen["justetf_url"])
        checked_key=(hit["id"],chosen["ticker"],str(start),str(end))
        if source=="Yahoo Finance" and st.button("Verifica disponibilità dello storico",key=f"check_{hit['id']}_{chosen['ticker']}"):
            try:
                with st.spinner("Controllo storico..."):
                    series,meta=load_yahoo((chosen["ticker"],),start,end)
                    prices,_,_=align_monthly(series,start,end)
                    actual=meta[chosen["ticker"]].get("instrument_type")
                    if actual: validate_instrument({"type":actual},is_benchmark)
                ss.listing_check={"key":checked_key,"ok":True,"message":f"{prices.index[0]:%d/%m/%Y} – {prices.index[-1]:%d/%m/%Y} · {len(prices)} chiusure mensili"}
            except Exception as exc: ss.listing_check={"key":checked_key,"ok":False,"message":str(exc)}
        check=ss.get("listing_check")
        failed=False
        if source=="Yahoo Finance" and check and check["key"]==checked_key:
            failed=not check["ok"]
            (st.warning if failed else st.success)(check["message"])
        verify=bool(chosen.get("isin") and not chosen.get("confirmed"))
        confirmed=st.checkbox("Confermo la corrispondenza tra ISIN e quotazione.",key=f"confirm_{hit['id']}_{chosen['ticker']}") if verify else False
        if not chosen.get("isin"): st.caption("ISIN non disponibile: verrà usato il ticker selezionato.")
        euros=slot_mode(slot)=="Euro"
        if euros:
            remaining=max(0.,target_budget(terms(slot,settings,False))-amount_total(slot))
            v=numeric_field("Importo da assegnare (€)",min(remaining,MAX_EUR),f"add_amount_{hit['id']}","money",blocking=False)
        else:
            remaining=max(0.,100.-sum(x["weight"] for x in slot["items"]))
            v=numeric_field("Peso da assegnare (%)",remaining,f"add_weight_{hit['id']}","weight",blocking=False)
        if st.button("Aggiungi al benchmark" if is_benchmark else "Aggiungi al portafoglio",
                     type="primary",disabled=v is None or failed or (verify and not confirmed),key=f"add_{hit['id']}"):
            try:
                record=register_item(chosen,confirmed)
                validate_instrument(record,is_benchmark)
                add_item(slot,record,0. if euros else v,registry,is_benchmark)
                if euros:
                    slot["items"][-1]["amount"]=v
                    sync_weights(slot)
                registry[record["ticker"]]=record
                structural_change()
            except ValueError as exc: st.error(str(exc))
        st.caption("La ricerca combina catalogo iniziale, OpenFIGI e Yahoo Finance. justETF si apre tramite i link: non è un feed completo o un'integrazione diretta.")

def edit_name(slot,key): slot["name"]=ss[key]


def editor_panel(label,sid):
    # A key lets newer Streamlit releases preserve the user's open state
    # through renames and edits, then discard it on the next successful run.
    # Older supported releases use the keyed parent container as a fallback.
    kwargs={"key":f"editor_{ss.editor_epoch}_{sid}"} if EXPANDER_HAS_KEY else {}
    return st.expander(label,expanded=not ss.editor_compact,**kwargs)

# Reserve the containers in visual reading order, but evaluate the simulation
# fields before the portfolio editors: the latter use the active budget/date
# values for allocation conversions, estimates, coverage warnings and searches.
composition_container=st.container(key=f"configuration_editors_{ss.editor_epoch}")
with st.container(key=f"simulation_settings_{ss.editor_epoch}"):
    with editor_panel("Simulazione · Periodo e versamenti", "simulation"):
        start=date_setting("start","Data iniziale",date(1990,1,1))
        end=date_setting("end","Data finale",date(1990,1,2))
        budget_mode=choice_setting(st.radio,"budget_mode","Budget dei confronti",BUDGET_MODES)
        if budget_mode=="Indipendente":
            st.info("Imposta PAC o PIC e i relativi versamenti nelle schede dei singoli portafogli e benchmark. Gli importi qui sotto sono soltanto i valori di riferimento per le nuove schede.")
        initial=numeric_field("Capitale iniziale (€)",settings["initial"],f"setting_initial_{sr}_{ss.common_input_revision}","money",settings,"initial",logical="common_initial",slider_max=INITIAL_SLIDER_MAX)
        payment=numeric_field("Rata mensile (€)",settings["payment"],f"setting_payment_{sr}_{ss.common_input_revision}","money",settings,"payment",logical="common_payment",slider_max=PAYMENT_SLIDER_MAX)
        # Keep the last valid value for previews; invalid text is separately blocking.
        initial=settings["initial"] if initial is None else initial
        payment=settings["payment"] if payment is None else payment
        rebalance=choice_setting(st.selectbox,"rebalance","Ribilanciamento",REBALANCES)
        st.caption("Si usano mesi conclusi e date di quotazione comuni. Prima rata inclusa nel mese d'ingresso. In budget comune, rata zero = PIC.")
    if ss.editor_compact:
        st.caption(f"{start:%d/%m/%Y} – {end:%d/%m/%Y} · Ribilanciamento: {rebalance}")
        if budget_mode=="Comune":
            st.caption(f"{'PIC' if payment==0 else 'PAC'} · Capitale iniziale: {fmt(initial,'euro')} · Rata mensile: {fmt(payment,'euro')}")
        else:
            st.caption("Budget indipendente · Versamenti specifici nelle schede dei portafogli e benchmark.")
    st.caption(f"Fonte prezzi: {source} (impostazioni nella barra laterale).")
    if source=="CSV in EUR" and upload is None:
        st.warning("Per eseguire il backtest, carica il CSV dei prezzi nella barra laterale.")
    if rf_input is None:
        st.warning("Correggi il tasso privo di rischio nelle impostazioni avanzate della barra laterale.")

with composition_container:
    for idx,slot in enumerate(workspace["slots"][:workspace["count"]]):
        sid=slot["id"]
        title=f"Portafoglio {idx+1} · {slot['name']} · {len(slot['items'])} strumenti"
        with editor_panel(title,sid):
            nk=f"name_{sid}_{rev}"
            st.text_input("Nome portafoglio",slot["name"],key=nk,max_chars=80,on_change=edit_name,args=(slot,nk))
            mode_editor(slot)
            cash_editor(slot)
            values=allocation_values(slot)
            if not slot["items"]: st.caption("Nessuno strumento. Aggiungi un ETF, ETC, ETN o un'azione.")
            for ix,item in enumerate(slot["items"]):
                t=item["ticker"]; record=registry[t]; iid=item["id"]
                c1,c2,c3=st.columns([5,2,1])
                with c1:
                    st.markdown("**"+record.get("name",t).replace("*","\\*")+"**")
                    st.caption(f"{t} · {record.get('isin') or 'ISIN n/d'} · {record.get('exchange') or 'borsa n/d'}")
                    if record.get("isin") and not record.get("confirmed"): st.caption("Identità importata/dichiarata, non riconvalidata.")
                with c2:
                    edit_allocation(slot,item)
                    st.caption(f"Peso: {item['weight']:.4f}%" if slot_mode(slot)=="Euro" else f"Importo: {fmt(values[ix],'euro')}")
                with c3:
                    if st.button("✕",help=f"Rimuovi {t}",key=f"remove_{iid}_{rev}"):
                        slot["items"].remove(item); sync_weights(slot); structural_change()
                st.divider()
            allocation_summary(slot)
            actions=st.columns([2,1,1])
            actions[0].button("Aggiungi strumento",key=f"open_{sid}_{rev}",on_click=open_search,args=(sid,),use_container_width=True)
            if actions[1].button("Equipondera",disabled=not slot["items"],key=f"equal_{sid}_{rev}",use_container_width=True):
                try: equalize_allocation(slot); structural_change()
                except ValueError as exc: st.warning(str(exc))
            if actions[2].button("Duplica",disabled=not slot["items"],key=f"duplicate_{sid}_{rev}",use_container_width=True):
                try: duplicate(workspace,sid); structural_change()
                except ValueError as exc: st.warning(str(exc))
            render_search(sid,slot)

    active=workspace["benchmarks"]; saved=workspace["saved_benchmarks"]
    benchmark_title="Benchmark · "+(" / ".join(slot["name"] for slot in active) if active else "Nessuno attivo")
    with editor_panel(benchmark_title,"benchmarks"):
        if ss.get("benchmark_saved_message"): st.success(ss.pop("benchmark_saved_message"))
        st.caption(f"{len(active)} / {MAX_BENCHMARKS} benchmark attivi. Facoltativi: stesso periodo e regola di ribilanciamento; flussi comuni o individuali.")
        if active:
            st.markdown("#### Benchmark attivi")
        else:
            st.caption("Nessun benchmark selezionato.")
        for slot in active:
            sid=slot["id"]; preset=slot.get("model_id")
            with st.container(border=True):
                if preset:
                    st.markdown("#### "+slot["name"])
                    m=MODELS[preset]
                    st.caption(f"{m['category']} · {m['model_type']}")
                    if m["notes"]: st.caption(m["notes"])
                    st.link_button("Fonte",m["source_url"])
                else:
                    nk=f"benchmark_name_{sid}_{rev}"
                    st.text_input("Nome benchmark",slot["name"],key=nk,max_chars=80,on_change=edit_name,args=(slot,nk))
                    if slot.get("derived_from"): st.caption("Derivato da "+MODELS[slot["derived_from"]]["name"]+" · composizione modificabile")
                if not preset: mode_editor(slot)
                cash_editor(slot,preset,True)
                values=allocation_values(slot)
                for ix,item in enumerate(slot["items"]):
                    r=registry[item["ticker"]]; iid=item["id"]
                    if preset:
                        st.write(f"**{item['weight']:g}%** · {fmt(values[ix],'euro')} · {r['name']} · {r['isin']} · {item['ticker']}")
                    else:
                        a,b,c=st.columns([5,2,1])
                        a.write(r["name"]); a.caption(f"{r.get('isin') or 'ISIN n/d'} · {item['ticker']}")
                        with b:
                            edit_allocation(slot,item,True)
                            st.caption(f"Peso: {item['weight']:.4f}%" if slot_mode(slot)=="Euro" else f"Importo: {fmt(values[ix],'euro')}")
                        if c.button("✕",help=f"Rimuovi {item['ticker']}",key=f"bench_rem_{iid}_{rev}"):
                            slot["items"].remove(item); sync_weights(slot); structural_change()
                if not preset:
                    allocation_summary(slot)
                    a,b,c=st.columns([2,1,1])
                    a.button("Aggiungi strumento al benchmark",key=f"bench_open_{sid}_{rev}",on_click=open_search,args=(sid,))
                    if b.button("Equipondera benchmark",disabled=not slot["items"],key=f"bench_eq_{sid}_{rev}"):
                        try: equalize_allocation(slot); structural_change()
                        except ValueError as exc: st.warning(str(exc))
                    if c.button("Salva / aggiorna",key=f"bench_save_{sid}_{rev}",disabled=not slot["items"]):
                        try:
                            from portfolio_state import _materialize_slots
                            _materialize_slots([slot],registry,True)
                            if any(k.startswith(f"alloc_{sid}_") for k in ss.numeric_drafts): raise ValueError("Correggi prima gli importi/pesi non validi.")
                            old=next((x for x in saved if x["name"].strip().casefold()==slot["name"].strip().casefold()),None)
                            if old is None and len(saved)>=MAX_SAVED: raise ValueError("Massimo 50 benchmark salvati.")
                            if old: saved.remove(old)
                            template=custom_slot(slot["name"].strip(),slot["items"],slot.get("derived_from"))
                            for i,u in zip(template["items"],apportion(10000,[x["weight"] for x in slot["items"]])): i["weight"]=u/100
                            saved.append(template)
                            ss.benchmark_saved_message="Salvato nella sessione. Scarica il JSON configurazione per conservarlo."
                            structural_change()
                        except ValueError as exc: st.error(str(exc))
                    render_search(sid,slot,True)
                a,b=st.columns(2)
                if a.button("Duplica come personalizzato",key=f"bench_dup_{sid}_{rev}",disabled=len(active)>=MAX_BENCHMARKS):
                    cloned=clone_custom(slot,active); copy_options(slot,cloned)
                    active.append(cloned); structural_change()
                if b.button("Rimuovi benchmark",key=f"bench_del_{sid}_{rev}"):
                    active.remove(slot); structural_change()
                if source=="Yahoo Finance":
                    dates=[registry[i["ticker"]].get("history_first") for i in slot["items"] if i["weight"]>0]
                    if dates and all(dates):
                        earliest=max(dates)
                        st.caption(f"Prima data osservata dal 2017 (quotazione più recente): {earliest}. Copertura effettiva verificata durante il backtest.")
                        if str(start)<earliest and earliest>"2017-01-03": st.warning("Lo storico selezionato può accorciare il periodo comune.")
                if any(registry[i["ticker"]].get("structure")=="USA" for i in slot["items"]): st.caption("Contiene ETF USA non UCITS, usati per analisi storica.")
        st.divider()
        st.markdown("#### Aggiungi un benchmark")
        st.caption("I modelli del catalogo entrano nel confronto solo dopo aver premuto Aggiungi benchmark.")
        category=st.radio("Origine benchmark",CATEGORIES,horizontal=True,key="benchmark_category")
        if category!="Personalizzati":
            models=[m for m in MODELS.values() if m["category"]==category]
            mid=st.selectbox("Scegli un modello",[m["id"] for m in models],format_func=lambda x:MODELS[x]["name"],index=None,placeholder="Scegli un modello da aggiungere",key=f"benchmark_model_{rev}_{ss.editor_epoch}_{category}")
            if mid is not None:
                m=MODELS[mid]
                st.write(m["description"])
                st.caption(m["model_type"])
                if m.get("test_coverage"): st.caption("Test isolato reale: "+m["test_coverage"]["first"]+" → "+m["test_coverage"]["last"]+" (EUR, verifica del 29/12/2026).")
                if m["notes"]: st.info(m["notes"])
                st.link_button("Fonte del modello",m["source_url"])
                rows=[{"Strumento":INSTRUMENTS[t]["name"],"ISIN":INSTRUMENTS[t]["isin"],"Ticker":t,"Peso %":w,"Struttura":INSTRUMENTS[t]["structure"],"Prima data dal 2017":INSTRUMENTS[t].get("history_first","Da verificare")} for t,w in m["weights"].items()]
                st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
                if any(INSTRUMENTS[t]["structure"]=="USA" for t in m["weights"]): st.caption("ETF quotati USA non UCITS: proxy per il backtest, non garanzia di acquistabilità in UE.")
                if st.button("Aggiungi benchmark",type="primary",disabled=len(active)>=MAX_BENCHMARKS or any(s.get("model_id")==mid or s["name"].casefold()==m["name"].casefold() for s in active),key=f"add_model_{rev}"):
                    active.append(model_slot(mid)); structural_change()
            else:
                st.button("Aggiungi benchmark",type="primary",disabled=True,key=f"add_model_{rev}")
        else:
            if st.button("Nuovo benchmark personalizzato",disabled=len(active)>=MAX_BENCHMARKS,key=f"add_custom_{rev}"):
                active.append(custom_slot(unique_name("Benchmark personalizzato",active))); structural_change()
            if saved:
                saved_id=st.selectbox("Benchmark salvati",[s["id"] for s in saved],format_func=lambda i:next(s["name"] for s in saved if s["id"]==i),key=f"saved_select_{rev}")
                sel=next(s for s in saved if s["id"]==saved_id)
                a,b=st.columns(2)
                if a.button("Carica benchmark salvato",disabled=len(active)>=MAX_BENCHMARKS,key=f"load_saved_{rev}"):
                    active.append(custom_slot(unique_name(sel["name"],active),sel["items"],sel.get("derived_from"))); structural_change()
                if b.button("Elimina da salvati",key=f"delete_saved_{rev}"):
                    saved.remove(sel); structural_change()
            st.caption("I modelli salvati contengono i pesi (arrotondati al centesimo di percentuale), non i versamenti; restano nella sessione. Scarica il JSON configurazione per riutilizzarli dopo aver chiuso l'app.")

try:
    portfolios=materialize(workspace,registry)
    benchmark_weights=materialize_benchmarks(workspace,registry)
    if {n.casefold() for n in portfolios}&{f"benchmark · {n}".casefold() for n in benchmark_weights}:
        raise ValueError("Nome portafoglio in conflitto con un'etichetta benchmark; rinominalo.")
    funding=funding_maps(workspace,settings)
    valid=True
except ValueError as exc:
    portfolios={}; benchmark_weights={}; funding={"portfolios":{},"benchmarks":{}}; valid=False
    st.warning(str(exc))
selected_tickers=sorted({t for w in [*portfolios.values(),*benchmark_weights.values()] for t in w})
identities={t:registry[t] for t in selected_tickers}
if end<=start:
    st.warning("Data finale deve essere successiva alla data iniziale.")
    valid=False
if any(item_kind(registry[t])=="INDEX" for w in benchmark_weights.values() for t in w):
    st.caption("Un indice non è direttamente investibile; il suo rendimento può non includere dividendi.")
if numeric_errors:
    st.warning("Correggi i campi numerici indicati prima di eseguire il backtest. Nessun valore non valido è stato applicato.")
    valid=False
if valid:
    st.success(f"{len(portfolios)} portafogli validi · {len(benchmark_weights)} benchmark validi")
    schedules={(f["initial"],f["payment"]) for group in funding.values() for f in group.values()}
    if len(schedules)>1: st.info("Flussi diversi: confronta i rendimenti percentuali e consulta separatamente i versamenti. Il capitale finale non è una misura omogenea di performance.")
definitions={s["name"].strip():{**provenance(s),"weights_percent":{x["ticker"]:x["weight"] for x in s["items"]}} for s in workspace["benchmarks"]}
params={"requested_start":str(start),"requested_end":str(end),"initial":initial if settings["budget_mode"]=="Comune" else None,"monthly_payment":payment if settings["budget_mode"]=="Comune" else None,
        "reference_defaults":{"initial":initial,"payment":payment},
        "rebalance":rebalance,"risk_free":risk_free,"currency":"EUR","price_source":source,"benchmark_definitions":definitions,"app_version":APP_VERSION,
        "budget_mode":settings["budget_mode"],"funding":funding}
import hashlib
config_sig=repr((portfolios,benchmark_weights,params,identities,hashlib.sha256(upload.getvalue()).hexdigest() if upload else None))
# Never render an earlier calculation after the input configuration changes.
# Also invalidate sessions migrated from v2.0.0 (they have no per-run ID).
previous_run=st.session_state.get("run")
if previous_run and (not valid or previous_run.get("sig")!=config_sig or not previous_run.get("run_id") or "comparison_rows" not in previous_run):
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
            for t,m in meta.items():
                actual=m.get("instrument_type")
                if actual:
                    validate_instrument({"type":actual},not any(t in w for w in portfolios.values()))
                    if item_kind({"type":actual})!=item_kind(identities[t]):
                        raise ValueError(f"{t}: tipo dichiarato diverso da quello restituito da Yahoo. Correggi la selezione.")
            # Attach identity provenance without replacing Yahoo's actual
            # price currency/name metadata. Exports retain ISIN and listing.
            meta={t:{**m,"isin":identities[t].get("isin") or None,
                     "identity_source":identities[t].get("identity_source") or "Ticker inserito manualmente",
                     "identity_status":identities[t].get("identity_status") or "ISIN non disponibile",
                     "instrument_kind":item_kind(identities[t]),
                     "justetf_url":identities[t].get("justetf_url") or None,
                     "structure":identities[t].get("structure"),"source_url":identities[t].get("source_url")}
                  for t,m in meta.items()}
            prices,coverage,warnings=align_monthly(series,start,end)
            if source=="CSV in EUR": warnings.append("CSV: valuta e rettifiche sono dichiarate dall'utente, non verificate.")
            if any(x.get("currency_conversion") not in (None,"none (EUR)") for x in meta.values()):
                warnings.append("Cambio EUR storico applicato alle date comuni; valuta di quotazione diversa dal rischio valutario dei sottostanti.")
            results={n:simulate(prices,w,funding["portfolios"][n]["initial"],funding["portfolios"][n]["payment"],rebalance,risk_free) for n,w in portfolios.items()}
            benches={n:simulate(prices,w,funding["benchmarks"][n]["initial"],funding["benchmarks"][n]["payment"],rebalance,risk_free) for n,w in benchmark_weights.items()}
            if len(schedules)>1: warnings.append("Flussi diversi (importi e/o distribuzione temporale): il capitale finale e il guadagno non sono confronti omogenei di rendimento. Il TWR neutralizza i flussi contabili ma i nuovi acquisti modificano i pesi se questi divergono.")
            if any(identities[t].get("structure")=="USA" for t in selected_tickers): warnings.append("ETF USA non UCITS: proxy di simulazione; non garanzia di acquistabilità UE. Tutti i risultati sono convertiti in EUR.")
            rows=validate_comparison_rows(comparisons(results,benches,risk_free),results,benches)
            st.session_state.run={"results":results,"benchmarks":benches,"prices":prices,"comparison_rows":rows,
                                  "metadata":meta,"coverage":coverage,"warnings":warnings,"params":params,"sig":config_sig,"run_id":uuid4().hex}
    except Exception as e:
        st.error(f"Backtest non completato: {e}")
    else:
        # Remount only the editors, closed, after a successfully stored run.
        # Widget values and the result/export lifecycle are not reset.
        ss.editor_compact=True
        ss.editor_epoch+=1
        ss.search_target=None
        ss.pop("search_hit",None)
        ss.pop("listing_check",None)
        st.rerun()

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
    figure.update_layout(uirevision=key,template="plotly_dark",paper_bgcolor="#0D1420",plot_bgcolor="#0D1420",font=dict(color="#E8EFF8"))
    st.plotly_chart(figure,use_container_width=True,key=key,theme=None)

def render_time_plot(figure,name):
    if chart_mode=="Touch" and touch_ready:
        try:
            touch_charts.show(figure,name,result_key("touch_"+name))
            return
        except (ValueError,OSError) as exc:
            st.warning(f"Grafico Touch non disponibile: {exc} Visualizzo Plotly.")
    render_plot(figure,name)

def render_table(frame,name,**kwargs):
    st.dataframe(frame,use_container_width=True,key=result_key(name),**kwargs)
results=run["results"]; benches=run["benchmarks"]; prices=run["prices"]
meta=run["metadata"]; coverage=run["coverage"]; warnings=run["warnings"]; params=run["params"]; rf=params["risk_free"]
with st.container(key=result_key("results")):
    report=recap_many(results,benches,rf)
    st.divider()
    st.subheader("Risultati")
    if not touch_ready:
        st.warning("Componente Touch non disponibile. Carica touch_charts.py e l'intera cartella touch_chart_frontend su GitHub; i risultati restano consultabili con Plotly.")
    st.caption(f"Periodo effettivo comune: {prices.index[0]:%d/%m/%Y} – {prices.index[-1]:%d/%m/%Y} · {len(prices)-1} rendimenti mensili · {params['price_source']}")
    for warning in warnings: st.warning(warning)
    with st.container(key="result_navigation"):
        tabs=st.tabs(["Sintesi","Analisi dettagliata","Diversificazione","Robustezza","Dati ed export"])
    with tabs[0]:
        summary_series={**results,**{f"Benchmark · {n}":r for n,r in benches.items()}}
        summary_name=st.selectbox("Serie da riepilogare",list(summary_series),key=result_key("summary_selection")) if len(summary_series)>1 else next(iter(summary_series))
        render_summary_cards(summary_series[summary_name].metrics)
        st.markdown("#### Evoluzione del capitale PAC / PIC")
        f=chart(results,"value","EUR",benchmarks=benches)
        # Group identical contribution paths. Every unequal schedule has its own dotted line.
        groups={}
        for i,(n,r) in enumerate(list(results.items())+[(f"Benchmark · {bn}",br) for bn,br in benches.items()]):
            key=tuple(r.path.contributed)
            if key not in groups: groups[key]=[n,r,i]
        for n,r,i in groups.values():
            color=COLORS[i] if i<len(results) else BENCH_COLORS[i-len(results)]
            f.add_scatter(x=r.path.index,y=r.path.contributed,mode="lines",
                          name="Capitale versato" if len(groups)==1 else f"Versato · {n}",
                          line=dict(color="#999999" if len(groups)==1 else color,dash="dot"))
        render_time_plot(f,"capital_pac")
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
        st.markdown("#### Flussi simulati")
        flowrows=[]
        all_series_for_rank=[*results.values(),*benches.values()]
        comparable_cashflows=all(r.path.deposit.equals(all_series_for_rank[0].path.deposit) for r in all_series_for_rank)
        for role,series in (("portfolios",results),("benchmarks",benches)):
            for n,r in series.items():
                f=params["funding"][role][n]
                flowrows.append({"Serie":n if role=="portfolios" else f"Benchmark · {n}","Tipo":f["strategy"],
                                 "Capitale iniziale":f["initial"],"Rata mensile":f["payment"],
                                 "Totale versato":r.metrics["contributed"],"Guadagno":r.metrics["profit"]})
        flow_numeric=pd.DataFrame(flowrows)
        flow_display=flow_numeric.copy()
        for col in ("Capitale iniziale","Rata mensile","Totale versato","Guadagno"):
            flow_display[col]=flow_numeric[col].map(lambda v:fmt(v,"euro"))
        render_table(ranked_table(flow_display,flow_numeric,{"Guadagno":"max"} if comparable_cashflows else {}),"funding",hide_index=True)
    with tabs[1]:
        st.markdown("#### Metriche")
        st.caption(RANK_LEGEND)
        all_metrics={n:r.metrics for n,r in results.items()}
        all_metrics.update({f"Benchmark · {n}":r.metrics for n,r in benches.items()})
        directions={METRICS[k][0]:direction for k,direction in METRIC_DIRECTIONS.items()}
        if comparable_cashflows:
            directions.update({"Capitale finale":"max","Guadagno":"max"})
        numbers=metric_numbers(all_metrics,METRICS)
        recovery_label=METRICS["longest_completed_recovery_months"][0]
        # Zero records no completed recovery, not a measured zero-duration one.
        recovery_groups=["completed" if v>0 else None for v in numbers[recovery_label]]
        render_table(ranked_table(metric_table(all_metrics,METRICS),numbers,directions,{recovery_label:recovery_groups}),"metrics")
        st.caption("CAGR e drawdown su indice TWR al netto dei flussi contabili; XIRR considera importi e date dei flussi effettivi. Capitale e guadagno si evidenziano solo con flussi identici; importi versati, conteggi e recuperi non conclusi non ricevono una classifica di durata conclusa.")
        render_details("Sintesi","Metriche")
        if benches:
            st.markdown("#### Confronto con benchmark")
            rows=run["comparison_rows"]
            df=pd.DataFrame([{"Portafoglio":row["Portafoglio"],"Benchmark":row["Benchmark"],"Flussi identici":"Sì" if row["same_cashflows"] else "No",**{label:fmt(row[k],kind) for k,(label,kind) in REL.items()}} for row in rows])
            relative_numeric=pd.DataFrame([{label:row[k] for k,(label,_) in REL.items()} for row in rows])
            relative_directions={REL[k][0]:v for k,v in REL_DIRECTIONS.items()}
            # Compare portfolios against the SAME benchmark, not unlike models.
            # Monetary differences only among rows with identical cashflows.
            relative_groups={REL[k][0]:[row["Benchmark"] if (k not in {"final_value_difference","profit_difference"} or row["same_cashflows"]) else None for row in rows] for k in REL_DIRECTIONS}
            render_table(ranked_table(df,relative_numeric,relative_directions,relative_groups),"benchmark_metrics",hide_index=True)
            st.caption("Colori per confronto con lo stesso benchmark. Beta, tracking error e differenze di versato restano neutri: il loro minimo o massimo non indica da solo una performance migliore.")
            render_details("Confronto con benchmark")
            with st.expander("Recap dei benchmark"):
                for n,item in report["benchmarks"].items():
                    st.markdown("**"+n+"**")
                    for kind in ("pro","contro","note"):
                        for t in item[kind]: st.write(f"{kind.capitalize()}: {t}")
        st.markdown("#### Indice TWR (base 100)")
        render_time_plot(chart(results,"index","Indice",benchmarks=benches),"twr_index")
        st.markdown("#### Drawdown (chiusure mensili)")
        render_time_plot(chart(results,"drawdown","%",100,benches,True),"drawdown")
        st.markdown("#### Rendimenti mensili")
        render_time_plot(chart(results,"twr","%",100,benches,True),"monthly_returns")
        st.markdown("#### Rendimento / volatilità")
        fig=go.Figure()
        for i,(n,r) in enumerate(results.items()):
            fig.add_scatter(x=[r.metrics["volatility"]*100],y=[r.metrics["cagr"]*100],name=n,
                mode="markers",marker=dict(size=14,color=COLORS[i%len(COLORS)],symbol="diamond" if n in report["pareto"] else "circle"))
        for i,(n,r) in enumerate(benches.items()):
            fig.add_scatter(x=[r.metrics["volatility"]*100],y=[r.metrics["cagr"]*100],name=f"Benchmark · {n}",
                            mode="markers",marker=dict(size=13,symbol="x",color=BENCH_COLORS[i]))
        front=sorted([results[n].metrics for n in report["pareto"]],key=lambda m:m["volatility"])
        if len(front)>1:
            fig.add_scatter(x=[m["volatility"]*100 for m in front],y=[m["cagr"]*100 for m in front],
                            mode="lines",name="Non dominati (guida)",line=dict(dash="dot",color="#888888"))
        fig.update_layout(xaxis_title="Volatilità annua (%)",yaxis_title="CAGR TWR (%)",height=380)
        render_plot(fig,"risk_return")
        st.caption("Diamanti: portafogli non dominati tra quelli inseriti. Non è una frontiera ottimizzata né una raccomandazione.")
        render_details("Rendimenti e rischio","Grafici di rendimento e rischio")
    with tabs[2]:
        diag={**results,**{f"Benchmark · {n}":r for n,r in benches.items()}}
        selected=st.selectbox("Portafoglio da analizzare",list(diag),key=result_key("diag_selection"))
        r=diag[selected]; d=r.diagnostics
        c1,c2,c3=st.columns(3)
        c1.metric("Numero strumenti",d["etf_count"]); c2.metric("Numero effettivo per pesi",fmt(d["effective_etfs"],"num"))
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
            render_table(ranked_table(df.map(lambda v:fmt(v)),df,{"CAGR strumento":"max"}),"risk_contribution")
            st.caption("Per gli strumenti si evidenzia soltanto il CAGR; peso e quota di varianza non hanno un valore ottimale universale.")
        else: st.caption("Non definito per varianza nulla.")
        st.caption("Contributi alla varianza ai pesi obiettivo, basati sulla covarianza storica (possono essere negativi). Non sono esposizioni ai titoli sottostanti.")
        render_details("Diversificazione")
    with tabs[3]:
        all_res=list(results.items())+[(f"Benchmark · {n}",r) for n,r in benches.items()]
        years=st.selectbox("Finestra rolling (anni)",[h//12 for h in HORIZONS],index=1,key=result_key("rolling_window"))
        h=years*12
        fig=go.Figure()
        tables=[]
        for i,(n,r) in enumerate(all_res):
            info=r.rolling[str(h)]
            tables.append({"Portafoglio":n,"Finestre":info["windows"],"Min":info["min"],"Mediana":info["median"],
                           "Max":info["max"],"Positive":info["positive_fraction"]})
            rr=r.rolling_series[h]
            if len(rr): fig.add_scatter(x=rr.index,y=rr*100,name=n,mode="lines",line=dict(color=COLORS[i%len(COLORS)] if i<len(results) else BENCH_COLORS[i-len(results)],dash="solid" if i<len(results) else ["dash","dashdot","longdash"][i-len(results)]))
        rolling_numeric=pd.DataFrame(tables)
        rolling_display=rolling_numeric.copy()
        rolling_directions={col:"max" for col in ("Min","Mediana","Max","Positive")}
        for col in rolling_directions: rolling_display[col]=rolling_numeric[col].map(fmt)
        render_table(ranked_table(rolling_display,rolling_numeric,rolling_directions),"rolling_table",hide_index=True)
        st.caption(RANK_LEGEND)
        if fig.data:
            fig.update_layout(height=370,yaxis_title="CAGR finestra (%)",legend=dict(orientation="h",y=-.2),hovermode="x unified")
            render_time_plot(fig,f"rolling_{h}")
        else: st.info("Periodo insufficiente per questa finestra.")
        st.caption("Finestre sovrapposte: frequenze storiche, non probabilità future.")
        st.markdown("#### Rendimenti per anno")
        yearly={}; annual_numbers={}; annual_groups={}
        for n,r in all_res:
            key=n
            while key in yearly: key+=" (benchmark)"
            yearly[key]={y:fmt(v["return"])+("" if v["complete"] else f" ({v['months']}m)") for y,v in r.annual.items()}
            annual_numbers[key]={y:v["return"] for y,v in r.annual.items()}
            annual_groups[key]={y:v["months"] for y,v in r.annual.items()}
        # Rows are series; each column is a single calendar year, allowing
        # fair best/worst comparison across portfolios for that year.
        calendar_display=pd.DataFrame.from_dict(yearly,orient="index").sort_index(axis=1)
        calendar_numeric=pd.DataFrame.from_dict(annual_numbers,orient="index").reindex_like(calendar_display)
        calendar_months=pd.DataFrame.from_dict(annual_groups,orient="index").reindex_like(calendar_display)
        calendar_groups={year:[int(v) if pd.notna(v) else None for v in calendar_months[year]] for year in calendar_display.columns}
        render_table(ranked_table(calendar_display,calendar_numeric,{year:"max" for year in calendar_display.columns},calendar_groups),"calendar_years")
        st.caption("Un anno per colonna: i colori confrontano le serie nello stesso anno e con lo stesso numero di mesi. Gli anni parziali indicano il numero di rendimenti mensili disponibili.")
        render_details("Robustezza")
    with tabs[4]:
        st.markdown("#### Esportazione")
        st.caption("I pulsanti creano file autonomi. Nessun dato viene inviato a ChatGPT o a servizi di AI.")
        detail=st.checkbox("Includi nel JSON anche valori e rendimenti mensili",value=False,key=result_key("json_detail"))
        if st.button("Genera JSON per ChatGPT",type="primary",use_container_width=True,key=result_key("json_generate")):
            payload=build_payload_many(results,benches,params,prices,meta,coverage,warnings,detail)
            st.session_state.json_export={"run_id":run_id,"detail":detail,"payload":payload}
        generated=st.session_state.get("json_export")
        if generated and generated.get("run_id")==run_id and generated["detail"]==detail:
            payload=generated["payload"]
            st.download_button("Scarica JSON per ChatGPT",payload,"portfolio_lab_analisi.json","application/json",use_container_width=True,key=result_key("json_download"))
            st.caption(f"File JSON: {len(payload)/1024:.1f} KB. Puoi allegarlo manualmente a ChatGPT, solo se lo desideri.")
        else:
            st.caption("Il JSON viene creato soltanto quando premi Genera; il download è manuale.")
        st.download_button("Esporta CSV (ZIP)",zipped_csv(results,benches,prices,meta,params,coverage,warnings),"portfolio_lab_csv.zip","application/zip",use_container_width=True,key=result_key("csv_download"))
        st.download_button("Esporta Excel",export_excel_many(results,benches,prices,meta,params,coverage,warnings),
                           "portfolio_lab.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True,key=result_key("excel_download"))
        st.markdown("#### Qualità dei dati e fonti")
        render_table(pd.DataFrame([{"Ticker":t,**v,**coverage[t]} for t,v in meta.items()]),"quality",hide_index=True)
        with st.expander("Prezzi adjusted mensili in EUR"):
            render_table(prices,"prices")
        render_details("Dati ed export")
        with st.expander("Metodologia completa"):
            for k,v in METHOD.items(): st.markdown(f"**{k.capitalize()}** — {v}")
            st.caption("Soglie recap: 0,25 pp CAGR, 1 pp volatilità, 2 pp drawdown, 0,10 Sharpe. Sono soglie descrittive, non test statistici.")
st.caption("ETF Portfolio Lab · Strumento di analisi storica, non consulenza finanziaria. Dati del provider soggetti a errori e revisioni.")
