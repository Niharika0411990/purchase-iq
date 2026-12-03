# PURCHASE IQ

**Intelligent Procurement Workspace**

PURCHASE IQ is a modular Streamlit application for Excel-based purchase cost and savings analytics.

## Features

- Cost & Savings analytics dashboard
- Excel upload, worksheet selection, previews and validation
- Vendor, purchase order and material analysis
- Rule-based procurement insights
- What-if negotiation calculator
- Professional Excel and PDF exports
- Session-only data handling; no database
- Company branding with the original logo in `assets/rajesh-logo.png`

## Technology

- Python
- Streamlit
- Pandas and NumPy
- Plotly
- OpenPyXL
- ReportLab

## Folder structure

```text
app.py
config.py
core/
modules/cost_savings/
components/
utils/
assets/
sample_data/
```

## Installation

```powershell
python -m pip install -r requirements.txt
```

## Run

```powershell
streamlit run app.py
```

## Excel format

The primary sheet is named `Purchase Cost & Saving` in the template. The application recognizes reasonable capitalization and header variations for:

- PO No.
- Material / Item
- Vendor
- Required Qty
- UOM
- Quoted Rate
- Negotiated Rate
- Quoted Value
- Final Value
- Savings
- Savings %

Download the template from the application upload screen.

## Limitations

- Version 1.0 has no database or persistent storage.
- Uploaded data is available only while the Streamlit session remains active.
- Insights are rule-based and reflect the uploaded dataset.
- A small or biased dataset is not evidence of long-term supplier performance.
- Other module cards are intentionally marked as coming soon.
