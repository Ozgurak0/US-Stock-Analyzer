
import yfinance as yf
import pandas as pd
from performance_cache import ttl_cache


def get_stock_data(symbol, period="5y"):
    """Hisse senedinin geçmiş fiyat verilerini çeker."""

    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError("Hisse kodu boş olamaz.")

    return _download_price(symbol, period)


@ttl_cache(900, maxsize=80)
def _download_price(symbol, period):
    # Yahoo Finance bağlantısı
    stock = yf.Ticker(symbol)

    # Son 5 yıllık günlük borsa verileri
    data = stock.history(
    period=period,
    interval="1d",
    auto_adjust=True,
    timeout=30
)


    if data.empty or "Close" not in data.columns:
        raise ValueError("Hisseye ait veri bulunamadı.")

    # Eksik kapanış fiyatlarını temizle
    data = data.dropna(subset=["Close"])

    if data.empty:
        raise ValueError("Geçerli fiyat verisi bulunamadı.")

    return data.sort_index()


if __name__ == "__main__":

    print("=" * 45)
    print("US STOCK ANALYZER AI")
    print("=" * 45)

    symbol = input("Hisse kodu giriniz: ")

    try:
        data = get_stock_data(symbol)

        print("\nVeriler başarıyla alındı!")
        print("\nSon 5 işlem günü:")
        print(data.tail())

        print("\nToplam veri sayısı:", len(data))
        print("Son düzeltilmiş kapanış:", round(
            data["Close"].iloc[-1], 2
        ))

    except Exception as error:
        print("Hata:", error)
