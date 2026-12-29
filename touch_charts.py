"""Presentation-only adapter for the locally bundled Lightweight Charts 5.2.0."""
from pathlib import Path
import math
import re
import pandas as pd
import streamlit.components.v1 as components

FRONTEND=Path(__file__).with_name("touch_chart_frontend")
ASSETS=("index.html","chart.js","chart.css","lightweight-charts.standalone.production.js","LICENSE.txt","NOTICE.txt")
TIME_CHARTS={"capital_pac","twr_index","drawdown","monthly_returns"}
UNITS={"capital_pac":"EUR","twr_index":"Indice","drawdown":"%","monthly_returns":"%"}
COLORS=("#38BDF8","#F6BD60","#49D6A4","#B89CF5","#F687A0","#C8D4E8","#EF9CDA","#E2D485")
STYLES={"solid":0,"dot":1,"dash":2,"longdash":3,"dashdot":4,"longdashdot":4}
SCHEMA="portfolio_lab_touch/v1"

def is_time_chart(name):
    return name in TIME_CHARTS or bool(re.fullmatch(r"rolling_[0-9]+",name))

def assets_available():
    return all((FRONTEND/f).is_file() and (FRONTEND/f).stat().st_size>0 for f in ASSETS)

# Registration is optional: an incomplete GitHub upload keeps the classic renderer usable.
_component=components.declare_component("portfolio_lab_touch_chart",path=str(FRONTEND)) if assets_available() else None

def available():
    return _component is not None and assets_available()

def make_payload(figure,name,chart_id):
    """Reuse the exact values, names, order and units of existing Plotly traces.
    Each non-finite value becomes a whitespace point (never a synthetic zero).
    The frontend receives only the data required by this particular chart.
    """
    if not is_time_chart(name):
        raise ValueError("Il grafico non rappresenta una serie temporale.")
    series=[]
    all_dates=set()
    for i,trace in enumerate(figure.data):
        if trace.type!="scatter" or trace.x is None or trace.y is None or len(trace.x)!=len(trace.y):
            raise ValueError("Serie temporale non compatibile.")
        points=[]
        previous=None
        finite_count=0
        for x,y in zip(trace.x,trace.y):
            if isinstance(x,(int,float)):
                raise ValueError("Asse temporale non valido.")
            ts=pd.Timestamp(x)
            if pd.isna(ts):
                raise ValueError("Data non valida nella serie.")
            day=ts.date().isoformat()
            if previous is not None and day<=previous:
                raise ValueError("Date della serie duplicate o non ordinate.")
            previous=day
            all_dates.add(day)
            p={"time":day}
            if y is not None:
                v=float(y)
                if math.isfinite(v):
                    p["value"]=v
                    finite_count+=1
            points.append(p)
        if not points or not finite_count:
            continue
        line=trace.line
        color=line.color if isinstance(line.color,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",line.color) else COLORS[i%len(COLORS)]
        series.append({"id":f"s{i}","name":str(trace.name or f"Serie {i+1}"),"color":color,
                       "style":STYLES.get(line.dash or "solid",0),
                       "points":points})
    if not series:
        raise ValueError("Nessuna serie temporale disponibile.")
    return {"schema":SCHEMA,"chart_id":chart_id,"unit":UNITS.get(name,"%"),
            "zero_line":name in {"drawdown","monthly_returns"},
            "dates":sorted(all_dates),"series":series}

def show(figure,name,key):
    if not available():
        raise ValueError("File del componente Touch mancanti.")
    payload=make_payload(figure,name,key)
    # A stable component key preserves the selected period across widget reruns.
    # A new backtest has a new run_id/key: no old trace, zoom or legend survives.
    _component(payload=payload,key=key,default=None)
