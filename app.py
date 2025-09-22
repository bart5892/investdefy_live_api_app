
import streamlit as st
import pandas as pd
import numpy as np
import requests
import altair as alt

st.set_page_config(layout="wide", page_title="InvestDEFY Trade Opportunity Monitor")

st.title("📈 InvestDEFY Daily Trade Opportunity Monitor")

# Sidebar inputs
st.sidebar.header("API Settings")
api_key = st.sidebar.text_input("InvestDEFY API Key", type="password")
base_url = "https://api.investdefy.com/v1"

strategy_types = st.sidebar.multiselect(
    "Select Strategy Type(s)",
    ["Funding Arbitrage", "Calendar Spreads", "STARS Pairs", "Volatility Surface"],
    default=["Funding Arbitrage", "Calendar Spreads", "STARS Pairs", "Volatility Surface"]
)

# Map strategy names to endpoints
strategy_endpoints = {
    "Funding Arbitrage": "/opportunities/funding-arb",
    "Calendar Spreads": "/opportunities/calendar-spreads",
    "STARS Pairs": "/opportunities/stars-pairs",
    "Volatility Surface": "/opportunities/vol-surface"
}

@st.cache_data(ttl=600)
def fetch_strategy_data(strategy_name):
    endpoint = strategy_endpoints.get(strategy_name)
    if endpoint is None or not api_key:
        return pd.DataFrame()
    headers = {"Authorization": f"Bearer {api_key}"}
    url = base_url + endpoint
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            st.warning(f"Failed to fetch {strategy_name} data: {response.status_code}")
            return pd.DataFrame()
        df = pd.DataFrame(response.json())
        if "asset" not in df.columns:
            df["asset"] = df.index
        df["strategy"] = strategy_name
        return df
    except Exception as e:
        st.error(f"Error fetching {strategy_name}: {e}")
        return pd.DataFrame()

# Combine all selected strategies
df_list = []
for strat in strategy_types:
    df = fetch_strategy_data(strat)
    if not df.empty:
        df_list.append(df)

if not df_list:
    st.warning("No data returned. Check your API key or selected strategies.")
    st.stop()

df_all = pd.concat(df_list, ignore_index=True)

# Basic ranking
required_cols = ["sharpe", "z_score", "expected_pnl_pct"]
for col in required_cols:
    if col not in df_all.columns:
        df_all[col] = np.nan

df_all["rank_score"] = (
    0.5 * df_all["sharpe"].fillna(0)
    + 0.3 * df_all["z_score"].fillna(0)
    + 0.2 * df_all["expected_pnl_pct"].fillna(0)
)
df_all = df_all.sort_values(by="rank_score", ascending=False)

# Show DataFrame
st.subheader("📊 Ranked Trade Opportunities")
st.dataframe(
    df_all[["strategy", "asset", "z_score", "sharpe", "expected_pnl_pct", "rank_score"]],
    use_container_width=True
)

# Chart
st.subheader("📈 Opportunity Chart")
top_n = st.slider("Number of top opportunities to chart", min_value=1, max_value=20, value=5)
chart_df = df_all.head(top_n)

chart = alt.Chart(chart_df).mark_bar().encode(
    x=alt.X("asset:N", sort="-y"),
    y=alt.Y("expected_pnl_pct:Q"),
    color="strategy:N",
    tooltip=["strategy", "asset", "z_score", "sharpe", "expected_pnl_pct"]
).properties(width=800, height=400)

st.altair_chart(chart)

# Backtest stub
st.subheader("🧪 Backtest Opportunity")
selected = st.selectbox("Select asset to simulate", df_all["asset"].unique())
st.info(f"Backtesting placeholder for {selected}. Live data required for simulation.")
