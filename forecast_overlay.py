
import pandas as pd
import plotly.graph_objects as go


def add_forecast_overlay(fig, data, scenario):

    last_date = data.index[-1]
    last_price = scenario["last_price"]

    # Yaklasik gelecek islem tarihi
    future_date = last_date + pd.offsets.BDay(
        scenario["horizon"]
    )

    scenarios = [
        ("Iyimser senaryo", "optimistic", "#22C55E"),
        ("Orta senaryo", "expected", "#22D3EE"),
        ("Kotumser senaryo", "pessimistic", "#EF4444")
    ]

    # Her senaryo icin kesik cizgi olustur
    for name, key, color in scenarios:

        fig.add_trace(go.Scatter(
            x=[last_date, future_date],
            y=[last_price, scenario[key]],
            mode="lines+markers",
            name=name,
            line=dict(
                color=color,
                width=3,
                dash="dash"
            )
        ))

    # Gelecek fiyat araligi
    fig.add_trace(go.Scatter(
        x=[last_date, future_date, future_date],
        y=[
            last_price,
            scenario["optimistic"],
            scenario["pessimistic"]
        ],
        fill="toself",
        fillcolor="rgba(34,211,238,0.10)",
        line=dict(width=0),
        hoverinfo="skip",
        name="Senaryo araligi"
    ))

    return fig
