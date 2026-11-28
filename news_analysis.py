"""Educational, rule-based English headline sentiment; not a trading signal."""
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit
from collections import Counter

POS = {'beat','beats','exceeds','upgrade','upgrades','growth','surge','surges','gain','gains','profit','profits','record','raises','rally','outperform','strong','approval'}
NEG = {'miss','misses','downgrade','downgrades','loss','losses','falls','drop','drops','decline','layoffs','lawsuit','probe','recall','cuts','weak','slump','warning','bankruptcy'}

def sentiment(title):
    words = set(re.findall(r'[a-z]+', title.lower()))
    pos, neg = sorted(words & POS), sorted(words & NEG)
    if words & {'not','no','never','without'}:
        return 'Belirsiz', pos + neg
    return ('Olumlu' if len(pos)>len(neg) else 'Olumsuz' if len(neg)>len(pos) else 'Belirsiz'), pos + neg

def clean_url(value):
    if isinstance(value, dict): value = value.get('url')
    if not isinstance(value, str): return ''
    try:
        p = urlsplit(value)
        return value if p.scheme in ('https','http') and p.hostname and not p.username and not p.password else ''
    except ValueError: return ''

def parse_news(items):
    out, seen = [], set()
    for item in items or []:
        if not isinstance(item, dict): continue
        c = item.get('content') or item
        if not isinstance(c, dict): continue
        title = c.get('title')
        if not isinstance(title, str) or not title.strip(): continue
        title = title.strip()
        if title.casefold() in seen: continue
        seen.add(title.casefold())
        provider = c.get('provider')
        publisher = provider.get('displayName') if isinstance(provider, dict) else c.get('publisher')
        date = c.get('pubDate') or c.get('providerPublishTime')
        try:
            d = datetime.fromtimestamp(date, timezone.utc) if isinstance(date,(int,float)) else datetime.fromisoformat(date.replace('Z','+00:00'))
            date = d.strftime('%d.%m.%Y %H:%M UTC') if d.utcoffset() == timezone.utc.utcoffset(None) else d.isoformat()
        except (ValueError, TypeError, AttributeError, OverflowError, OSError): date = 'Tarih yok'
        label, matches = sentiment(title)
        url = clean_url(c.get('canonicalUrl')) or clean_url(c.get('clickThroughUrl')) or clean_url(c.get('link'))
        out.append(dict(title=title,publisher=str(publisher or 'Kaynak belirtilmemiş'),date=date,url=url,label=label,matches=matches))
    return out

def fetch_news(symbol):
    import yfinance as yf
    ticker = yf.Ticker(symbol)
    try: items = ticker.get_news(count=20)
    except (AttributeError, TypeError): items = ticker.news
    return parse_news(items)

def render_news(symbol):
    import streamlit as st
    st.subheader(f'{symbol} | Şirket haberleri')
    st.caption('Yahoo Finance • İngilizce başlıklar • Kural tabanlı duygu analizi (yapay zekâ modeli değildir).')
    key = 'news:v25:' + symbol
    if st.button('Haberleri getir / yenile', key='news_fetch_v25'):
        st.session_state.pop(key, None)
        try:
            with st.spinner('Haberler alınıyor...'):
                st.session_state[key] = fetch_news(symbol)
        except Exception as exc:
            st.error(f'Haberler alınamadı: {exc}')
    if key not in st.session_state: return
    rows = st.session_state[key]
    if not rows:
        st.info('Haber bulunamadı. Veri sağlayıcısı veya dil ayarı nedeniyle sonuç boş olabilir.')
        return
    counts = Counter(r['label'] for r in rows)
    for col, label in zip(st.columns(3), ['Olumlu','Olumsuz','Belirsiz']):
        col.metric(label, counts[label])
    st.caption('Sayım yalnızca bulunan benzersiz başlıkları kapsar. Haber başka şirketlerle de ilgili olabilir.')
    choice = st.selectbox('Duygu filtresi',['Tümü','Olumlu','Olumsuz','Belirsiz'],key='news_filter_v25')
    for r in rows:
        if choice != 'Tümü' and choice != r['label']: continue
        with st.container(border=True):
            st.text(r['title'])
            st.text(f"{r['publisher']} | {r['date']} | {r['label']}")
            if r['matches']: st.caption('Eşleşen kelimeler: ' + ', '.join(r['matches']))
            if r['url']: st.link_button('Haberi kaynağında oku',r['url'])
    st.warning('Başlık sözcükleri bağlamı, ironiyi ve şirket üzerindeki gerçek etkiyi ölçmez. Alım/satım sinyali değildir.')
