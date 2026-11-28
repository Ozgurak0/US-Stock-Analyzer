
from data_fetcher import get_stock_data
from technical_analysis import calculate_indicators


def find_levels(data, period=20):

    # Son 20 işlem gününü al
    recent_data = data.tail(period)

    # Olası destek ve direnç seviyeleri
    support = recent_data["Low"].min()
    resistance = recent_data["High"].max()

    return support, resistance


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:
        data = get_stock_data(symbol)
        data = calculate_indicators(data)

        support, resistance = find_levels(data)

        price = data["Close"].iloc[-1]

        print("\n--- OTOMATIK ANALIZ ---")
        print(f"Hisse: {symbol.upper()}")
        print(f"Son fiyat: ${price:.2f}")
        print(f"Destek: ${support:.2f}")
        print(f"Direnc: ${resistance:.2f}")

        if price > data["SMA50"].iloc[-1] and \
           price > data["SMA200"].iloc[-1]:

            print("Trend: Yukselis egilimi")

        elif price < data["SMA50"].iloc[-1] and \
             price < data["SMA200"].iloc[-1]:

            print("Trend: Dusus egilimi")

        else:
            print("Trend: Karisik / Belirsiz")

    except Exception as error:
        print("Hata:", error)
