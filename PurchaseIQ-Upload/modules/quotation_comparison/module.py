import csv
import io
from pathlib import Path
from uuid import uuid4

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from components.header import render_header
from .analytics import render_analytics
from .logic import compare, lowest_label
from .statement import clipboard_html, statement, table_html

STATE = "purchase_iq_quotation"
FIELDS = {"part": "Part Code", "description": "Material Description", "qty": "Qty"}


def identity():
    return uuid4().hex


def material(**values):
    return {"id": identity(), **values}


def add_vendor(state):
    key = identity()
    number = state["vendor_number"]
    state["vendors"][key] = {"name": f"Vendor {number}", "default_name": f"Vendor {number}"}
    state["vendor_number"] += 1
    refresh_grid(state)
    return key


def refresh_grid(state):
    state["revision"] += 1
    state.pop("grid_base", None)


def initial():
    state = {"id": identity(), "revision": 0, "vendor_number": 1,
             "vendors": {}, "rows": [material()]}
    add_vendor(state)
    add_vendor(state)
    return state


def remove_vendor(state, vendor):
    del state["vendors"][vendor]
    for row in state["rows"]:
        row.pop(vendor, None)
    refresh_grid(state)


def vendors_section(state, key):
    with st.container(key="quote-vendors", border=True):
        heading, action = st.columns([4, 1], vertical_alignment="center")
        heading.subheader("Vendors")
        if action.button("Add Vendor", icon=":material/add:", key=key+":add", use_container_width=True):
            add_vendor(state)
        vendors = list(state["vendors"].items())
        for start in range(0, len(vendors), 3):
            for card, (vendor, data) in zip(st.columns(3), vendors[start:start+3]):
                prefix = key + ":" + vendor
                with card:
                    name, remove = st.columns([5, 1], vertical_alignment="bottom")
                    name_key = prefix + ":name"
                    if name_key not in st.session_state:
                        st.session_state[name_key] = data["name"]

                    def rename(data=data, name_key=name_key):
                        data["name"] = st.session_state[name_key].strip() or data["default_name"]
                        st.session_state[name_key] = data["name"]
                        refresh_grid(state)

                    name.text_input("Vendor name", label_visibility="collapsed",
                                    key=name_key, on_change=rename)
                    if remove.button(":material/close:", key=prefix+":remove",
                                     help=f"Remove {data['name']}", disabled=len(vendors) == 1,
                                     use_container_width=True):
                        if any(str(row.get(vendor) or "").strip() for row in state["rows"]):
                            state["pending_vendor"] = vendor
                        else:
                            remove_vendor(state, vendor)
                            st.rerun()
        if state.get("pending_vendor") in state["vendors"]:
            vendor = state["pending_vendor"]
            st.warning(f"Remove {state['vendors'][vendor]['name']} and its entered quotations?")
            confirm, cancel = st.columns([1, 4])
            if confirm.button("Confirm removal", key=key+":confirm-vendor"):
                remove_vendor(state, vendor)
                state.pop("pending_vendor")
                st.rerun()
            if cancel.button("Cancel", key=key+":cancel-vendor"):
                state.pop("pending_vendor")
                st.rerun()


def grid_change(state, widget_key):
    changes = st.session_state[widget_key]
    deleted = set(changes["deleted_rows"])
    state["rows"] = [
        {**row, **changes["edited_rows"].get(index, {})}
        for index, row in enumerate(state["grid_base"]) if index not in deleted
    ]
    state["rows"].extend(material(**row) for row in changes["added_rows"])


def entry(state, key):
    with st.container(key="quote-entry", border=True):
        st.subheader("Material & Quotation Entry")
        st.caption("Tab moves across cells. Use + to add rows, or select rows and press Delete to remove them.")
        vendors = state["vendors"]
        columns = {**FIELDS, **{vendor: data["name"] + " Rate" for vendor, data in vendors.items()}}
        with st.expander("Paste rows from Excel", icon=":material/content_paste:"):
            st.caption("Paste cells without headers in the same column order as the grid.")
            pasted = st.text_area("Excel cells", key=key+":paste", height=90)
            if st.button("Append pasted rows", key=key+":append", disabled=not pasted.strip()):
                records = list(csv.reader(io.StringIO(pasted), delimiter="\t"))
                records = [record for record in records if any(cell.strip() for cell in record)]
                if any(len(record) > len(columns) for record in records):
                    st.error("Pasted data has more columns than this comparison.")
                else:
                    state["rows"].extend(material(**dict(zip(columns, record))) for record in records)
                    refresh_grid(state)
        widget_key = key + f":dynamic-grid:{state['revision']}"
        if widget_key not in st.session_state or "grid_base" not in state:
            state["grid_base"] = [row.copy() for row in state["rows"]]
        frame = pd.DataFrame(state["grid_base"], columns=list(columns), dtype="string").fillna("")
        widths = {"part": 120, "description": 245, "qty": 75}
        st.data_editor(
            frame, key=widget_key, hide_index=True, num_rows="dynamic", use_container_width=True,
            height=min(380, max(150, 38 + 35 * (len(state["grid_base"]) + 2))),
            column_config={column: st.column_config.TextColumn(
                label, width=widths.get(column, max(120, min(245, len(label)*8 + 24))),
                pinned=True if column == "part" else None,
            ) for column, label in columns.items()},
            on_change=grid_change, args=(state, widget_key),
        )


def render_quotation_comparison():
    st.html(Path(__file__).with_name("workspace.css"))
    with st.container(key="quotation-workspace"):
        render_workspace()


def render_workspace():
    if STATE not in st.session_state:
        st.session_state[STATE] = initial()
    state = st.session_state[STATE]
    key = STATE + ":" + state["id"]
    title, actions = st.columns([5, 1], vertical_alignment="center")
    with title:
        render_header("Quotation Comparison", "Compare vendor quotations and copy the comparative statement to Excel.")
    if actions.button("Reset", icon=":material/restart_alt:", key=key+":reset"):
        state["reset_pending"] = True
    if state.get("reset_pending"):
        st.warning("Clear all materials and vendor quotations?")
        confirm, cancel, _ = st.columns([1, 1, 4])
        if confirm.button("Confirm reset", key=key+":confirm-reset"):
            st.session_state[STATE] = initial()
            st.rerun()
        if cancel.button("Cancel", key=key+":cancel-reset"):
            state.pop("reset_pending")
            st.rerun()
    vendors_section(state, key)
    entry(state, key)
    vendors = state["vendors"]
    result = compare(state["rows"], vendors)
    for blocking, message in result["errors"]:
        (st.error if blocking else st.warning)(message)
    if not result["items"]:
        st.info("Enter a material, quantity and vendor rates to generate a comparative statement.")
        return
    with st.container(key="quote-statement", border=True):
        heading, copy = st.columns([3, 2])
        heading.subheader("Comparative Statement")
        entries, total = statement(result, vendors)
        with copy:
            if any(blocking for blocking, _ in result["errors"]):
                st.caption("Resolve flagged inputs before copying.")
            else:
                components.html(clipboard_html(entries, total, vendors), height=82)
        st.html('<div class="quote-table" tabindex="0" role="region" aria-label="Comparative statement">'
                + table_html(entries, total, vendors) + "</div>")
    winners, single, _, _, _ = result["single"]
    split = result["split"]
    savings = single-split if single is not None and split is not None else None
    def display(value):
        return "N/A" if value is None else f"₹{value:,.2f}"
    for col, (label, value) in zip(st.columns(3), [
        ("Lowest Vendor", lowest_label(winners, vendors)),
        ("Lowest Quotation Value", display(single)),
        ("Potential Split-Purchase Savings", display(savings)),
    ]):
        col.metric(label, value, border=True)
    if savings is not None:
        st.caption(f"The lowest complete quote is {display(single)}. Buying each item at its lowest rate totals {display(split)}, before freight or other vendor charges.")
    render_analytics(result, vendors)
