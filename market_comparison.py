
import pandas as pd
import plotly.graph_objects as go

from data_fetcher import get_stock_data


def compare_market(symbol):

    print("Hisse verileri indiriliyor...")

    stock = get_stock_data(symbol, period="1y")

    print("S&P 500 verileri indiriliyor...")

    market = get_stock_data("^GSPC", period="1y")

    # Kapanis fiyatlarini ayir
    stock_close = stock["Close"].copy()
    market_close = market["Close"].copy()

    # Tarihleri ortak formata getir
    stock_close.index = stock_close.index.tz_localize(None).normalize()
    market_close.index = market_close.index.tz_localize(None).normalize()

    # Ortak islem gunlerini birlestir
    data = pd.concat(
        [
            stock_close.rename("Stock"),
            market_close.rename("Market")
        ],
        axis=1
    ).dropna().sort_index()

    if len(data) < 2:
        raise ValueError("Karsilastirma icin yeterli veri yok.")

    # Baslangic degerine gore yuzdelik getiri
    performance = (data / data.iloc[0] - 1) * 100

    stock_return = performance["Stock"].iloc[-1]
    market_return = performance["Market"].iloc[-1]

    difference = stock_return - market_return

    print("\n--- PIYASA KARSILASTIRMASI ---")

    print(f"Hisse: {symbol.upper()}")
    print(f"Yillik hisse getirisi: %{stock_return:.2f}")
    print(f"S&P 500 getirisi: %{market_return:.2f}")
    print(f"Performans farki: {difference:.2f} yuzde puan")

    if difference > 0:
        print("SONUC: Hisse piyasadan daha iyi performans gosterdi.")

    elif difference < 0:
        print("SONUC: Hisse piyasanin gerisinde kaldi.")

    else:
        print("SONUC: Performanslar esit.")

    # Interaktif performans grafigi
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=performance.index,
        y=performance["Stock"],
        name=symbol.upper(),
        line=dict(color="cyan", width=3)
    ))

    fig.add_trace(go.Scatter(
        x=performance.index,
        y=performance["Market"],
        name="S&P 500",
        line=dict(color="orange", width=2)
    ))

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig.update_layout(
        title=f"{symbol.upper()} vs S&P 500",
        template="plotly_dark",
        xaxis_title="Tarih",
        yaxis_title="Getiri (%)",
        height=700,
        hovermode="x unified"
    )

    fig.show()

    return performance


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:
        compare_market(symbol)

    except Exception as error:
        print("Hata:", error)
