def inr(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "₹0.00"
    sign = "-" if value < 0 else ""
    abs_value = abs(value)
    if abs_value >= 10000000:
        return f"{sign}₹{abs_value/10000000:,.2f} Cr"
    if abs_value >= 100000:
        return f"{sign}₹{abs_value/100000:,.2f} L"
    return f"{sign}₹{abs_value:,.2f}"
