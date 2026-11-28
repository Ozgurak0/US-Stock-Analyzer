import numpy as np
import pandas as pd


def backtest(data, fast=20, slow=50, sessions=252, capital=10000, fee_bps=10):
    """Long/cash strategy: close signal, next open execution; adjusted OHLC."""
    if not (1 <= fast < slow and sessions >= 2 and capital > 0 and 0 <= fee_bps < 10000):
        raise ValueError('Geçersiz strateji parametresi.')
    df = data[['Open', 'Close']].sort_index().copy()
    if df.index.has_duplicates or not np.isfinite(df.to_numpy()).all() or (df <= 0).any().any():
        raise ValueError('Fiyat verisi eksik, tekrarlı veya geçersiz.')
    if len(df) < slow + sessions:
        raise ValueError('Seçilen süre ve hareketli ortalama için yeterli veri yok.')
    signal = (df.Close.rolling(fast).mean() > df.Close.rolling(slow).mean()).shift(1)
    df = df.tail(sessions)
    signal = signal.reindex(df.index).astype(bool)
    fee = fee_bps / 10000
    cash, shares, trades = float(capital), 0.0, 0
    benchmark_shares = capital * (1-fee) / df.Open.iloc[0]
    rows = []
    for i, (date, row) in enumerate(df.iterrows()):
        target = bool(signal.loc[date])
        if target and shares == 0:
            shares = cash * (1-fee) / row.Open
            cash = 0.0
            trades += 1
        elif not target and shares > 0:
            cash = shares * row.Open * (1-fee)
            shares = 0.0
            trades += 1
        # Mark to market at close; no forced liquidation.
        rows.append((cash + shares * row.Close, benchmark_shares * row.Close, int(shares > 0)))
    curve = pd.DataFrame(rows, index=df.index, columns=['Strateji', 'Al-tut', 'Pozisyon'])
    def metrics(s):
        peak = s.cummax().clip(lower=capital)
        return float(s.iloc[-1]/capital-1), float((s/peak-1).min())
    r, dd = metrics(curve.Strateji)
    b, bdd = metrics(curve['Al-tut'])
    return dict(curve=curve, strategy_return=r, benchmark_return=b, drawdown=dd,
                benchmark_drawdown=bdd, trades=trades, exposure=float(curve.Pozisyon.mean()))


def render_backtest(symbol, load_data):
    import streamlit as st
    import plotly.graph_objects as go
    st.subheader(f'{symbol} | Geçmiş strateji testi')
    st.caption('Kısa ortalama uzun ortalamanın üzerindeyse hisse, değilse nakit. Sinyal kapanışta, işlem sonraki açılışta. Açığa satış ve kaldıraç yok.')
    with st.form('backtest_v26'):
        a,b,c = st.columns(3)
        fast = a.selectbox('Kısa ortalama', [10,20,50], index=1)
        slow = b.selectbox('Uzun ortalama', [50,100,200])
        sessions = c.selectbox('Test dönemi (işlem günü)', [126,252,504], index=1)
        capital = a.number_input('Başlangıç sermayesi (USD)', min_value=100.0, value=10000.0)
        fee = b.number_input('Tek yön işlem maliyeti (%)', min_value=0.0, max_value=5.0, value=0.1, step=0.05)
        submit = st.form_submit_button('Stratejiyi test et')
    key = 'backtest_v26:' + symbol
    if submit:
        st.session_state.pop(key, None)
        try:
            with st.spinner('Geçmiş fiyatlar test ediliyor...'):
                result = backtest(load_data(symbol), fast, slow, sessions, capital, fee*100)
            st.session_state[key] = (result, fast, slow, sessions, capital, fee)
        except Exception as exc:
            st.error(str(exc))
    if key not in st.session_state:
        return
    r, f, s, n, initial, cost = st.session_state[key]
    st.caption(f'Son test: SMA{f}/{s} · {n} işlem günü · ${initial:,.2f} · tek yön maliyet %{cost:g}')
    a,b,c,d = st.columns(4)
    a.metric('Strateji getirisi', f"{r['strategy_return']:.2%}")
    b.metric('Al-tut getirisi', f"{r['benchmark_return']:.2%}")
    c.metric('En büyük düşüş', f"{r['drawdown']:.2%}")
    d.metric('İşlem sayısı', r['trades'])
    curve = r['curve']
    fig = go.Figure()
    for label in ['Strateji','Al-tut']:
        fig.add_scatter(x=curve.index, y=curve[label], name=label)
    fig.update_layout(template='plotly_dark', yaxis_title='Portföy değeri (USD)', height=450)
    st.plotly_chart(fig)
    st.caption(f'Al-tut en büyük düşüş: {r["benchmark_drawdown"]:.2%} | Piyasada kalınan süre: {r["exposure"]:.2%}')
    st.download_button('Test sonuçlarını CSV indir', curve.to_csv().encode('utf-8-sig'), file_name=f'{symbol}_backtest.csv', mime='text/csv')
    st.warning('Eğitim amaçlı tarihsel simülasyon. Düzeltilmiş fiyatlar, kesirli hisseler ve sabit maliyet varsayılır; vergi, nakit faizi ve ek kayma yoktur. Son pozisyon kapanış fiyatıyla değerlenir, zorunlu satış yapılmaz. Geçmiş performans geleceği garanti etmez.')
