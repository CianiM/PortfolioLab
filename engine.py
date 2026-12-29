"""Motore indipendente dalla UI: prezzi adjusted in EUR, simulazioni mensili long-only."""
from __future__ import annotations
import io
import json
import math
from dataclasses import dataclass
import numpy as np
import pandas as pd

VERSION = "4.1.0"
DEFAULT_ROWS = [
    ("A · Tradizionale", "SWDA.MI", 80.), ("A · Tradizionale", "EIMI.MI", 20.),
    ("B · Momentum", "SWDA.MI", 70.), ("B · Momentum", "EIMI.MI", 20.), ("B · Momentum", "IWMO.MI", 10.),
    ("C · Multifattoriale", "SWDA.MI", 60.), ("C · Multifattoriale", "EIMI.MI", 20.),
    ("C · Multifattoriale", "IWMO.MI", 10.), ("C · Multifattoriale", "MVOL.MI", 10.),
]
COLS = ["Portafoglio", "Ticker", "Peso (%)"]
HORIZONS = (12, 36, 60, 120)
THRESHOLDS = {"cagr": .0025, "volatility": .01, "max_drawdown": .02, "sharpe": .10}
METHOD = {
    "prices": "Adjusted Close (distribuzioni e split secondo il provider), convertiti in EUR; nessuna stima di prezzi mancanti.",
    "calendar": "Ultimo giorno con quotazioni comuni di ogni mese completo. Primo mese disponibile = data di ingresso.",
    "cashflows": "PAC: capitale iniziale e prima rata al primo mese; rata al termine di ogni mese successivo. PIC: unico capitale iniziale, nessuna rata. Flussi uguali o individuali per serie. Acquisti frazionari al prezzo adjusted; nuove rate allocate ai pesi obiettivo.",
    "rebalance": "Ribilanciamento alla chiusura del mese previsto, dopo i versamenti; in assenza di ribilanciamento i pesi possono divergere.",
    "return": "TWR esatto con flussi a fine periodo: valore prima della rata / valore post-rata precedente - 1. Indice base 100 composto; CAGR su n/12 anni. TWR neutralizza i flussi contabili ma i nuovi acquisti possono cambiare i pesi effettivi.",
    "risk": "Rendimenti mensili TWR; volatilità campionaria × sqrt(12); Sharpe e Sortino con RF mensile equivalente; drawdown su indice TWR mensile, non sul capitale; intramese non osservato.",
    "xirr": "IRR annuale dei flussi datati (365 giorni); ultimo valore come liquidazione teorica.",
    "allocation": "HHI/numero effettivo misurano i pesi degli strumenti, non delle partecipazioni sottostanti. Correlazioni e contributo al rischio sui rendimenti mensili storici ai pesi obiettivo; non misurano sovrapposizione di titoli.",
    "rolling": "Finestre scorrevoli di 12/36/60/120 rendimenti mensili, CAGR della singola finestra; finestre sovrapposte non indipendenti.",
    "benchmark": "Uno o più benchmark, anche multi-strumento, con lo stesso ribilanciamento e calendario, flussi uguali o individuali; alpha regressivo annualizzato aritmeticamente, beta, tracking error e information ratio sui rendimenti TWR mensili.",
    "costs": "Costi interni dei fondi normalmente riflessi nei prezzi; commissioni, spread, imposte e costi FX esclusi. Nessuna previsione.",
    "recap": "Regole deterministiche con soglie illustrative di rilevanza pratica (non test di significatività statistica).",
}

def parse_portfolios(rows: pd.DataFrame) -> dict[str, dict[str, float]]:
    out = {}
    for _, row in rows.iterrows():
        name = "" if pd.isna(row["Portafoglio"]) else str(row["Portafoglio"]).strip()
        ticker = "" if pd.isna(row["Ticker"]) else str(row["Ticker"]).strip().upper()
        weight = row["Peso (%)"]
        if not name or not ticker or pd.isna(weight):
            raise ValueError("Ogni riga deve avere nome portafoglio, ticker e peso.")
        if any(c.isspace() for c in ticker):
            raise ValueError(f"Ticker non valido: {ticker}")
        weight = float(weight)
        if not math.isfinite(weight) or not 0 <= weight <= 100:
            raise ValueError(f"Peso non valido per {name} / {ticker}.")
        bucket = out.setdefault(name, {})
        if ticker in bucket:
            raise ValueError(f"{name}: ticker duplicato {ticker}.")
        bucket[ticker] = weight
    if not out:
        raise ValueError("Aggiungi almeno un portafoglio.")
    for name, weights in out.items():
        total = sum(weights.values())
        if not math.isclose(total, 100, abs_tol=.001):
            raise ValueError(f"{name}: somma pesi {total:.4g}%, deve essere 100%.")
        out[name] = {t: v/total for t, v in weights.items() if v > 0}
    return out

def clean_series(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce").copy()
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index)).tz_localize(None).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index().dropna()
    if not np.isfinite(s).all() or (s <= 0).any():
        raise ValueError(f"Prezzi non positivi o non finiti: {s.name}")
    return s

def complete_end(end):
    d = pd.Timestamp(end).normalize()
    return d if d.is_month_end else d - pd.offsets.MonthEnd(1)

def align_monthly(series: dict[str, pd.Series], start, end):
    """Intersection of real dates; no forward-fill, no internal month omission."""
    start, end = pd.Timestamp(start), complete_end(end)
    if end < start:
        raise ValueError("Nessun mese completo nel periodo richiesto.")
    clipped = {}
    coverage = {}
    for t, s in series.items():
        s = clean_series(s).loc[start:end]
        if s.empty:
            raise ValueError(f"{t}: nessuna quotazione nel periodo richiesto.")
        coverage[t] = {"first": s.index[0].date().isoformat(),
                       "last": s.index[-1].date().isoformat(), "observations": len(s)}
        clipped[t] = s
    first_month = max(s.index[0].to_period("M") for s in clipped.values())
    last_month = min(s.index[-1].to_period("M") for s in clipped.values())
    if last_month < first_month:
        raise ValueError("Gli strumenti non hanno un periodo storico comune.")
    daily = pd.concat(clipped, axis=1, join="inner").dropna()
    daily = daily.loc[(daily.index.to_period("M") >= first_month) &
                      (daily.index.to_period("M") <= last_month)]
    if daily.empty:
        raise ValueError("Nessuna data di quotazione comune.")
    monthly = daily.groupby(daily.index.to_period("M")).tail(1)
    expected = pd.period_range(first_month, last_month, freq="M")
    found = monthly.index.to_period("M")
    missing = expected.difference(found)
    if len(missing):
        raise ValueError("Mesi interni privi di data comune: " + ", ".join(map(str, missing[:12])) + ". Verifica le serie.")
    stale = [(d, (d + pd.offsets.MonthEnd(0) - d).days) for d in monthly.index
             if (d + pd.offsets.MonthEnd(0) - d).days > 7]
    # Incomplete last coverage: exclude it, rather than mark an early quote as month-end.
    if stale and stale[-1][0] == monthly.index[-1]:
        monthly = monthly.iloc[:-1]
        stale.pop()
    if stale:
        raise ValueError("Quotazione comune troppo lontana da fine mese: " + ", ".join(str(d.date()) for d, _ in stale[:8]))
    if len(monthly) < 3:
        raise ValueError("Servono almeno 3 chiusure mensili comuni (2 rendimenti).")
    warnings = []
    if monthly.index[0].to_period("M") > start.to_period("M"):
        warnings.append("Periodo iniziale ridotto per disponibilità delle quotazioni.")
    if monthly.index[-1].to_period("M") < end.to_period("M"):
        warnings.append("Periodo finale ridotto per disponibilità delle quotazioni.")
    if len(monthly) < 37:
        warnings.append("Campione inferiore a tre anni: metriche e confronti poco robusti.")
    return monthly, coverage, warnings

@dataclass
class Result:
    weights: dict
    path: pd.DataFrame
    metrics: dict
    rolling: dict
    rolling_series: dict
    annual: dict
    diagnostics: dict

def xirr(dates, deposits, final):
    # All flows are nonpositive until the final liquidation. Future value of
    # deposits is monotone in annual rate; solve in log(1+r) to avoid singularities.
    days = np.asarray((dates[-1] - dates).days, dtype=float)/365.
    a = np.asarray(deposits, dtype=float)
    mask = a > 0
    days, a = days[mask], a[mask]
    if final <= 0 or not len(a) or not (days > 0).any():
        return np.nan
    def f(lograte):
        with np.errstate(over="ignore"):
            return float(np.sum(a*np.exp(days*lograte))) - final
    lo, hi = -50., 50.
    if f(lo) >= 0 or f(hi) <= 0:
        return np.nan
    for _ in range(160):
        mid = (lo+hi)/2
        if f(mid) < 0: lo = mid
        else: hi = mid
    return float(np.expm1((lo+hi)/2))

def risk_stats(r, rf=0.):
    r = pd.Series(r).dropna()
    vol = r.std(ddof=1)*np.sqrt(12) if len(r)>1 else np.nan
    excess = r - np.expm1(np.log1p(rf)/12)
    downside = np.sqrt(np.mean(np.minimum(excess,0)**2)*12) if len(r) else np.nan
    return {"volatility": float(vol), "sharpe": float(excess.mean()*12/vol) if vol>1e-12 else np.nan,
            "sortino": float(excess.mean()*12/downside) if downside>1e-12 else np.nan,
            "downside_deviation": float(downside)}

def max_recovery(index):
    """Longest completed underwater interval and open months from last peak."""
    peak, start, recovered = index.iloc[0], 0, []
    for i, v in enumerate(index.iloc[1:], 1):
        if v >= peak*(1-1e-12):
            if i-start>1: recovered.append(i-start)
            peak, start = max(v, peak), i
    return max(recovered, default=0), len(index)-1-start

def diagnostics(prices, weights):
    r = prices.pct_change(fill_method=None).dropna()
    w = pd.Series(weights).reindex(prices.columns)
    corr = r.corr()
    cov = r.cov()*12
    variance = float(w @ cov @ w)
    rc = w*(cov @ w)/variance if variance>1e-15 else pd.Series(np.nan, index=w.index)
    a = np.outer(w,w); valid = np.triu(np.isfinite(corr.to_numpy()),1)
    weighted = float(np.sum(a[valid]*corr.to_numpy()[valid])/np.sum(a[valid])) if np.sum(a[valid])>0 else np.nan
    return {"etf_count": len(w), "max_weight": float(w.max()), "hhi": float((w*w).sum()),
            "effective_etfs": float(1/(w*w).sum()), "weighted_pairwise_correlation": weighted,
            "correlation": corr.to_dict(), "target_risk_contribution": rc.to_dict(),
            "target_static_volatility": float(np.sqrt(max(variance,0))),
            "asset_cagr": ((prices.iloc[-1]/prices.iloc[0])**(12/(len(prices)-1))-1).to_dict()}

def simulate(prices, weights, initial, payment, rebalance="Annuale", rf=0.):
    if not all(isinstance(x,(int,float,np.integer,np.floating)) and not isinstance(x,(bool,np.bool_)) and 0<=x<=1e12 and math.isfinite(x) for x in (initial,payment)) or initial+payment<=0:
        raise ValueError("Capitale e rata non negativi; almeno uno deve essere positivo.")
    if not isinstance(rf,(int,float,np.integer,np.floating)) or isinstance(rf,(bool,np.bool_)) or not -.99<=rf<=1 or not math.isfinite(rf):
        raise ValueError("Tasso privo di rischio non valido.")
    if rebalance not in ("Nessuno","Annuale","Trimestrale","Mensile"):
        raise ValueError("Ribilanciamento non riconosciuto.")
    w = pd.Series(weights,dtype=float)
    if (w<=0).any() or not np.isfinite(w).all() or not np.isclose(w.sum(),1):
        raise ValueError("Pesi non validi.")
    p = prices.loc[:,w.index]
    if not np.isfinite(p.to_numpy()).all() or (p<=0).any().any() or len(p)<3:
        raise ValueError("Prezzi non validi o insufficienti.")
    if not p.index.is_monotonic_increasing or p.index.has_duplicates or not (
        p.index.to_period("M") == pd.period_range(p.index[0].to_period("M"), periods=len(p), freq="M")).all():
        raise ValueError("Il motore richiede una chiusura per mese, continua e ordinata.")
    units = (initial+payment)*w/p.iloc[0]
    value = initial+payment
    paid, idx = value, 100.
    rows = [(value, paid, initial+payment, np.nan, idx, 0.)]
    for date, px in p.iloc[1:].iterrows():
        pre = float((units*px).sum())
        ret = pre/value - 1
        idx *= 1+ret
        units += payment*w/px
        paid += payment
        value = pre+payment
        reb = rebalance=="Mensile" or (rebalance=="Trimestrale" and date.month%3==0) or (rebalance=="Annuale" and date.month==12)
        turnover = 0.
        if reb:
            current = units*px
            turnover = float((current-value*w).abs().sum()/2/value)
            units = value*w/px
        rows.append((value,paid,payment,ret,idx,turnover))
    path = pd.DataFrame(rows,index=p.index,columns=["value","contributed","deposit","twr","index","rebalance_turnover"])
    path.index.name="date"
    path["profit"] = path.value-path.contributed
    path["drawdown"] = path["index"]/path["index"].cummax()-1
    r = path.twr.dropna()
    cagr = (idx/100)**(12/len(r))-1
    dd = float(path.drawdown.min())
    completed, open_months = max_recovery(path["index"])
    met = {"final_value": value, "contributed": paid, "profit": value-paid,
           "xirr": xirr(path.index,path.deposit,value), "total_twr": idx/100-1, "cagr": cagr,
           **risk_stats(r,rf), "max_drawdown": dd, "calmar": cagr/abs(dd) if dd<-1e-12 else np.nan,
           "positive_months": float((r>0).mean()), "underwater_fraction": float((path.drawdown.iloc[1:]<-1e-12).mean()),
           "longest_completed_recovery_months": completed, "open_recovery_months": open_months,
           "months": len(r)}
    annual = {}
    for year, group in r.groupby(r.index.year):
        annual[str(year)] = {"return": float((1+group).prod()-1), "months": len(group), "complete": len(group)==12}
    rolling, rs = {}, {}
    logret = np.log1p(r)
    for h in HORIZONS:
        rr = np.expm1(logret.rolling(h).sum()*12/h).dropna()
        rs[h] = rr
        rolling[str(h)] = {"windows": len(rr), "min": float(rr.min()), "median": float(rr.median()),
                           "max": float(rr.max()), "positive_fraction": float((rr>0).mean()) if len(rr) else np.nan}
    return Result(weights,path,met,rolling,rs,annual,diagnostics(p,weights))

def relative_metrics(r: Result, benchmark: Result, rf=0.):
    a,b = r.path.twr.dropna().align(benchmark.path.twr.dropna(),join="inner")
    excess = a-b
    te = excess.std(ddof=1)*np.sqrt(12)
    bv = b.var(ddof=1)
    beta = a.cov(b)/bv if bv>1e-15 else np.nan
    rm = np.expm1(np.log1p(rf)/12)
    return {"cagr_difference": r.metrics["cagr"]-benchmark.metrics["cagr"],
            "final_value_difference": r.metrics["final_value"]-benchmark.metrics["final_value"],
            "contribution_difference": r.metrics["contributed"]-benchmark.metrics["contributed"],
            "profit_difference": r.metrics["profit"]-benchmark.metrics["profit"],
            "xirr_difference": r.metrics["xirr"]-benchmark.metrics["xirr"],
            "same_cashflows": bool(r.path.deposit.equals(benchmark.path.deposit)),
            "beta": float(beta), "alpha_annual_arithmetic": float(((a.mean()-rm)-beta*(b.mean()-rm))*12),
            "tracking_error": float(te), "information_ratio": float(excess.mean()*12/te) if te>1e-12 else np.nan,
            "outperformance_months": float((excess>0).mean())}

def pareto(results):
    """Non-dominated observed points: maximize CAGR, minimize volatility."""
    good = {n:r.metrics for n,r in results.items() if np.isfinite([r.metrics["cagr"],r.metrics["volatility"]]).all()}
    return [n for n,m in good.items() if not any(
        o!=n and q["cagr"]>=m["cagr"]-1e-12 and q["volatility"]<=m["volatility"]+1e-12 and
        (q["cagr"]>m["cagr"]+1e-12 or q["volatility"]<m["volatility"]-1e-12)
        for o,q in good.items())]

def recap(results, benchmark=None, rf=0.):
    """Data-driven messages for any cardinality; no invented holdings or forecasts."""
    front = pareto(results)
    out={}
    for name,r in results.items():
        m,d = r.metrics,r.diagnostics
        pro,con,notes = [],[],[]
        if m["cagr"]>0: pro.append(f"CAGR storico positivo ({m['cagr']:.2%}), al netto dei flussi.")
        elif m["cagr"]<0: con.append(f"CAGR storico negativo ({m['cagr']:.2%}).")
        else: notes.append("CAGR storico nullo.")
        if m["max_drawdown"]<0: con.append(f"Perdita massima osservata su chiusure mensili: {m['max_drawdown']:.2%}.")
        else: notes.append("Nessun drawdown mensile osservato: ciò non esclude perdite intramese o future.")
        if m["open_recovery_months"]: notes.append(f"Alla fine del test l'indice TWR è sotto il massimo da {m['open_recovery_months']} mesi.")
        if d["etf_count"]==1:
            pro.append("Un solo strumento: gestione semplice.")
            notes.append("La diversificazione dei sottostanti non è misurabile dal numero di ETF.")
        else:
            notes.append(f"{d['etf_count']} strumenti; numero effettivo per pesi {d['effective_etfs']:.2f}.")
            if d["max_weight"]>=.60: notes.append(f"Peso elevato sul singolo strumento maggiore ({d['max_weight']:.0%}); non implica concentrazione dei sottostanti.")
            c=d["weighted_pairwise_correlation"]
            if np.isfinite(c):
                if c>=.80: con.append(f"Correlazione storica ponderata elevata ({c:.2f}): benefici di diversificazione potenzialmente limitati.")
                elif c<=.50: pro.append(f"Correlazione storica ponderata contenuta ({c:.2f}).")
            else: notes.append("Correlazione tra strumenti non disponibile (serie costante o dati insufficienti).")
        if len(results)>1:
            for field,sign,label,fmt in [("cagr",1,"CAGR",".2%"),("volatility",-1,"volatilità",".2%"),
                    ("max_drawdown",1,"drawdown",".2%"),("sharpe",1,"Sharpe",".2f")]:
                val=m[field]
                others=[sign*a.metrics[field] for k,a in results.items() if k!=name and np.isfinite(a.metrics[field])]
                if not np.isfinite(val) or not others: continue
                gap=sign*val-np.median(others)
                if gap>=THRESHOLDS[field]:
                    pro.append(f"{label.capitalize()} favorevole rispetto alla mediana degli altri ({val:{fmt}}).")
                elif gap<=-THRESHOLDS[field]:
                    con.append(f"{label.capitalize()} sfavorevole rispetto alla mediana degli altri ({val:{fmt}}).")
            notes.append("Non dominato nel confronto CAGR/volatilità." if name in front else "Dominato da almeno un'alternativa nel confronto CAGR/volatilità.")
        if benchmark:
            rel=relative_metrics(r,benchmark,rf)
            diff=rel["cagr_difference"]
            if diff>=THRESHOLDS["cagr"]: pro.append(f"CAGR sopra il benchmark di {diff*100:.2f} punti percentuali.")
            elif diff<=-THRESHOLDS["cagr"]: con.append(f"CAGR sotto il benchmark di {-diff*100:.2f} punti percentuali.")
            else: notes.append("CAGR vicino al benchmark (scarto inferiore alla soglia pratica).")
        for h in (36,60,120):
            roll=r.rolling[str(h)]
            if roll["windows"]:
                notes.append(f"Finestre {h//12} anni: CAGR da {roll['min']:.2%} a {roll['max']:.2%} ({roll['windows']} finestre sovrapposte).")
                break
        out[name]={"pro":pro,"contro":con,"note":notes}
    if len(results)>1:
        hi=max(results,key=lambda n:results[n].metrics["final_value"])
        lo=min(results,key=lambda n:results[n].metrics["final_value"])
        vhi=results[hi].metrics["final_value"]; vlo=results[lo].metrics["final_value"]
        conclusion=f"Valore finale massimo: {hi}; minimo: {lo}; differenza € {vhi-vlo:,.2f}."
        if vlo>0 and (vhi-vlo)/vlo<.01: conclusion+=" Scarto inferiore all'1%: vantaggio economico storico contenuto."
        conclusion+=" Frontiera CAGR/volatilità osservata: "+(", ".join(front) or "non disponibile")+"."
    else:
        conclusion="Analisi assoluta di un solo portafoglio"+(" e confronto con benchmark." if benchmark else ": nessuna graduatoria relativa.")
    conclusion+=" I risultati non stabiliscono quale strategia renderà meglio in futuro."
    return {"portfolios":out,"conclusion":conclusion,"thresholds":THRESHOLDS,"pareto":front}

def safe_json(obj):
    if isinstance(obj,dict): return {str(k):safe_json(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)): return [safe_json(v) for v in obj]
    if isinstance(obj,(np.integer,)): return int(obj)
    if isinstance(obj,(float,np.floating)): return float(obj) if np.isfinite(obj) else None
    if isinstance(obj,(np.bool_,)): return bool(obj)
    if isinstance(obj,pd.Timestamp): return obj.date().isoformat()
    return obj

def build_payload(results, benchmark_name, benchmark, params, prices, metadata, coverage, warnings, include_monthly=False):
    rf=params["risk_free"]
    def pack(r):
        obj={"weights":r.weights,"metrics":r.metrics,"annual_returns":r.annual,
             "rolling":r.rolling,"diagnostics":r.diagnostics}
        if include_monthly:
            obj["monthly_twr"]=[None]+r.path.twr.iloc[1:].tolist()
            obj["monthly_values"]=r.path.value.tolist()
        return obj
    payload={"schema":"etf_portfolio_lab/v2","version":VERSION,
             "purpose":"Analisi storica quantitativa; interpreta solo i dati forniti e segnala limiti. Nessuna previsione o scelta automatica.",
             "units":{"returns":"fractions (0.10 = 10%)","weights":"fractions","money":"EUR","risk_contribution":"fraction of target portfolio variance"},
             "parameters":params,"methodology":METHOD,
             "data":{"first_date":prices.index[0],"last_date":prices.index[-1],"observations":len(prices),
                     "metadata":metadata,"coverage":coverage,"warnings":warnings},
             "portfolios":{n:pack(r) for n,r in results.items()},
             "recap":recap(results,benchmark,rf)}
    if benchmark:
        payload["benchmark"]={"ticker":benchmark_name,**pack(benchmark)}
        payload["benchmark_comparison"]={n:relative_metrics(r,benchmark,rf) for n,r in results.items()}
    if include_monthly: payload["data"]["dates"]=prices.index.tolist()
    return json.dumps(safe_json(payload),ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")

def export_excel(results, benchmark_name, benchmark, prices, metadata, params, coverage, warnings):
    buf=io.BytesIO()
    all_results=list(results.items())+([(f"Benchmark · {benchmark_name}",benchmark)] if benchmark else [])
    with pd.ExcelWriter(buf,engine="xlsxwriter",engine_kwargs={"options":{"strings_to_formulas":False,"strings_to_urls":False}}) as writer:
        def sheet(frame, name, index=True):
            frame.to_excel(writer,sheet_name=name,index=index)
            ws=writer.sheets[name]; ws.freeze_panes(1,1 if index else 0)
            ws.set_column(0,0,29); ws.set_column(1,max(1,len(frame.columns)),20)
        sheet(pd.DataFrame([{"role":"portfolio","name":n,**r.metrics} for n,r in results.items()]+
            ([{"role":"benchmark","name":benchmark_name,**benchmark.metrics}] if benchmark else [])),"Metriche",False)
        sheet(pd.DataFrame([{"series":i+1,"name":n,"role":"benchmark" if benchmark and i==len(all_results)-1 else "portfolio",
                             "ticker":t,"weight":w} for i,(n,r) in enumerate(all_results) for t,w in r.weights.items()]),"Pesi",False)
        sheet(prices,"Prezzi EUR")
        sheet(pd.DataFrame([{"parametro":k,"valore":str(v)} for k,v in params.items()]+
                           [{"parametro":"metodo "+k,"valore":v} for k,v in METHOD.items()]+
                           [{"parametro":"avviso","valore":v} for v in warnings]),"Metodo",False)
        sheet(pd.DataFrame([{"ticker":t,**v,**coverage.get(t,{})} for t,v in metadata.items()]),"Fonti",False)
        for i,(name,r) in enumerate(all_results,1):
            sheet(r.path,f"Serie_{i}")
            sheet(pd.DataFrame(r.rolling).T,f"Rolling_{i}")
            sheet(pd.DataFrame(r.diagnostics["correlation"]),f"Corr_{i}")
            sheet(pd.DataFrame(r.annual).T,f"Annuali_{i}")
            sheet(pd.DataFrame({"weight":r.weights,
                                "variance_contribution":r.diagnostics["target_risk_contribution"],
                                "asset_cagr":r.diagnostics["asset_cagr"]}),f"Rischio_{i}")
        summary=recap(results,benchmark,params["risk_free"])
        sheet(pd.DataFrame([{"name":n,"type":kind,"text":v} for n,item in summary["portfolios"].items()
                            for kind,values in item.items() for v in values]+
                           [{"name":"Confronto","type":"conclusion","text":summary["conclusion"]}]),"Recap",False)
        writer.sheets["Recap"].set_column(2,2,100)
        if benchmark:
            sheet(pd.DataFrame({n:relative_metrics(r,benchmark,params["risk_free"]) for n,r in results.items()}).T,"Benchmark")
    return buf.getvalue()

def recap_many(results, benchmarks, rf=0.):
    report=recap(results,None,rf)
    all_r=[*results.values(),*benchmarks.values()]
    mixed=any(not r.path.deposit.equals(all_r[0].path.deposit) for r in all_r[1:])
    for name,r in results.items():
        item=report["portfolios"][name]
        for bn,b in benchmarks.items():
            for field,sign,label,fmt in [("cagr",1,"CAGR",".2%"),("volatility",-1,"volatilità",".2%"),("max_drawdown",1,"drawdown",".2%"),("sharpe",1,"Sharpe",".2f")]:
                a,v=r.metrics[field],b.metrics[field]
                if not np.isfinite(a) or not np.isfinite(v): continue
                gap=sign*(a-v)
                if abs(gap)>=THRESHOLDS[field]:
                    item["pro" if gap>0 else "contro"].append(f"{label.capitalize()} {'favorevole' if gap>0 else 'sfavorevole'} vs {bn}: {a:{fmt}} vs {v:{fmt}}.")
                elif field=="cagr":
                    item["note"].append(f"CAGR vicino a {bn} (scarto sotto la soglia pratica).")
    if len(results)==1 and benchmarks:
        report["conclusion"]=f"Analisi di un portafoglio e confronto con {len(benchmarks)} benchmark. I risultati storici non sono previsioni."
    if mixed:
        report["conclusion"]="Versamenti differenti per importo e/o calendario. Il valore finale e il guadagno in euro non misurano da soli la performance. Confronta TWR, XIRR e rischio tenendo conto dei flussi. Frontiera CAGR/volatilità osservata: "+(", ".join(report["pareto"]) or "non disponibile")+". I risultati storici non sono previsioni."
    # Independent absolute recap for the reference portfolios.
    report["benchmarks"]=recap(benchmarks,None,rf)["portfolios"] if benchmarks else {}
    return report

def comparisons(results, benchmarks, rf):
    return [{"Portafoglio":n,"Benchmark":bn,**relative_metrics(r,b,rf)}
            for n,r in results.items() for bn,b in benchmarks.items()]

def all_series(results, benchmarks):
    return [(n,r,"portfolio") for n,r in results.items()]+[(n,r,"benchmark") for n,r in benchmarks.items()]

def build_payload_many(results,benchmarks,params,prices,metadata,coverage,warnings,include_monthly=False):
    obj=json.loads(build_payload(results,None,None,params,prices,metadata,coverage,warnings,include_monthly))
    obj["schema"]="etf_portfolio_lab/v4"
    obj["version"]=params.get("app_version","4.1.0")
    obj["benchmarks"]={}
    for n,r in results.items():
        obj["portfolios"][n]["funding"]=params.get("funding",{}).get("portfolios",{}).get(n,{})
        if include_monthly: obj["portfolios"][n]["monthly_deposits"]=r.path.deposit.tolist()
    for n,r in benchmarks.items():
        packed=json.loads(build_payload({n:r},None,None,params,prices,metadata,coverage,warnings,include_monthly))["portfolios"][n]
        packed["funding"]=params.get("funding",{}).get("benchmarks",{}).get(n,{})
        if include_monthly: packed["monthly_deposits"]=r.path.deposit.tolist()
        packed["provenance"]=params.get("benchmark_definitions",{}).get(n,{})
        obj["benchmarks"][n]=packed
    obj["benchmark_comparison"]={bn:{n:relative_metrics(r,b,params["risk_free"]) for n,r in results.items()} for bn,b in benchmarks.items()}
    obj["recap"]=recap_many(results,benchmarks,params["risk_free"])
    return json.dumps(safe_json(obj),ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")

def export_frames(results,benchmarks,prices,metadata,params,coverage,warnings):
    """Single source for CSV and Excel so both contain every active series."""
    rows=all_series(results,benchmarks)
    yield "Metriche",pd.DataFrame([{"role":role,"name":n,**r.metrics} for n,r,role in rows]),False
    funds=params.get("funding",{})
    yield "Flussi",pd.DataFrame([{"role":role,"name":n,**{k:v for k,v in funds.get("portfolios" if role=="portfolio" else "benchmarks",{}).get(n,{}).items() if k!="amounts_eur"}, "contributed":r.metrics["contributed"]} for n,r,role in rows]),False
    yield "Pesi",pd.DataFrame([{"series":i,"role":role,"name":n,"ticker":t,"weight":w,
                                "monthly_target_eur":funds.get("portfolios" if role=="portfolio" else "benchmarks",{}).get(n,{}).get("payment",0)*w,
                                "initial_target_eur":funds.get("portfolios" if role=="portfolio" else "benchmarks",{}).get(n,{}).get("initial",0)*w}
                                for i,(n,r,role) in enumerate(rows,1) for t,w in r.weights.items()]),False
    yield "Prezzi EUR",prices,True
    yield "Metodo",pd.DataFrame([{"parametro":k,"valore":str(v)} for k,v in params.items()]+
          [{"parametro":"metodo "+k,"valore":v} for k,v in METHOD.items()]+[{"parametro":"avviso","valore":v} for v in warnings]),False
    yield "Fonti",pd.DataFrame([{"ticker":t,**v,**coverage.get(t,{})} for t,v in metadata.items()]),False
    for i,(n,r,role) in enumerate(rows,1):
        yield f"Serie_{i}",r.path,True
        yield f"Rolling_{i}",pd.DataFrame(r.rolling).T,True
        yield f"Corr_{i}",pd.DataFrame(r.diagnostics["correlation"]),True
        yield f"Annuali_{i}",pd.DataFrame(r.annual).T,True
        yield f"Rischio_{i}",pd.DataFrame({"weight":r.weights,"variance_contribution":r.diagnostics["target_risk_contribution"],"asset_cagr":r.diagnostics["asset_cagr"]}),True
    report=recap_many(results,benchmarks,params["risk_free"])
    yield "Recap",pd.DataFrame([{"role":role,"name":n,"type":kind,"text":v} for key,role in [("portfolios","portfolio"),("benchmarks","benchmark")] for n,item in report[key].items() for kind,values in item.items() for v in values]+[{"name":"Confronto","type":"conclusion","text":report["conclusion"]}]),False
    if benchmarks:
        yield "Benchmark",pd.DataFrame(comparisons(results,benchmarks,params["risk_free"])),False
        yield "Origine benchmark",pd.DataFrame([{"name":n,**p} for n,p in params.get("benchmark_definitions",{}).items()]),False

def export_excel_many(results,benchmarks,prices,metadata,params,coverage,warnings):
    buf=io.BytesIO()
    with pd.ExcelWriter(buf,engine="xlsxwriter",engine_kwargs={"options":{"strings_to_formulas":False,"strings_to_urls":False}}) as writer:
        for name,frame,index in export_frames(results,benchmarks,prices,metadata,params,coverage,warnings):
            frame.to_excel(writer,sheet_name=name,index=index)
            ws=writer.sheets[name]; ws.freeze_panes(1,1 if index else 0)
            ws.set_column(0,0,29); ws.set_column(1,max(1,len(frame.columns)),20)
            if name=="Recap": ws.set_column(3,3,100)
    return buf.getvalue()
