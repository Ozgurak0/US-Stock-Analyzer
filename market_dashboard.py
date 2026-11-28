"""Small market overview; prices come from Yahoo Finance, never mock values."""
import math
import pandas as pd
import streamlit as st
import yfinance as yf

MARKET = [('S&P 500','^GSPC'),('NASDAQ','^IXIC'),('DOW','^DJI')]
WATCH = [('AMD','AMD'),('PLTR','PLTR'),('TSLA','TSLA')]


def extract_quotes(frame, symbols):
    result = {}
    if not isinstance(frame.columns, pd.MultiIndex) and len(symbols) != 1:
        return result
    for symbol in symbols:
        try:
            close = frame['Close'][symbol] if isinstance(frame.columns, pd.MultiIndex) else frame['Close']
            close = close.dropna().sort_index()
            if len(close) < 2:
                continue
            last, prev = float(close.iloc[-1]), float(close.iloc[-2])
            if not all(math.isfinite(x) and x > 0 for x in (last,prev)):
                continue
            result[symbol] = (last, (last/prev-1)*100, str(close.index[-1].date()))
        except (KeyError, TypeError, ValueError, IndexError):
            continue
    return result


@st.cache_data(ttl=300, show_spinner=False, max_entries=2)
def load_overview():
    symbols = [ticker for _,ticker in MARKET+WATCH]
    try:
        frame = yf.download(symbols, period='5d', interval='1d', auto_adjust=False, group_by='column', threads=3, progress=False, timeout=6)
        return extract_quotes(frame, symbols)
    except Exception:
        return {}


def render_quotes(quotes, items, key, dollars=False):
    with st.container(key=key):
        for col,(label,ticker) in zip(st.columns(3),items):
            if ticker in quotes:
                price, change, date = quotes[ticker]
                col.metric(label, f'{"$" if dollars else ""}{price:,.2f}', f'{change:+.2f}%', help=f'Son mevcut günlük kapanış: {date}; önceki işlem gününe göre değişim.')
            else:
                col.metric(label,'—',help='Veri alınamadı.')
