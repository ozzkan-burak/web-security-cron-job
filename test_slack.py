#!/usr/bin/env python3
"""
Slack bildirim entegrasyonunu test etmek için basit bir script.
"""

import os
from dotenv import load_dotenv
import requests

load_dotenv()

def test_slack_notification():
    """Slack webhook'unu test eder."""
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    
    if not webhook_url:
        print("❌ HATA: SLACK_WEBHOOK_URL çevre değişkeni bulunamadı!")
        print("Lütfen .env dosyasına SLACK_WEBHOOK_URL ekleyin.")
        return False
    
    print(f"📡 Slack webhook testi başlatılıyor...")
    print(f"🔗 Webhook URL: {webhook_url[:50]}...")
    
    # Test mesajı
    test_message = {
        "text": "🎉 *Slack Entegrasyonu Başarılı!*\n\n"
                "Security Alerts sistemi başarıyla yapılandırıldı ve test edildi.\n"
                "Artık güvenlik bildirimleri bu kanala gelecek! 🔐"
    }
    
    try:
        response = requests.post(webhook_url, json=test_message, timeout=10)
        response.raise_for_status()
        
        if response.status_code == 200:
            print("✅ Test mesajı başarıyla gönderildi!")
            print("📱 Slack kanalınızı kontrol edin.")
            return True
        else:
            print(f"⚠️  Beklenmeyen yanıt kodu: {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Slack bildirimi gönderilemedi!")
        print(f"Hata: {e}")
        return False

if __name__ == "__main__":
    success = test_slack_notification()
    exit(0 if success else 1)
