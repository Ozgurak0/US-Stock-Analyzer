
import pandas as pd
import numpy as np

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score

from technical_analysis import calculate_indicators
from data_fetcher import get_stock_data


def train_model(symbol):

    horizon = 5

    print("Borsa verileri indiriliyor...")

    data = get_stock_data(symbol)
    data = calculate_indicators(data)

    print("Teknik gostergeler hesaplaniyor...")

    # Modele yeni ozellikler ekle
    data["Return"] = data["Close"].pct_change()
    data["Momentum_5"] = data["Close"].pct_change(5)
    data["Momentum_10"] = data["Close"].pct_change(10)

    data["Volatility"] = data["Return"].rolling(20).std()

    data["Volume_Ratio"] = (
        data["Volume"] /
        data["Volume"].rolling(20).mean()
    )

    # Fiyatin hareketli ortalamalara uzakligi
    data["Trend50"] = data["Close"] / data["SMA50"] - 1
    data["Trend200"] = data["Close"] / data["SMA200"] - 1

    # MACD degerini fiyat seviyesine gore normalize et
    data["MACD_Ratio"] = data["MACD"] / data["Close"]

    features = [
        "RSI",
        "MACD_Ratio",
        "Momentum_5",
        "Momentum_10",
        "Volatility",
        "Volume_Ratio",
        "Trend50",
        "Trend200"
    ]

    # Gelecekteki 5 gunluk getiri
    future_return = (
        data["Close"].shift(-horizon) /
        data["Close"] - 1
    )

    X_all = data[features].replace(
        [np.inf, -np.inf], np.nan
    )

    # Gelecegi bilinmeyen satirlari egitime alma
    valid = (
        X_all.notna().all(axis=1)
        & future_return.notna()
    )

    X = X_all.loc[valid]
    y = (future_return.loc[valid] > 0).astype(int)

    if len(X) < 250:
        raise ValueError("Yeterli egitim verisi yok.")

    # Zaman serisine uygun 5 asamali test
    tscv = TimeSeriesSplit(
        n_splits=5,
        gap=horizon
    )

    scores = []
    baseline_scores = []

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=5,
        min_samples_leaf=10,
        random_state=42,
        n_jobs=-1
    )

    print("Yapay zeka modeli egitiliyor...")

    for train_index, test_index in tscv.split(X):

        X_train = X.iloc[train_index]
        X_test = X.iloc[test_index]

        y_train = y.iloc[train_index]
        y_test = y.iloc[test_index]

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        scores.append(
            accuracy_score(y_test, predictions)
        )

        # Basit referans: en sik gorulen yon
        majority = y_train.mode().iloc[0]

        baseline_scores.append(
            (y_test == majority).mean()
        )

    accuracy = np.mean(scores)
    baseline = np.mean(baseline_scores)

    # Testler bittikten sonra tum bilinen verilerle egit
    model.fit(X, y)

    latest = X_all.iloc[[-1]]

    if latest.isna().any().any():
        raise ValueError("Son gune ait veriler eksik.")

    probabilities = dict(zip(
        model.classes_,
        model.predict_proba(latest)[0]
    ))

    up = probabilities.get(1, 0)
    down = probabilities.get(0, 0)

    print("\n--- GELISMIS YAPAY ZEKA ANALIZI ---")
    print(f"Hisse: {symbol.upper()}")
    print(f"Model dogrulugu: %{accuracy * 100:.2f}")
    print(f"Referans dogrulugu: %{baseline * 100:.2f}")
    print(f"Yukselis skoru: %{up * 100:.2f}")
    print(f"Dusus veya yatay skoru: %{down * 100:.2f}")

    if accuracy <= max(baseline, 0.50):
        print("UYARI: Model yeterince guvenilir degil.")

    elif up > down:
        print("Tahmin: Yukselis egilimi olabilir.")

    else:
        print("Tahmin: Dusus veya yatay hareket olabilir.")

    return model


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:
        train_model(symbol)

    except Exception as error:
        print("Hata:", error)
