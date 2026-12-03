MANDATORY = {
    "PO No.": ["po no", "po number", "po", "purchase order", "purchase order no", "purchase order number"],
    "Material / Item": ["material", "material item", "item", "item description", "item name", "material / item"],
    "Vendor": ["vendor", "vendor name", "supplier", "supplier name"],
    "Required Qty": ["required qty", "quantity", "qty", "required quantity"],
    "UOM": ["uom", "unit", "unit of measure"],
    "Quoted Rate": ["quoted rate", "quote rate", "quoted price", "quoted unit rate"],
    "Negotiated Rate": ["negotiated rate", "final rate", "agreed rate", "negotiated unit rate"],
    "Quoted Value": ["quoted value", "quote value", "total quoted value", "quoted amount"],
    "Final Value": ["final value", "negotiated value", "final amount", "agreed value"],
    "Savings": ["savings", "saving", "cost saving", "cost savings"],
    "Savings %": ["savings %", "saving %", "savings percentage", "saving percentage"],
}

def normalize_header(value):
    import re
    text = str(value).strip().lower()
    text = text.replace("%", " percent")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()

def map_headers(columns):
    mapped = {}
    norm_lookup = {normalize_header(c): c for c in columns}
    for canonical, aliases in MANDATORY.items():
        exact = norm_lookup.get(normalize_header(canonical))
        if exact is not None:
            mapped[canonical] = exact
            continue
        for alias in aliases:
            match = norm_lookup.get(normalize_header(alias))
            if match is not None:
                mapped[canonical] = match
                break
    return mapped
