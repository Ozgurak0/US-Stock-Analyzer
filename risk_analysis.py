
import numpy as np
import pandas as pd

from data_fetcher import get_stock_data


def calculate_risk(symbol, risk_free_rate=0.04):

    print("Hisse verileri indiriliyor...")
    stock = get_stock_data(symbol, period="1y")

    print("Piyasa verileri indiriliyor...")
    market = get_stock_data("^GSPC", period="1y")

    stock_close = stock["Close"].copy()
    market_close = market["Close"].copy()

    # Tarihleri esitle
    stock_close.index = (
        stock_close.index.tz_localize(None).normalize()
    )

    market_close.index = (
        market_close.index.tz_localize(None).normalize()
    )

    # Ortak islem gunleri
    prices = pd.concat(
        [
            stock_close.rename("Stock"),
            market_close.rename("Market")
        ],
        axis=1
    ).dropna().sort_index()

    returns = prices.pct_change().dropna()

    if len(returns) < 100:
        raise ValueError("Risk analizi icin veri yetersiz.")

    stock_returns = returns["Stock"]
    market_returns = returns["Market"]

    # Yillik getiri
    annual_return = (
        prices["Stock"].iloc[-1] /
        prices["Stock"].iloc[0]
    ) ** (252 / len(returns)) - 1

    # Yillik volatilite
    volatility = stock_returns.std() * np.sqrt(252)

    # Zirveden maksimum dusus
    peak = prices["Stock"].cummax()

    drawdown = prices["Stock"] / peak - 1

    max_drawdown = drawdown.min()

    # Sharpe orani
    sharpe = None

    daily_risk_free = (
        (1 + risk_free_rate) ** (1 / 252) - 1
    )

    if stock_returns.std() > 0:
        sharpe = (
            (stock_returns.mean() - daily_risk_free) /
            stock_returns.std()
        ) * np.sqrt(252)

    # Beta katsayisi
    beta = None

    if market_returns.var() > 0:
        beta = (
            stock_returns.cov(market_returns) /
            market_returns.var()
        )

    # Tarihsel %95 gunluk VaR
    var_95 = -stock_returns.quantile(0.05)

    return {
        "annual_return": annual_return,
        "volatility": volatility,
        "max_drawdown": max_drawdown,
        "sharpe": sharpe,
        "beta": beta,
        "var_95": var_95
    }


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:

        result = calculate_risk(symbol)

        print("\n" + "=" * 45)
        print("FINANSAL RISK ANALIZI")
        print("=" * 45)

        print(f"Hisse: {symbol.upper()}")

        for key, value in result.items():

            if value is None or not np.isfinite(value):
                print(f"{key}: Veri mevcut degil")

            elif key in ["sharpe", "beta"]:
                print(f"{key}: {value:.2f}")

            else:
                print(f"{key}: %{value * 100:.2f}")

    except Exception as error:
        print("Hata:", error)
