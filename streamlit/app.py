import os
import pandas as pd
import plotly.express as px
import streamlit as st

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl — Night Delivery Dashboard")
st.caption("Night = 00:00-04:00 IST | Since launch = 28 Sep 2026 se")

# KPI cards (verified numbers)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cleaned Delivered Orders", "316,981")
c2.metric("Night Share (since launch)", "16.89%")
c3.metric("Night Margin / Order", "-₹21.52")
c4.metric("Day Margin / Order", "+₹97.17")

city = pd.read_csv(os.path.join(BASE, "city_night_economics.csv"))
selected = st.sidebar.multiselect("City chuno", city["city"].unique(), default=list(city["city"].unique()))
city_f = city[city["city"].isin(selected)]

st.subheader("City-wise Night Margin (₹ per order)")
fig = px.bar(city_f, x="city", y="contribution_per_order", color="contribution_per_order",
             color_continuous_scale="RdYlGn", text="contribution_per_order")
st.plotly_chart(fig, use_container_width=True)
st.dataframe(city_f, use_container_width=True)

st.subheader("Margin Waterfall — Night vs Day")
wf = pd.read_csv(os.path.join(BASE, "margin_waterfall.csv"))
period = st.radio("Period", ["Night", "Day"], horizontal=True)
st.plotly_chart(px.bar(wf[wf.period == period], x="category", y="amount_per_order",
                       color="amount_per_order", color_continuous_scale="RdYlGn"),
                use_container_width=True)

st.subheader("Free Delivery Experiment")
exp = pd.read_csv(os.path.join(BASE, "experiment_summary.csv"))
st.plotly_chart(px.bar(exp, x="experiment_group", y="orders_per_user", text="orders_per_user"),
                use_container_width=True)
st.write("Lift: **+14.85%** night orders per assigned user (free_delivery vs control)")

st.subheader("Data Cleaning Funnel")
fun = pd.read_csv(os.path.join(BASE, "cleaning_funnel.csv"))
st.plotly_chart(px.bar(fun, x="stage", y="rows", text="rows"), use_container_width=True)

st.info("Takeaway: Night loss store-cost driven hai. Break-even ~47 orders/store-night, actual 32.7. "
        "Bengaluru (45.0) break-even ke paas hai, Hyderabad (22.6) sabse peeche.")
