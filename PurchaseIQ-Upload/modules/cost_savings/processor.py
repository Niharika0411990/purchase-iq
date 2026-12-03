import numpy as np
import pandas as pd

from .schema import map_headers

def numeric_series(df, col):
    return pd.to_numeric(df[col].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False).str.strip(),
                         errors="coerce")

def process_cost_savings(raw_df):
    mapping = map_headers(raw_df.columns)
    missing = [c for c in ("PO No.", "Material / Item", "Vendor", "Required Qty", "UOM",
                            "Quoted Rate", "Negotiated Rate") if c not in mapping]
    work = raw_df.copy()

    for canonical, source in mapping.items():
        work[canonical] = work[source]

    for c in ("Required Qty", "Quoted Rate", "Negotiated Rate", "Quoted Value", "Final Value", "Savings", "Savings %"):
        if c in work.columns:
            work[f"__{c}_numeric"] = numeric_series(work, c)

    work["__row_id"] = [f"ROW-{i+1:05d}" for i in range(len(work))]
    issues = []
    status = np.array(["Valid"] * len(work), dtype=object)

    def add_issue(mask, issue):
        nonlocal status
        for idx in work.index[mask]:
            issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": issue})
        status[work.index[mask].tolist()] = np.where(status[work.index[mask].tolist()] == "Valid", "Warning", status[work.index[mask].tolist()])

    if missing:
        status[:] = "Invalid"
        issues.append({"row": "-", "issue": "Missing mandatory columns: " + ", ".join(missing)})
        return work, {"status_counts": {"Valid": 0, "Warning": 0, "Invalid": len(work)}, "issues": issues,
                      "missing_columns": missing, "mapping": mapping}

    qty = work["__Required Qty_numeric"]
    qr = work["__Quoted Rate_numeric"]
    nr = work["__Negotiated Rate_numeric"]
    work["Calculated Quoted Value"] = qty * qr
    work["Calculated Final Value"] = qty * nr
    work["Calculated Savings"] = work["Calculated Quoted Value"] - work["Calculated Final Value"]
    work["Calculated Savings %"] = np.where(
        work["Calculated Quoted Value"] != 0,
        work["Calculated Savings"] / work["Calculated Quoted Value"] * 100,
        np.nan,
    )

    mask_empty = work["PO No."].isna() & work["Vendor"].isna() & work["Material / Item"].isna()
    status[work.index[mask_empty].tolist()] = "Warning"
    add_issue(mask_empty, "Entirely empty record")

    for col, label in (("PO No.", "Missing PO number"), ("Vendor", "Missing vendor name"),
                       ("Material / Item", "Missing material name"), ("UOM", "Missing UOM"),
                       ("Required Qty", "Missing or invalid quantity"), ("Quoted Rate", "Missing or invalid quoted rate"),
                       ("Negotiated Rate", "Missing or invalid negotiated rate")):
        if col in work:
            if col in ("Required Qty", "Quoted Rate", "Negotiated Rate"):
                mask = work[f"__{col}_numeric"].isna()
            else:
                mask = work[col].isna() | work[col].astype(str).str.strip().isin(["", "nan", "None"])
            status[work.index[mask].tolist()] = "Invalid"
            for idx in work.index[mask]:
                issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": label})

    negative_qty = qty < 0
    status[work.index[negative_qty].tolist()] = "Invalid"
    for idx in work.index[negative_qty]:
        issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": "Negative quantity"})
    negative_rates = (qr < 0) | (nr < 0)
    status[work.index[negative_rates].tolist()] = "Invalid"
    for idx in work.index[negative_rates]:
        issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": "Negative rate"})

    duplicate_mask = work.duplicated(subset=[c for c in ("PO No.", "Material / Item", "Vendor") if c in work], keep=False)
    status[work.index[duplicate_mask].tolist()] = np.where(status[work.index[duplicate_mask].tolist()] == "Invalid",
                                                            "Invalid", "Warning")
    for idx in work.index[duplicate_mask]:
        issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": "Possible duplicate record"})

    supplied_quoted = work["__Quoted Value_numeric"] if "__Quoted Value_numeric" in work else None
    supplied_final = work["__Final Value_numeric"] if "__Final Value_numeric" in work else None
    supplied_savings = work["__Savings_numeric"] if "__Savings_numeric" in work else None
    supplied_pct = work["__Savings %_numeric"] if "__Savings %_numeric" in work else None

    if supplied_quoted is not None:
        mismatch = supplied_quoted.notna() & (abs(supplied_quoted - work["Calculated Quoted Value"]) > 0.01)
        work["Quoted Value Check"] = np.where(mismatch, "Mismatch", np.where(supplied_quoted.isna(), "Not supplied", "OK"))
    if supplied_final is not None:
        mismatch = supplied_final.notna() & (abs(supplied_final - work["Calculated Final Value"]) > 0.01)
        work["Final Value Check"] = np.where(mismatch, "Mismatch", np.where(supplied_final.isna(), "Not supplied", "OK"))
    if supplied_savings is not None:
        mismatch = supplied_savings.notna() & (abs(supplied_savings - work["Calculated Savings"]) > 0.01)
        work["Savings Check"] = np.where(mismatch, "Mismatch", np.where(supplied_savings.isna(), "Not supplied", "OK"))
    if supplied_pct is not None:
        mismatch = supplied_pct.notna() & (abs(supplied_pct - work["Calculated Savings %"]) > 0.01)
        work["Savings % Check"] = np.where(mismatch, "Mismatch", np.where(supplied_pct.isna(), "Not supplied", "OK"))

    for col in ("Quoted Value Check", "Final Value Check", "Savings Check", "Savings % Check"):
        if col in work:
            mismatch = work[col].eq("Mismatch")
            status[work.index[mismatch].tolist()] = np.where(status[work.index[mismatch].tolist()] == "Invalid",
                                                              "Invalid", "Warning")
            for idx in work.index[mismatch]:
                issues.append({"row": int(work.loc[idx, "__row_id"].replace("ROW-", "")), "issue": f"{col.replace(' Check','')} discrepancy"})

    work["Validation Status"] = status
    work["Line Item Key"] = work["PO No."].astype(str).str.strip() + " | " + work["Material / Item"].astype(str).str.strip()
    counts = work["Validation Status"].value_counts().to_dict()
    return work, {
        "status_counts": {k: counts.get(k, 0) for k in ("Valid", "Warning", "Invalid")},
        "issues": issues,
        "missing_columns": missing,
        "mapping": mapping,
    }
