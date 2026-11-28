
import streamlit as st
from design import apply_design, render_brand, render_hero, render_navigation, render_shortcuts, navigate, NAV
from market_dashboard import load_overview, render_quotes, MARKET, WATCH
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
    page_title="QUANT US | Market Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto"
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


# Responsive navigation and a single shared symbol selector.
if "symbol" not in st.session_state:
    st.session_state.symbol = "AAPL"
if INPUT_KEY not in st.session_state:
    st.session_state[INPUT_KEY] = st.session_state.symbol


def choose_symbol(candidate=None):
    old = st.session_state.symbol
    if activate_symbol(st.session_state, st.session_state[INPUT_KEY] if candidate is None else candidate):
        if old != st.session_state.symbol:
            st.session_state.pop('report_v29_result', None)
            st.session_state.pop('report_v29_active_symbol', None)
        navigate('Ana Sayfa')


render_brand()
page = render_navigation()
with st.sidebar:
    st.header("QUANT US")
    for label, icon in NAV:
        st.button(label, icon=f':material/{icon}:', key='side_nav_'+icon,
                  type='primary' if page==label else 'secondary',
                  use_container_width=True, on_click=navigate, args=(label,))
    st.divider()
    st.subheader("Hazır ABD hisseleri")
    category = st.selectbox("Kategori seç", list(CATEGORIES), key="catalog_category_v23")
    for ticker, name in CATEGORIES[category].items():
        st.button(f"{name} · {ticker}", key=f"catalog_pick_{ticker}",
                  use_container_width=True, on_click=choose_symbol, args=(ticker,))
    st.caption("Örnek şirket listesi; tüm ABD hisselerini kapsamaz.")
    st.caption(f"Aktif hisse: {st.session_state.symbol} | V3.2")
    st.caption("Yahoo Finance · gecikmeli/günlük veri")

symbol = st.session_state.symbol
if page == 'Ana Sayfa':
    render_hero()
    quotes = load_overview()
    render_quotes(quotes, MARKET, 'quant_market')
    st.caption('Endeksler: son mevcut günlük kapanışlar ve önceki kapanışa göre değişim.')

with st.container(key='quant_search'):
    with st.form('single_search_form_v23'):
        left, right = st.columns([4,1], vertical_alignment='bottom')
        with left:
            st.text_input('Hisse ara', key=INPUT_KEY, placeholder='AAPL, MSFT, NVDA…', label_visibility='collapsed')
        with right:
            st.form_submit_button('Analiz Et', on_click=choose_symbol, use_container_width=True, type='primary')
if st.session_state.get('single_search_error'):
    st.warning(st.session_state.single_search_error)

section = None
if page == 'Analiz':
    section = st.selectbox('Analiz türü', ['Teknik Analiz','Fiyat Senaryoları','Temel Analiz','Risk Analizi','Yapay Zekâ','Backtesting','Analiz Raporu'], key='quant_analysis')
elif page == 'Piyasalar':
    section = st.selectbox('Piyasa araçları', ['Hisse Tarama','S&P 500','Haber Analizi'], key='quant_market_section')
elif page == 'Ayarlar':
    st.subheader('Görünüm ayarları')
    st.info('Sağ üstteki ⋮ → Theme / Tema menüsünden Dark (Siyah & Altın), Light (Beyaz & Mavi) veya System seçin. Başlık görseli hemen değişmezse sayfayı yenileyin.')
    st.button('Tema görünümünü yenile', icon=':material/refresh:', key='refresh_theme_v32')
    st.caption('Mobilde alt menü, geniş ekranda sol menü kullanılır.')

# Daily chart range is independent of theme and symbol.
days = 30
if section == 'Teknik Analiz':
    days = st.selectbox('Grafik zaman aralığı (işlem günü)', [30,90,180,365], index=2, key='full_chart_days')
elif page == 'Ana Sayfa':
    days = 30



if page == "Ana Sayfa" or (page == "Analiz" and section in {"Teknik Analiz","Fiyat Senaryoları","Temel Analiz","Risk Analizi","Yapay Zekâ"}) or section == "S&P 500":
    try:

        started = perf_counter()
        with st.spinner("Borsa verileri analiz ediliyor..."):

            data = load_data(symbol)

        st.caption(f"Fiyat verisi ve göstergeler: {perf_counter() - started:.2f} saniye | Önbellek: en çok 15 dk.")
        price = float(data["Close"].iloc[-1])

        support, resistance = find_levels(data)

        scenario = forecast_price(data)


        if page != 'Ana Sayfa':
            st.header(f"{NAMES[symbol]} ({symbol})" if symbol in NAMES else symbol)
            st.caption(f"Son veri tarihi: {data.index[-1]}")
        else:
            from html import escape
            from plotly.subplots import make_subplots
            with st.container(key='quant_stock_card', border=True):
                title_col, price_col = st.columns([1.2,1])
                with title_col:
                    name = escape(NAMES.get(symbol, symbol))
                    ticker = escape(symbol)
                    st.markdown(f'<div class="quant-company"><span class="quant-ticker">{ticker[:4]}</span><div><strong>{ticker}</strong><small>{name}</small></div></div>', unsafe_allow_html=True)
                daily_change = (price/float(data['Close'].iloc[-2])-1)*100 if len(data)>1 and data['Close'].iloc[-2]>0 else None
                currency = '$' if symbol in NAMES else ''
                price_col.metric('Son düzeltilmiş fiyat', f'{currency}{price:,.2f}', f'{daily_change:+.2f}%' if daily_change is not None else None)
                home_range = st.session_state.get('home_days_v32',21) or 21
                home_data = data.tail(home_range)
                home_fig = make_subplots(rows=2,cols=1,shared_xaxes=True,row_heights=[.79,.21],vertical_spacing=.03)
                home_fig.add_trace(go.Candlestick(x=home_data.index,open=home_data['Open'],high=home_data['High'],low=home_data['Low'],close=home_data['Close'],increasing_line_color='#1DB66B',decreasing_line_color='#E04D55',name=symbol),row=1,col=1)
                if 'Volume' in home_data:
                    colors = ['#1DB66B' if c>=o else '#E04D55' for c,o in zip(home_data['Close'],home_data['Open'])]
                    home_fig.add_trace(go.Bar(x=home_data.index,y=home_data['Volume'],marker_color=colors,opacity=.65,name='Hacim'),row=2,col=1)
                home_fig.update_layout(height=300,margin=dict(l=12,r=12,t=12,b=15),showlegend=False,xaxis_rangeslider_visible=False)
                home_fig.update_xaxes(rangebreaks=[dict(bounds=['sat','mon'])])
                st.plotly_chart(home_fig,theme='streamlit',config={'displayModeBar':False})
                st.segmented_control('Grafik dönemi', [5,21,63,126,252], default=21, format_func=lambda n: {5:'5G',21:'1A',63:'3A',126:'6A',252:'1Y'}[n], key='home_days_v32', label_visibility='collapsed')
                st.caption(f'Son veri: {data.index[-1]:%d.%m.%Y} · Yaklaşık dönemler, işlem günü bazında.')
            render_shortcuts()
            st.subheader('Günün takip listesi')
            render_quotes(quotes, WATCH, 'quant_watch', dollars=True)
            st.caption('Sabit örnek takip listesi; alım önerisi veya fırsat sinyali değildir.')

        if page != 'Ana Sayfa':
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

        if section == 'Teknik Analiz':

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
                ("SMA50", "#B88726"),
                ("SMA200", "#477FBE"),
                ("EMA20", "#A06ACD")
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
                line_color="#198754",
                annotation_text="Destek"
            )

            fig.add_hline(
                y=resistance,
                line_dash="dash",
                line_color="#DC4754",
                annotation_text="Direnç"
            )

            fig.update_layout(
            
                height=600,
                xaxis_rangeslider_visible=False
            )
            fig = add_forecast_overlay(fig, data, scenario)
            st.plotly_chart(fig, theme="streamlit")
            st.caption("Kesikli çizgiler tarihsel senaryolardır; gelecek tarih yaklaşık olup borsa tatillerini içermez.")

            st.subheader("RSI Göstergesi")
            st.line_chart(chart_data["RSI"])

            st.subheader("MACD Göstergesi")
            st.line_chart(
                chart_data[["MACD", "Signal"]]
            )


        if section == 'Fiyat Senaryoları':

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


        if section == 'Temel Analiz':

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


        if section == 'Risk Analizi':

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


        if section == 'Yapay Zekâ':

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
                    
                    ))

                    fig_ai.update_layout(
                    
                        yaxis_title="Çapraz doğrulama dengeli doğruluk (%)",
                        yaxis_range=[0, 100],
                        height=400
                    )

                    st.plotly_chart(fig_ai, theme="streamlit")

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


        if section == 'S&P 500':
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
                for column, label in [("stock", symbol), ("benchmark", "SPY")]:
                    fig_market.add_trace(go.Scatter(x=perf.index, y=perf[column], name=label))
                fig_market.update_layout( height=450, yaxis_title="Birikimli getiri (%)")
                st.plotly_chart(fig_market, theme="streamlit")
                st.caption(f"Ortak veri dönemi: {perf.index[0]:%d.%m.%Y} – {perf.index[-1]:%d.%m.%Y}. yp: yüzde puan.")




    except Exception as error:

        st.error(f"{symbol} analiz hatası: {error}")

if section == 'Hisse Tarama':
    render_scanner(get_financial_analysis, lambda ticker: calculate_indicators(get_stock_data(ticker)))

if section == 'Haber Analizi':
    render_news(symbol)

if section == 'Backtesting':
    render_backtest(symbol, load_data)

if page == 'Portföy':
    render_portfolio(symbol)

if section == 'Analiz Raporu':
    render_report(symbol, load_data, find_levels, forecast_price, load_financials, load_risk)


st.divider()

st.caption(
    "US Stock Analyzer AI | Eğitim amaçlıdır. "
    "Yatırım tavsiyesi değildir."
)
