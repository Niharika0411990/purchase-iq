from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

CENT = Decimal("0.01")
ZERO = Decimal(0)


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def number(raw):
    if raw is None or str(raw).strip() == "":
        return None
    value = Decimal(str(raw).strip())
    if not value.is_finite() or value < 0 or value >= Decimal("1e15"):
        raise ValueError("Enter a non-negative number below 1 quadrillion.")
    return value


def rank(values):
    ordered = sorted(values.values())
    if not ordered:
        return [], None, None, None, None
    low = ordered[0]
    second = ordered[1] if len(ordered) > 1 else None
    gap = second - low if second is not None else None
    pct = gap / second * 100 if second else None
    return [key for key, value in values.items() if value == low], low, gap, pct, second


def compare(rows, vendors):
    items, errors, seen = [], [], set()
    for index, row in enumerate(rows):
        if not any(str(row.get(key) or "").strip()
                   for key in ("part", "description", "qty", *vendors)):
            continue
        label = str(row.get("part") or "").strip()
        if label and label.casefold() in seen:
            errors.append((False, f"Duplicate part code: {label} (row {index + 1})."))
        seen.add(label.casefold())
        fields = {}
        for key in ("qty", *vendors):
            try:
                fields[key] = number(row.get(key))
            except (InvalidOperation, ValueError):
                fields[key] = None
                errors.append((True, f"Row {index + 1}: invalid {'quantity' if key == 'qty' else vendors[key]['name']} input."))
        qty = fields.pop("qty")
        ready = bool(label and str(row.get("description") or "").strip()
                     and qty)
        if not ready:
            errors.append((True, f"Row {index + 1}: part code, description and a positive quantity are required."))
        amounts = {}
        for key, rate in fields.items():
            if rate is not None and ready:
                with localcontext() as context:
                    context.prec = 40
                    amounts[key] = money(qty * rate)
        items.append(dict(row=row, qty=qty, rates=fields, amounts=amounts, ranking=rank(amounts)))
    coverage = {key: sum(key in item["amounts"] for item in items) for key in vendors}
    totals = {key: sum((item["amounts"][key] for item in items if key in item["amounts"]), ZERO)
              for key in vendors if coverage[key]}
    complete = {key: value for key, value in totals.items() if coverage[key] == len(items)}
    split = sum((item["ranking"][1] for item in items), ZERO) if items and all(
        item["amounts"] for item in items) else None
    return dict(items=items, errors=errors, coverage=coverage, totals=totals,
                complete=complete, single=rank(complete), split=split)


def lowest_label(winners, vendors):
    if len(winners) > 1:
        return "Tie"
    return vendors[winners[0]]["name"] if winners else "N/A"


def note(ranking, vendors, overall=False):
    winners, _, gap, _, _ = ranking
    if not winners:
        return "No complete quotation." if overall else "No quotation received."
    names = " and ".join(vendors[key]["name"] for key in winners)
    if len(winners) > 1:
        return f"{names} have identical lowest {'totals' if overall else 'amounts'}."
    if gap is None:
        return f"Only one {'complete ' if overall else ''}quotation received, from {names}."
    if overall:
        return f"{names} offers the lowest complete quotation."
    return f"{names} is cheaper by ₹{gap:,.2f} than the next quote."
