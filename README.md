# Kisisel Finansal Dashboard

Portfoy yonetimi, piyasa takibi ve AI destekli finansal analiz icin gelistirilmis acik kaynakli web uygulamasi.

---

## Ozellikler

### Portfoy Yonetimi
- Varlik ekleme ve takibi (Hisse, Kripto, ETF, Emtia, Doviz)
- Alim/Satim islem kaydi
- Gercek zamanli fiyat guncelleme
- Ortalama maliyet hesaplama

### Analiz ve Raporlama
- Toplam portfoy degeri
- Gerceklesmemis Kar/Zarar
- Gerceklesmis Kar/Zarar
- Varlik dagilimi grafikleri
- Performans karsilastirma

### AI Destekli Analiz
- DeepSeek LLM ile hisse analizi
- Otomatik haber cekme (Google News RSS)
- Haber sentiment analizi (Pozitif/Negatif/Notr)
- Turkce detayli analiz raporlari
- Streaming yanit destegi

### Veri Kaynaklari
- **Tiingo** - Birincil veri kaynagi
- **Alpha Vantage** - Yedek kaynak
- **yfinance** - Fallback mekanizmasi

---

## Hizli Baslangic

### Gereksinimler
- Python 3.10 veya uzeri
- pip (Python paket yoneticisi)

### Kurulum

```bash
# 1. Projeyi indirin
git clone https://github.com/erenailab/finans.git
cd finans

# 2. Sanal ortam olusturun
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# veya: .\venv\Scripts\activate  # Windows

# 3. Bagimliliklari yukleyin
pip install -r requirements.txt

# 4. API anahtarlarini ayarlayin
cp .env.example .env
# .env dosyasini duzenleyin ve API anahtarlarinizi girin

# 5. Uygulamayi baslatin
streamlit run Home.py
```

Tarayicinizda acilacak adres: **http://localhost:8501**

---

## API Anahtarlarini Alma (Detayli Rehber)

### Zorunlu API'ler

#### 1. Tiingo (Finansal Veri - Birincil)

| Bilgi | Deger |
|-------|-------|
| URL | https://www.tiingo.com |
| Ucretsiz Limit | Gunluk 1000 istek |
| Gereklilik | ZORUNLU |

**Kayit Adimlari:**
1. https://www.tiingo.com adresine gidin
2. "Sign Up" butonuna tiklayin
3. Email ve sifre ile kayit olun
4. Email dogrulamasini yapin
5. Giris yapip "API" sekmesine gidin
6. API Token'inizi kopyalayin
7. `.env` dosyasina yapisitirin: `TIINGO_API_KEY=sizin_tokeniniz`

---

#### 2. Alpha Vantage (Finansal Veri - Yedek)

| Bilgi | Deger |
|-------|-------|
| URL | https://www.alphavantage.co |
| Ucretsiz Limit | Dakikada 5 istek |
| Gereklilik | ONERILEN |

**Kayit Adimlari:**
1. https://www.alphavantage.co/support/#api-key adresine gidin
2. Formu doldurun (isim, email)
3. "GET FREE API KEY" butonuna tiklayin
4. API Key ekranda gorunecek
5. `.env` dosyasina yapisitirin: `ALPHAVANTAGE_API_KEY=sizin_keyiniz`

---

#### 3. OpenRouter (AI Analiz - DeepSeek)

| Bilgi | Deger |
|-------|-------|
| URL | https://openrouter.ai |
| Fiyatlandirma | Kullanim basina (DeepSeek ucuz) |
| Gereklilik | AI OZELLIKLERI ICIN ZORUNLU |

**Kayit Adimlari:**
1. https://openrouter.ai adresine gidin
2. "Sign In" -> Google veya GitHub ile giris yapin
3. Sol menuden "Keys" sekmesine gidin
4. "Create Key" butonuna tiklayin
5. Key'i kopyalayin (sadece bir kez gosterilir!)
6. `.env` dosyasina yapisitirin: `OPENROUTER_API_KEY=sk-or-v1-...`

**Not:** DeepSeek modeli cok uygun fiyatli (~$0.14/1M token). Hesabiniza kredi eklemeniz gerekebilir.

---

### Opsiyonel API'ler

#### 4. Firecrawl (Web Scraping)

| Bilgi | Deger |
|-------|-------|
| URL | https://firecrawl.dev |
| Ucretsiz | 500 kredi/ay |
| Gereklilik | OPSIYONEL |

**Ne Icin Kullanilir:** Kurumsal raporlari (BlackRock, JPMorgan vb.) web sitelerinden cekmek icin.

**Kayit Adimlari:**
1. https://firecrawl.dev adresine gidin
2. "Get Started" butonuna tiklayin
3. GitHub ile giris yapin
4. Dashboard'dan API Key'i kopyalayin
5. `.env` dosyasina yapisitirin: `FIRECRAWL_API_KEY=fc-...`

---

## Ornek .env Dosyasi

```env
# Zorunlu
TIINGO_API_KEY=abc123def456
ALPHAVANTAGE_API_KEY=XYZ789

# AI icin zorunlu
OPENROUTER_API_KEY=sk-or-v1-abcdef123456
OPENROUTER_MODEL=deepseek/deepseek-chat

# Opsiyonel
FIRECRAWL_API_KEY=fc-abc123
```

---

## Sayfalar

| Sayfa | Aciklama |
|-------|----------|
| **Home** | Portfoy ozeti, metrik kartlari, varlik listesi |
| **Portfoy Analizi** | Detayli grafikler, pozisyon tablosu, K/Z analizi |
| **Haberler ve AI** | Haber cekme ve AI destekli hisse analizi |
| **Ayarlar** | API durumu, sistem bilgileri |

---

## Proje Yapisi

```
finans/
├── Home.py                      # Ana sayfa
├── pages/
│   ├── 1_Portfoy_Analizi.py     # Portfoy detaylari
│   ├── 2_Haberler_ve_AI.py      # AI analiz sayfasi
│   └── 3_Ayarlar.py             # Sistem ayarlari
├── components/
│   ├── add_asset_dialog.py      # Varlik ekleme dialog
│   └── news_detail_dialog.py    # Haber detay popup
├── services/
│   ├── database.py              # SQLite veritabani yonetimi
│   ├── data_provider.py         # Finansal veri API'leri
│   ├── portfolio_service.py     # Portfoy hesaplamalari
│   ├── ai_analyst.py            # AI ve haber servisleri
│   └── market_research.py       # Kurumsal rapor scraping
├── models/
│   └── models.py                # SQLAlchemy ORM modelleri
├── utils/
│   ├── helpers.py               # Yardimci fonksiyonlar
│   └── config.py                # Merkezi yapilandirma
├── data/
│   └── .gitkeep                 # Veritabani klasoru (db gitignore'da)
├── .env.example                 # API anahtarlari sablonu
├── .gitignore                   # Git ignore kurallari
├── requirements.txt             # Python bagimliliklari
└── README.md                    # Bu dosya
```

---

## Veritabani Semasi

### Asset (Varliklar)
| Alan | Tur | Aciklama |
|------|-----|----------|
| id | INTEGER | Birincil anahtar |
| symbol | VARCHAR | Sembol (AAPL, XAG) |
| name | VARCHAR | Varlik adi |
| type | ENUM | STOCK, CRYPTO, COMMODITY, vb. |
| currency | VARCHAR | Para birimi |

### Transaction (Islemler)
| Alan | Tur | Aciklama |
|------|-----|----------|
| id | INTEGER | Birincil anahtar |
| asset_id | INTEGER | Varlik referansi |
| type | ENUM | BUY veya SELL |
| amount | FLOAT | Miktar |
| price | FLOAT | Birim fiyat |
| total_value | FLOAT | Toplam deger |
| date | DATETIME | Islem tarihi |

---

## Teknik Detaylar

- **Framework:** Streamlit
- **Veritabani:** SQLite (WAL modu)
- **ORM:** SQLAlchemy 2.0
- **Grafikler:** Plotly
- **AI:** OpenRouter + DeepSeek
- **Config:** python-dotenv (.env dosyasi)

---

## Guvenlik

- API anahtarlari `.env` dosyasinda saklanir
- `.env` dosyasi `.gitignore`'da - GitHub'a YUKLENMEZ
- Veritabani dosyasi `.gitignore`'da - kisisel veriler YUKLENMEZ
- Kullanicilar kendi API anahtarlarini kullanir

---

## Sorun Giderme

### "API anahtari bulunamadi" hatasi
1. `.env` dosyasinin var oldugundan emin olun
2. API anahtarlarinin dogru girildigini kontrol edin
3. Uygulamayi yeniden baslatin

### "Fiyat bilgisi alinamadi" hatasi
1. Internet baglantinizi kontrol edin
2. API limitinizi kontrol edin (Tiingo: 1000/gun)
3. Sembolun dogru oldugundan emin olun (AAPL, GOOGL, XAG vb.)

### AI analiz calismiyor
1. OpenRouter API anahtarini kontrol edin
2. OpenRouter hesabinizda kredi oldugundan emin olun
3. Model adinin dogru oldugunu kontrol edin

---

## Katki

Pull request'ler memnuniyetle karsilanir. Buyuk degisiklikler icin once bir issue acin.

1. Fork'layin
2. Feature branch olusturun (`git checkout -b feature/yeni-ozellik`)
3. Degisikliklerinizi commit edin (`git commit -m 'Yeni ozellik eklendi'`)
4. Branch'i push edin (`git push origin feature/yeni-ozellik`)
5. Pull Request acin

---

## Lisans

MIT

---

## Gelistirici

**ErenAILab**

*Son guncelleme: Ocak 2026*
