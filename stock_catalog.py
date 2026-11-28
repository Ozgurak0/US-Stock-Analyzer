"""Elle hazırlanmış örnek ABD hisse kataloğu; canlı endeks listesi değildir."""
import re

CATEGORIES = {
    'Teknoloji': {'AAPL': 'Apple', 'MSFT': 'Microsoft', 'NVDA': 'NVIDIA', 'AMD': 'AMD', 'AVGO': 'Broadcom', 'ORCL': 'Oracle'},
    'İnternet ve iletişim': {'GOOGL': 'Alphabet (Google)', 'META': 'Meta', 'NFLX': 'Netflix', 'DIS': 'Disney'},
    'Otomotiv ve tüketim': {'TSLA': 'Tesla', 'AMZN': 'Amazon', 'F': 'Ford', 'GM': 'General Motors', 'NKE': 'Nike', 'HD': 'Home Depot'},
    'Bankacılık ve finans': {'JPM': 'JPMorgan Chase', 'BAC': 'Bank of America', 'GS': 'Goldman Sachs', 'V': 'Visa', 'MA': 'Mastercard'},
    'Enerji': {'XOM': 'ExxonMobil', 'CVX': 'Chevron', 'COP': 'ConocoPhillips', 'SLB': 'SLB'},
    'Sağlık': {'JNJ': 'Johnson & Johnson', 'LLY': 'Eli Lilly', 'PFE': 'Pfizer', 'UNH': 'UnitedHealth'},
    'Temel tüketim': {'KO': 'Coca-Cola', 'PEP': 'PepsiCo', 'WMT': 'Walmart', 'COST': 'Costco', 'PG': 'Procter & Gamble'},
    'Sanayi': {'CAT': 'Caterpillar', 'BA': 'Boeing', 'GE': 'GE Aerospace', 'HON': 'Honeywell'},
}
NAMES = {ticker: name for group in CATEGORIES.values() for ticker, name in group.items()}
INPUT_KEY = 'single_ticker_input_v23'


def activate_symbol(state, candidate):
    """Hem hazır seçim hem elle arama için tek oturum güncellemesi."""
    ticker = str(candidate).strip().upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9.\-]{0,9}', ticker):
        state['single_search_error'] = 'Tek bir hisse kodu girin (ör. TSLA).'
        return False
    state['symbol'] = ticker
    state[INPUT_KEY] = ticker
    state['single_search_error'] = ''
    return True
