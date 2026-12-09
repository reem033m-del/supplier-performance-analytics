
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# Page Configuration
st.set_page_config(
    page_title="Supplier Performance Analytics",
    page_icon="📦",
    layout="wide"
)

# Load Data
@st.cache_data
def load_data():
    return pd.read_csv(
        Path(__file__).parent / "shipments.csv",
        parse_dates=["Shipment_Date"]
    )

df = load_data()

# Dashboard Header
st.title("Supplier Performance Analytics")
st.markdown(
    "Supply Chain Intelligence | 2025"
)

st.caption(
    "Monitoring shipment efficiency, supplier performance "
    "and customer satisfaction."
)

st.divider()

# Sidebar Filters
st.sidebar.header("Dashboard Filters")

selected_suppliers = st.sidebar.multiselect(
    "Select Supplier",
    options=sorted(df["Supplier"].unique()),
    default=sorted(df["Supplier"].unique())
)

selected_status = st.sidebar.multiselect(
    "Shipment Status",
    options=sorted(df["Status"].unique()),
    default=sorted(df["Status"].unique())
)

date_range = st.sidebar.date_input(
    "Shipment Date Range",
    value=(
        df["Shipment_Date"].min().date(),
        df["Shipment_Date"].max().date()
    )
)

# Date Validation
if len(date_range) != 2:
    st.info("Please select a start and end date.")
    st.stop()

# Filter Data
filtered = df[
    df["Supplier"].isin(selected_suppliers) &
    df["Status"].isin(selected_status) &
    df["Shipment_Date"].dt.date.between(
        date_range[0], date_range[1]
    )
].copy()

if filtered.empty:
    st.warning("No shipments match the selected filters.")
    st.stop()

# KPI Calculations
total_shipments = len(filtered)
total_value = filtered["Shipment Value"].sum()
delay_rate = filtered["Delayed"].mean() * 100
avg_satisfaction = filtered["satisfaction"].mean()

# KPI Cards
st.subheader("Executive Summary")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric(
    "Total Shipments",
    f"{total_shipments:,}"
)

kpi2.metric(
    "Total Shipment Value",
    f"{total_value / 1000000:.2f}M SAR"
)

kpi3.metric(
    "Delay Rate",
    f"{delay_rate:.2f}%"
)

kpi4.metric(
    "Average Satisfaction",
    f"{avg_satisfaction:.2f} / 5"
)

st.divider()

# Supplier Performance Summary
supplier_summary = filtered.groupby(
    "Supplier"
).agg(
    Total_Shipments=("Shipment_ID", "count"),
    Delayed_Shipments=("Delayed", "sum"),
    Total_Value=("Shipment Value", "sum"),
    Average_Satisfaction=("satisfaction", "mean")
).reset_index()

supplier_summary["Delay Rate (%)"] = (
    supplier_summary["Delayed_Shipments"] /
    supplier_summary["Total_Shipments"]
) * 100

# Visual 1
fig1 = px.bar(
    supplier_summary.sort_values("Delay Rate (%)"),
    x="Delay Rate (%)",
    y="Supplier",
    orientation="h",
    text="Delay Rate (%)",
    title="Shipment Delay Rate by Supplier",
    hover_data=[
        "Total_Shipments",
        "Delayed_Shipments"
    ]
)

fig1.update_traces(
    marker_color="#0072B2",
    texttemplate="%{x:.1f}%",
    textposition="outside"
)

fig1.add_vline(
    x=delay_rate,
    line_dash="dash",
    line_color="orange",
    annotation_text="Overall Rate"
)

fig1.update_layout(
    template="plotly_white",
    height=400,
    xaxis_range=[
        0,
        max(5, supplier_summary["Delay Rate (%)"].max() * 1.3)
    ]
)

# Visual 2 — Monthly Trend
monthly = filtered.copy()

monthly["Month"] = (
    monthly["Shipment_Date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)

monthly = monthly.groupby("Month").agg(
    Total_Shipments=("Shipment_ID", "count"),
    Delay_Rate=("Delayed", "mean")
).reset_index()

monthly["Delay Rate (%)"] = (
    monthly["Delay_Rate"] * 100
)

fig2 = px.line(
    monthly,
    x="Month",
    y="Delay Rate (%)",
    markers=True,
    title="Monthly Shipment Delay Trend",
    hover_data=["Total_Shipments"]
)

fig2.update_traces(
    line_color="#0072B2",
    line_width=3
)

fig2.add_hline(
    y=delay_rate,
    line_dash="dash",
    line_color="orange"
)

fig2.update_layout(
    template="plotly_white",
    height=400,
    yaxis_rangemode="tozero"
)

fig2.update_xaxes(tickformat="%b")

# Display Visuals
col1, col2 = st.columns(2)

with col1:
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.plotly_chart(fig2, use_container_width=True)

# Visual 3 — Satisfaction Distribution
filtered["Delay Outcome"] = filtered["Delayed"].map({
    0: "Not Delayed",
    1: "Delayed"
})

ratings = filtered.groupby(
    ["Delay Outcome", "satisfaction"]
).size().reset_index(name="Count")

ratings["Share (%)"] = (
    ratings["Count"] /
    ratings.groupby("Delay Outcome")["Count"]
    .transform("sum")
) * 100

fig3 = px.bar(
    ratings,
    x="satisfaction",
    y="Share (%)",
    color="Delay Outcome",
    barmode="group",
    text="Share (%)",
    title="Satisfaction Distribution by Delay Outcome",
    color_discrete_map={
        "Not Delayed": "#0072B2",
        "Delayed": "#E69F00"
    }
)

fig3.update_traces(
    texttemplate="%{y:.1f}%",
    textposition="outside"
)

fig3.update_layout(
    template="plotly_white",
    height=400,
    xaxis_title="Satisfaction Score",
    yaxis_title="Percentage of Shipments (%)",
    yaxis_range=[0, ratings["Share (%)"].max() * 1.25]
)

fig3.update_xaxes(
    tickmode="array",
    tickvals=[1, 2, 3, 4, 5]
)

st.plotly_chart(fig3, use_container_width=True)

# Executive Insights
st.divider()
st.subheader("Key Insights")

highest = supplier_summary.loc[
    supplier_summary["Delay Rate (%)"].idxmax()
]

lowest = supplier_summary.loc[
    supplier_summary["Delay Rate (%)"].idxmin()
]

peak = monthly.loc[
    monthly["Delay Rate (%)"].idxmax()
]

st.markdown(
    f"""
    - **Highest Delay Rate:** Supplier {highest['Supplier']}
      ({highest['Delay Rate (%)']:.1f}%).
    - **Lowest Delay Rate:** Supplier {lowest['Supplier']}
      ({lowest['Delay Rate (%)']:.1f}%).
    - **Peak Delay Month:** {peak['Month'].strftime('%B %Y')}
      ({peak['Delay Rate (%)']:.1f}%).
    """
)

if filtered["Delayed"].nunique() == 2:
    satisfaction_gap = (
        filtered.loc[filtered["Delayed"] == 0, "satisfaction"].mean()
        - filtered.loc[filtered["Delayed"] == 1, "satisfaction"].mean()
    )
    st.write(
        f"Satisfaction gap: {satisfaction_gap:.2f} points "
        "(non-delayed minus delayed)."
    )

# Detailed Table
st.divider()
st.subheader("Supplier Performance Details")

st.dataframe(
    supplier_summary.sort_values(
        "Delay Rate (%)",
        ascending=False
    ).round(2),
    hide_index=True,
    use_container_width=True
)

# Download Filtered Data
st.download_button(
    label="Download Filtered Data",
    data=filtered.to_csv(index=False),
    file_name="filtered_shipments.csv",
    mime="text/csv"
)

# Footer
st.divider()
st.caption(
    "Developed by Reem Almuhaisin | "
    "Synthetic data for educational purposes."
)
