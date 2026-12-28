"""Instrument identity and listing discovery. No AI or scraping of justETF.

justETF links are for user-initiated viewing. The small starter catalogue
contains factual identifiers checked against its public product pages.
Live ISIN mapping uses the documented OpenFIGI mapping API; prices are
separately obtained from Yahoo Finance by the existing data source.
"""
from __future__ import annotations

import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

JUSTETF_SCREENER = "https://www.justetf.com/it/search.html?search=ETFS"
OPENFIGI_API = "https://api.openfigi.com/v3/mapping"
ISIN_RE = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")
# Standard Bloomberg exchange codes; MIC used for Xetra. Yahoo listing
# suffixes are candidates, not an assurance of historical price coverage.
MARKETS = (
    ({"exchCode": "IM"}, "Borsa Italiana", ".MI"),
    ({"micCode": "XETR"}, "Xetra", ".DE"),
    ({"exchCode": "NA"}, "Euronext Amsterdam", ".AS"),
    ({"exchCode": "FP"}, "Euronext Paris", ".PA"),
    ({"exchCode": "LN"}, "London Stock Exchange", ".L"),
    ({"exchCode": "US"}, "USA", ""),
)

# Independent, small starter catalogue (not a complete or live justETF feed).
# Source: the individual profile links, ISIN, Italian listing and fund names.
# No dynamic TER, fund size, returns, rankings or holdings are cached.
STARTER = (
    ("IE00B4L5Y983", "SWDA.MI", "iShares Core MSCI World UCITS ETF USD (Acc)"),
    ("IE00BKM4GZ66", "EIMI.MI", "iShares Core MSCI Emerging Markets IMI UCITS ETF (Acc)"),
    ("IE00BP3QZ825", "IWMO.MI", "iShares Edge MSCI World Momentum Factor UCITS ETF (Acc)"),
    ("IE00B8FHGS14", "MVOL.MI", "iShares Edge MSCI World Minimum Volatility UCITS ETF USD (Acc)"),
    ("IE00BK5BQT80", "VWCE.MI", "Vanguard FTSE All-World UCITS ETF (USD) Accumulating"),
    ("IE00BF4RFH31", "IUSN.MI", "iShares MSCI World Small Cap UCITS ETF"),
    ("IE00BDBRDM35", "AGGH.MI", "iShares Core Global Aggregate Bond UCITS ETF EUR Hedged (Acc)"),
    ("IE00B5BMR087", "CSSPX.MI", "iShares Core S&P 500 UCITS ETF USD (Acc)"),
    ("IE00B3XXRP09", "VUSA.MI", "Vanguard S&P 500 UCITS ETF (USD) Distributing"),
    ("IE00B53SZB19", "CSNDX.MI", "iShares Nasdaq 100 UCITS ETF (Acc)"),
)

def instrument_kind(value):
    kind=str(value or "").strip().upper()
    if kind in {"ETF","ETP","ETN","ETC","EXCHANGE TRADED FUND","EXCHANGE TRADED PRODUCT"}: return "ETP"
    if kind in {"EQUITY","STOCK","COMMON STOCK","PREFERRED STOCK","ADR","GDR","REIT","DEPOSITARY RECEIPT"}: return "STOCK"
    if kind=="INDEX": return "INDEX"
    return "UNSUPPORTED"

def valid_isin(value: str) -> bool:
    value=str(value).strip().upper()
    if not ISIN_RE.fullmatch(value):
        return False
    digits="".join(str(ord(c)-55) if c.isalpha() else c for c in value)
    total=0
    for i,c in enumerate(reversed(digits)):
        n=int(c)*(2 if i%2 else 1)
        total+=n//10+n%10
    return total%10==0

def profile_url(isin: str) -> str:
    isin=isin.strip().upper()
    if not valid_isin(isin):
        raise ValueError("Codice ISIN non valido (controlla anche la cifra finale).")
    return "https://www.justetf.com/it/etf-profile.html?"+urlencode({"isin":isin})

def parse_query(query: str) -> tuple[str,str]:
    """Accept an exact ISIN or a justETF profile link, otherwise name/ticker."""
    q=query.strip()
    if not q: raise ValueError("Inserisci ISIN, nome, ticker o link a una scheda justETF.")
    if q.lower().startswith(("http://","https://","www.justetf.com/","justetf.com/")):
        url=urlsplit(q if "://" in q else "https://"+q)
        if url.hostname not in ("www.justetf.com","justetf.com") or not url.path.endswith("/etf-profile.html"):
            raise ValueError("Incolla il link di una scheda singolo ETF di justETF (con parametro isin).")
        matches=parse_qs(url.query).get("isin",[])
        if len(matches)!=1:
            raise ValueError("Il link justETF deve contenere un solo ISIN.")
        isin=matches[0].strip().upper()
        if not valid_isin(isin): raise ValueError("ISIN non valido nel link justETF.")
        return "isin",isin
    compact=q.upper().replace(" ","")
    if ISIN_RE.fullmatch(compact):
        if not valid_isin(compact):
            raise ValueError("ISIN non valido: la cifra di controllo non corrisponde.")
        return "isin",compact
    # Catch common malformed ISIN (12 alphanumeric, prefix two letters, but
    # last character not numeric). A name/ticker containing punctuation is fine.
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{10}",compact) and re.search(r"\d",compact):
        raise ValueError("ISIN non valido: deve terminare con una cifra di controllo.")
    if len(q)>160: raise ValueError("Ricerca troppo lunga.")
    return "text",q

def starter_rows() -> list[dict]:
    return [{"isin":i,"ticker":t,"name":n,"exchange":"Borsa Italiana","currency":"EUR",
             "type":"ETF","identity_source":"Profilo pubblico justETF (catalogo iniziale)",
             "identity_status":"ISIN e quotazione da catalogo","confirmed":True,
             "justetf_url":profile_url(i)} for i,t,n in STARTER]

def catalogue_search(query: str) -> list[dict]:
    mode,q=parse_query(query)
    if mode=="isin":
        return [r for r in starter_rows() if r["isin"]==q]
    terms=q.casefold().split()
    return [r for r in starter_rows() if all(t in " ".join(
        (r["isin"],r["ticker"],r["name"])).casefold() for t in terms)]

def _openfigi_request(jobs):
    body=json.dumps(jobs).encode("utf-8")
    req=Request(OPENFIGI_API,data=body,headers={"Content-Type":"application/json","Accept":"application/json",
                                                "User-Agent":"ETF Portfolio Lab/3.0"},method="POST")
    with urlopen(req,timeout=10) as response:
        return json.load(response)

def figi_listings(isin: str) -> list[dict]:
    if not valid_isin(isin): raise ValueError("ISIN non valido.")
    jobs=[{"idType":"ID_ISIN","idValue":isin,**market} for market,_,_ in MARKETS]
    response=_openfigi_request(jobs)
    if not isinstance(response,list) or len(response)!=len(jobs):
        raise ValueError("Risposta OpenFIGI non riconosciuta.")
    out=[]
    for (_,exchange,suffix), job in zip(MARKETS,response):
        if not isinstance(job,dict): continue
        for row in job.get("data") or []:
            kind=instrument_kind(row.get("securityType"))
            if kind not in ("ETP","STOCK"): continue
            raw=str(row.get("ticker") or "").upper()
            # Limit conversion to simple listing tickers; ambiguous aliases
            # are not fabricated. Price availability checked separately.
            if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,20}",raw): continue
            out.append({"isin":isin,"ticker":raw+suffix,"name":row.get("name") or raw,
                        "exchange":exchange,"currency":"","type":row.get("securityType") or "ETP",
                        "identity_source":"OpenFIGI (mapping per ISIN e mercato)",
                        "identity_status":"ISIN mappato; simbolo Yahoo candidato","confirmed":True,
                        "justetf_url":profile_url(isin) if kind=="ETP" else ""})
    return out

def _yahoo_quotes(query):
    import yfinance as yf
    quotes=yf.Search(query,max_results=20,news_count=0,timeout=10).quotes
    return [q for q in quotes if q.get("symbol")]

def _from_yahoo(q,requested_isin=None):
    raw=str(q["symbol"]).strip().upper()
    explicit=str(q.get("isin") or "").upper()
    explicit=explicit if valid_isin(explicit) else ""
    if requested_isin and explicit and explicit!=requested_isin:
        return None
    isin=explicit or requested_isin or ""
    return {"ticker":raw,"isin":isin,"name":q.get("longname") or q.get("shortname") or raw,
            "exchange":q.get("exchDisp") or q.get("exchange") or "",
            "currency":q.get("currency") or "", "type":q.get("quoteType") or "",
            "identity_source":"Yahoo Finance (ricerca)",
            "identity_status":("ISIN restituito dal provider" if explicit else
                "Candidato da ricerca ISIN; conferma necessaria" if requested_isin else "ISIN non disponibile"),
            "confirmed":bool(explicit),
            "justetf_url":profile_url(isin) if isin and instrument_kind(q.get("quoteType"))=="ETP" else ""}

def _priority(item):
    ticker=item["ticker"]
    order={".MI":0,".DE":1,".AS":2,".PA":3,".L":4}
    p=next((v for suf,v in order.items() if ticker.endswith(suf)),5)
    return (not item["confirmed"],p,ticker)

def _merge(rows):
    by_ticker={}
    for row in rows:
        t=row["ticker"]
        old=by_ticker.get(t)
        if old is None:
            by_ticker[t]=row.copy()
        elif old["isin"] and row["isin"] and old["isin"]!=row["isin"]:
            # Do not silently accept two incompatible identifiers.
            by_ticker[t]={**old,"confirmed":False,"identity_status":"Conflitto tra fonti: verifica ISIN",
                          "identity_source":"Conflitto tra fonti"}
        elif not old["confirmed"] and row["confirmed"]:
            by_ticker[t]=row.copy()
    return sorted(by_ticker.values(),key=_priority)

def discover(query: str) -> tuple[list[dict],list[str],str]:
    """User-triggered, cached by UI. Exact ISIN mapping + name/ticker fallback."""
    mode,q=parse_query(query)
    found=catalogue_search(query)
    warnings=[]
    if mode=="isin":
        try:
            found+=figi_listings(q)
        except Exception as exc:
            warnings.append(f"OpenFIGI non disponibile: {type(exc).__name__}. Puoi usare il catalogo o verificare una quotazione su justETF.")
    try:
        for quote in _yahoo_quotes(q):
            kind=instrument_kind(quote.get("quoteType"))
            if kind not in ({"ETP","STOCK"} if mode=="isin" else {"ETP","STOCK","INDEX"}): continue
            item=_from_yahoo(quote,q if mode=="isin" else None)
            if item: found.append(item)
    except Exception as exc:
        warnings.append(f"Ricerca Yahoo Finance non disponibile: {type(exc).__name__}.")
    return _merge(found),warnings,q if mode=="isin" else ""

def registry_record(item, user_confirmed=False):
    """Retain provenance; explicit confirmation is not provider verification."""
    row=dict(item)
    if row.get("isin") and not valid_isin(row["isin"]):
        raise ValueError("ISIN non valido.")
    if row.get("isin") and not row.get("confirmed") and not user_confirmed:
        raise ValueError("Conferma espressamente la corrispondenza ISIN/ticker.")
    if user_confirmed and not row.get("confirmed"):
        row["identity_status"]="Corrispondenza dichiarata e confermata dall'utente"
        row["identity_source"]="Verifica manuale dell'utente; "+row.get("identity_source","")
        row["confirmed"]=True
    return row

def manual_listing(isin,ticker,kind="ETP"):
    isin=isin.strip().upper(); ticker=ticker.strip().upper()
    if isin and not valid_isin(isin): raise ValueError("ISIN non valido.")
    if kind not in {"ETP","STOCK","INDEX"}: raise ValueError("Tipo non supportato.")
    if not re.fullmatch(r"\^?[A-Z0-9][A-Z0-9.=-]{0,29}",ticker) or valid_isin(ticker):
        raise ValueError("Inserisci un ticker Yahoo con la borsa corretta, ad es. SWDA.MI.")
    known=next((r for r in starter_rows() if r["ticker"]==ticker),None)
    if known and (isin and known["isin"]!=isin or kind!="ETP"): raise ValueError("Il ticker è associato a un altro ISIN nel catalogo.")
    if known: return known
    return {"isin":isin,"ticker":ticker,"name":ticker,"exchange":"","currency":"","type":kind,
            "identity_source":"Inserimento manuale utente","identity_status":"Conferma necessaria",
            "confirmed":False,"justetf_url":profile_url(isin) if isin and kind=="ETP" else ""}
