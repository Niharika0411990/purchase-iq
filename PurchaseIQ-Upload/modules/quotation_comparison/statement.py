import html
import json
from decimal import Decimal

from .logic import lowest_label, note


DETAILS = ["Part Code", "Material Description", "Qty"]
OUTCOMES = ["Difference", "Lowest Vendor", "Notes"]
NAVY = "173653"
STRIPE = "F1F5F9"
LOWEST = "DCF4E4"
TOTAL = "FFE6A3"


def statement(result, vendors):
    entries = []
    for item in result["items"]:
        row = item["row"]
        values = [row.get("part"), row.get("description"), item["qty"]]
        formats = {}
        for key in vendors:
            index = len(values)
            values.extend([item["rates"][key] if key in item["amounts"] else None,
                           item["amounts"].get(key)])
            if key in item["ranking"][0]:
                formats.update({index: LOWEST, index + 1: LOWEST})
        winners, _, difference, _, _ = item["ranking"]
        values.extend([difference if difference is not None else "N/A",
                       lowest_label(winners, vendors), note(item["ranking"], vendors)])
        entries.append((values, formats))
    total = ["", "Case Total", None]
    for key in vendors:
        total.extend([None, result["totals"].get(key)])
    winners, _, gap, _, _ = result["single"]
    partial = [f"{vendors[key]['name']}: {coverage}/{len(entries)} quoted"
               for key, coverage in result["coverage"].items() if coverage < len(entries)]
    total_note = " ".join([note(result["single"], vendors, overall=True), "; ".join(partial)]).strip()
    total.extend([gap if gap is not None else "N/A", lowest_label(winners, vendors), total_note])
    return entries, total


def safe_text(text):
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def plain(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return safe_text(value.replace("\t", " ").replace("\r", " ").replace("\n", " "))
    return format(value, "f")


def tsv(entries, total, vendors):
    headers = DETAILS + [f"{vendor['name']} {field}" for vendor in vendors.values()
                         for field in ("Unit Rate", "Amount")] + OUTCOMES
    rows = [headers, *(values for values, _ in entries), total]
    def row_text(row, material):
        cells = [plain(value) for value in row]
        if material and cells[0].startswith("0") and cells[0].isdigit():
            cells[0] = "'" + cells[0]
        return "\t".join(cells)
    return "\r\n".join(row_text(row, 0 < index < len(rows)-1)
                        for index, row in enumerate(rows))


def table_html(entries, total, vendors, clipboard=False):
    def header(value, attrs=""):
        text = safe_text(value) if clipboard else value
        return f'<th {attrs} style="background:#{NAVY};color:white;padding:7px;border:1px solid #cbd5e1">{html.escape(text)}</th>'

    top = "".join(header(label, 'rowspan="2"') for label in DETAILS)
    top += "".join(header(vendor["name"], 'colspan="2"') for vendor in vendors.values())
    top += "".join(header(label, 'rowspan="2"') for label in OUTCOMES)
    bottom = "".join(header(label) for _ in vendors for label in ("Unit Rate", "Amount"))
    rows = []
    for row_index, (values, fills) in enumerate([*entries, (total, {})]):
        cells = []
        is_total = row_index == len(entries)
        for index, value in enumerate(values):
            numeric = isinstance(value, Decimal)
            fill = TOTAL if is_total else fills.get(index, STRIPE if row_index % 2 else "FFFFFF")
            style = f"background:#{fill};color:#172b42;border:1px solid #d1dbe5;padding:7px;white-space:pre-wrap"
            if numeric:
                style += ";text-align:right;white-space:nowrap"
                if clipboard and index != 2:
                    style += r';mso-number-format:"0\.00"'
                value = (format(value, "f") if index == 2 else
                         f"{value:.2f}" if clipboard else f"{value:,.2f}")
            elif value is None:
                value = "N/A" if index == len(values)-3 and not clipboard else ""
            elif clipboard:
                style += r';mso-number-format:"\@"'
                value = safe_text(str(value))
            if is_total:
                style += ";font-weight:bold"
            cells.append(f'<td style=\'{style}\'>{html.escape(str(value))}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    width = "" if clipboard else f"min-width:{655 + 185*len(vendors)}px;"
    return (f'<table style="border-collapse:collapse;width:100%;{width}font:14px Arial">'
            f"<thead><tr>{top}</tr><tr>{bottom}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def clipboard_html(entries, total, vendors):
    payload = json.dumps({"html": table_html(entries, total, vendors, True),
                          "text": tsv(entries, total, vendors)}).replace("<", "\\u003c")
    return """<!doctype html><meta charset="utf-8">
<div style="display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:center;gap:8px"><span id="status" role="status" style="font:13px Arial;color:#173653"></span><button id="copy" style="font:600 14px Arial;background:#173653;color:white;border:0;border-radius:6px;padding:6px 10px;cursor:pointer">▣ Copy to Excel</button>
</div>
<textarea id="fallback" hidden aria-label="Comparative statement TSV" style="display:block;width:96%;margin-top:5px;height:42px" ></textarea>
<style>[hidden]{display:none!important}</style>
<script>
const data = """ + payload + """;
const button = document.getElementById('copy');
const status = document.getElementById('status');
const fallback = document.getElementById('fallback');
button.onclick = async () => {
  fallback.hidden = true;
  try {
    await navigator.clipboard.write([new ClipboardItem({
      'text/html': new Blob([data.html], {type:'text/html'}),
      'text/plain': new Blob([data.text], {type:'text/plain'})
    })]);
    status.textContent = 'Copied formatted statement.';
    return;
  } catch {}
  try {
    await navigator.clipboard.writeText(data.text);
    status.textContent = 'Copied as tab-separated values.';
    return;
  } catch {}
  const handler = event => {
    if (!event.clipboardData) return;
    event.clipboardData.setData('text/html', data.html);
    event.clipboardData.setData('text/plain', data.text);
    event.preventDefault();
    handler.copied = true;
  };
  fallback.value = data.text;
  fallback.hidden = false;
  fallback.focus();
  fallback.select();
  document.addEventListener('copy', handler);
  let copied = false;
  try { copied = document.execCommand('copy'); } catch {}
  document.removeEventListener('copy', handler);
  if (copied && handler.copied) {
    fallback.hidden = true;
    button.focus();
    status.textContent = 'Copied statement.';
    return;
  }
  status.textContent = 'Clipboard blocked. Press Ctrl+C to copy the selected table.';
};
</script>"""
