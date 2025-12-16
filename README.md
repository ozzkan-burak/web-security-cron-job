# Web Security Cron Job - Kullanım Kılavuzu

## 🎯 Genel Bakış

Bu sistem, GitHub Security Advisories ve NVD'den (National Vulnerability Database) güvenlik açıklarını otomatik olarak tarar ve Slack'e bildirim gönderir.

## 🚀 İlk Kurulum

### 1. Bağımlılıkları Yükleyin

```bash
source venv/bin/activate
pip install -r requirements.txt
```

### 2. .env Dosyasını Yapılandırın

```bash
cp .env.example .env
# Ardından .env dosyasını düzenleyip API anahtarlarınızı ekleyin
```

Gerekli API Anahtarları:

- **GEMINI_API_KEY**: https://ai.google.dev/
- **GITHUB_TOKEN**: https://github.com/settings/tokens
- **SLACK_WEBHOOK_URL**: https://api.slack.com/apps

### 3. Config.yaml'ı Özelleştirin

`config.yaml` dosyasında izlemek istediğiniz teknolojileri ve tarama ayarlarını yapılandırın:

```yaml
keywords:
  - 'react'
  - 'nextjs'
  - 'npm'

scan_settings:
  hours_to_look_back: 24

notifications:
  enabled: true
```

## 🧪 Test Etme

### Slack Entegrasyonunu Test Edin

```bash
source venv/bin/activate
python test_slack.py
```

### Manuel Tarama Çalıştırın

```bash
source venv/bin/activate
python security_explorer.py
```

## ⚙️ Otomatik Tarama (Cron Job)

### Cron Job Kurulumu

```bash
chmod +x setup_cron.sh
./setup_cron.sh
```

Bu script, her gün saat 09:00'da otomatik tarama yapacak şekilde cron job oluşturur.

### Cron Job'u Kontrol Edin

```bash
crontab -l
```

### Log Dosyasını İzleyin

```bash
tail -f cron.log
```

## 📊 Gemini API Limitleri

**Ücretsiz Plan:**

- Dakikada 5 istek
- Günlük 50 istek

**Çözümler:**

1. **Toplu İşleme:** CVE'leri gruplara ayırıp analiz edin
2. **Gecikme Ekleyin:** Her istek arasında 15 saniye bekleyin
3. **Önceliklendirme:** Sadece yüksek öncelikli CVE'leri analiz edin
4. **Ücretli Plan:** https://ai.google.dev/pricing

## 📁 Dosya Yapısı

```
.
├── security_explorer.py      # Ana tarama scripti
├── test_slack.py             # Slack test scripti
├── setup_cron.sh             # Cron job kurulum scripti
├── config.yaml               # Yapılandırma dosyası
├── .env                      # API anahtarları (Git'e eklenmez)
├── .env.example              # API anahtarı şablonu
├── bildirilmis_cveler.json   # Bildirilen CVE'lerin kaydı
├── cron.log                  # Cron job log dosyası
└── README.md                 # Bu dosya
```

## 🔧 Sorun Giderme

### "Module not found" Hatası

```bash
source venv/bin/activate
pip install google-genai requests pyyaml python-dotenv
```

### Slack Bildirimleri Gelmiyor

1. `.env` dosyasındaki `SLACK_WEBHOOK_URL`'yi kontrol edin
2. `config.yaml`'da `notifications.enabled: true` olduğunu doğrulayın
3. `python test_slack.py` ile test edin

### Gemini API Quota Aşımı

Hata mesajında belirtilen süre kadar bekleyin veya:

- İstekleri azaltın (keywords'ü daraltın)
- Tarama sıklığını azaltın (hours_to_look_back: 168 # 7 gün)
- Ücretli plana geçin

### GitHub Token Hatası

Token'ın şu izinlere sahip olduğundan emin olun:

- `public_repo`
- `read:packages`

## 📈 Öneriler

1. **İlk çalıştırmada** `hours_to_look_back: 24` kullanın
2. **Üretimde** `hours_to_look_back: 168` (7 gün) kullanarak haftalık tarama yapın
3. **Keywords'ü** projenizle alakalı teknolojilerle sınırlandırın
4. **Cron log'larını** düzenli kontrol edin

## 🔐 Güvenlik Notları

- `.env` dosyasını **asla** Git'e eklemeyin
- API anahtarlarını **paylaşmayın**
- Webhook URL'lerini **gizli** tutun
- Production ortamında `.env` dosyasını **şifreleyin**

## 📞 Destek

Sorularınız için: [GitHub Issues](https://github.com/ozzkan-burak/web-security-cron-job/issues)
