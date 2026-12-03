import plotly.graph_objects as go
import streamlit as st


def render_analytics(result, vendors):
    if not result["totals"]:
        return
    st.subheader("Vendor Quotation Totals")
    winners = result["single"][0]
    ranked = sorted(result["totals"], key=result["totals"].__getitem__)
    count = len(result["items"])
    labels = {}
    for index, (key, data) in enumerate(vendors.items(), 1):
        name = data["name"]
        duplicate = sum(other["name"] == name for other in vendors.values()) > 1
        labels[key] = f"{name} ({index})" if duplicate else name
    chart = go.Figure()
    for name, color, group in [
        ("Lowest complete", "#27865C", [key for key in ranked if key in winners]),
        ("Complete", "#416885", [key for key in ranked if key in result["complete"] and key not in winners]),
        ("Partial", "#A57632", [key for key in ranked if key not in result["complete"]]),
    ]:
        if group:
            totals = [result["totals"][key] for key in group]
            chart.add_bar(
                name=name, x=[labels[key] for key in group], y=[float(total) for total in totals],
                text=[f"₹{total:,.2f}" for total in totals], textposition="outside", cliponaxis=False,
                marker_color=color, customdata=[f"{result['coverage'][key]} of {count} items" for key in group],
                hovertemplate="%{x}<br>%{text}<br>%{customdata}<extra></extra>",
            )
    chart.update_layout(height=280, margin=dict(t=26, r=20, b=14, l=12), barmode="stack",
                        xaxis=dict(categoryorder="array", categoryarray=[labels[key] for key in ranked]),
                        yaxis_title="Quoted total (INR)", legend=dict(orientation="h", y=-0.22),
                        font=dict(color="#243C56"), bargap=0.45)
    chart.update_yaxes(gridcolor="#E3EAF2", tickprefix="₹", separatethousands=True)
    st.plotly_chart(chart, use_container_width=True, config={"displaylogo": False})
