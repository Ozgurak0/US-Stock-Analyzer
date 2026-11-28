"""Downloadable research report; no trade recommendation."""
from datetime import datetime, timezone
import math
import streamlit as st


def fmt(value, percent=False):
    try:
        v = float(value)
        if math.isfinite(v):
            return f'{v * 100:.2f}%' if percent else f'{v:,.2f}'
    except (TypeError, ValueError):
        pass
    return 'Veri yok'


def build_report(symbol, data, scenario, levels, financial=None, risk=None, ai=None):
    last = data.iloc[-1]
    lines = [f'# QUANT US | {symbol} analiz raporu', '',
             f'Rapor oluşturma (UTC): {datetime.now(timezone.utc):%Y-%m-%d %H:%M}',
             f'Son fiyat verisi: {data.index[-1]:%Y-%m-%d}',
             'Kaynak: Yahoo Finance; fiyatlar düzeltilmiş günlük verilerdir.', '',
             '## Teknik analiz']
    def add(label, value, percent=False):
        lines.append(f'- {label}: {fmt(value, percent)}')
    for label, key in [('Düzeltilmiş kapanış','Close'),('RSI','RSI'),('SMA 50','SMA50'),('SMA 200','SMA200'),('EMA 20','EMA20'),('MACD','MACD')]:
        add(label, last.get(key))
    add('Destek (20 günlük en düşük)', levels[0]); add('Direnç (20 günlük en yüksek)', levels[1])
    lines.extend(['', '## Tarihsel fiyat senaryoları', f'Vade: {scenario["horizon"]} işlem günü.'])
    for label,key in [('Kötümser','pessimistic'),('Orta','expected'),('İyimser','optimistic')]:
        add(label,scenario.get(key))
    lines.append('Geçmiş getiri dağılımına dayanır; kesin tahmin veya doğrulanmış güven aralığı değildir.')
    lines.extend(['','## Temel analiz'])
    if financial is None: lines.append('Bu raporda finansal veri alınamadı veya seçilmedi.')
    else:
        lines.append(f'Raporlama para birimi: {financial.get("currency") or "Veri yok"}')
        for label,key,pct in [('F/K','pe_ratio',False),('Net kâr marjı','profit_margin',True),('Borç / özsermaye','debt_equity',False),('Yıllık gelir','revenue',False),('Serbest nakit akışı','fcf',False)]: add(label,financial.get(key),pct)
    lines.extend(['','## Risk analizi'])
    if risk is None: lines.append('Bu raporda risk verisi alınamadı veya seçilmedi.')
    else:
        for label,key,pct in [('Yıllıklandırılmış getiri','annual_return',True),('Yıllıklandırılmış volatilite','volatility',True),('Maksimum düşüş','max_drawdown',True),('Sharpe','sharpe',False),('Beta','beta',False),('Günlük VaR %95','var_95',True)]: add(label,risk.get(key),pct)
        lines.append('Sharpe için varsayımsal %4 risksiz faiz kullanılır.')
    lines.extend(['','## Makine öğrenmesi'])
    if ai is None: lines.append('Bu oturumda bu hisse için model sonucu bulunamadı veya seçilmedi.')
    else:
        lines.append(f'Seçilen model: {ai.get("best_model", "Veri yok")}')
        for label,key,pct in [('Test doğruluğu','accuracy',True),('Referans doğruluğu','baseline',True),('Dengeli doğruluk','balanced_accuracy',True),('Brier skoru','brier',False),('Yükseliş skoru','up',True)]: add(label,ai.get(key),pct)
        lines.append(f'Test dönemi: {ai.get("test_start", "?")} – {ai.get("test_end", "?")}')
        lines.append('Model skorları kalibre edilmiş olasılık değildir. İleriye dönük bağımsız doğrulama yoktur.')
    lines.extend(['','---','Eğitim ve araştırma amaçlıdır. Yatırım tavsiyesi veya alım/satım sinyali değildir. Veriler gecikmeli veya eksik olabilir.'])
    return '\n'.join(lines)+'\n'


def render_report(symbol, load_data, find_levels, forecast_price, load_financials, load_risk):
    # Tek aktif rapor: hisse değişince önceki rapor kaldırılır.
    symbol = str(symbol).strip().upper()
    active_key = 'report_v29_active_symbol'
    result_key = 'report_v29_result'
    if st.session_state.get(active_key) != symbol:
        st.session_state.pop(result_key, None)
        st.session_state[active_key] = symbol
    st.subheader(f'{symbol} — İndirilebilir hisse analiz raporu')
    st.caption(f'Aktif hisse: {symbol}. Hisse değiştiğinde yeni rapor oluşturun.')
    with st.form(f'report_v29_form_{symbol}'):
        include_financial = st.checkbox('Temel analiz dahil', value=True)
        include_risk = st.checkbox('Risk analizi dahil', value=True)
        include_ai = st.checkbox('Varsa bu oturumdaki yapay zekâ sonucu dahil', value=True)
        submit = st.form_submit_button(f'{symbol} raporunu oluştur')
    if submit:
        st.session_state.pop(result_key, None)
        try:
            with st.spinner(f'{symbol} raporu hazırlanıyor...'):
                data = load_data(symbol)
                scenario = forecast_price(data)
                levels = find_levels(data)
                sections = {}
                for name, enabled, loader in [('financial', include_financial, load_financials), ('risk', include_risk, load_risk)]:
                    if enabled:
                        try:
                            sections[name] = loader(symbol)
                        except Exception as exc:
                            st.warning(f'{name} bölümü alınamadı: {exc}')
                if include_ai:
                    sections['ai'] = st.session_state.get('ai_v24:' + symbol)
                report = build_report(symbol, data, scenario, levels, **sections)
                st.session_state[result_key] = {'symbol': symbol, 'text': report}
        except Exception as exc:
            st.error(f'{symbol} raporu oluşturulamadı: {exc}')
    result = st.session_state.get(result_key)
    if result and result['symbol'] == symbol:
        report = result['text']
        st.download_button(f'{symbol} raporunu indir (.md)', report.encode('utf-8'),
                           file_name=f'{symbol}_QUANT_US_rapor.md', mime='text/markdown',
                           key=f'download_report_v29_{symbol}')
        st.markdown(report)
    else:
        st.info(f'{symbol} için henüz rapor oluşturulmadı.')
