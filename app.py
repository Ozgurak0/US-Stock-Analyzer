
import streamlit as st
from design import apply_design
from news_analysis import render_news
from backtesting import render_backtest
from portfolio import render_portfolio
from analysis_report import render_report
from stock_scanner import render_scanner
from stock_catalog import CATEGORIES, NAMES, INPUT_KEY, activate_symbol
from multi_model import analyze_history
from time import perf_counter
from forecast_overlay import add_forecast_overlay
import plotly.graph_objects as go
import pandas as pd

from data_fetcher import get_stock_data
from technical_analysis import calculate_indicators
from support_resistance import find_levels
from price_forecast import forecast_price
from Financial_ratios import get_financial_analysis
from risk_analysis import calculate_risk


st.set_page_config(
    page_title="US Stock Analyzer AI",
    page_icon="📈",
    layout="wide"
)
apply_design()



# Verileri 15 dakika boyunca onbellekte tut
def load_data(symbol):

    data = get_stock_data(symbol)
    return calculate_indicators(data)


def load_financials(symbol):

    return get_financial_analysis(symbol)


@st.cache_data(ttl=900, show_spinner=False)
def load_risk(symbol):

    return calculate_risk(symbol)

@st.cache_data(ttl=3600, show_spinner=False, max_entries=40)
def _analyze_snapshot(symbol, data):
    return analyze_history(data, symbol)

def load_ai_analysis(symbol):
    return _analyze_snapshot(symbol, load_data(symbol))


@st.cache_data(ttl=900, show_spinner=False)
def load_comparison(symbol):
    def adjusted_close(ticker):
        close = get_stock_data(ticker, period="1y")["Close"].copy()
        close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
        return close[~close.index.duplicated(keep="last")].sort_index()

    aligned = pd.concat([adjusted_close(symbol).rename("stock"),
                         adjusted_close("SPY").rename("benchmark")], axis=1, join="inner").dropna()
    if len(aligned) < 2 or (aligned.iloc[0] <= 0).any():
        raise ValueError("Karşılaştırma için yeterli ortak fiyat verisi yok.")
    return (aligned / aligned.iloc[0] - 1) * 100


def format_value(value, percent=False):

    if value is None or pd.isna(value):
        return "Veri yok"

    if percent:
        return f"%{value * 100:.2f}"

    return f"{value:,.2f}"


# Baslik
st.title("📈 QUANT US | Stock Analyzer AI")

st.caption(
    "ABD Borsası Teknik Analiz, Temel Analiz "
    "ve Fiyat Senaryo Platformu"
)


# Sol menu
with st.sidebar:

    st.header("Analiz Merkezi")

    if "symbol" not in st.session_state:
        st.session_state.symbol = "AAPL"
    if INPUT_KEY not in st.session_state:
        st.session_state[INPUT_KEY] = st.session_state.symbol

    def select_symbol():
        activate_symbol(st.session_state, st.session_state[INPUT_KEY])

    # Form ve hazır seçim aynı oturum değişkenini günceller.
    with st.form("single_search_form_v23"):
        st.text_input("Hisse kodu", key=INPUT_KEY)
        st.form_submit_button("Analiz Et", on_click=select_symbol)

    if st.session_state.get("single_search_error"):
        st.warning(st.session_state.single_search_error)

    st.divider()
    st.subheader("Hazır ABD hisseleri")
    category = st.selectbox("Kategori seç", list(CATEGORIES), key="catalog_category_v23")
    for ticker, name in CATEGORIES[category].items():
        st.button(f"{name} · {ticker}", key=f"catalog_pick_{ticker}",
                  on_click=activate_symbol, args=(st.session_state, ticker))
    st.caption("Örnek şirket listesi; tüm ABD hisselerini kapsamaz.")
    symbol = st.session_state.symbol
    st.caption(f"Aktif hisse: {symbol} | V3.0")

    days = st.selectbox(
        "Grafik zaman aralığı (işlem günü)",
        [30, 90, 180, 365],
        index=2
    )

    st.info("Veri kaynağı: Yahoo Finance")


# Sekmeler
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11 = st.tabs([
    "📊 Teknik Analiz",
    "🔮 Fiyat Senaryoları",
    "💰 Temel Analiz",
    "🛡️ Risk Analizi",
    "🤖 Yapay Zeka",
    "📈 S&P 500",
    "🔎 Hisse Tarama",
    "📰 Haber Analizi",
    "⏱️ Backtesting",
    "💼 Sanal Portföy",
    "📄 Analiz Raporu"
])



try:

    started = perf_counter()
    with st.spinner("Borsa verileri analiz ediliyor..."):

        data = load_data(symbol)

    st.caption(f"Fiyat verisi ve göstergeler: {perf_counter() - started:.2f} saniye | Önbellek: en çok 15 dk.")
    price = float(data["Close"].iloc[-1])

    support, resistance = find_levels(data)

    scenario = forecast_price(data)


    st.header(f"{NAMES[symbol]} ({symbol})" if symbol in NAMES else symbol)

    st.caption(f"Son veri tarihi: {data.index[-1]}")

    # Ana gostergeler
    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Son düzeltilmiş fiyat", f"{price:.2f}")

    c2.metric("RSI", format_value(
        data["RSI"].iloc[-1]
    ))

    c3.metric("Destek", f"{support:.2f}")

    c4.metric("Direnç", f"{resistance:.2f}")


    # Otomatik teknik yorum: kural tabanli, AI tahmini degil.
    last = data.iloc[-1]
    if pd.notna(last["SMA50"]) and pd.notna(last["SMA200"]):
        if price > last["SMA50"] and price > last["SMA200"]:
            trend = "Fiyat, 50 ve 200 günlük ortalamaların üzerinde."
        elif price < last["SMA50"] and price < last["SMA200"]:
            trend = "Fiyat, 50 ve 200 günlük ortalamaların altında."
        else:
            trend = "Hareketli ortalamalar karışık bir görünüm sunuyor."
    else:
        trend = "Trend yorumu için yeterli veri yok."
    rsi = last["RSI"]
    if pd.isna(rsi):
        momentum = "RSI verisi yok."
    elif rsi >= 70:
        momentum = "RSI aşırı alım bölgesinde; tek başına satış sinyali değildir."
    elif rsi <= 30:
        momentum = "RSI aşırı satım bölgesinde; tek başına alım sinyali değildir."
    else:
        momentum = "RSI 30–70 aralığında."
    st.info(f"Otomatik teknik yorum: {trend} {momentum}")

    with tab1:

        chart_data = data.tail(days)

        fig = go.Figure()

        fig.add_trace(go.Candlestick(
            x=chart_data.index,
            open=chart_data["Open"],
            high=chart_data["High"],
            low=chart_data["Low"],
            close=chart_data["Close"],
            name=symbol
        ))

        for column, color in [
            ("SMA50", "orange"),
            ("SMA200", "blue"),
            ("EMA20", "purple")
        ]:

            fig.add_trace(go.Scatter(
                x=chart_data.index,
                y=chart_data[column],
                name=column,
                line=dict(color=color)
            ))

        fig.add_hline(
            y=support,
            line_dash="dash",
            line_color="green",
            annotation_text="Destek"
        )

        fig.add_hline(
            y=resistance,
            line_dash="dash",
            line_color="red",
            annotation_text="Direnç"
        )

        fig.update_layout(
            template="plotly_dark",
            height=600,
            xaxis_rangeslider_visible=False
        )
        fig = add_forecast_overlay(fig, data, scenario)
        st.plotly_chart(fig)
        st.caption("Kesikli çizgiler tarihsel senaryolardır; gelecek tarih yaklaşık olup borsa tatillerini içermez.")

        st.subheader("RSI Göstergesi")
        st.line_chart(chart_data["RSI"])

        st.subheader("MACD Göstergesi")
        st.line_chart(
            chart_data[["MACD", "Signal"]]
        )


    with tab2:

        st.subheader("5 İşlem Günlük Fiyat Senaryosu")

        a, b, c = st.columns(3)

        a.metric(
            "Kötümser",
            f"{scenario['pessimistic']:.2f}"
        )

        b.metric(
            "Orta Senaryo",
            f"{scenario['expected']:.2f}"
        )

        c.metric(
            "İyimser",
            f"{scenario['optimistic']:.2f}"
        )

        st.bar_chart({
            "Senaryo": [
                scenario["pessimistic"],
                scenario["expected"],
                scenario["optimistic"]
            ]
        })

        st.warning(
            "Bu değerler tarihsel getiri "
            "dağılımına dayanmaktadır. "
            "Kesin fiyat tahmini değildir."
        )


    with tab3:

        st.subheader("Şirketin Finansal Sağlığı")

        panel_key = "financial:" + symbol
        if st.button("Finansal Analizi Getir"):
            try:
                with st.spinner("Finansal veriler alınıyor..."):
                    st.session_state[panel_key] = load_financials(symbol)
            except Exception as error:
                st.error(str(error))

        if panel_key in st.session_state:
            try:
                financial = st.session_state[panel_key]

                st.write(financial["name"])
                st.caption(financial["currency"])

                a, b, c = st.columns(3)

                a.metric(
                    "F/K",
                    format_value(financial["pe_ratio"])
                )

                b.metric(
                    "Net Kâr Marjı",
                    format_value(
                        financial["profit_margin"], True
                    )
                )

                c.metric(
                    "Borç / Özsermaye",
                    format_value(financial["debt_equity"])
                )

                st.metric(
                    "Serbest Nakit Akışı",
                    format_value(financial["fcf"])
                )

                st.metric(
                    "Yıllık Gelir",
                    format_value(financial["revenue"])
                )
                with st.expander("Finansal oranlar ne anlatır?"):
                    st.write("F/K: Fiyatın hisse başına kâra oranı; sektör ve büyüme ile birlikte değerlendirilir.")
                    st.write("Net kâr marjı: Net kâr / gelir. Her 100 birim satıştan kalan net kârı gösterir.")
                    st.write("Borç / özsermaye: Finansal borcun özsermayeye oranı; sektörler arasında değişir.")
                    st.write("FCF: Faaliyet nakit akışı eksi sermaye harcamaları. Pozitif olması tek başına şirketin sağlıklı olduğunu kanıtlamaz.")

            except Exception as error:
                st.error(str(error))


    with tab4:

        st.subheader("Finansal Risk Analizi")

        panel_key = "risk:" + symbol
        if st.button("Risk Analizini Getir"):
            try:
                with st.spinner("Risk hesaplanıyor..."):
                    st.session_state[panel_key] = load_risk(symbol)
            except Exception as error:
                st.error(str(error))

        if panel_key in st.session_state:
            try:
                risk = st.session_state[panel_key]

                a, b, c = st.columns(3)

                a.metric(
                    "Yıllık Getiri",
                    format_value(risk["annual_return"], True)
                )

                b.metric(
                    "Volatilite",
                    format_value(risk["volatility"], True)
                )

                c.metric(
                    "Maksimum Düşüş",
                    format_value(risk["max_drawdown"], True)
                )

                a, b, c = st.columns(3)

                a.metric(
                    "Sharpe",
                    format_value(risk["sharpe"])
                )

                b.metric(
                    "Beta",
                    format_value(risk["beta"])
                )

                c.metric(
                    "Günlük VaR",
                    format_value(risk["var_95"], True)
                )

                st.caption(
                    "Sharpe hesabında varsayımsal "
                    "%4 risksiz faiz kullanılır."
                )

            except Exception as error:
                st.error(str(error))


    with tab5:

        st.subheader("Yapay Zeka Analiz Merkezi")

        st.caption(
            "5 farklı makine öğrenmesi algoritması "
            "ile 5 işlem günlük yön analizi."
        )

        panel_key = "ai_v24:" + symbol
        if st.button("Yapay Zeka Analizini Başlat"):
            try:
                with st.spinner("Modeller eğitiliyor ve test ediliyor..."):
                    st.session_state[panel_key] = load_ai_analysis(symbol)
            except Exception as error:
                st.error(str(error))

        if panel_key in st.session_state:
            try:
                ai = st.session_state[panel_key]

                a, b, c = st.columns(3)

                a.metric(
                    "En İyi Model",
                    ai["best_model"]
                )

                b.metric(
                    "Test Doğruluğu",
                    f"{ai['accuracy']:.2%}"
                )

                c.metric(
                    "Referans Doğruluğu",
                    f"{ai['baseline']:.2%}"
                )

                st.subheader("Model Karşılaştırması")

                model_df = pd.DataFrame({
                    "Model": list(ai["models"].keys()),
                    "CV Dengeli Doğruluk": [
                        value * 100
                        for value in ai["models"].values()
                    ]
                })

                fig_ai = go.Figure(go.Bar(
                    x=model_df["Model"],
                    y=model_df["CV Dengeli Doğruluk"],
                    marker_color="#22D3EE"
                ))

                fig_ai.update_layout(
                    template="plotly_dark",
                    yaxis_title="Çapraz doğrulama dengeli doğruluk (%)",
                    yaxis_range=[0, 100],
                    height=400
                )

                st.plotly_chart(fig_ai)

                st.subheader("Fiyat Yönü Analizi")

                st.write(
                    f"Yükseliş skoru: {ai['up']:.2%}"
                )
                st.progress(float(ai["up"]))

                st.write(
                    f"Düşüş veya yatay skoru: {ai['down']:.2%}"
                )
                st.progress(float(ai["down"]))

                st.warning("Araştırma modeli: ileriye dönük bağımsız doğrulama yapılmadığı için yatırım sinyali üretilmez.")
                st.subheader("Model güvenilirlik raporu")
                a, b, c = st.columns(3)
                a.metric("Dengeli test doğruluğu", f"{ai['balanced_accuracy']:.2%}")
                b.metric("Brier skoru", f"{ai['brier']:.3f}")
                c.metric("Referans Brier", f"{ai['baseline_brier']:.3f}")
                st.caption(f"Örtüşmeyen test örnekleri: {ai['test_count']} | {ai['test_start']} – {ai['test_end']}")
                st.dataframe(pd.DataFrame(ai["confusion"], index=["Gerçek düşüş/yatay", "Gerçek yükseliş"], columns=["Tahmin düşüş/yatay", "Tahmin yükseliş"]))
                st.caption("Dengeli doğruluk iki yönün başarı oranlarının ortalamasıdır. Brier skorunda daha düşük değer daha iyidir. Model skorları kalibre edilmiş olasılıklar değildir. Geçmiş testler ileriye dönük başarıyı garanti etmez.")

            except Exception as error:
                st.error(f"Yapay zeka hatası: {error}")


    with tab6:
        st.subheader("S&P 500 karşılaştırması")
        st.caption("SPY ETF, S&P 500 için yaklaşık bir karşılaştırma aracıdır. Her iki seri temettü ve bölünmelere göre düzeltilmiş kapanışlardan hesaplanır; SPY endeksin birebir aynısı değildir.")
        market_key = "market:" + symbol
        if st.button("Piyasa karşılaştırmasını getir"):
            try:
                with st.spinner("Karşılaştırma verileri alınıyor..."):
                    st.session_state[market_key] = load_comparison(symbol)
            except Exception as error:
                st.error(f"Karşılaştırma hatası: {error}")
        if market_key in st.session_state:
            perf = st.session_state[market_key]
            stock_return, spy_return = perf.iloc[-1]
            a, b, c = st.columns(3)
            a.metric(symbol, f"%{stock_return:.2f}")
            b.metric("SPY", f"%{spy_return:.2f}")
            c.metric("Getiri farkı", f"{stock_return - spy_return:+.2f} yp")
            fig_market = go.Figure()
            for column, label, color in [("stock", symbol, "#22D3EE"), ("benchmark", "SPY", "#FBBF24")]:
                fig_market.add_trace(go.Scatter(x=perf.index, y=perf[column], name=label, line=dict(color=color)))
            fig_market.update_layout(template="plotly_dark", height=450, yaxis_title="Birikimli getiri (%)")
            st.plotly_chart(fig_market)
            st.caption(f"Ortak veri dönemi: {perf.index[0]:%d.%m.%Y} – {perf.index[-1]:%d.%m.%Y}. yp: yüzde puan.")




except Exception as error:

    st.error(f"{symbol} analiz hatası: {error}")

with tab7:
    render_scanner(get_financial_analysis, lambda ticker: calculate_indicators(get_stock_data(ticker)))

with tab8:
    render_news(symbol)

with tab9:
    render_backtest(symbol, load_data)

with tab10:
    render_portfolio(symbol)

with tab11:
    render_report(symbol, load_data, find_levels, forecast_price, load_financials, load_risk)


st.divider()

st.caption(
    "US Stock Analyzer AI | Eğitim amaçlıdır. "
    "Yatırım tavsiyesi değildir."
)
