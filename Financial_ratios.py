
import yfinance as yf
import pandas as pd
import math
from performance_cache import ttl_cache


def safe_value(value):
    """Eksik ve gecersiz sayilari kontrol eder."""

    try:
        value = float(value)

        if not math.isfinite(value):
            return None

        return value

    except (ValueError, TypeError):
        return None


def get_value(table, row):

    if table is None or table.empty:
        return None

    if row not in table.index:
        return None

    table = table.sort_index(
        axis=1, ascending=False
    )

    return safe_value(table.loc[row].iloc[0])


def safe_divide(a, b):

    if a is None or b is None or b <= 0:
        return None

    return a / b


def get_financial_analysis(symbol):

    symbol = symbol.strip().upper()

    if not symbol:
        raise ValueError("Hisse kodu bos olamaz.")

    return _download_financials(symbol)


@ttl_cache(900, maxsize=80)
def _download_financials(symbol):
    stock = yf.Ticker(symbol)

    print("Sirket bilgileri aliniyor...")
    info = stock.info

    print("Gelir tablosu aliniyor...")
    income = stock.income_stmt

    print("Bilanco aliniyor...")
    balance = stock.balance_sheet

    print("Nakit akisi aliniyor...")
    cashflow = stock.cashflow

    # Temel finansal veriler
    revenue = get_value(income, "Total Revenue")
    net_income = get_value(income, "Net Income")

    debt = get_value(balance, "Total Debt")
    equity = get_value(
        balance, "Stockholders Equity"
    )

    operating_cash = get_value(
        cashflow, "Operating Cash Flow"
    )

    capex = get_value(
        cashflow, "Capital Expenditure"
    )

    # Finansal oranlar
    profit_margin = safe_divide(
        net_income, revenue
    )

    debt_equity = safe_divide(debt, equity)

    pe_ratio = safe_value(info.get("trailingPE"))

    if pe_ratio is not None and pe_ratio <= 0:
        pe_ratio = None

    # Serbest nakit akisi
    fcf = None

    if operating_cash is not None and capex is not None:
        fcf = operating_cash - abs(capex)

    return {
        "symbol": symbol,
        "name": info.get("longName", symbol),
        "sector": info.get("sector", "Bilinmiyor"),
        "currency": info.get(
            "financialCurrency", "Bilinmiyor"
        ),
        "market_cap": safe_value(
            info.get("marketCap")
        ),
        "pe_ratio": pe_ratio,
        "revenue": revenue,
        "net_income": net_income,
        "profit_margin": profit_margin,
        "debt": debt,
        "equity": equity,
        "debt_equity": debt_equity,
        "fcf": fcf
    }


def format_number(value):

    if value is None:
        return "Veri mevcut degil"

    return f"{value:,.2f}"


def format_percent(value):

    if value is None:
        return "Veri mevcut degil"

    return f"%{value * 100:.2f}"


if __name__ == "__main__":

    symbol = input("Hisse kodu giriniz: ")

    try:

        result = get_financial_analysis(symbol)

        print("\n" + "=" * 50)
        print("FINANSAL SAGLIK ANALIZI")
        print("=" * 50)

        print("Sirket:", result["name"])
        print("Sektor:", result["sector"])
        print("Raporlama para birimi:", result["currency"])

        print("Piyasa degeri:",
              format_number(result["market_cap"]))

        print("F/K orani:",
              format_number(result["pe_ratio"]))

        print("Yillik gelir:",
              format_number(result["revenue"]))

        print("Yillik net kar:",
              format_number(result["net_income"]))

        print("Net kar marji:",
              format_percent(result["profit_margin"]))

        print("Toplam borc:",
              format_number(result["debt"]))

        print("Ozsermaye:",
              format_number(result["equity"]))

        print("Borc/Ozsermaye:",
              format_number(result["debt_equity"]))

        print("Serbest nakit akisi:",
              format_number(result["fcf"]))

    except Exception as error:

        print("Hata:", error)
