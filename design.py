"""QUANT US responsive dashboard; native Streamlit light/dark themes."""
from pathlib import Path
import inspect
import base64
import streamlit as st

ASSETS = Path(__file__).resolve().parent / 'assets'
NAV = [('Ana Sayfa', 'home'), ('Piyasalar', 'monitoring'), ('Analiz', 'analytics'), ('Portföy', 'account_balance_wallet'), ('Ayarlar', 'settings')]


def theme_type():
    try:
        return st.context.theme.type
    except (AttributeError, KeyError):
        return 'dark'


def apply_design():
    st.markdown('''<style>
    .block-container {max-width: 1450px; padding: 2.8rem 2rem 2rem;}
    [data-testid="stSidebar"] {border-right: 1px solid color-mix(in srgb,currentColor 17%,transparent);}
    [data-testid="stMetric"] {border: 1px solid color-mix(in srgb,currentColor 22%,transparent); border-radius:12px; padding:13px 15px; background:color-mix(in srgb,currentColor 4%,transparent); min-width:0;}
    [data-testid="stMetricLabel"] {opacity:.88;}
    [data-testid="stMetricValue"] {font-weight:700; font-variant-numeric:tabular-nums; font-size:clamp(1.15rem,2vw,1.85rem);}
    .stButton button,.stFormSubmitButton button {border-radius:9px; font-weight:600;}
    .quant-brand {display:flex; align-items:center; gap:12px; margin:0 0 12px;}
    .quant-brand svg {width:42px;height:42px;flex:none;}
    .quant-brand strong {font-size:1.25rem;letter-spacing:.035em;}
    .quant-brand small {display:block;font-size:.68rem;letter-spacing:.075em;opacity:.8;}
    .quant-hero {position:relative;overflow:hidden;isolation:isolate;border-radius:14px; min-height:155px;padding:25px 24px; display:flex; align-items:center; border:1px solid var(--q-border);background:var(--q-bg);color:var(--q-text);}
    .quant-hero .art {position:absolute;inset:0 0 0 auto;width:54%;height:100%;object-fit:cover;object-position:right center;z-index:0;mask-image:linear-gradient(to right,transparent,#000 34%);}
    .quant-hero .copy {position:relative;z-index:1;width:70%;text-shadow:0 1px 2px var(--q-bg);}
    .quant-hero h1 {font-size:clamp(1.4rem,3vw,2.5rem);line-height:1.1;color:var(--q-accent);margin:0 0 8px;padding:0;letter-spacing:-.035em;}
    .quant-hero p {font-size:.9rem;line-height:1.4;margin:0;max-width:35ch;}
    .quant-hero .eyebrow {font-size:.62rem;letter-spacing:.13em;font-weight:700;color:var(--q-accent);margin-bottom:8px;}
    .quant-dark {--q-bg:#11100e;--q-accent:#f2cd70;--q-text:#f5f2e9;--q-border:#6b552b;}
    .quant-light {--q-bg:#e7f2fd;--q-accent:#124f9f;--q-text:#142a45;--q-border:#b7cfe9;}
    .quant-brand.quant-dark {color:#e5b94f;} .quant-brand.quant-light {color:#1767c6;}
    .st-key-quant_market [data-testid="stMetric"],.st-key-quant_watch [data-testid="stMetric"] {padding:11px 12px;}
    .st-key-quant_shortcuts button {min-height:74px;white-space:normal;}
    .quant-company {display:flex;align-items:center;gap:10px;padding:10px 0;}
    .quant-company strong {display:block;font-size:1.3rem;}
    .quant-company small {display:block;font-size:.8rem;opacity:.85;}
    .quant-ticker {display:grid;place-items:center;border:1px solid currentColor;border-radius:10px;width:46px;height:46px;flex:none;font-weight:750;font-size:.75rem;}
    .st-key-quant_stock_card [data-testid="stMetric"] {border:0;background:transparent;text-align:right;padding:5px;}
    .st-key-quant_stock_card [data-testid="stPlotlyChart"] {border:0;}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-dark) .st-key-quant_shortcuts button, html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-dark) .st-key-quant_market [data-testid="stMetric"], html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-dark) .st-key-quant_watch [data-testid="stMetric"] {border-color:#82642f;background:#211c13;}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-light) .st-key-quant_shortcuts button, html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-light) .st-key-quant_market [data-testid="stMetric"], html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-light) .st-key-quant_watch [data-testid="stMetric"] {border-color:#B7CFE9;background:#E7F1FC;}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-dark) .quant-ticker {color:#e5b94f;}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-light) .quant-ticker {color:#1767c6;}

    .st-key-quant_nav button {min-height:44px;}
    @media(min-width:701px) {.st-key-quant_nav {display:none!important;}}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-dark) {--quant-nav-bg:#11100e;}
    html:not([data-quant-theme]) .stApp:has(.quant-brand.quant-light) {--quant-nav-bg:#F7FAFE;}
    /* Live theme overrides: the browser is the source of truth. */
    html[data-quant-theme="dark"] .quant-hero {--q-bg:#11100e;--q-accent:#f2cd70;--q-text:#f5f2e9;--q-border:#6b552b;}
    html[data-quant-theme="light"] .quant-hero {--q-bg:#e7f2fd;--q-accent:#124f9f;--q-text:#142a45;--q-border:#b7cfe9;}
    html[data-quant-theme="dark"] .quant-brand {color:#e5b94f;}
    html[data-quant-theme="light"] .quant-brand {color:#1767c6;}
    .quant-hero.quant-dark .art-light,.quant-hero.quant-light .art-dark {display:none;}
    html[data-quant-theme="dark"] .quant-hero .art-dark,html[data-quant-theme="light"] .quant-hero .art-light {display:block;}
    html[data-quant-theme="dark"] .quant-hero .art-light,html[data-quant-theme="light"] .quant-hero .art-dark {display:none;}
    html[data-quant-theme="dark"] .stApp .st-key-quant_shortcuts button,html[data-quant-theme="dark"] .stApp .st-key-quant_market [data-testid="stMetric"],html[data-quant-theme="dark"] .stApp .st-key-quant_watch [data-testid="stMetric"] {border-color:#82642f;background:#211c13;}
    html[data-quant-theme="light"] .stApp .st-key-quant_shortcuts button,html[data-quant-theme="light"] .stApp .st-key-quant_market [data-testid="stMetric"],html[data-quant-theme="light"] .stApp .st-key-quant_watch [data-testid="stMetric"] {border-color:#B7CFE9;background:#E7F1FC;}
    html[data-quant-theme="dark"] .stApp .quant-ticker {color:#e5b94f;}
    html[data-quant-theme="light"] .stApp .quant-ticker {color:#1767c6;}
    html[data-quant-theme="dark"] .stApp {--quant-nav-bg:#11100e;}
    html[data-quant-theme="light"] .stApp {--quant-nav-bg:#F7FAFE;}
    .st-key-quant_search [data-testid="stForm"] {padding:10px 12px;border-radius:12px;}
    .st-key-quant_nav [data-testid="stHorizontalBlock"] {gap:.35rem;}
    [data-testid="stPlotlyChart"] {border:1px solid color-mix(in srgb,currentColor 15%,transparent);border-radius:12px;overflow:hidden;}
    @media(max-width: 700px) {
      .block-container {padding:3.3rem .75rem 6.5rem;}
      .quant-brand {gap:9px;margin-bottom:6px;}.quant-brand svg {width:34px;height:34px;}
      .quant-brand strong {font-size:1rem;}.quant-brand small{font-size:.58rem;}
      .quant-hero {min-height:118px;padding:12px 13px;}.quant-hero .art {width:53%;}.quant-hero .copy{width:69%;}.quant-hero p{font-size:.74rem;}.quant-hero h1{font-size:1.4rem;}.quant-hero .eyebrow{font-size:.55rem;}
      .st-key-quant_nav {position:fixed!important;bottom:0;left:0;right:0;z-index:990;background:var(--quant-nav-bg, Canvas);border-top:1px solid color-mix(in srgb,currentColor 23%,transparent);padding:6px 5px calc(6px + env(safe-area-inset-bottom));box-shadow:0 -4px 20px #0002;}
      .st-key-quant_nav [data-testid="stHorizontalBlock"],.st-key-quant_market [data-testid="stHorizontalBlock"],.st-key-quant_watch [data-testid="stHorizontalBlock"],.st-key-quant_shortcuts [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:5px!important;}
      .st-key-quant_nav [data-testid="stColumn"],.st-key-quant_market [data-testid="stColumn"],.st-key-quant_watch [data-testid="stColumn"],.st-key-quant_shortcuts [data-testid="stColumn"] {flex:1 1 0!important;width:0!important;min-width:0!important;}
      .st-key-quant_nav button {padding:4px 1px!important;min-height:52px;flex-direction:column;gap:0;font-size:.65rem;white-space:nowrap;}
      .st-key-quant_nav button p {font-size:.65rem;}
      .st-key-quant_market [data-testid="stMetric"],.st-key-quant_watch [data-testid="stMetric"] {padding:7px 5px;}
      .st-key-quant_market [data-testid="stMetricValue"],.st-key-quant_watch [data-testid="stMetricValue"] {font-size:clamp(.8rem,3.8vw,1.1rem);}
      .st-key-quant_market [data-testid="stMetricLabel"],.st-key-quant_watch [data-testid="stMetricLabel"] {font-size:.7rem;}
      .st-key-quant_shortcuts button {min-height:72px;padding:5px 2px;flex-direction:column;gap:2px;}
      .st-key-quant_shortcuts button p{font-size:.7rem;line-height:1.15;}
      .st-key-quant_search [data-testid="stForm"] {padding:7px;}
      .st-key-quant_search [data-testid="stHorizontalBlock"],.st-key-quant_stock_card [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:6px!important;}
      .st-key-quant_search [data-testid="stColumn"],.st-key-quant_stock_card [data-testid="stColumn"] {min-width:0!important;}
      .st-key-quant_search [data-testid="stColumn"]:first-child {flex:3 1 0!important;width:0!important;}
      .st-key-quant_search [data-testid="stColumn"]:last-child {flex:1.5 1 0!important;width:0!important;}
      .st-key-quant_stock_card [data-testid="stColumn"] {flex:1 1 0!important;width:0!important;}
      .quant-company {gap:6px;}.quant-company strong {font-size:1rem;}.quant-company small {font-size:.69rem;}.quant-ticker{width:34px;height:34px;font-size:.6rem;}

      [data-testid="stMetric"] {padding:10px;}
    }
    </style>''',unsafe_allow_html=True)


    # Static trusted script. Never interpolates user input or sends any data.
    if 'unsafe_allow_javascript' in inspect.signature(st.html).parameters:
        st.html(THEME_SYNC, unsafe_allow_javascript=True)


THEME_SYNC = """<script>
(() => {
  const root = document.documentElement;
  if (window.__quantThemeSyncV33) {
    window.__quantThemeSyncV33.sync();
    return;
  }
  function rgb(value) {
    const parts = value.match(/[0-9.]+/g);
    if (!parts || parts.length < 3 || (parts.length === 4 && Number(parts[3]) < 0.5)) return null;
    return parts.slice(0,3).map(Number);
  }
  function sync() {
    const app = document.querySelector('.stApp');
    if (!app) return;
    const candidates = [app, app.querySelector('[data-testid="stAppViewContainer"]'), document.body];
    let color = null;
    for (const el of candidates) {
      if (!el) continue;
      color = rgb(getComputedStyle(el).backgroundColor);
      if (color) break;
    }
    let mode;
    if (color) {
      const luminance = (color[0]*0.2126 + color[1]*0.7152 + color[2]*0.0722)/255;
      mode = luminance < 0.5 ? 'dark' : 'light';
    } else {
      const fg = rgb(getComputedStyle(app).color);
      if (!fg) return;
      mode = (fg[0]*0.2126 + fg[1]*0.7152 + fg[2]*0.0722)/255 > 0.5 ? 'dark' : 'light';
    }
    if (root.getAttribute('data-quant-theme') !== mode) root.setAttribute('data-quant-theme', mode);
  }
  let pending = false;
  function schedule() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; sync(); });
  }
  const observer = new MutationObserver(schedule);
  observer.observe(root, {subtree:true, childList:true, attributes:true, attributeFilter:['class','style','data-theme']});
  const timer = setInterval(sync, 400);
  window.__quantThemeSyncV33 = {sync, observer, timer};
  sync();
})();
</script>"""


def render_brand():
    mode = 'dark' if theme_type() == 'dark' else 'light'
    # Original geometric market emblem, no external font or network request.
    logo = '''<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M4 6 16 14 24 4 32 14 44 6 39 24 30 29 24 44 18 29 9 24Z" stroke="currentColor" stroke-width="2"/><path d="M4 6 19 20 24 4 29 20 44 6M9 24l15-4 15 4M18 29l6-9 6 9M24 20v24" stroke="currentColor" stroke-width="1.5"/><path d="m13 22 7 2-4 3m19-5-7 2 4 3" fill="currentColor"/></svg>'''
    st.markdown(f'<div class="quant-brand quant-{mode}">{logo}<div><strong>QUANT US <span style="opacity:.75">V3.2</span></strong><small>AI MARKET INTELLIGENCE · ABD BORSASI</small></div></div>',unsafe_allow_html=True)


def render_hero():
    mode = 'dark' if theme_type() == 'dark' else 'light'
    bull = base64.b64encode((ASSETS / 'bull.jpg').read_bytes()).decode('ascii')
    rise = base64.b64encode((ASSETS / 'market-rise.svg').read_bytes()).decode('ascii')
    st.markdown(f'''<div class="quant-hero quant-{mode}"><img class="art art-dark" alt="" src="data:image/jpeg;base64,{bull}"><img class="art art-light" alt="" src="data:image/svg+xml;base64,{rise}"><div class="copy"><div class="eyebrow">MARKET INTELLIGENCE</div><h1>QUANT US V3.2</h1><p>ABD borsası hisse analizi ve yapay zekâ araştırma platformu</p></div></div>''', unsafe_allow_html=True)


def navigate(page, section=None):
    st.session_state['quant_page'] = page
    if section is not None:
        st.session_state['quant_analysis'] = section


def render_navigation():
    page = st.session_state.setdefault('quant_page','Ana Sayfa')
    with st.container(key='quant_nav'):
        for col, (label, icon) in zip(st.columns(5), NAV):
            col.button(label, icon=f':material/{icon}:', key='nav_'+icon, type='primary' if page==label else 'secondary', use_container_width=True, on_click=navigate,args=(label,))
    return page


def render_shortcuts():
    with st.container(key='quant_shortcuts'):
        for col,(label,icon,section) in zip(st.columns(4), [('Teknik Analiz','show_chart','Teknik Analiz'),('Temel Analiz','bar_chart','Temel Analiz'),('Yapay Zekâ','psychology','Yapay Zekâ'),('Risk Analizi','shield','Risk Analizi')]):
            col.button(label,icon=f':material/{icon}:',key='quick_'+icon,use_container_width=True,on_click=navigate,args=('Analiz',section))
