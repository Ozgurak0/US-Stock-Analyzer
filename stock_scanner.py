"""Egitim amacli finansal saglik tarayicisi."""
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import perf_counter


def number(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def health_score(fin):
    # Finansal sirketlerde borc ve nakit akisinin anlami farklidir.
    sector = fin.get('sector')
    if not sector or sector in ('Financial Services', 'Real Estate', 'Bilinmiyor'):
        return None, 'Sektör için bu puanlama uygulanmaz.'
    margin, debt, equity, fcf, revenue = (number(fin.get(k)) for k in
        ('profit_margin', 'debt', 'equity', 'fcf', 'revenue'))
    if None in (margin, debt, equity, fcf, revenue) or revenue <= 0 or debt < 0:
        return None, 'Eksik veya geçersiz finansal veri.'
    # 40 + 30 + 30; esikler egitim amacli, ampirik olarak kalibre edilmedi.
    profit = 40 if margin >= .20 else 30 if margin >= .10 else 15 if margin > 0 else 0
    ratio = debt / equity if equity > 0 else None
    leverage = 0 if ratio is None else 30 if ratio <= .5 else 20 if ratio <= 1 else 10 if ratio <= 2 else 0
    cash_margin = fcf / revenue
    cash = 30 if cash_margin >= .15 else 20 if cash_margin >= .05 else 10 if cash_margin > 0 else 0
    return profit + leverage + cash, f'Kârlılık {profit}/40 | Borç {leverage}/30 | Nakit {cash}/30'


def scan_one(symbol, financial_loader, price_loader):
    fin = financial_loader(symbol)
    score, explanation = health_score(fin)
    row = {'Hisse': symbol, 'Sektör': fin.get('sector'), 'Sağlık puanı': score,
           'F/K': number(fin.get('pe_ratio')), 'Net kâr marjı (%)': None,
           'Borç/Özsermaye': number(fin.get('debt_equity')), 'Trend': 'Veri yok',
           'Volatilite (%)': None, 'Açıklama': explanation}
    margin = number(fin.get('profit_margin'))
    if margin is not None:
        row['Net kâr marjı (%)'] = round(margin * 100, 2)
    try:
        data = price_loader(symbol)
        last = data.iloc[-1]
        price, sma50, sma200 = (number(last.get(k)) for k in ('Close', 'SMA50', 'SMA200'))
        if None not in (price, sma50, sma200):
            row['Trend'] = 'Pozitif' if price > max(sma50, sma200) else 'Negatif' if price < min(sma50, sma200) else 'Karışık'
        returns = data['Close'].tail(253).pct_change().dropna()
        if len(returns) >= 60:
            vol = number(returns.std() * math.sqrt(252) * 100)
            row['Volatilite (%)'] = round(vol, 2) if vol is not None else None
    except Exception as exc:
        row['Açıklama'] += f' | Fiyat verisi hatası: {exc}'
    return row


def render_scanner(financial_loader, price_loader):
    import streamlit as st
    import pandas as pd
    st.subheader('Hisse Tarama Merkezi')
    st.caption('Seçilen hisseleri karşılaştırır; tüm NYSE/NASDAQ evrenini taramaz.')
    from stock_catalog import CATEGORIES
    input_key = 'scanner_input_v23'
    if input_key not in st.session_state:
        st.session_state[input_key] = 'AAPL, MSFT, NVDA, GOOGL, AMZN, TSLA'
    category = st.selectbox('Hazır tarama kategorisi', list(CATEGORIES), key='scanner_category_v23')

    def fill_category():
        selected = st.session_state['scanner_category_v23']
        st.session_state[input_key] = ', '.join(CATEGORIES[selected])
        st.session_state.pop('scanner_rows', None)
        st.session_state.pop('scanner_symbols', None)

    st.button('Kategori hisselerini doldur', key='scanner_fill_v23', on_click=fill_category)
    raw = st.text_input('Hisse kodları (virgülle ayır)', key=input_key)
    submitted = st.button('Hisseleri Tara', key='scanner_submit_v23')
    if submitted:
        st.session_state.pop('scanner_rows', None)
        st.session_state.pop('scanner_symbols', None)
        symbols = list(dict.fromkeys(re.split(r'[,\s]+', raw.strip().upper())))
        symbols = [s for s in symbols if s]
        if not symbols or len(symbols) > 10 or any(not re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,9}', s) for s in symbols):
            st.error('1–10 geçerli hisse kodu girin.')
        else:
            st.session_state['scanner_symbols'] = symbols
            rows = []
            progress = st.progress(0)
            status = st.empty()
            started = perf_counter()
            # Workers only run data functions; all Streamlit updates stay on main thread.
            with ThreadPoolExecutor(max_workers=min(3, len(symbols))) as pool:
                pending = {pool.submit(scan_one, ticker, financial_loader, price_loader): ticker
                           for ticker in symbols}
                for i, future in enumerate(as_completed(pending), 1):
                    ticker = pending[future]
                    try:
                        rows.append(future.result())
                    except Exception as exc:
                        rows.append({'Hisse': ticker, 'Sağlık puanı': None, 'Açıklama': f'Veri hatası: {exc}'})
                    status.write(f'{ticker} tamamlandı ({i}/{len(symbols)})')
                    progress.progress(i/len(symbols))
            st.session_state['scanner_elapsed_v291'] = perf_counter() - started
            status.empty()
            st.session_state['scanner_rows'] = rows
    if 'scanner_rows' in st.session_state:
        if 'scanner_elapsed_v291' in st.session_state:
            st.caption(f"Son tarama süresi: {st.session_state['scanner_elapsed_v291']:.2f} saniye")
        st.caption('Son taranan hisseler: ' + ', '.join(st.session_state.get('scanner_symbols', [])))
        df = pd.DataFrame(st.session_state['scanner_rows']).sort_values('Sağlık puanı', ascending=False, na_position='last')
        st.dataframe(df, hide_index=True, use_container_width=True)
        st.download_button('Sonuçları CSV indir', df.to_csv(index=False).encode('utf-8-sig'), 'hisse_tarama.csv', 'text/csv')
    with st.expander('Puanlama nasıl çalışır?'):
        st.markdown('**Kârlılık (40):** net marj ≥ %20: 40; ≥ %10: 30; pozitif: 15; diğer: 0.\n\n**Borç (30):** borç/özsermaye ≤ 0,5: 30; ≤ 1: 20; ≤ 2: 10; diğer: 0. Negatif veya sıfır özsermaye: 0.\n\n**Nakit (30):** FCF/gelir ≥ %15: 30; ≥ %5: 20; pozitif: 10; diğer: 0.')
    st.info('Eşikler eğitim amaçlıdır ve sektörlere göre kalibre edilmemiştir. Aynı sektördeki şirketleri karşılaştırın. Finans ve gayrimenkul sektörleri puanlanmaz. F/K ve volatilite ayrı göstergelerdir; puana katılmaz. Bu puan yatırım önerisi değildir.')
