"""Plotly figure builders. Each takes a small DataFrame from `data.py` and
returns a styled figure. All visual tokens come from `theme.py`."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

import theme as T


def _empty(height: int = 320) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text="No data for the current filters",
                       showarrow=False, font=dict(color=T.SUBTLE, size=13))
    return T.style(fig, height=height)


# --------------------------------------------------------------------------- #
def booking_outcomes(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(300)
    df = df.sort_values("n")
    total = df["n"].sum()
    colors = [T.STATUS_COLORS.get(s, T.SLATE) for s in df["status"]]
    fig = go.Figure(go.Bar(
        x=df["n"], y=df["status"], orientation="h",
        marker_color=colors,
        text=[f"{T.fmt_int(n)}   {n / total * 100:.0f}%" for n in df["n"]],
        textposition="outside", textfont=dict(color=T.INK, size=12),
        cliponaxis=False,
        hovertemplate="%{y}<br>%{x:,} bookings<extra></extra>",
    ))
    T.style(fig, height=300, horizontal=True)
    fig.update_xaxes(showticklabels=False)
    fig.update_layout(margin=dict(l=8, r=86, t=8, b=8))
    return fig


def demand_by_hour(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(320)
    df = df.sort_values("hour")
    fig = go.Figure(go.Bar(
        x=df["hour"], y=df["bookings"], marker_color=T.SLATE,
        hovertemplate="%{x}:00 \u2013 %{x}:59<br>%{y:,} bookings<extra></extra>",
    ))
    T.style(fig, height=320)
    fig.update_xaxes(dtick=3, ticksuffix=":00")
    fig.update_yaxes(tickformat="~s")
    return fig


def revenue_trend(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(330)
    df = df.copy()
    df["label"] = pd.to_datetime(df["month"]).dt.strftime("%b %Y")
    fig = go.Figure(go.Scatter(
        x=df["label"], y=df["revenue"], mode="lines+markers",
        line=dict(color=T.GREEN, width=2.5),
        marker=dict(size=6, color=T.GREEN),
        fill="tozeroy", fillcolor="rgba(30,125,90,0.07)",
        hovertemplate="%{x}<br>Revenue: " + T.CURRENCY + "%{y:,.0f}<extra></extra>",
    ))
    T.style(fig, height=330)
    fig.update_yaxes(tickprefix=T.CURRENCY, tickformat="~s")
    return fig


def revenue_by_vehicle(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(330)
    df = df.sort_values("revenue")
    fig = go.Figure(go.Bar(
        x=df["revenue"], y=df["vehicle"], orientation="h",
        marker_color=T.GREEN,
        text=[T.fmt_money(v) for v in df["revenue"]],
        textposition="outside", textfont=dict(color=T.INK, size=12),
        cliponaxis=False,
        hovertemplate="%{y}<br>Revenue: " + T.CURRENCY + "%{x:,.0f}<extra></extra>",
    ))
    T.style(fig, height=330, horizontal=True)
    fig.update_xaxes(showticklabels=False)
    fig.update_layout(margin=dict(l=8, r=80, t=8, b=8))
    return fig


def top_pickups(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(330)
    df = df.sort_values("n")
    fig = go.Figure(go.Bar(
        x=df["n"], y=df["location"], orientation="h",
        marker_color=T.SLATE,
        text=[T.fmt_int(n) for n in df["n"]],
        textposition="outside", textfont=dict(color=T.INK, size=12),
        cliponaxis=False,
        hovertemplate="%{y}<br>%{x:,} rides<extra></extra>",
    ))
    T.style(fig, height=330, horizontal=True)
    fig.update_xaxes(showticklabels=False)
    fig.update_layout(margin=dict(l=8, r=64, t=8, b=8))
    return fig


def cancellation_reasons(df: pd.DataFrame, top: int = 6) -> go.Figure:
    if df.empty:
        return _empty(330)
    order = (df.groupby("reason")["n"].sum()
               .sort_values().index.tolist()[-top:])
    fig = go.Figure()
    for party, color in [("Customer", T.AMBER), ("Driver", T.RED)]:
        sub = (df[df["party"] == party].set_index("reason")
                 .reindex(order)["n"].fillna(0))
        fig.add_bar(y=order, x=sub.values, orientation="h", name=party,
                    marker_color=color,
                    hovertemplate=party + ": %{x:,}<extra></extra>")
    fig.update_layout(barmode="group")
    T.style(fig, height=330, showlegend=True, horizontal=True)
    return fig


def payment_mix(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(300)
    df = df.sort_values("n", ascending=False)
    fig = go.Figure(go.Pie(
        labels=df["method"], values=df["n"], hole=0.62, sort=False,
        marker=dict(colors=T.CATEGORICAL,
                    line=dict(color=T.SURFACE, width=2)),
        textposition="outside", textinfo="label+percent",
        textfont=dict(size=12, color=T.INK),
        hovertemplate="%{label}<br>%{value:,} rides (%{percent})<extra></extra>",
    ))
    T.style(fig, height=300)
    fig.update_layout(margin=dict(l=8, r=8, t=8, b=8))
    return fig


def ratings_by_vehicle(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return _empty(300)
    fig = go.Figure()
    fig.add_bar(x=df["vehicle"], y=df["customer"], name="Customer rating",
                marker_color=T.SLATE,
                hovertemplate="%{x}<br>Customer: %{y:.2f}<extra></extra>")
    fig.add_bar(x=df["vehicle"], y=df["driver"], name="Driver rating",
                marker_color=T.GREEN,
                hovertemplate="%{x}<br>Driver: %{y:.2f}<extra></extra>")
    fig.update_layout(barmode="group")
    T.style(fig, height=300, showlegend=True)
    fig.update_yaxes(range=[0, 5])
    return fig
