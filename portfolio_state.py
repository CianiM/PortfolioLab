"""Pure state and configuration logic. No Streamlit or network dependencies."""
from copy import deepcopy
from datetime import date
import json
import math
import re
from uuid import uuid4
from etf_catalog import valid_isin, profile_url, starter_rows, instrument_kind

from benchmark_library import (MODELS, MAX_BENCHMARKS, MAX_SAVED, catalog_registry, custom_slot, model_slot)

from cashflows import (BUDGET_MODES, STRATEGIES, ALLOCATION_MODES, slot_mode, sync_weights, copy_options, checked_number, amount_total)

SCHEMA = "portfolio_lab_config/v3"
LIMIT = 5
MAX_ITEMS = 100
REBALANCES = ["Annuale", "Trimestrale", "Mensile", "Nessuno"]
SOURCES = ["Yahoo Finance", "CSV in EUR"]

def uid():
    return uuid4().hex

def new_slot(index):
    return {"id":uid(), "name":f"Portafoglio {chr(65+index)}", "items":[]}

def new_item(ticker, weight):
    return {"id":uid(),"ticker":ticker,"weight":float(weight)}

def new_workspace():
    return {"count":1,"slots":[new_slot(i) for i in range(LIMIT)],"benchmarks":[], "saved_benchmarks":[]}

def default_settings():
    return {"start":"2017-01-01","end":date.today().isoformat(),"initial":3000.,
            "payment":200.,"budget_mode":"Comune","rebalance":"Annuale","risk_free_pct":0.,"source":SOURCES[0]}

def ticker_ok(ticker):
    return isinstance(ticker,str) and bool(re.fullmatch(r"\^?[A-Z0-9][A-Z0-9.=-]{0,29}",ticker)) and not valid_isin(ticker)

def item_kind(record):
    return instrument_kind(record.get("type",""))

def validate_instrument(record, benchmark=False):
    kind=item_kind(record)
    if kind not in ({"ETP","STOCK","INDEX"} if benchmark else {"ETP","STOCK"}):
        raise ValueError("Strumento non supportato qui. Usa ETF/ETC/ETN o azioni; indici solo come benchmark. Obbligazioni singole escluse.")

def add_item(slot,record,weight,registry,benchmark=False):
    validate_instrument(record,benchmark)
    if benchmark and slot["items"] and (item_kind(record)=="INDEX" or any(item_kind(registry.get(i["ticker"],{}))=="INDEX" for i in slot["items"])):
        raise ValueError("Un indice può essere solo un benchmark singolo al 100%.")
    ticker=record["ticker"]
    if not ticker_ok(ticker): raise ValueError("Ticker Yahoo non valido.")
    if not math.isfinite(float(weight)) or not 0<=float(weight)<=100: raise ValueError("Peso non valido.")
    if len(slot["items"])>=MAX_ITEMS: raise ValueError("Limite di 100 strumenti per portafoglio.")
    for item in slot["items"]:
        existing=registry.get(item["ticker"],{})
        if item["ticker"]==ticker or (record.get("isin") and record["isin"]==existing.get("isin")):
            raise ValueError("Strumento già presente: mantieni una sola quotazione per ISIN.")
    slot["items"].append(new_item(ticker,weight))

def equalize(slot):
    if not slot["items"]: return
    base,extra=divmod(10000,len(slot["items"]))
    for i,item in enumerate(slot["items"]): item["weight"]=(base+(i<extra))/100

def duplicate(workspace,slot_id):
    slots=workspace["slots"]
    source=next(s for s in slots[:workspace["count"]] if s["id"]==slot_id)
    indexes=[i for i,s in enumerate(slots) if s["id"]!=slot_id and not s["items"]]
    if not indexes: raise ValueError("Nessuna scheda vuota disponibile. Libera prima un portafoglio.")
    idx=indexes[0]
    target=slots[idx]
    names={s["name"].casefold() for s in slots}
    root=(source["name"][:65] or "Portafoglio")+" (copia)"
    name=root; n=2
    while name.casefold() in names:
        name=f"{root} {n}"; n+=1
    target["name"]=name
    target["items"]=[new_item(x["ticker"],x["weight"]) for x in source["items"]]
    copy_options(source,target)
    if idx>=workspace["count"]:
        slots.insert(workspace["count"],slots.pop(idx))
        workspace["count"]+=1

def _materialize_slots(slots,registry,benchmark=False):
    result={}; errors=[]
    names=set()
    for i,slot in enumerate(slots,1):
        name=slot["name"].strip()
        label=name or f"Portafoglio {i}"
        if not name or name.casefold() in names: errors.append(f"{label}: assegna un nome non vuoto e univoco.")
        names.add(name.casefold())
        if not slot["items"]:
            errors.append(f"{label}: aggiungi almeno uno strumento."); continue
        if slot_mode(slot)=="Euro":
            try:
                checked_number(amount_total(slot),"money")
                sync_weights(slot)
            except ValueError as exc: errors.append(f"{label}: {exc}")
        total=sum(x["weight"] for x in slot["items"])
        if not math.isclose(total,100,abs_tol=.001): errors.append(f"{label}: somma pesi {total:.2f}%, deve essere 100%.")
        seen=set(); ids=set()
        for item in slot["items"]:
            t=item["ticker"]; w=item["weight"]; record=registry.get(t,{})
            try:
                if not ticker_ok(t) or not math.isfinite(w) or not 0<=w<=100: raise ValueError("Ticker o peso non valido.")
                validate_instrument(record,benchmark)
                if t in seen or (record.get("isin") and record["isin"] in ids):
                    raise ValueError("Strumento duplicato.")
                seen.add(t)
                if record.get("isin"): ids.add(record["isin"])
            except ValueError as exc: errors.append(f"{label} / {t}: {exc}")
        if total>0 and name: result[name]={x["ticker"]:x["weight"]/total for x in slot["items"] if x["weight"]>0}
        if benchmark and any(item_kind(registry.get(x["ticker"],{}))=="INDEX" for x in slot["items"]) and len(slot["items"])!=1:
            errors.append(f"{label}: un indice deve essere l'unico strumento al 100%.")
        if benchmark and slot.get("model_id"):
            model=MODELS.get(slot["model_id"])
            if not model or model["weights"]!={x["ticker"]:x["weight"] for x in slot["items"]} or model["name"]!=name:
                errors.append(f"{label}: modello del catalogo alterato; duplica in un benchmark personalizzato.")
    if errors: raise ValueError("\n".join(errors))
    return result

def materialize(workspace,registry):
    return _materialize_slots(workspace["slots"][:workspace["count"]],registry)

def materialize_benchmarks(workspace,registry):
    slots=workspace["benchmarks"]
    if len(slots)>MAX_BENCHMARKS: raise ValueError("Massimo 3 benchmark.")
    return _materialize_slots(slots,registry,True)

def migrate_workspace(workspace):
    if "benchmarks" not in workspace:
        b=workspace.pop("benchmark","")
        workspace["benchmarks"]=[custom_slot(b,[{"ticker":b,"weight":100}])] if b else []
    workspace.setdefault("saved_benchmarks",[])
    return workspace

def default_registry():
    return {**{r["ticker"]:r for r in starter_rows()},**catalog_registry()}

def dump_config(workspace,registry,settings):
    workspace=migrate_workspace(deepcopy(workspace))
    for slot in workspace["slots"]+workspace["benchmarks"]+workspace["saved_benchmarks"]: sync_weights(slot)
    tickers={x["ticker"] for s in workspace["slots"]+workspace["benchmarks"]+workspace["saved_benchmarks"] for x in s["items"]}
    return json.dumps({"schema":SCHEMA,"workspace":workspace,"instruments":{t:registry[t] for t in sorted(tickers)},
                       "settings":settings},ensure_ascii=False,indent=2,allow_nan=False).encode("utf-8")

def _number(value,lo,hi):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError("Valore numerico fuori intervallo nella configurazione.")
    return float(value)

def _string(value,maxlen):
    if not isinstance(value,str) or len(value)>maxlen: raise ValueError("Testo non valido nella configurazione.")
    return value

def load_config(data):
    """Validate all fields before modifying any session state; regenerate UI IDs."""
    if len(data)>1_000_000: raise ValueError("Configurazione troppo grande (massimo 1 MB).")
    try:
        obj=json.loads(data)
        if obj["schema"] not in (SCHEMA,"portfolio_lab_config/v1","portfolio_lab_config/v2"): raise ValueError("Schema non riconosciuto: usa il JSON configurazione, non il JSON analisi.")
        w=obj["workspace"]; count=w["count"]
        if type(count) is not int or not 1<=count<=LIMIT or len(w["slots"])!=LIMIT: raise ValueError("Numero di schede non valido.")
        registry=default_registry()
        if len(obj["instruments"])>(LIMIT+MAX_BENCHMARKS+MAX_SAVED)*MAX_ITEMS: raise ValueError("Troppi strumenti.")
        for t,r in obj["instruments"].items():
            if not ticker_ok(t) or r["ticker"]!=t: raise ValueError("Ticker non valido.")
            isin=_string(r.get("isin","") or "",12)
            if isin and not valid_isin(isin): raise ValueError(f"{t}: ISIN non valido.")
            typ=_string(r["type"],40)
            if item_kind({"type":typ}) not in {"ETP","STOCK","INDEX"}: raise ValueError(f"{t}: tipo non supportato.")
            known=registry.get(t)
            if known and (isin and isin!=known["isin"] or item_kind(known)!=item_kind({"type":typ})):
                raise ValueError(f"{t}: conflitto con il catalogo locale.")
            registry[t]=known or {"ticker":t,"isin":isin,"name":_string(r.get("name",t),240),
                "exchange":_string(r.get("exchange","") or "",100),"currency":_string(r.get("currency","") or "",12),
                "type":typ,"identity_source":"Import configurazione (dati dichiarati)",
                "identity_status":"Identità importata, non riconvalidata","confirmed":False,
                "justetf_url":profile_url(isin) if isin and item_kind({"type":typ})=="ETP" else ""}
        def restore_options(raw,dest):
            mode=raw.get("allocation_mode","Percentuale")
            if mode not in ALLOCATION_MODES or (dest.get("model_id") and mode!="Percentuale"):
                raise ValueError("Modalità allocazione non valida.")
            dest["allocation_mode"]=mode
            if mode=="Euro":
                for x,y in zip(raw["items"],dest["items"]):
                    y["amount"]=checked_number(x["amount"],"money")
                sync_weights(dest)
            f=raw.get("funding")
            if f is not None:
                if f["strategy"] not in STRATEGIES: raise ValueError("Strategia flussi non valida.")
                dest["funding"]={"strategy":f["strategy"],"initial":checked_number(f["initial"],"money"),"payment":checked_number(f["payment"],"money")}
        out=new_workspace(); out["count"]=count
        for dest,s in zip(out["slots"],w["slots"]):
            dest["name"]=_string(s["name"],80)
            if not isinstance(s["items"],list) or len(s["items"])>MAX_ITEMS: raise ValueError("Troppi strumenti in una scheda.")
            for x in s["items"]:
                t=x["ticker"]
                if t not in obj["instruments"]: raise ValueError(f"{t}: identità mancante.")
                weight=_number(x["weight"],0,100) if slot_mode(s)=="Euro" else checked_number(x["weight"],"weight")
                add_item(dest,registry[t],weight,registry)
            restore_options(s,dest)
        w=migrate_workspace(w)
        def import_benchmarks(key,limit):
            raw=w[key]
            if not isinstance(raw,list) or len(raw)>limit: raise ValueError("Numero benchmark non valido.")
            slots=[]
            for item in raw:
                name=_string(item["name"],80)
                m_id=item.get("model_id")
                derived=item.get("derived_from") or m_id
                if derived is not None: derived=_string(derived,80)
                dest=custom_slot(name,derived_from=derived if derived in MODELS else None)
                if not isinstance(item["items"],list) or len(item["items"])>MAX_ITEMS: raise ValueError("Troppi strumenti nel benchmark.")
                for x in item["items"]:
                    t=x["ticker"]
                    if t not in obj["instruments"]: raise ValueError(f"{t}: identità mancante.")
                    weight=_number(x["weight"],0,100) if slot_mode(item)=="Euro" else checked_number(x["weight"],"weight")
                    add_item(dest,registry[t],weight,registry,True)
                if m_id and key=="benchmarks":
                    m=MODELS.get(m_id)
                    if m and m["name"]==name and m["weights"]=={i["ticker"]:i["weight"] for i in dest["items"]}:
                        dest=model_slot(m_id)
                restore_options(item,dest)
                slots.append(dest)
            return slots
        out["benchmarks"]=import_benchmarks("benchmarks",MAX_BENCHMARKS)
        out["saved_benchmarks"]=import_benchmarks("saved_benchmarks",MAX_SAVED)
        _materialize_slots(out["saved_benchmarks"],registry,True) if out["saved_benchmarks"] else None
        s=obj["settings"]; settings=default_settings()
        for k,min_date in [("start",date(1990,1,1)),("end",date(1990,1,2))]:
            d=date.fromisoformat(s[k])
            if not min_date<=d<=date.today(): raise ValueError("Data fuori intervallo.")
            settings[k]=d.isoformat()
        for k in ("initial","payment"): settings[k]=checked_number(s[k],"money")
        settings["risk_free_pct"]=checked_number(s["risk_free_pct"],"risk_free")
        settings["budget_mode"]=s.get("budget_mode","Comune")
        if settings["budget_mode"] not in BUDGET_MODES: raise ValueError("Modalità budget non valida.")
        if s["rebalance"] not in REBALANCES or s["source"] not in SOURCES: raise ValueError("Opzione non valida.")
        settings.update(rebalance=s["rebalance"],source=s["source"])
        return out,registry,settings
    except (KeyError,TypeError,AttributeError,OverflowError) as exc:
        raise ValueError("Struttura del JSON configurazione non valida.") from exc
