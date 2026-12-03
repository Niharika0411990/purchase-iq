import numpy as np
import pandas as pd

def generate_insights(df, validation):
    data = df[df["Validation Status"] != "Invalid"].copy()
    insights = []
    if data.empty:
        return [{"title": "No valid records", "text": "The uploaded dataset has no rows suitable for analytics.", "evidence": "0 valid records", "class": "ATTENTION"}]

    spend = data["Calculated Final Value"].fillna(0).sum()
    quoted = data["Calculated Quoted Value"].fillna(0).sum()
    savings = quoted - spend
    vendor = data.groupby("Vendor", dropna=False)["Calculated Savings"].sum().sort_values(ascending=False)
    vendor_spend = data.groupby("Vendor", dropna=False)["Calculated Final Value"].sum().sort_values(ascending=False)
    po = data.groupby("PO No.", dropna=False)["Calculated Savings"].sum().sort_values()

    if len(vendor) and savings != 0:
        top_vendor = vendor.index[0]
        insights.append({"title": f"{top_vendor} has the highest observed savings",
                         "text": "This is an observed result in the uploaded records, not a claim about supplier performance.",
                         "evidence": f"₹{vendor.iloc[0]:,.2f}", "class": "OPPORTUNITY"})
    if len(vendor_spend):
        top_spend = vendor_spend.index[0]
        insights.append({"title": f"{top_spend} has the highest final spend",
                         "text": "The result reflects purchase concentration in the current dataset.",
                         "evidence": f"₹{vendor_spend.iloc[0]:,.2f}", "class": "INFORMATION"})

    zero_neg = data[data["Calculated Savings"] <= 0]
    if len(zero_neg):
        insights.append({"title": "Zero or negative savings found",
                         "text": "These records indicate limited or negative negotiation benefit and should be reviewed.",
                         "evidence": f"{len(zero_neg)} of {len(data)} records", "class": "ATTENTION"})

    low = data[data["Calculated Savings %"].fillna(0) < 5]
    if len(low):
        insights.append({"title": "Low-savings records may offer negotiation opportunities",
                         "text": "Records below 5% are flagged for further commercial review.",
                         "evidence": f"{len(low)} records", "class": "OPPORTUNITY"})

    if len(vendor_spend) >= 3:
        top_three_share = vendor_spend.nlargest(3).sum() / vendor_spend.sum() if vendor_spend.sum() else 0
        insights.append({"title": "Vendor spend concentration",
                         "text": "This share is observed across the uploaded records.",
                         "evidence": f"{top_three_share:.1%} of spend with top 3 vendors", "class": "INFORMATION"})

    quality_count = validation["status_counts"]["Warning"] + validation["status_counts"]["Invalid"]
    if quality_count:
        insights.append({"title": "Data-quality issues require attention",
                         "text": "Resolve the listed issues before relying on final-management totals.",
                         "evidence": f"{quality_count} affected records", "class": "ATTENTION"})

    if len(data) < 10:
        insights.append({"title": "Limited dataset",
                         "text": "The current sample is too small to support broad trend or supplier-performance conclusions.",
                         "evidence": f"{len(data)} usable records", "class": "INFORMATION"})
    return insights
