
import pandas as pd
import numpy as np

from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.base import clone

from xgboost import XGBClassifier
from lightgbm import LGBMClassifier

from data_fetcher import get_stock_data
from technical_analysis import calculate_indicators


def analyze_stock(symbol):

    horizon = 5

    print("Borsa verileri indiriliyor...")
    data = get_stock_data(symbol)
    return analyze_history(data, symbol)


def analyze_history(data, symbol="TEST"):
    horizon = 5
    data = data.sort_index().copy()
    if not data.index.is_unique:
        raise ValueError("Tekrarlanan tarih bulundu.")

    print("Teknik gostergeler hesaplaniyor...")
    data = calculate_indicators(data)

    # Modelin kullanacagi finansal gostergeler
    data["Return"] = data["Close"].pct_change()
    data["Momentum5"] = data["Close"].pct_change(5)
    data["Momentum10"] = data["Close"].pct_change(10)
    data["Momentum20"] = data["Close"].pct_change(20)

    data["Volatility"] = data["Return"].rolling(20).std()

    data["Trend50"] = data["Close"] / data["SMA50"] - 1
    data["Trend200"] = data["Close"] / data["SMA200"] - 1

    data["MACD_Ratio"] = data["MACD"] / data["Close"]

    data["VolumeRatio"] = (
        data["Volume"] /
        data["Volume"].rolling(20).mean()
    )

    data["RSI_change"] = data["RSI"].diff(5)
    data["MACD_hist"] = (data["MACD"] - data["Signal"]) / data["Close"]
    data["RangeRatio"] = (data["High"] - data["Low"]) / data["Close"]
    data["VolRatio"] = data["Volatility"] / data["Return"].rolling(60).std()

    # Modele verilecek sutunlar
    features = [
        "RSI",
        "MACD_Ratio",
        "Momentum5",
        "Momentum10",
        "Momentum20",
        "Volatility",
        "Trend50",
        "Trend200",
        "VolumeRatio", "RSI_change", "MACD_hist", "RangeRatio", "VolRatio"
    ]

    # Gelecek 5 islem gununun getirisi
    future_return = (
        data["Close"].shift(-horizon) /
        data["Close"] - 1
    )

    X_all = data[features].replace(
        [np.inf, -np.inf], np.nan
    )

    valid = (
        X_all.notna().all(axis=1)
        & future_return.notna()
    )

    X = X_all.loc[valid]
    y = (future_return.loc[valid] > 0).astype(int)

    if len(X) < 300:
        raise ValueError("Yeterli egitim verisi yok.")

    # Son %20'yi bagimsiz test icin ayir
    split = int(len(X) * 0.8)

    X_dev = X.iloc[:split - horizon]
    y_dev = y.iloc[:split - horizon]

    # Birbirini örtmeyen 5 günlük test hedefleri
    X_test = X.iloc[split::horizon]
    y_test = y.iloc[split::horizon]
    if y_dev.nunique() < 2 or y_test.nunique() < 2:
        raise ValueError("Her iki yön için yeterli örnek yok.")

    models = {

        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=5,
            min_samples_leaf=10,
            random_state=42,
            n_jobs=-1
        ),

        "Logistic Regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=1000)
        ),

        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=100,
            max_depth=3,
            random_state=42
        ),

        "XGBoost": XGBClassifier(
            n_estimators=100,
            max_depth=3,
            learning_rate=0.03,
            random_state=42,
            n_jobs=2,
            eval_metric="logloss"
        ),

        "LightGBM": LGBMClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.03,
            random_state=42,
            verbosity=-1,
            n_jobs=2
        )
    }

    # Kronolojik dogrulama
    tscv = TimeSeriesSplit(
        n_splits=5,
        gap=horizon
    )

    results = {}

    print("\n--- MODEL KARSILASTIRMASI ---")

    for name, model in models.items():

        print(f"\n{name} test ediliyor...")

        scores = []

        for train_idx, val_idx in tscv.split(X_dev):

            current_model = clone(model)

            if y_dev.iloc[train_idx].nunique() < 2 or y_dev.iloc[val_idx[::horizon]].nunique() < 2:
                raise ValueError("Kronolojik doğrulamada iki sınıf da gerekli.")
            val_idx = val_idx[::horizon]
            current_model.fit(
                X_dev.iloc[train_idx],
                y_dev.iloc[train_idx]
            )

            predictions = current_model.predict(
                X_dev.iloc[val_idx]
            )

            scores.append(
                balanced_accuracy_score(
                    y_dev.iloc[val_idx],
                    predictions
                )
            )

        results[name] = np.mean(scores)

        print(
            f"Dogrulama basarisi: "
            f"%{results[name] * 100:.2f}"
        )

    # En basarili modeli sec
    best_name = max(results, key=results.get)
    best_model = clone(models[best_name])

    best_model.fit(X_dev, y_dev)

    # Bagimsiz test
    predictions = best_model.predict(X_test)
    test_accuracy = accuracy_score(y_test, predictions)
    balanced = balanced_accuracy_score(y_test, predictions)
    test_scores = best_model.predict_proba(X_test)[:, list(best_model.classes_).index(1)]
    brier = brier_score_loss(y_test, test_scores)
    tn, fp, fn, tp = confusion_matrix(y_test, predictions, labels=[0, 1]).ravel()

    # Basit referans model
    majority = y_dev.mode().iloc[0]
    baseline = (y_test == majority).mean()
    baseline_brier = brier_score_loss(y_test, np.full(len(y_test), y_dev.mean()))

    # Tum sonucu bilinen verilerle son egitim
    best_model.fit(X, y)

    latest = X_all.iloc[[-1]]

    if latest.isna().any().any():
        raise ValueError("Guncel gostergeler eksik.")

    probabilities = dict(zip(
        best_model.classes_,
        best_model.predict_proba(latest)[0]
    ))

    up = probabilities.get(1, 0)
    down = probabilities.get(0, 0)

    print("\n" + "=" * 45)
    print("US STOCK ANALYZER AI")
    print("=" * 45)

    print(f"Hisse: {symbol.upper()}")
    print(f"En iyi model: {best_name}")
    print(f"Test dogrulugu: %{test_accuracy * 100:.2f}")
    print(f"Referans dogrulugu: %{baseline * 100:.2f}")

    print(f"Yukselis skoru: %{up * 100:.2f}")
    print(f"Dusus veya yatay skoru: %{down * 100:.2f}")

    print("SONUC: Arastirma modeli; ileriye donuk bagimsiz dogrulama gerekli.")

    print("Tahmin suresi: 5 islem gunu")

    return {
        "models": results,
        "best_model": best_name,
        "accuracy": test_accuracy,
        "baseline": baseline,
        "up": up,
        "down": down,
        "reliable": False,
        "balanced_accuracy": float(balanced),
        "brier": float(brier), "baseline_brier": float(baseline_brier),
        "test_count": len(y_test),
        "test_start": str(X_test.index[0].date()),
        "test_end": str(X_test.index[-1].date()),
        "confusion": [[int(tn), int(fp)], [int(fn), int(tp)]]
    }


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:
        analyze_stock(symbol)

    except Exception as error:
        print("Hata:", error)
