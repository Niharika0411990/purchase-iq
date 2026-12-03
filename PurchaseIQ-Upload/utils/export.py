from io import BytesIO
from datetime import datetime

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

TEMPLATE_COLUMNS = ["PO No.", "Material / Item", "Vendor", "Required Qty", "UOM",
                    "Quoted Rate", "Negotiated Rate", "Quoted Value", "Final Value", "Savings", "Savings %"]

def to_excel_bytes(sheets):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for name, df in sheets:
            clean = df.copy()
            clean.to_excel(writer, sheet_name=name[:31], index=False)
            ws = writer.sheets[name[:31]]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="173B67")
                cell.alignment = Alignment(horizontal="center")
            for i, col in enumerate(clean.columns, 1):
                width = min(max(len(str(col)) + 2, 12), 28)
                ws.column_dimensions[get_column_letter(i)].width = width
    output.seek(0)
    return output

def template_bytes():
    example = pd.DataFrame([{
        "PO No.": "PO-001", "Material / Item": "Ball Bearing", "Vendor": "Example Vendor",
        "Required Qty": 100, "UOM": "Nos", "Quoted Rate": 120, "Negotiated Rate": 108,
        "Quoted Value": 12000, "Final Value": 10800, "Savings": 1200, "Savings %": 10
    }])
    return to_excel_bytes([("Purchase Cost & Saving", example)])

def pdf_report(df, vendor_df, po_df, insights, validation):
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("PURCHASE IQ", styles["Title"]),
        Paragraph("Cost & Savings Management Report", styles["Heading1"]),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}", styles["Normal"]),
        Spacer(1, 12),
    ]
    usable = df[df["Validation Status"] != "Invalid"]
    quoted = usable["Calculated Quoted Value"].fillna(0).sum()
    final = usable["Calculated Final Value"].fillna(0).sum()
    savings = quoted - final
    weighted = savings / quoted * 100 if quoted else 0
    kpis = [
        ["Metric", "Value"],
        ["Usable records", str(len(usable))],
        ["Quoted value", f"₹{quoted:,.2f}"],
        ["Final value", f"₹{final:,.2f}"],
        ["Negotiated savings", f"₹{savings:,.2f}"],
        ["Weighted savings", f"{weighted:.2f}%"],
        ["Purchase orders", str(usable["PO No."].nunique())],
        ["Vendors", str(usable["Vendor"].nunique())],
    ]
    table = Table(kpis, colWidths=[180, 230])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#173B67")),
                               ("TEXTCOLOR",(0,0),(-1,0),colors.white),
                               ("GRID",(0,0),(-1,-1),0.25,colors.HexColor("#C7D4E3")),
                               ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                               ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                               ("FONTSIZE",(0,0),(-1,-1),9),
                               ("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    story += [Paragraph("Executive Overview", styles["Heading2"]), table, Spacer(1, 12),
              Paragraph("Key Insights", styles["Heading2"])]
    for insight in insights[:8]:
        story.append(Paragraph(f"<b>{insight['class']}: {insight['title']}</b> — {insight['text']} ({insight['evidence']})",
                               styles["Normal"]))
        story.append(Spacer(1, 5))
    story += [Spacer(1, 8), Paragraph("Data Quality", styles["Heading2"]),
              Paragraph(f"Valid: {validation['status_counts']['Valid']} | Warning: {validation['status_counts']['Warning']} | Invalid: {validation['status_counts']['Invalid']}",
                        styles["Normal"]),
              Spacer(1, 8), Paragraph("Limitations", styles["Heading2"]),
              Paragraph("This report reflects only the currently uploaded dataset. It does not establish long-term supplier performance or market benchmarks.",
                        styles["Normal"])]
    doc.build(story)
    output.seek(0)
    return output
