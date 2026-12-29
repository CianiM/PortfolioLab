"""Validation, exact cent allocations and independent PAC/PIC schedules."""
from decimal import Decimal, InvalidOperation
from copy import deepcopy
import re

MAX_EUR = 1_000_000_000_000
BUDGET_MODES = ["Comune", "Indipendente"]
STRATEGIES = ["PAC", "PIC"]
ALLOCATION_MODES = ["Percentuale", "Euro"]
# All free-form numeric widgets use these same limits.
LIMITS = {"money": (0, MAX_EUR), "weight": (0, 100), "risk_free": (-99, 100)}

def parse_numeric(raw, kind):
    """No coercion, clipping, exponent, thousands separators, NaN or Infinity."""
    lo, hi = LIMITS[kind]
    if not isinstance(raw, str) or len(raw)>40:
        raise ValueError("Inserisci un numero valido (massimo 2 decimali).")
    s=raw.strip()
    if not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]{1,2})?",s):
        raise ValueError("Inserisci un numero, senza lettere o separatori delle migliaia (massimo 2 decimali).")
    try:
        v=Decimal(s.replace(",","."))
    except InvalidOperation as exc:
        raise ValueError("Numero non valido.") from exc
    if not Decimal(lo)<=v<=Decimal(hi):
        raise ValueError(f"Valore fuori intervallo: da {lo:,} a {hi:,}.".replace(","," "))
    return float(v)

def numeric_text(value):
    return f"{value:.2f}".replace(".",",")

def checked_number(value, kind):
    if isinstance(value,bool) or not isinstance(value,(int,float)):
        raise ValueError("Valore numerico non valido.")
    d=Decimal(str(value))
    lo,hi=LIMITS[kind]
    if not d.is_finite() or not Decimal(lo)<=d<=Decimal(hi) or d*100!=(d*100).to_integral_value():
        raise ValueError("Valore numerico non valido: controlla intervallo e massimo 2 decimali.")
    return float(d)

def cents(value):
    return int(Decimal(str(checked_number(value,"money")))*100)

def apportion(total_units, weights):
    """Largest remainder, deterministic, exact total even for 1 cent / many assets."""
    if not weights: return []
    ds=[Decimal(str(w)) for w in weights]
    sumw=sum(ds)
    if sumw<=0: return [0]*len(ds)
    quotas=[Decimal(total_units)*d/sumw for d in ds]
    units=[int(q) for q in quotas]
    remaining=total_units-sum(units)
    if not 0<=remaining<=len(units): raise ValueError("Ripartizione non valida.")
    for i in sorted(range(len(units)),key=lambda i:(-(quotas[i]-units[i]),i))[:remaining]:
        units[i]+=1
    return units

def slot_mode(slot):
    return slot.get("allocation_mode","Percentuale")

def amount_total(slot):
    return sum(cents(i.get("amount",0)) for i in slot["items"])/100

def sync_weights(slot):
    if slot_mode(slot)!="Euro": return
    total=amount_total(slot)
    for i in slot["items"]:
        i["weight"]=(i.get("amount",0)/total*100) if total>0 else 0.

def ensure_funding(slot,settings):
    if slot.get("funding") is None:
        slot["funding"]={"strategy":"PIC" if settings["payment"]==0 else "PAC",
                         "initial":settings["initial"],"payment":settings["payment"]}
    return slot["funding"]

def shared_terms(settings):
    return {"strategy":"PIC" if settings["payment"]==0 else "PAC",
            "initial":settings["initial"],"payment":settings["payment"]}

def terms(slot,settings,validate=True):
    """Use common schedule, or own PAC/PIC. Euro entries set own target amount."""
    independent=settings.get("budget_mode","Comune")=="Indipendente"
    f=ensure_funding(slot,settings) if independent else shared_terms(settings)
    result={"strategy":f["strategy"],"initial":f["initial"],"payment":0. if f["strategy"]=="PIC" else f["payment"]}
    if independent and slot_mode(slot)=="Euro":
        total=amount_total(slot)
        result["initial" if f["strategy"]=="PIC" else "payment"]=total
    if validate:
        for k in ("initial","payment"): checked_number(result[k],"money")
        if result["strategy"]=="PAC" and result["payment"]<=0:
            raise ValueError("Rata PAC deve essere positiva; per un versamento unico scegli PIC.")
        if result["initial"]+result["payment"]<=0:
            raise ValueError("Inserisci almeno un versamento positivo.")
        if slot_mode(slot)=="Euro" and not independent and cents(amount_total(slot))!=cents(target_budget(result)):
            raise ValueError("Somma importi in euro diversa dal budget comune; adegua la ripartizione o il budget.")
    return result

def target_budget(f):
    return f["initial"] if f["strategy"]=="PIC" else f["payment"]

def switch_mode(slot,mode,settings):
    previous=slot_mode(slot)
    if previous==mode: return
    if slot.get("model_id") or mode not in ALLOCATION_MODES:
        raise ValueError("Modalità di composizione non valida.")
    if mode=="Euro":
        budget=target_budget(terms(slot,settings,False))
        weights=[i["weight"] for i in slot["items"]]
        total=sum(weights)
        if abs(total-100)<.001:
            units=apportion(cents(budget),weights)
        else:
            # Partial allocation is preserved; no silent normalization.
            units=[min(MAX_EUR*100,int(Decimal(cents(budget))*Decimal(str(w))/100)) for w in weights]
        for i,u in zip(slot["items"],units): i["amount"]=u/100
        slot["allocation_mode"]=mode
        sync_weights(slot)
    else:
        f=terms(slot,settings,False)
        checked_number(amount_total(slot),"money")
        if settings.get("budget_mode")=="Indipendente":
            own=ensure_funding(slot,settings)
            own["initial" if f["strategy"]=="PIC" else "payment"]=target_budget(f)
        total=amount_total(slot)
        units=apportion(10000,[i.get("amount",0) for i in slot["items"]]) if total else [0]*len(slot["items"])
        for i,u in zip(slot["items"],units):
            i["weight"]=u/100
            i.pop("amount",None)
        slot["allocation_mode"]=mode

def distribute_euros(slot,budget,weights):
    for i,u in zip(slot["items"],apportion(cents(budget),weights)): i["amount"]=u/100
    sync_weights(slot)

def copy_options(source,target):
    target["allocation_mode"]=slot_mode(source)
    if source.get("funding") is not None: target["funding"]=deepcopy(source["funding"])
    else: target.pop("funding",None)
    if slot_mode(source)=="Euro":
        for old,new in zip(source["items"],target["items"]): new["amount"]=old.get("amount",0.)
        sync_weights(target)

def funding_maps(workspace,settings):
    """Only active slots; names are kept separate by role."""
    maps={}
    for role,slots in (("portfolios",workspace["slots"][:workspace["count"]]),("benchmarks",workspace["benchmarks"])):
        maps[role]={}
        for s in slots:
            try: f=terms(s,settings)
            except ValueError as exc: raise ValueError(f"{s['name']}: {exc}") from exc
            maps[role][s["name"].strip()]={**f,"allocation_mode":slot_mode(s),
                "amounts_eur":{i["ticker"]:i["amount"] for i in s["items"]} if slot_mode(s)=="Euro" else None,
                "amount_basis":"initial" if f["strategy"]=="PIC" else "monthly"}
    return maps
