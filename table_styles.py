"""Presentation only: rank comparable finite values, never formatted strings."""
from collections import defaultdict
import numpy as np
import pandas as pd

BEST_BG="#BDEBC9"
BEST_FG="#153D25"
WORST_BG="#F5B7BE"
WORST_FG="#631D28"
BEST=f"background-color: {BEST_BG}; color: {BEST_FG};"
WORST=f"background-color: {WORST_BG}; color: {WORST_FG};"


def extrema_styles(display, numeric, directions, groups=None):
    """Return a CSS matrix. Only columns with an explicit objective are ranked.

    ``groups[col]`` (optional) identifies comparable rows within a column.
    None means exclude the row. At least two finite distinct displayed values
    are required. Ties at display precision share a color; all-equal is neutral.
    DataFrame indices and column labels must match by position where ranked.
    """
    if not display.index.equals(numeric.index) or not display.columns.is_unique or not numeric.columns.is_unique:
        raise ValueError("Tabelle di confronto non allineate.")
    styles=pd.DataFrame("",index=display.index,columns=display.columns)
    groups=groups or {}
    for col,direction in directions.items():
        if direction not in ("max","min") or col not in numeric.columns or col not in display.columns:
            raise ValueError("Colonna o direzione di confronto non valida.")
        column=display.columns.get_loc(col)
        vals=pd.to_numeric(numeric[col],errors="coerce").to_numpy(dtype=float,na_value=np.nan)
        labels=display[col].tolist()
        keys=groups.get(col,["all"]*len(display))
        if len(keys)!=len(display): raise ValueError("Gruppi di confronto non allineati.")
        buckets=defaultdict(list)
        for i,k in enumerate(keys):
            if k is not None and np.isfinite(vals[i]): buckets[k].append(i)
        for indices in buckets.values():
            if len(indices)<2: continue
            lo=min(indices,key=lambda i:vals[i]); hi=max(indices,key=lambda i:vals[i])
            # Keep rounded equal display values consistent, even when the raw
            # floats differ by much less than the visible precision.
            if vals[lo]==vals[hi] or labels[lo]==labels[hi]: continue
            best,worst=(hi,lo) if direction=="max" else (lo,hi)
            for i in indices:
                if vals[i]==vals[best] or labels[i]==labels[best]: styles.iat[i,column]=BEST
                elif vals[i]==vals[worst] or labels[i]==labels[worst]: styles.iat[i,column]=WORST
    return styles


def ranked_table(display,numeric,directions,groups=None):
    """Streamlit understands Pandas Styler background/text colors.

    The display dataframe (including Italian currency/percentage formatting)
    is unchanged; numeric values are used only to choose cell colors.
    """
    colors=extrema_styles(display,numeric,directions,groups)
    return display.style.apply(lambda _:colors,axis=None)
