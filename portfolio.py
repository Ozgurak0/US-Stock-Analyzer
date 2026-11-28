"""Local paper portfolio; no broker connection or real orders."""
import json
import math
import os
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import pandas as pd

PATH = Path(__file__).resolve().parent / 'paper_portfolio.json'
START = 10000.0


def load_book(path=PATH):
    path = Path(path)
    if not path.exists():
        return {'cash': START, 'positions': {}, 'trades': [], 'realized': 0.0}
    return json.loads(path.read_text(encoding='utf-8'))


def save_book(book, path=PATH):
    path = Path(path)
    tmp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    tmp.write_text(json.dumps(book, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    os.replace(tmp, path)


def trade(book, symbol, side, qty, price, fee_rate=0.001):
    import copy
    book = copy.deepcopy(book)
    symbol = symbol.strip().upper()
    if not symbol or side not in ('BUY', 'SELL') or not all(math.isfinite(x) for x in (qty, price, fee_rate)) or qty <= 0 or price <= 0 or not 0 <= fee_rate < 1:
        raise ValueError('Geçersiz işlem bilgisi.')
    pos = book['positions'].get(symbol, {'qty': 0.0, 'cost': 0.0})
    gross = qty * price
    fee = gross * fee_rate
    if side == 'BUY':
        total = gross + fee
        if total > book['cash']:
            raise ValueError('Sanal nakit yetersiz.')
        book['cash'] -= total
        book['positions'][symbol] = {'qty': pos['qty'] + qty, 'cost': pos['cost'] + total}
    else:
        if qty > pos['qty']:
            raise ValueError('Yeterli hisse bulunmuyor.')
        cost = pos['cost'] * qty / pos['qty']
        proceeds = gross - fee
        book['cash'] += proceeds
        book['realized'] += proceeds - cost
        if qty == pos['qty']:
            del book['positions'][symbol]
        else:
            book['positions'][symbol] = {'qty': pos['qty'] - qty, 'cost': pos['cost'] - cost}
    book['trades'].append({'UTC': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'Hisse': symbol, 'İşlem': side, 'Adet': qty, 'Fiyat ($)': price, 'Maliyet ($)': fee})
    return book


def render_portfolio(symbol):
    import streamlit as st
    import yfinance as yf

    @st.cache_data(ttl=300, show_spinner=False)
    def quote(ticker):
        obj = yf.Ticker(ticker)
        data = obj.history(period='5d', interval='1d', auto_adjust=False, timeout=20)
        currency = obj.history_metadata.get('currency')
        if currency != 'USD':
            raise ValueError('Yalnızca USD fiyatlı hisseler desteklenir; para birimi doğrulanamadı veya USD değil.')
        close = data['Close'].dropna()
        if close.empty or not math.isfinite(float(close.iloc[-1])) or close.iloc[-1] <= 0:
            raise ValueError('Geçerli fiyat bulunamadı.')
        return float(close.iloc[-1]), str(close.index[-1].date())

    st.subheader('Sanal Portföy Merkezi')
    st.caption('10.000 USD başlangıç nakdi • %0,1 işlem maliyeti • Gerçek emir gönderilmez. Son mevcut günlük düzeltilmemiş fiyat kullanılır; seans içi veri değişebilir.')
    local = os.environ.get('QUANT_LOCAL_PORTFOLIO') == '1'
    st.caption('Yerel kayıt modu.' if local else 'Oturuma özel demo portföyü; oturum sona erdiğinde kayıtlar kaybolabilir.')
    st.caption('Temettü, bölünme, vergi ve ek fiyat kayması otomatik işlenmez.')
    try:
        book = load_book() if local else st.session_state.setdefault("paper_book_v30", {"cash": START, "positions": {}, "trades": [], "realized": 0.0})
    except Exception as exc:
        st.error(f'Portföy dosyası okunamadı: {exc}')
        return
    if st.button('Fiyatları yenile', key='paper_refresh'):
        quote.clear()
    with st.form('paper_order'):
        st.write(f'İşlem yapılacak aktif hisse: **{symbol}**')
        side = st.radio('İşlem', ['Al', 'Sat'], horizontal=True)
        qty = st.number_input('Adet', min_value=1, max_value=1000000, value=1, step=1)
        submit = st.form_submit_button('Sanal işlemi gerçekleştir')
    if submit:
        try:
            px, date = quote(symbol)
            updated = trade(book, symbol, 'BUY' if side == 'Al' else 'SELL', float(qty), px)
            if local:
                save_book(updated)
            else:
                st.session_state["paper_book_v30"] = updated
            book = updated
            st.success(f'{symbol}: {qty} adet, ${px:,.2f} fiyatından sanal {side.lower()} işlemi kaydedildi. Veri tarihi: {date}.')
        except Exception as exc:
            st.error(f'İşlem yapılamadı: {exc}')
    rows = []
    for ticker, pos in book['positions'].items():
        row = {'Hisse': ticker, 'Adet': pos['qty'], 'Ortalama maliyet ($)': pos['cost']/pos['qty'], 'Toplam maliyet ($)': pos['cost']}
        try:
            px, date = quote(ticker)
            row.update({'Fiyat ($)': px, 'Veri tarihi': date, 'Değer ($)': px*pos['qty'], 'Açık K/Z ($)': px*pos['qty']-pos['cost']})
        except Exception as exc:
            row.update({'Fiyat ($)': None, 'Değer ($)': None, 'Açık K/Z ($)': None})
            st.warning(f'{ticker}: fiyat alınamadı ({exc})')
        rows.append(row)
    a,b,c = st.columns(3)
    a.metric('Sanal nakit', f"${book['cash']:,.2f}")
    complete = all(r['Değer ($)'] is not None for r in rows)
    if complete:
        equity = book['cash'] + sum(r['Değer ($)'] for r in rows)
        b.metric('Portföy değeri', f'${equity:,.2f}')
        c.metric('Toplam K/Z', f'${equity-START:,.2f}', f'{equity/START-1:+.2%}')
    else:
        b.metric('Portföy değeri', 'Eksik fiyat')
        c.metric('Toplam K/Z', 'Hesaplanamadı')
    st.metric('Gerçekleşen sanal K/Z', f"${book['realized']:,.2f}")
    st.subheader('Açık pozisyonlar')
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.info('Henüz açık pozisyon yok.')
    st.subheader('İşlem geçmişi')
    if book['trades']:
        history = pd.DataFrame(book['trades'])
        st.dataframe(history.iloc[::-1], hide_index=True)
        st.download_button('İşlem geçmişini CSV indir', history.to_csv(index=False).encode('utf-8-sig'), 'sanal_islemler.csv', 'text/csv')
    else:
        st.caption('Henüz işlem yok.')
