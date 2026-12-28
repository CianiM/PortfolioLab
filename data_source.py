"""Yahoo Finance and optional user CSV. No AI, account credentials or OpenAI calls."""
from __future__ import annotations
import io
import re
import pandas as pd
import numpy as np
from engine import clean_series, complete_end

def yahoo_search(query):
    import yfinance as yf
    obj=yf.Search(query,max_results=12,news_count=0)
    return [{"ticker":q["symbol"],"name":q.get("longname") or q.get("shortname") or q["symbol"],
             "exchange":q.get("exchDisp") or q.get("exchange",""),"type":q.get("quoteType","")}
            for q in obj.quotes if q.get("symbol")]

def _history(ticker,start,end):
    import yfinance as yf
    t=yf.Ticker(ticker)
    frame=t.history(start=pd.Timestamp(start).date().isoformat(),
                    end=(pd.Timestamp(end)+pd.Timedelta(days=1)).date().isoformat(),
                    interval="1d",auto_adjust=True,actions=False,raise_errors=True)
    if frame.empty or "Close" not in frame:
        raise ValueError(f"{ticker}: nessun prezzo disponibile da Yahoo Finance.")
    s=clean_series(frame["Close"].rename(ticker))
    return t,s

def _currency_scale(raw):
    # Yahoo sometimes quotes British listings in pence, or other minor units.
    if raw in ("GBp","GBX"): return "GBP",.01
    if raw in ("ZAc","ZAC"): return "ZAR",.01
    if raw in ("ILA","ILa"): return "ILS",.01
    if raw in ("USc","USX"): return "USD",.01
    if not raw or not re.fullmatch(r"[A-Z]{3}",raw):
        raise ValueError(f"Valuta non riconosciuta: {raw!r}. Usa un ticker in EUR o CSV già convertiti.")
    return raw,1.

def yahoo_prices(tickers,start,end):
    end=complete_end(end)
    if end<pd.Timestamp(start): raise ValueError("Nessun mese completo nel periodo.")
    series,meta,fx_cache={}, {}, {}
    for ticker in tickers:
        try:
            t,s=_history(ticker,start,end)
            md=t.history_metadata or {}
            raw=md.get("currency")
            currency,scale=_currency_scale(raw)
            s=s*scale
            fx_symbol=None
            if currency!="EUR":
                if currency not in fx_cache:
                    direct=currency+"EUR=X"
                    try:
                        _,fx=_history(direct,start,end)
                        fx_cache[currency]=(direct,fx)
                    except Exception:
                        inverse="EUR"+currency+"=X"
                        _,fx=_history(inverse,start,end)
                        fx_cache[currency]=(inverse+" (inverso)",1/fx)
                fx_symbol,fx=fx_cache[currency]
                # Exact-date FX only: no fabricated rates or indefinite forward fill.
                joined=pd.concat([s.rename("asset"),fx.rename("fx")],axis=1,join="inner").dropna()
                if joined.empty:
                    raise ValueError("Nessuna data comune con il cambio EUR.")
                s=joined.asset*joined.fx
            series[ticker]=s.rename(ticker)
            meta[ticker]={"source":"Yahoo Finance via yfinance","ticker":ticker,
                          "name":md.get("longName") or md.get("shortName") or ticker,
                          "exchange":md.get("exchangeName"),"instrument_type":md.get("instrumentType"),"quote_currency":raw,
                          "currency_conversion":fx_symbol or "none (EUR)",
                          "minor_unit_scale":scale,"price_type":"adjusted close"}
        except Exception as e:
            raise ValueError(f"{ticker}: {e}") from e
    return series,meta

def csv_prices(data,tickers):
    # User-supplied wide CSV: Date,SWDA.MI,EIMI.MI,..., all prices in EUR.
    frame=pd.read_csv(io.BytesIO(data),sep=None,engine="python")
    frame.columns=[str(c).strip() for c in frame.columns]
    date_col=next((c for c in frame if c.lower() in ("date","data","datetime")),None)
    if not date_col: raise ValueError("Il CSV deve contenere una colonna Date o Data.")
    idx=pd.to_datetime(frame.pop(date_col),errors="raise")
    frame.index=pd.DatetimeIndex(idx)
    if frame.index.has_duplicates: raise ValueError("Date duplicate nel CSV.")
    frame.columns=[c.upper() for c in frame.columns]
    if frame.columns.has_duplicates: raise ValueError("Ticker duplicati nel CSV.")
    missing=set(tickers)-set(frame.columns)
    if missing: raise ValueError("Colonne mancanti: "+", ".join(sorted(missing)))
    series={t:clean_series(pd.to_numeric(frame[t],errors="raise")) for t in tickers}
    meta={t:{"source":"CSV caricato dall'utente","ticker":t,"quote_currency":"EUR (dichiarata)",
             "price_type":"adjusted close dichiarato, non verificato"} for t in tickers}
    return series,meta
