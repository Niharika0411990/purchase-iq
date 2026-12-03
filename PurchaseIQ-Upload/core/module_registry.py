MODULES = [
    {"id": "cost_savings", "title": "Cost & Savings", "icon": "📊", "description": "Turn purchase data into savings, vendor and negotiation intelligence.", "status": "ACTIVE"},
    {"id": "quotation_comparison", "title": "Quotation Comparison", "icon": "⚖", "description": "Compare vendor quotes and prepare a comparative statement.", "status": "ACTIVE"},
    {"id": "po_tracking", "title": "PO Tracking", "icon": "🧾", "description": "Track purchase order status, milestones and exceptions.", "status": "COMING SOON"},
    {"id": "vendor_intelligence", "title": "Vendor Intelligence", "icon": "🏢", "description": "Understand supplier pricing and observed purchase patterns.", "status": "COMING SOON"},
    {"id": "material_qc", "title": "Material & QC", "icon": "🧪", "description": "Monitor material quality, inspections and acceptance.", "status": "COMING SOON"},
    {"id": "purchase_reports", "title": "Purchase Reports", "icon": "📑", "description": "Build recurring procurement reports and management summaries.", "status": "COMING SOON"},
    {"id": "ai_assistant", "title": "AI Assistant", "icon": "✨", "description": "Ask procurement questions using governed, explainable insights.", "status": "COMING SOON"},
]

def get_active_modules():
    return [m for m in MODULES if m["status"] == "ACTIVE"]
