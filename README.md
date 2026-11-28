# QUANT US V3.0
Eğitim amaçlı ABD hisse analiz platformu. Yatırım tavsiyesi değildir. Veri kaynağı Yahoo Finance; veriler gecikebilir. Yapay zekâ skorları garanti değildir. Herkese açık kullanım öncesinde veri sağlayıcısının kullanım koşullarını kontrol edin.

## Yerel kullanım (PowerShell, Python 3.12)
Mevcut .venv kullanılabilir. Yeni ortamda `py -3.12 -m venv .venv` ve ` .\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
Varsayılan portföy oturuma özeldir. Yalnızca kendi bilgisayarınızda, tek kullanıcı için kalıcı kayıt isterseniz:
```powershell
$env:QUANT_LOCAL_PORTFOLIO="1"
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8505
```
Mevcut paper_portfolio.json dosyanızı yerelde koruyun, GitHub'a yüklemeyin.

## Cloud
GitHub deposundan app.py giriş dosyasıyla Streamlit Community Cloud üzerinde Python 3.12 seçerek yayınlayın. QUANT_LOCAL_PORTFOLIO değişkenini bulutta ayarlamayın. Portföy her oturuma özeldir ve kalıcı değildir. İlk dağıtımı özel erişimle test edin. requirements.txt sürümleri sabitlenmemiştir; dağıtım testi sonrası sabitleyin. Mobil CSS temel düzenlemedir; gerçek cihaz testi gerekir.
