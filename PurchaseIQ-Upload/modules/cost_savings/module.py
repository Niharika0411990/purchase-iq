from html import escape
from io import BytesIO
import hashlib

import pandas as pd
import streamlit as st

from core.session_manager import clear_upload_data
from components.header import render_header
from utils.formatting import inr
from utils.export import to_excel_bytes, template_bytes, pdf_report
from .processor import process_cost_savings
from .insights import generate_insights
from .calculator import simulate
from .dashboard import (spend_comparison, vendor_spend, vendor_savings, top_po_savings,
                        rate_comparison, material_spend)

def metric(label, value, highlight=False):
    card_class = "metric-card savings" if highlight else "metric-card"
    st.markdown(
        f'<div class="{card_class}"><div class="metric-label">{escape(label)}</div>'
        f'<div class="metric-value">{escape(value)}</div></div>',
        unsafe_allow_html=True,
    )


def render_cost_savings():
    render_header("Cost & Savings", "Purchase cost intelligence and negotiation workspace")

    tab_upload, tab_overview, tab_vendor, tab_cost, tab_po, tab_insights, tab_whatif, tab_export = st.tabs(
        ["Upload & Validate", "Executive Overview", "Vendor Intelligence", "Cost & Negotiation",
         "PO Explorer", "Insights Centre", "What-if Calculator", "Exports"]
    )

    with tab_upload:
        uploaded = st.file_uploader("Upload purchase workbook", type=["xlsx"], key="cost_savings_uploader")
        st.download_button(
            "Download Excel template",
            template_bytes(),
            file_name="Purchase_IQ_Template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        if uploaded is not None:
            fingerprint = hashlib.sha256(uploaded.getvalue()).hexdigest()
            if st.session_state.uploaded_fingerprint != fingerprint:
                clear_upload_data()
                st.session_state.uploaded_name = uploaded.name
                st.session_state.uploaded_bytes = uploaded.getvalue()
                st.session_state.uploaded_fingerprint = fingerprint

            try:
                xls = pd.ExcelFile(BytesIO(st.session_state.uploaded_bytes))
                previous_sheet = st.session_state.selected_sheet
                sheet = st.selectbox("Worksheet", xls.sheet_names,
                                     index=xls.sheet_names.index(st.session_state.selected_sheet)
                                     if st.session_state.selected_sheet in xls.sheet_names else 0)
                st.session_state.selected_sheet = sheet
                raw = pd.read_excel(BytesIO(st.session_state.uploaded_bytes), sheet_name=sheet)
                if st.session_state.raw_df is None or not raw.equals(st.session_state.raw_df) or previous_sheet != sheet:
                    st.session_state.raw_df = raw
                    st.session_state.validated_df, st.session_state.validation = process_cost_savings(raw)
                    st.session_state.processed_df = st.session_state.validated_df[
                        st.session_state.validated_df["Validation Status"] != "Invalid"
                    ].copy()
            except Exception as exc:
                st.error(f"The workbook could not be processed. {exc}")
                return

            raw = st.session_state.raw_df
            validation = st.session_state.validation
            st.caption(f"Uploaded: **{st.session_state.uploaded_name}**  •  Worksheet: **{sheet}**  •  Rows: **{len(raw)}**")
            st.markdown("#### Validation Summary")
            c1, c2, c3 = st.columns(3)
            with c1: st.metric("Valid", validation["status_counts"]["Valid"])
            with c2: st.metric("Warning", validation["status_counts"]["Warning"])
            with c3: st.metric("Invalid", validation["status_counts"]["Invalid"])

            if validation["missing_columns"]:
                st.error("Missing mandatory columns: " + ", ".join(validation["missing_columns"]))
            if validation["issues"]:
                with st.expander("View record-level validation observations", expanded=bool(validation["status_counts"]["Invalid"])):
                    issues_df = pd.DataFrame(validation["issues"])
                    st.dataframe(issues_df, use_container_width=True, hide_index=True)

            st.markdown("#### Uploaded Data Preview")
            st.dataframe(raw.head(100), use_container_width=True, hide_index=True)
        else:
            st.info("Upload a purchase workbook or download the template to begin.")

    if st.session_state.processed_df is None:
        for tab in (tab_overview, tab_vendor, tab_cost, tab_po, tab_insights, tab_whatif, tab_export):
            with tab:
                st.info("Upload and validate a workbook in the first tab.")
        return

    df = st.session_state.processed_df.copy()
    usable = df

    quoted = usable["Calculated Quoted Value"].fillna(0).sum()
    final = usable["Calculated Final Value"].fillna(0).sum()
    savings = quoted - final
    weighted_pct = savings / quoted * 100 if quoted else 0

    with tab_overview:
        st.markdown("#### Executive Overview")
        a, b, c, d = st.columns(4)
        with a: metric("Final Purchase Spend", inr(final))
        with b: metric("Quoted Value", inr(quoted))
        with c: metric("Negotiated Savings", inr(savings), highlight=True)
        with d: metric("Weighted Savings", f"{weighted_pct:.2f}%", highlight=True)
        e, f = st.columns(2)
        with e: metric("Purchase Orders", f"{usable['PO No.'].nunique():,}")
        with f: metric("Active Vendors", f"{usable['Vendor'].nunique():,}")

        st.markdown("#### Purchase Value and Spend")
        st.plotly_chart(spend_comparison(usable), use_container_width=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### Vendor-wise Purchase Spend")
            st.plotly_chart(vendor_spend(usable), use_container_width=True)
        with c2:
            st.markdown("##### Vendor-wise Savings")
            st.plotly_chart(vendor_savings(usable), use_container_width=True)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("##### Top Purchase Orders")
            st.plotly_chart(top_po_savings(usable), use_container_width=True)
        with c2:
            st.markdown("##### Material-wise Purchase Spend")
            st.plotly_chart(material_spend(usable), use_container_width=True)
        st.markdown("##### Quoted vs Negotiated Rate")
        st.plotly_chart(rate_comparison(usable), use_container_width=True)

    vendor_summary = usable.groupby("Vendor", dropna=False).agg(
        Final_Value=("Calculated Final Value", "sum"),
        Quoted_Value=("Calculated Quoted Value", "sum"),
        Savings=("Calculated Savings", "sum"),
        Records=("__row_id", "count"),
        Purchase_Orders=("PO No.", "nunique"),
    ).reset_index()
    vendor_summary["Savings_Percentage"] = (vendor_summary["Savings"] / vendor_summary["Quoted_Value"] * 100).fillna(0)
    vendor_summary["Purchase_Contribution"] = (vendor_summary["Final_Value"] / final * 100).fillna(0) if final else 0
    vendor_summary = vendor_summary.rename(columns={"Vendor":"Vendor Name"})

    po_summary = usable.groupby("PO No.", dropna=False).agg(
        Final_Value=("Calculated Final Value", "sum"),
        Quoted_Value=("Calculated Quoted Value", "sum"),
        Savings=("Calculated Savings", "sum"),
        Vendors=("Vendor", "nunique"),
        Line_Items=("__row_id", "count"),
    ).reset_index()
    po_summary["Savings_Percentage"] = (po_summary["Savings"] / po_summary["Quoted_Value"] * 100).fillna(0)

    with tab_vendor:
        st.markdown("#### Vendor Intelligence")
        selected_vendor = st.selectbox("Vendor filter", ["All vendors"] + sorted(usable["Vendor"].dropna().astype(str).unique()))
        view_vendors = vendor_summary if selected_vendor == "All vendors" else vendor_summary[vendor_summary["Vendor Name"].astype(str) == selected_vendor]
        display_vendor = view_vendors.rename(columns={
            "Final_Value":"Total Purchase Value", "Quoted_Value":"Total Quoted Value",
            "Savings":"Total Savings", "Savings_Percentage":"Savings %",
            "Purchase_Contribution":"Purchase Contribution %",
            "Purchase_Orders":"Purchase Orders",
        }).round(2)
        st.dataframe(display_vendor, use_container_width=True, hide_index=True)
        if len(vendor_summary):
            top_value = vendor_summary.sort_values("Final_Value", ascending=False).iloc[0]
            top_savings = vendor_summary.sort_values("Savings", ascending=False).iloc[0]
            c1, c2 = st.columns(2)
            with c1: metric("Highest observed spend", f"{top_value['Vendor Name']} • {inr(top_value['Final_Value'])}")
            with c2: metric("Highest observed savings", f"{top_savings['Vendor Name']} • {inr(top_savings['Savings'])}", highlight=True)
        st.caption("Observed purchase patterns only. Small samples should not be treated as supplier-performance evidence.")

    with tab_cost:
        st.markdown("#### Cost & Negotiation")
        avg_savings = usable["Calculated Savings"].mean() if len(usable) else 0
        highest_po = po_summary.sort_values("Savings", ascending=False).iloc[0] if len(po_summary) else None
        lowest_po = po_summary.sort_values("Savings", ascending=True).iloc[0] if len(po_summary) else None
        c1, c2, c3, c4 = st.columns(4)
        with c1: metric("Total Negotiated Savings", inr(savings), highlight=True)
        with c2: metric("Average Record Savings", inr(avg_savings))
        with c3: metric("Highest Quoted Rate", inr(usable["Quoted Rate"].map(float).max()) if usable["Quoted Rate"].notna().any() else "₹0")
        with c4: metric("Highest Negotiated Rate", inr(usable["Negotiated Rate"].map(float).max()) if usable["Negotiated Rate"].notna().any() else "₹0")
        c1, c2, c3 = st.columns(3)
        with c1: metric("Highest Savings PO", f"{highest_po['PO No.']} • {inr(highest_po['Savings'])}" if highest_po is not None else "None")
        with c2: metric("Lowest Savings PO", f"{lowest_po['PO No.']} • {inr(lowest_po['Savings'])}" if lowest_po is not None else "None")
        reductions = usable["Quoted Rate"].map(float).fillna(0) - usable["Negotiated Rate"].map(float).fillna(0)
        with c3: metric("Largest Rate Reduction", inr(reductions.max()) if len(reductions) else "₹0", highlight=True)
        c1, c2 = st.columns(2)
        with c1: metric("Zero Savings Records", f"{(usable['Calculated Savings'].abs() < 0.005).sum()}")
        with c2: metric("Negative Savings Records", f"{(usable['Calculated Savings'] < 0).sum()}")

    with tab_po:
        st.markdown("#### Purchase Order Explorer")
        f1, f2, f3, f4 = st.columns(4)
        with f1: search_po = st.text_input("Search PO")
        with f2: search_material = st.text_input("Search material")
        with f3: vendor_filter = st.selectbox("Vendor", ["All"] + sorted(usable["Vendor"].dropna().astype(str).unique()), key="po_vendor")
        with f4:
            status_filter = st.selectbox("Savings status", ["All", "Positive Savings", "Zero Savings", "Negative Savings"])

        explorer = usable.copy()
        if search_po:
            explorer = explorer[explorer["PO No."].astype(str).str.contains(search_po, case=False, na=False)]
        if search_material:
            explorer = explorer[explorer["Material / Item"].astype(str).str.contains(search_material, case=False, na=False)]
        if vendor_filter != "All":
            explorer = explorer[explorer["Vendor"].astype(str) == vendor_filter]
        if status_filter == "Positive Savings":
            explorer = explorer[explorer["Calculated Savings"] > 0]
        elif status_filter == "Zero Savings":
            explorer = explorer[explorer["Calculated Savings"].abs() < 0.005]
        elif status_filter == "Negative Savings":
            explorer = explorer[explorer["Calculated Savings"] < 0]

        sort_field, sort_order = st.columns(2, vertical_alignment="bottom")
        with sort_field:
            sort_col = st.selectbox("Sort by", ["Calculated Savings", "Calculated Quoted Value", "Calculated Savings %"],
                                    format_func=lambda x: {"Calculated Savings":"Savings","Calculated Quoted Value":"Purchase Value","Calculated Savings %":"Savings Percentage"}[x])
        with sort_order:
            sort_desc = st.toggle("Descending", value=True)
        explorer = explorer.sort_values(sort_col, ascending=not sort_desc)
        st.dataframe(explorer[[c for c in ["PO No.","Material / Item","Vendor","Required Qty","UOM","Quoted Rate","Negotiated Rate",
                                           "Calculated Quoted Value","Calculated Final Value","Calculated Savings","Calculated Savings %",
                                           "Validation Status","__row_id"] if c in explorer.columns]],
                     use_container_width=True, hide_index=True)
        st.download_button("Export filtered records",
                           to_excel_bytes([("Filtered Records", explorer)]),
                           file_name="Purchase_IQ_Filtered.xlsx",
                           mime="application/vnd.openpyxlformats-officedocument.spreadsheetml.sheet")

    with tab_insights:
        st.markdown("#### Insights Centre")
        insights = generate_insights(usable, st.session_state.validation)
        for insight in insights:
            cls = insight["class"].lower()
            st.markdown(f'<div class="insight-card {cls}"><div class="insight-class">{insight["class"]}</div>'
                        f'<h3>{insight["title"]}</h3><p>{insight["text"]}</p>'
                        f'<strong>{insight["evidence"]}</strong></div>', unsafe_allow_html=True)

    with tab_whatif:
        st.markdown("#### What-if Savings Calculator")
        st.caption("All figures in this section are hypothetical and do not modify uploaded data.")
        c1, c2, c3 = st.columns(3)
        with c1: sim_vendor = st.selectbox("Vendor", ["All"] + sorted(usable["Vendor"].dropna().astype(str).unique()), key="sim_vendor")
        with c2: sim_po = st.selectbox("Purchase Order", ["All"] + sorted(usable["PO No."].dropna().astype(str).unique()), key="sim_po")
        with c3: sim_material = st.selectbox("Material", ["All"] + sorted(usable["Material / Item"].dropna().astype(str).unique()), key="sim_material")
        pct = st.slider("Additional negotiation reduction", 0, 30, 5, 1)
        result = simulate(
            usable,
            vendor=None if sim_vendor == "All" else sim_vendor,
            po=None if sim_po == "All" else sim_po,
            material=None if sim_material == "All" else sim_material,
            additional_pct=pct,
        )
        c1, c2, c3, c4 = st.columns(4)
        with c1: metric("Current Final Value", inr(result["current_final"]))
        with c2: metric("Current Savings", inr(result["current_savings"]))
        with c3: metric("Hypothetical Additional Savings", inr(result["additional_savings"]), highlight=True)
        with c4: metric("Projected Final Value", inr(result["projected_final"]), highlight=True)
        c1, c2 = st.columns(2)
        with c1: metric("Projected Total Savings", inr(result["projected_savings"]))
        with c2: metric("Projected Savings %", f"{result['projected_pct']:.2f}%")

    with tab_export:
        st.markdown("#### Export Workspace")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.download_button("Processed purchase data",
                               to_excel_bytes([("Processed Data", usable)]),
                               file_name="Purchase_IQ_Processed.xlsx",
                               mime="application/vnd.openpyxlformats-officedocument.spreadsheetml.sheet",
                               use_container_width=True)
        with c2:
            st.download_button("Vendor and PO analysis",
                               to_excel_bytes([("Vendor Analysis", vendor_summary), ("PO Analysis", po_summary), ("Savings Analysis", usable)]),
                               file_name="Purchase_IQ_Analysis.xlsx",
                               mime="application/vnd.openpyxlformats-officedocument.spreadsheetml.sheet",
                               use_container_width=True)
        insights = generate_insights(usable, st.session_state.validation)
        with c3:
            st.download_button("Download management PDF report",
                               pdf_report(usable, vendor_summary, po_summary, insights, st.session_state.validation),
                               file_name="Purchase_IQ_Management_Report.pdf",
                               mime="application/pdf",
                               use_container_width=True)
