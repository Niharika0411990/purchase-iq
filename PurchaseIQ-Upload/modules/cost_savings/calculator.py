def simulate(df, vendor=None, po=None, material=None, additional_pct=0):
    subset = df[df["Validation Status"] != "Invalid"].copy()
    if vendor:
        subset = subset[subset["Vendor"] == vendor]
    if po:
        subset = subset[subset["PO No."].astype(str) == str(po)]
    if material:
        subset = subset[subset["Material / Item"] == material]
    current_final = float(subset["Calculated Final Value"].fillna(0).sum())
    quoted = float(subset["Calculated Quoted Value"].fillna(0).sum())
    current_savings = quoted - current_final
    additional_savings = current_final * (additional_pct / 100.0)
    projected_final = current_final - additional_savings
    projected_savings = quoted - projected_final
    projected_pct = projected_savings / quoted * 100 if quoted else 0
    return {
        "records": len(subset),
        "quoted": quoted,
        "current_final": current_final,
        "current_savings": current_savings,
        "current_pct": current_savings / quoted * 100 if quoted else 0,
        "additional_savings": additional_savings,
        "projected_final": projected_final,
        "projected_savings": projected_savings,
        "projected_pct": projected_pct,
    }
