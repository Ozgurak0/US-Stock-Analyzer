
import pandas as pd
import plotly.graph_objects as go
from data_fetcher import get_stock_data


def calculate_indicators(data):

    data = data.copy()

    # Hareketli ortalamalar
    data["SMA50"] = data["Close"].rolling(50).mean()
    data["SMA200"] = data["Close"].rolling(200).mean()

    # Üstel hareketli ortalama
    data["EMA20"] = data["Close"].ewm(
        span=20, adjust=False
    ).mean()

    # RSI hesaplama
    delta = data["Close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14, adjust=False, min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14, adjust=False, min_periods=14
    ).mean()

    rs = avg_gain / avg_loss
    data["RSI"] = 100 - (100 / (1 + rs))

    # Fiyat değişmiyorsa RSI nötr kabul edilir
    data.loc[
        (avg_gain == 0) & (avg_loss == 0), "RSI"
    ] = 50

    # MACD hesaplama
    ema12 = data["Close"].ewm(
        span=12, adjust=False
    ).mean()

    ema26 = data["Close"].ewm(
        span=26, adjust=False
    ).mean()

    data["MACD"] = ema12 - ema26

    data["Signal"] = data["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    return data


def create_chart(data, symbol):

    # Grafikte son 180 işlem gününü göster
    data = data.tail(180)

    fig = go.Figure()

    # Mum grafiği
    fig.add_trace(go.Candlestick(
        x=data.index,
        open=data["Open"],
        high=data["High"],
        low=data["Low"],
        close=data["Close"],
        name=symbol
    ))

    # 50 günlük hareketli ortalama
    fig.add_trace(go.Scatter(
        x=data.index,
        y=data["SMA50"],
        name="SMA 50",
        line=dict(color="orange")
    ))

    # 200 günlük hareketli ortalama
    fig.add_trace(go.Scatter(
        x=data.index,
        y=data["SMA200"],
        name="SMA 200",
        line=dict(color="blue")
    ))

    # 20 günlük üstel hareketli ortalama
    fig.add_trace(go.Scatter(
        x=data.index,
        y=data["EMA20"],
        name="EMA 20",
        line=dict(color="purple")
    ))
    # Otomatik destek ve direnç seviyeleri
    support = data.tail(20)["Low"].min()
    resistance = data.tail(20)["High"].max()

    fig.add_hline(
        y=support,
        line_dash="dash",
        line_color="green",
        annotation_text=f"Destek: ${support:.2f}"
    )

    fig.add_hline(
        y=resistance,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Direnc: ${resistance:.2f}"
    )
    fig.update_layout(
        title=f"{symbol} - US Stock Analyzer AI",
        template="plotly_dark",
        xaxis_title="Tarih",
        yaxis_title="Fiyat",
        xaxis_rangeslider_visible=False,
        height=750
    )

    fig.show()


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:
        data = get_stock_data(symbol)
        data = calculate_indicators(data)

        print("\n--- TEKNIK ANALIZ ---")

        for indicator in [
            "RSI", "MACD", "SMA50", "SMA200", "EMA20"
        ]:
            value = data[indicator].iloc[-1]

            if pd.isna(value):
                print(f"{indicator}: Veri yetersiz")
            else:
                print(f"{indicator}: {value:.2f}")

        create_chart(data, symbol.upper())

    except Exception as error:
        print("Hata:", error)
