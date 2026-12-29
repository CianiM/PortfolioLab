"""Static, sourced benchmark library. No network or AI calls."""
from copy import deepcopy
from pathlib import Path
import json
from uuid import uuid4
from etf_catalog import valid_isin

_data=json.loads(Path(__file__).with_name("benchmark_library.json").read_text(encoding="utf-8"))
MODELS={m["id"]:m for m in _data["models"]}
INSTRUMENTS=_data["instruments"]
MAX_BENCHMARKS=3
MAX_SAVED=50
CATEGORIES=("Storici e classici","Modelli esterni","Personalizzati")
assert len(MODELS)==len(_data["models"])
for m in MODELS.values():
    assert abs(sum(m["weights"].values())-100)<1e-8 and all(w>0 for w in m["weights"].values())
    assert len({INSTRUMENTS[t]["isin"] for t in m["weights"]})==len(m["weights"])
assert all(valid_isin(i["isin"]) and t==i["ticker"] for t,i in INSTRUMENTS.items())

def catalog_registry():
    return deepcopy(INSTRUMENTS)

def model_slot(model_id):
    model=MODELS[model_id]
    return {"id":uuid4().hex,"name":model["name"],"model_id":model_id,"derived_from":None,
            "items":[{"id":uuid4().hex,"ticker":t,"weight":w} for t,w in model["weights"].items()]}

def custom_slot(name="Benchmark personalizzato",items=(),derived_from=None):
    return {"id":uuid4().hex,"name":name,"model_id":None,"derived_from":derived_from,
            "items":[{"id":uuid4().hex,"ticker":i["ticker"],"weight":float(i["weight"])} for i in items]}

def unique_name(name, slots):
    names={s["name"].strip().casefold() for s in slots}
    root=name[:70]; n=root; k=2
    while n.casefold() in names:
        n=f"{root} ({k})"; k+=1
    return n

def clone_custom(slot,slots):
    return custom_slot(unique_name(slot["name"]+" (copia)",slots),slot["items"],slot.get("model_id") or slot.get("derived_from"))

def provenance(slot):
    model_id=slot.get("model_id")
    derived=slot.get("derived_from")
    model=MODELS.get(model_id or derived)
    return {"origin":"catalogo" if model_id else "personalizzato","model_id":model_id,"derived_from":derived,
            "model_name":model["name"] if model else None,"category":model["category"] if model else "Personalizzati",
            "source_url":model["source_url"] if model else None,
            "model_type":model["model_type"] if model else "Allocazione utente",
            "notes":model["notes"] if model else "",
            "source_weights":model["weights"] if model else None,
            "allocation_modified":bool(not model_id and derived)}
