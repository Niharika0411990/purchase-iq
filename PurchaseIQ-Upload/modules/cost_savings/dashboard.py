import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def chart_layout(fig, height=320):
    fig.update_layout(
        height=height, margin=dict(l=12, r=20, t=12, b=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(automargin=True)
    return fig

def spend_comparison(df):
    d = df.groupby("PO No.", dropna=False)[["Calculated Quoted Value","Calculated Final Value"]].sum().reset_index()
    fig = go.Figure()
    fig.add_bar(x=d["PO No."].astype(str), y=d["Calculated Quoted Value"], name="Quoted Value")
    fig.add_bar(x=d["PO No."].astype(str), y=d["Calculated Final Value"], name="Final Value")
    fig.update_layout(barmode="group")
    return chart_layout(fig)

def vendor_spend(df):
    d = df.groupby("Vendor", dropna=False)["Calculated Final Value"].sum().sort_values(ascending=False).reset_index()
    fig = px.bar(d, x="Vendor", y="Calculated Final Value", text_auto=".2s")
    return chart_layout(fig)

def vendor_savings(df):
    d = df.groupby("Vendor", dropna=False)["Calculated Savings"].sum().sort_values(ascending=True).reset_index()
    fig = px.bar(d, x="Calculated Savings", y="Vendor", orientation="h", text_auto=".2s")
    return chart_layout(fig)

def top_po_savings(df):
    d = df.groupby("PO No.", dropna=False)["Calculated Savings"].sum().nlargest(10).reset_index()
    fig = px.bar(d, x="PO No.", y="Calculated Savings", text_auto=".2s")
    return chart_layout(fig)

def rate_comparison(df):
    d = df[["Vendor","Quoted Rate","Negotiated Rate"]].copy()
    d["Quoted Rate"] = pd.to_numeric(d["Quoted Rate"], errors="coerce")
    d["Negotiated Rate"] = pd.to_numeric(d["Negotiated Rate"], errors="coerce")
    fig = px.scatter(d, x="Quoted Rate", y="Negotiated Rate", color="Vendor", hover_data=["Vendor"])
    fig.add_trace(go.Scatter(x=d["Quoted Rate"], y=d["Quoted Rate"], mode="lines", name="No reduction",
                             line=dict(dash="dash", color="#93A4B8")))
    return chart_layout(fig)

def material_spend(df):
    d = df.groupby("Material / Item", dropna=False)["Calculated Final Value"].sum().nlargest(12).reset_index()
    fig = px.bar(d, x="Calculated Final Value", y="Material / Item", orientation="h", text_auto=".2s")
    fig.update_yaxes(categoryorder="total ascending")
    return chart_layout(fig)
