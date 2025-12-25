import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# ======================================================
# PAGE CONFIG
# ======================================================
st.set_page_config(
    page_title="Sales Performance Dashboard",
    layout="wide"
)

plt.style.use("seaborn-v0_8")
plt.rcParams["figure.autolayout"] = True

# ======================================================
# GLOBAL CSS
# ======================================================
st.markdown("""
<style>
.block-container { max-width: 1200px; padding: 2rem; }
[data-testid="stSidebar"] { min-width: 280px; max-width: 280px; }

.kpi-card {
    background: linear-gradient(135deg, #1f2933, #111827);
    border-radius: 14px;
    padding: 16px;
    color: white;
    box-shadow: 0 8px 20px rgba(0,0,0,0.25);
    min-height: 110px;
}
.kpi-title { font-size: 13px; opacity: 0.8; }
.kpi-value { font-size: 26px; font-weight: 600; }
.kpi-sub { font-size: 11px; opacity: 0.7; }

.alert-card {
    background: linear-gradient(135deg, #2a0f0f, #111827);
    border-left: 6px solid #ef4444;
    border-radius: 12px;
    padding: 16px;
    color: white;
}
.alert-ok {
    background: linear-gradient(135deg, #052e1a, #111827);
    border-left: 6px solid #22c55e;
}

.insight-card {
    background: #0f172a;
    border-radius: 12px;
    padding: 14px;
    color: white;
}

.reco-card {
    background: linear-gradient(135deg, #0b1220, #111827);
    border-left: 5px solid #22c55e;
    border-radius: 12px;
    padding: 16px;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ======================================================
# LOAD DATA
# ======================================================
@st.cache_data
def load_data():
    df = pd.read_excel("Data.xlsx")
    df["Date"] = pd.to_datetime(df["Date"])
    for c in ["Time of Day", "Channel", "Customer Type", "Sales Rep", "Business"]:
        df[c] = df[c].astype(str).str.strip()
    df["Month_Name"] = df["Date"].dt.month_name()
    df["Month_Num"] = df["Date"].dt.month
    return df

df = load_data()

# ======================================================
# SIDEBAR FILTERS
# ======================================================
st.sidebar.title("🎛️ Filters")

selected_channel = st.sidebar.selectbox("Channel", ["All"] + sorted(df["Channel"].unique()))
cust_type = st.sidebar.selectbox("Customer Type", ["All"] + sorted(df["Customer Type"].unique()))
selected_time = st.sidebar.selectbox("Time of Day", ["All"] + sorted(df["Time of Day"].unique()))

min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
date_range = st.sidebar.date_input("Date Range", (min_d, max_d))

# ======================================================
# DATE NORMALIZATION
# ======================================================
if isinstance(date_range, tuple):
    start_date, end_date = map(pd.to_datetime, date_range)
else:
    start_date = end_date = pd.to_datetime(date_range)

# ======================================================
# APPLY FILTERS
# ======================================================
filtered_df = df[df["Date"].between(start_date, end_date)]

if selected_channel != "All":
    filtered_df = filtered_df[filtered_df["Channel"] == selected_channel]
if cust_type != "All":
    filtered_df = filtered_df[filtered_df["Customer Type"] == cust_type]
if selected_time != "All":
    filtered_df = filtered_df[filtered_df["Time of Day"] == selected_time]

# ======================================================
# TITLE
# ======================================================
st.title("📊 Sales Performance Dashboard")
st.markdown("**Business:** Heritage Bakes")

# ======================================================
# KPI CARDS
# ======================================================
def kpi(title, value, sub):
    return f"""
    <div class="kpi-card">
        <div class="kpi-title">{title}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-sub">{sub}</div>
    </div>
    """

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("Total Revenue", f"${filtered_df['Revenue'].sum():,.0f}", "Filtered"), unsafe_allow_html=True)
k2.markdown(kpi("Avg Order Size", f"${filtered_df['Average Order Size'].mean():.2f}", "Per order"), unsafe_allow_html=True)
k3.markdown(kpi("Total Conversions", f"{int(filtered_df['Conversions'].sum()):,}", "Actions"), unsafe_allow_html=True)
k4.markdown(kpi("Records", len(filtered_df), "Rows"), unsafe_allow_html=True)

st.divider()

# ======================================================
# MONTHLY + TIME CHARTS
# ======================================================
left, right = st.columns([1.2, 0.8])

with left:
    st.subheader("📈 Monthly Revenue Trend")
    monthly = filtered_df.groupby(["Month_Num", "Month_Name"])["Revenue"].sum().sort_index()
    if monthly.empty:
        st.info("No data available.")
    else:
        fig, ax = plt.subplots()
        monthly.reset_index(level=0, drop=True).plot(marker="o", ax=ax)
        ax.set_ylabel("Revenue ($)")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

with right:
    st.subheader("⏰ Revenue by Time of Day")
    time_rev = filtered_df.groupby("Time of Day")["Revenue"].sum()
    if time_rev.empty:
        st.info("No data available.")
    else:
        fig, ax = plt.subplots()
        time_rev.plot(kind="bar", ax=ax)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# ======================================================
# SALES REPS
# ======================================================
left, right = st.columns(2)

with left:
    st.subheader("🧑‍💼 Top Sales Reps")
    rep_rev = filtered_df.groupby("Sales Rep")["Revenue"].sum().nlargest(10)
    if rep_rev.empty:
        st.info("No data.")
    else:
        fig, ax = plt.subplots()
        rep_rev.plot(kind="barh", ax=ax)
        ax.invert_yaxis()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

with right:
    st.subheader("⚡ Rep Efficiency")
    rep_eff = filtered_df.groupby("Sales Rep").agg(
        Revenue=("Revenue", "sum"),
        Conversions=("Conversions", "sum")
    )
    rep_eff = rep_eff[rep_eff["Conversions"] > 5]
    if rep_eff.empty:
        st.info("Not enough data.")
    else:
        rep_eff["RPC"] = rep_eff["Revenue"] / rep_eff["Conversions"]
        fig, ax = plt.subplots()
        rep_eff.sort_values("RPC", ascending=False).head(10)["RPC"].plot(kind="barh", ax=ax)
        ax.invert_yaxis()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# ======================================================
# CHANNEL ANALYSIS (ALL RESPONSIVE)
# ======================================================
st.subheader("📦 Revenue by Channel")

channel_rev = filtered_df.groupby("Channel")["Revenue"].sum().sort_values(ascending=False)
if channel_rev.empty:
    st.info("No data.")
else:
    fig, ax = plt.subplots()
    channel_rev.plot(kind="bar", ax=ax)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

st.subheader("📈 Channel Trend Over Time")

channel_trend = (
    filtered_df
    .groupby(["Month_Num", "Month_Name", "Channel"])["Revenue"]
    .sum()
    .reset_index()
    .sort_values("Month_Num")
)

if channel_trend.empty:
    st.info("No data.")
else:
    fig, ax = plt.subplots()
    for ch in channel_trend["Channel"].unique():
        d = channel_trend[channel_trend["Channel"] == ch]
        ax.plot(d["Month_Name"], d["Revenue"], marker="o", label=ch)
    ax.legend(fontsize=8)
    plt.xticks(rotation=45)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

st.subheader("🎯 Channel ROI & Intelligence")

channel_perf = filtered_df.groupby("Channel").agg(
    Revenue=("Revenue", "sum"),
    Conversions=("Conversions", "sum")
)
channel_perf = channel_perf[channel_perf["Conversions"] > 0]

if channel_perf.empty:
    st.info("No data.")
else:
    channel_perf["ROI"] = channel_perf["Revenue"] / channel_perf["Conversions"]

    fig, ax = plt.subplots()
    channel_perf.sort_values("ROI", ascending=False)["ROI"].plot(kind="bar", ax=ax, color="darkgreen")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    best_channel = channel_perf["ROI"].idxmax()
    st.markdown(
        f"<div class='insight-card'>🏆 <b>{best_channel}</b> is the best-performing channel</div>",
        unsafe_allow_html=True
    )

    channel_perf["Score"] = (
        0.4 * (channel_perf["Revenue"] / channel_perf["Revenue"].max()) +
        0.4 * (channel_perf["ROI"] / channel_perf["ROI"].max()) +
        0.2 * (channel_perf["Conversions"] / channel_perf["Conversions"].max())
    ) * 100

    fig, ax = plt.subplots()
    channel_perf.sort_values("Score", ascending=False)["Score"].plot(kind="bar", ax=ax)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

# ======================================================
# RECOMMENDATIONS
# ======================================================
st.subheader("🎯 Recommended Actions")

if not filtered_df.empty:
    for r in [
        f"Increase budget for {best_channel}.",
        "Reduce spend on low-ROI channels.",
        "Align campaigns with high-performing time periods.",
        "Replicate strategies from top channels.",
        "Monitor ROI weekly."
    ]:
        st.markdown(f"<div class='reco-card'>💡 {r}</div>", unsafe_allow_html=True)
