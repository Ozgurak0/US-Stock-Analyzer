
import pandas as pd
import plotly.graph_objects as go

from data_fetcher import get_stock_data


def forecast_price(data, horizon=5):

    close = data["Close"].dropna()

    # Gecmiste gerceklesen 5 gunluk getiriler
    returns = close.pct_change(horizon).dropna()

    # Son 252 islem gunundeki getiri dagilimi
    recent_returns = returns.tail(252)

    if len(recent_returns) < 100:
        raise ValueError("Yeterli gecmis veri yok.")

    last_price = float(close.iloc[-1])

    # Tarihsel getiri dagilimina gore senaryolar
    pessimistic = last_price * (
        1 + recent_returns.quantile(0.10)
    )

    expected = last_price * (
        1 + recent_returns.quantile(0.50)
    )

    optimistic = last_price * (
        1 + recent_returns.quantile(0.90)
    )

    return {
        "last_price": last_price,
        "pessimistic": pessimistic,
        "expected": expected,
        "optimistic": optimistic,
        "horizon": horizon
    }


def create_forecast_chart(data, result, symbol):

    history = data.tail(90)
    x = list(range(len(history)))

    last_x = x[-1]
    future_x = last_x + result["horizon"]

    fig = go.Figure()

    # Gecmis mum grafigi
    fig.add_trace(go.Candlestick(
        x=x,
        open=history["Open"],
        high=history["High"],
        low=history["Low"],
        close=history["Close"],
        name="Gecmis fiyat"
    ))

    # Orta senaryoya kesik cizgi
    fig.add_trace(go.Scatter(
        x=[last_x, future_x],
        y=[
            result["last_price"],
            result["expected"]
        ],
        mode="lines+markers",
        name="Orta senaryo",
        line=dict(color="cyan", dash="dash", width=3)
    ))

    # Iyimser ve kotumser fiyat araligi
    fig.add_trace(go.Scatter(
        x=[future_x, future_x],
        y=[
            result["pessimistic"],
            result["optimistic"]
        ],
        mode="lines+markers",
        name="Tarihsel senaryo araligi",
        line=dict(color="orange", width=3)
    ))

    fig.add_vline(
        x=last_x,
        line_dash="dot",
        line_color="gray"
    )

    tick_positions = x[::15] + [
        last_x, future_x
    ]

    tick_labels = [
        history.index[i].strftime("%d.%m.%Y")
        for i in x[::15]
    ] + [
        "Son fiyat",
        f"+{result['horizon']} islem gunu"
    ]

    fig.update_layout(
        title=f"{symbol} - Fiyat Senaryo Analizi",
        template="plotly_dark",
        height=750,
        yaxis_title="Fiyat",
        xaxis_rangeslider_visible=False,
        xaxis=dict(
            tickmode="array",
            tickvals=tick_positions,
            ticktext=tick_labels
        )
    )

    fig.show()


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ").upper()

    try:

        print("Borsa verileri indiriliyor...")

        data = get_stock_data(symbol)

        print("Fiyat senaryolari hesaplaniyor...")

        result = forecast_price(data)

        print("\n--- FIYAT SENARYO ANALIZI ---")

        print(f"Hisse: {symbol}")
        print(f"Son fiyat: ${result['last_price']:.2f}")

        print(
            f"Kotumser senaryo: "
            f"${result['pessimistic']:.2f}"
        )

        print(
            f"Orta senaryo: "
            f"${result['expected']:.2f}"
        )

        print(
            f"Iyimser senaryo: "
            f"${result['optimistic']:.2f}"
        )

        print("Sure: 5 islem gunu")

        print(
            "UYARI: Bunlar tarihsel getirilere "
            "dayali senaryolardir."
        )

        create_forecast_chart(data, result, symbol)

    except Exception as error:
        print("Hata:", error)

