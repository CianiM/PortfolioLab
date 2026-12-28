import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.express as px
import plotly.graph_objects as go
from datetime import date

st.set_page_config(page_title="ETF Portfolio Lab", page_icon="📈", layout="wide")

TICKERS = {
    "SWDA": "SWDA.MI",
    "EIMI": "EIMI.MI",
    "IWMO": "IWMO.MI",
    "MVOL": "MVOL.MI",
}
DEFAULT_PORTFOLIOS = {
    "A · Tradizionale": {"SWDA": 80, "EIMI": 20, "IWMO": 0, "MVOL": 0},
    "B · Momentum": {"SWDA": 70, "EIMI": 20, "IWMO": 10, "MVOL": 0},
    "C · Multifattoriale": {"SWDA": 60, "EIMI": 20, "IWMO": 10, "MVOL": 10},
}

@st.cache_data(ttl=3600, show_spinner=False)
def download_monthly_prices(start_date, end_date):
    # Yahoo's end date is exclusive; include the requested final date.
    end_exclusive = pd.Timestamp(end_date) + pd.Timedelta(days=1)
    raw = yf.download(
        list(TICKERS.values()),
        start=pd.Timestamp(start_date).strftime("%Y-%m-%d"),
        end=end_exclusive.strftime("%Y-%m-%d"),
        interval="1d",
        auto_adjust=True,
        actions=False,
        progress=False,
        threads=True,
    )
    if raw.empty:
        raise RuntimeError("Yahoo Finance non ha restituito dati. Riprova più tardi.")
    if isinstance(raw.columns, pd.MultiIndex):
        lvl0 = raw.columns.get_level_values(0)
        if "Close" in lvl0:
            daily = raw["Close"].copy()
        else:
            raise RuntimeError("Formato dei dati Yahoo non riconosciuto.")
    else:
        raise RuntimeError("Yahoo Finance ha restituito un formato inatteso.")
    daily = daily.rename(columns={v: k for k, v in TICKERS.items()})
    missing = [k for k in TICKERS if k not in daily.columns or daily[k].dropna().empty]
    if missing:
        raise RuntimeError(
            "Quotazioni non disponibili per: " + ", ".join(missing) +
            ". Verifica i ticker o riprova."
        )
    daily.index = pd.to_datetime(daily.index).tz_localize(None)
    daily = daily.sort_index().ffill()
    monthly = daily.resample("ME").last()
    # Do not silently fill missing historical months before an ETF's inception.
    return monthly.dropna(how="all")


def simulate(prices, weights_pct, initial, monthly_payment, rebalance):
    weights = pd.Series(weights_pct, dtype=float) / 100.0
    weights = weights[weights > 0]
    assets = list(weights.index)
    p = prices[assets].dropna(how="any")
    if len(p) < 2:
        raise ValueError("Periodo comune insufficiente per gli ETF selezionati.")
    w = weights / weights.sum()

    holdings = pd.Series(0.0, index=assets)
    # Initial capital invested on first common monthly observation.
    first_date = p.index[0]
    first_px = p.iloc[0]
    for a in assets:
        holdings[a] = initial * w[a] / first_px[a]

    rows = []
    paid = initial
    for i, (dt, pxrow) in enumerate(p.iterrows()):
        if i > 0:
            # Monthly contribution is invested at the month-end observation.
            for a in assets:
                holdings[a] += monthly_payment * w[a] / pxrow[a]
            paid += monthly_payment

        # Annual rebalance on December month-end, after that month's contribution.
        if rebalance == "Annuale" and dt.month == 12:
            total = float((holdings * pxrow).sum())
            for a in assets:
                holdings[a] = total * w[a] / pxrow[a]

        total_value = float((holdings * pxrow).sum())
        rows.append((dt, total_value, paid))

    result = pd.DataFrame(rows, columns=["Data", "Valore", "Versato"]).set_index("Data")
    result["Profitto"] = result["Valore"] - result["Versato"]
    result["Indice_capitale"] = result["Valore"] / result["Valore"].iloc[0] * 100
    result["Drawdown"] = result["Indice_capitale"] / result["Indice_capitale"].cummax() - 1
    # Return series on portfolio value. Cash flows are at month-end; use a time-weighted
    # approximation that neutralizes the new contribution for risk metrics.
    r = []
    prev = None
    prev_paid = None
    for idx, row in result.iterrows():
        if prev is None:
            r.append(np.nan)
        else:
            contribution = row["Versato"] - prev_paid
            r.append((row["Valore"] - contribution) / prev - 1 if prev else np.nan)
        prev = row["Valore"]
        prev_paid = row["Versato"]
    result["Rendimento_TWR"] = r
    return result


def xirr(flows):
    # flows: list of (date, amount); negative deposits, positive final value
    dates = [x[0] for x in flows]
    amounts = [x[1] for x in flows]
    base = dates[0]
    def npv(rate):
        return sum(v / ((1 + rate) ** ((d - base).days / 365.25)) for d, v in flows)
    lo, hi = -0.9999, 20.0
    try:
        if npv(lo) * npv(hi) > 0:
            return np.nan
        for _ in range(250):
            mid = (lo + hi) / 2
            if npv(mid) > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    except Exception:
        return np.nan


def metric_row(name, data):
    ret = data["Rendimento_TWR"].dropna()
    years = (data.index[-1] - data.index[0]).days / 365.25
    cagr = (data["Valore"].iloc[-1] / data["Valore"].iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
    vol = ret.std(ddof=1) * np.sqrt(12) if len(ret) > 1 else np.nan
    sharpe = (ret.mean() * 12) / vol if vol and vol > 0 else np.nan
    downside = np.minimum(ret, 0)
    downside_dev = np.sqrt(np.mean(downside ** 2) * 12) if len(ret) else np.nan
    sortino = (ret.mean() * 12) / downside_dev if downside_dev and downside_dev > 0 else np.nan
    flows = [(data.index[0], -float(data["Versato"].iloc[0]))]
    for i in range(1, len(data)):
        delta = float(data["Versato"].iloc[i] - data["Versato"].iloc[i-1])
        if delta:
            flows.append((data.index[i], -delta))
    flows.append((data.index[-1], float(data["Valore"].iloc[-1])))
    return {
        "Portafoglio": name,
        "Valore finale (€)": data["Valore"].iloc[-1],
        "Versato (€)": data["Versato"].iloc[-1],
        "Guadagno (€)": data["Profitto"].iloc[-1],
        "XIRR PAC": xirr(flows),
        "CAGR portafoglio": cagr,
        "Volatilità ann.": vol,
        "Sharpe (RF 0%)": sharpe,
        "Sortino (RF 0%)": sortino,
        "Max drawdown": data["Drawdown"].min(),
    }


st.title("📈 ETF Portfolio Lab")
st.caption("Simulatore storico di PAC su ETF UCITS · dati Yahoo Finance · valori in EUR")

with st.sidebar:
    st.header("Impostazioni")
    start = st.date_input("Data iniziale", value=date(2017, 1, 1), min_value=date(2000, 1, 1))
    end = st.date_input("Data finale", value=date.today(), min_value=date(2017, 1, 2))
    initial = st.number_input("Capitale iniziale (€)", min_value=0.0, value=3000.0, step=500.0)
    payment = st.number_input("Versamento mensile (€)", min_value=0.0, value=200.0, step=25.0)
    rebalance = st.selectbox("Ribilanciamento", ["Annuale", "Nessuno"])
    st.divider()
    st.caption("Pesi dei portafogli modificabili")
    custom = st.checkbox("Modifica manualmente i pesi", value=False)

if end <= start:
    st.error("La data finale deve essere successiva alla data iniziale.")
    st.stop()

portfolios = {}
for name, defaults in DEFAULT_PORTFOLIOS.items():
    if custom:
        st.subheader(name)
        cols = st.columns(4)
        vals = {}
        for col, asset in zip(cols, TICKERS):
            with col:
                vals[asset] = st.number_input(f"{asset} (%)", min_value=0, max_value=100, value=defaults[asset], key=f"{name}_{asset}")
        if sum(vals.values()) != 100:
            st.warning(f"{name}: la somma dei pesi è {sum(vals.values())}%, deve essere 100%.")
            st.stop()
        portfolios[name] = vals
    else:
        portfolios[name] = defaults

if st.button("▶ Esegui backtest", type="primary", use_container_width=True):
    try:
        with st.spinner("Scaricamento delle quotazioni e simulazione in corso..."):
            monthly_prices = download_monthly_prices(start, end)
            # Ensure all four ETF prices are shown; each portfolio uses only its selected assets.
            outputs = {}
            metrics = []
            for name, weights in portfolios.items():
                outputs[name] = simulate(monthly_prices, weights, initial, payment, rebalance)
                metrics.append(metric_row(name, outputs[name]))
            st.session_state["outputs"] = outputs
            st.session_state["metrics"] = pd.DataFrame(metrics).set_index("Portafoglio")
            st.session_state["prices"] = monthly_prices
            st.session_state["params"] = {
                "start": str(start), "end": str(end), "initial": initial,
                "payment": payment, "rebalance": rebalance
            }
    except Exception as e:
        st.error(f"Errore durante il backtest: {e}")

if "outputs" in st.session_state:
    outputs = st.session_state["outputs"]
    summary = st.session_state["metrics"]
    st.success("Backtest completato.")
    st.subheader("Risultati principali")
    display = summary.copy()
    pct_cols = ["XIRR PAC", "CAGR portafoglio", "Volatilità ann.", "Sharpe (RF 0%)", "Sortino (RF 0%)", "Max drawdown"]
    for c in pct_cols:
        display[c] = display[c].map(lambda x: f"{x:.2%}" if pd.notna(x) and c not in ["Sharpe (RF 0%)", "Sortino (RF 0%)"] else (f"{x:.2f}" if pd.notna(x) else "n/d"))
    for c in ["Valore finale (€)", "Versato (€)", "Guadagno (€)"]:
        display[c] = display[c].map(lambda x: f"€ {x:,.0f}")
    st.dataframe(display, use_container_width=True)

    st.subheader("Evoluzione del capitale")
    fig = go.Figure()
    for name, df in outputs.items():
        fig.add_trace(go.Scatter(x=df.index, y=df["Valore"], mode="lines", name=name))
    fig.update_layout(xaxis_title="Data", yaxis_title="Valore (€)", hovermode="x unified", legend_title="Portafoglio")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Drawdown")
    fig_dd = go.Figure()
    for name, df in outputs.items():
        fig_dd.add_trace(go.Scatter(x=df.index, y=df["Drawdown"] * 100, mode="lines", name=name))
    fig_dd.update_layout(xaxis_title="Data", yaxis_title="Drawdown (%)", hovermode="x unified")
    st.plotly_chart(fig_dd, use_container_width=True)

    st.subheader("Rendimenti mensili time-weighted")
    fig_ret = go.Figure()
    for name, df in outputs.items():
        fig_ret.add_trace(go.Scatter(x=df.index, y=df["Rendimento_TWR"] * 100, mode="lines", name=name))
    fig_ret.update_layout(xaxis_title="Data", yaxis_title="Rendimento mensile (%)", hovermode="x unified")
    st.plotly_chart(fig_ret, use_container_width=True)

    st.subheader("Esporta i dati")
    for name, df in outputs.items():
        st.download_button(
            f"Scarica {name} (CSV)",
            data=df.to_csv().encode("utf-8"),
            file_name=f"{name.replace(' ', '_')}_backtest.csv",
            mime="text/csv",
            key=f"download_{name}",
        )
    st.download_button(
        "Scarica riepilogo metriche (CSV)",
        data=st.session_state["metrics"].to_csv().encode("utf-8"),
        file_name="riepilogo_backtest.csv",
        mime="text/csv",
    )
    st.download_button(
        "Scarica prezzi mensili (CSV)",
        data=st.session_state["prices"].to_csv().encode("utf-8"),
        file_name="prezzi_mensili.csv",
        mime="text/csv",
    )
    st.caption("Dati aggiornati tramite Yahoo Finance. I risultati sono storici e non costituiscono previsioni.")

else:
    st.info("Imposta i parametri nella barra laterale e premi «Esegui backtest».")
    st.markdown("""
    **Portafogli preimpostati**
    - **A · Tradizionale:** 80% SWDA · 20% EIMI
    - **B · Momentum:** 70% SWDA · 20% EIMI · 10% IWMO
    - **C · Multifattoriale:** 60% SWDA · 20% EIMI · 10% IWMO · 10% MVOL

    Il modello usa prezzi adjusted in EUR, investimenti mensili a fine mese e ribilanciamento annuale.
    """)
