"""Design system for the Uber operations dashboard.

Single source of truth for colour, number formatting, the Plotly look, and the
CSS for the KPI cards. Keeping every visual token here means the dashboard stays
consistent and is trivial to restyle from one place.
"""
from __future__ import annotations

import plotly.graph_objects as go

# --------------------------------------------------------------------------- #
# Currency
# --------------------------------------------------------------------------- #
# The Kaggle "NCR ride bookings" dataset is from Delhi, so fares are in Indian
# Rupees. Change this single constant if your data is in another currency.
CURRENCY = "\u20b9"  # ₹

# --------------------------------------------------------------------------- #
# Palette  (muted, enterprise, no neon)
# --------------------------------------------------------------------------- #
INK = "#16161A"        # primary text + default single-series bars
SUBTLE = "#6B7280"     # secondary text, axis labels
HAIRLINE = "#E6E6E9"   # borders + gridlines
SURFACE = "#FFFFFF"
CANVAS = "#F6F6F7"

GREEN = "#1E7D5A"      # positive: revenue, completed rides
RED = "#B5403A"        # cancellations
AMBER = "#C7842A"      # at-risk: no driver found / incomplete
SLATE = "#3A5A78"      # neutral categorical accent

# Cohesive categorical sequence used only where a chart shows true categories.
CATEGORICAL = ["#16161A", "#3A5A78", "#1E7D5A", "#C7842A", "#8C6BA8", "#6E8FA3"]

# Booking statuses carry meaning, so they get fixed semantic colours.
STATUS_COLORS = {
    "Completed": GREEN,
    "Cancelled by Driver": RED,
    "Cancelled by Customer": "#D08A86",
    "No Driver Found": AMBER,
    "Incomplete": "#9AA0AA",
}

FONT = ("system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, "
        "sans-serif")


# --------------------------------------------------------------------------- #
# Number formatting
# --------------------------------------------------------------------------- #
def fmt_int(n) -> str:
    return f"{int(round(float(n))):,}"


def fmt_compact(n) -> str:
    """1_240_000 -> '1.2M'. Keeps headline numbers scannable."""
    n = float(n)
    if abs(n) >= 1e6:
        return f"{n / 1e6:.2f}M".replace(".00M", "M")
    if abs(n) >= 1e3:
        return f"{n / 1e3:.1f}K".replace(".0K", "K")
    return f"{n:.0f}"


def fmt_money(n, compact: bool = True) -> str:
    return f"{CURRENCY}{fmt_compact(n) if compact else fmt_int(n)}"


def fmt_pct(x, digits: int = 1) -> str:
    return f"{float(x) * 100:.{digits}f}%"


# --------------------------------------------------------------------------- #
# Plotly base styling
# --------------------------------------------------------------------------- #
def style(fig: go.Figure, height: int = 340, showlegend: bool = False,
          horizontal: bool = False) -> go.Figure:
    """Apply the shared chart look. `horizontal` flips which axis shows the
    value gridlines (for horizontal bar charts)."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=16, t=8, b=8),
        font=dict(family=FONT, size=13, color=INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=showlegend,
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left",
                    x=0, font=dict(size=12, color=SUBTLE), title_text=""),
        colorway=CATEGORICAL,
        hoverlabel=dict(bgcolor=INK, bordercolor=INK,
                        font=dict(color="white", family=FONT, size=12)),
        bargap=0.28,
    )
    value_axis = dict(showgrid=True, gridcolor=HAIRLINE, zeroline=False,
                      showline=False, ticks="",
                      tickfont=dict(color=SUBTLE, size=12), title_text="")
    label_axis = dict(showgrid=False, zeroline=False, showline=False, ticks="",
                      tickfont=dict(color=SUBTLE, size=12), title_text="")
    if horizontal:
        fig.update_xaxes(**value_axis)
        fig.update_yaxes(**label_axis)
    else:
        fig.update_xaxes(**label_axis)
        fig.update_yaxes(**value_axis)
    return fig


# --------------------------------------------------------------------------- #
# CSS  (KPI cards, spacing, headings)
# --------------------------------------------------------------------------- #
CSS = f"""
<style>
.block-container {{ padding-top: 2.0rem; padding-bottom: 3rem; max-width: 1240px; }}

h1, h2, h3 {{
    font-family: {FONT};
    color: {INK};
    letter-spacing: -0.015em;
}}

.dash-title {{ font-size: 26px; font-weight: 700; color: {INK}; margin: 0; }}
.dash-sub   {{ font-size: 13px; color: {SUBTLE}; margin: 2px 0 0; }}

.live-pill {{
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 11px; font-weight: 600; letter-spacing: .06em;
    text-transform: uppercase; color: {GREEN};
    background: rgba(30,125,90,.08); border: 1px solid rgba(30,125,90,.20);
    padding: 4px 10px; border-radius: 999px;
}}
.live-dot {{ width: 7px; height: 7px; border-radius: 50%; background: {GREEN}; }}

.kpi {{
    background: {SURFACE}; border: 1px solid {HAIRLINE}; border-radius: 12px;
    padding: 16px 18px 18px; position: relative; overflow: hidden; height: 100%;
}}
.kpi::before {{
    content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px;
    background: var(--accent, {INK});
}}
.kpi .label {{
    font-size: 11px; font-weight: 600; letter-spacing: .08em;
    text-transform: uppercase; color: {SUBTLE};
}}
.kpi .value {{
    font-size: 30px; font-weight: 700; color: {INK};
    line-height: 1.1; margin-top: 8px; font-variant-numeric: tabular-nums;
}}
.kpi .sub {{ font-size: 12px; color: {SUBTLE}; margin-top: 6px; }}

.section {{
    font-size: 12px; font-weight: 600; letter-spacing: .06em;
    text-transform: uppercase; color: {SUBTLE};
    margin: 26px 0 10px; padding-bottom: 8px;
    border-bottom: 1px solid {HAIRLINE};
}}
.chart-title {{ font-size: 15px; font-weight: 600; color: {INK}; margin: 2px 0 0; }}
.chart-note  {{ font-size: 12px; color: {SUBTLE}; margin: 1px 0 6px; }}

[data-testid="stSidebar"] {{ background: {SURFACE}; border-right: 1px solid {HAIRLINE}; }}
</style>
"""


def kpi_card(label: str, value: str, sub: str = "", accent: str = INK) -> str:
    return (f'<div class="kpi" style="--accent:{accent}">'
            f'<div class="label">{label}</div>'
            f'<div class="value">{value}</div>'
            f'<div class="sub">{sub}</div></div>')


def chart_header(title: str, note: str = "") -> str:
    note_html = f'<div class="chart-note">{note}</div>' if note else ""
    return f'<div class="chart-title">{title}</div>{note_html}'
