import os
from dotenv import load_dotenv

load_dotenv()

import requests
import json
import yaml
from datetime import datetime, timedelta, timezone
from google import genai
from google.genai.errors import APIError

# --- YAPILANDIRMA ---
def load_config():
    """Config dosyasını ve çevre değişkenlerini yükler."""
    config = {
        "keywords": ["react", "nextjs", "npm", "javascript"], # Varsayılanlar
        "scan_settings": {"hours_to_look_back": 24},
        "notifications": {"enabled": False}
    }
    
    if os.path.exists("config.yaml"):
        try:
            with open("config.yaml", 'r') as f:
                yaml_config = yaml.safe_load(f)
                if yaml_config:
                    config.update(yaml_config)
        except Exception as e:
            print(f"Uyarı: config.yaml okunamadı, varsayılanlar kullanılıyor. Hata: {e}")
            
    return config

CONFIG = load_config()
KEYWORDS = CONFIG["keywords"]
HOURS_TO_LOOK_BACK = CONFIG["scan_settings"]["hours_to_look_back"]
GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
# --- YAPILANDIRMA SONU ---

# API Anahtarları Kontrolü
if 'GEMINI_API_KEY' not in os.environ:
    print("HATA: GEMINI_API_KEY çevre değişkeni ayarlanmadı.")
    exit(1)
if 'GITHUB_TOKEN' not in os.environ:
    print("HATA: GITHUB_TOKEN çevre değişkeni ayarlanmadı.")
    exit(1)

# API Veri Yolları
STATE_FILE = "bildirilmis_cveler.json" 
GITHUB_HEADERS = {
    "Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN')}",
    "Content-Type": "application/json"
}

# --- YARDIMCI FONKSİYONLAR (Önceki Betikten) ---
def load_reported_cves():
    """Daha önce bildirilen CVE kimliklerini yükler."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, 'r') as f:
            return set(json.load(f))
    return set()

def save_reported_cves(cve_ids):
    """Yeni bildirilen CVE kimliklerini kaydeder."""
    with open(STATE_FILE, 'w') as f:
        json.dump(list(cve_ids), f)

def send_slack_notification(message):
    """Slack Webhook URL'sine mesaj gönderir."""
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url or not CONFIG["notifications"]["enabled"]:
        return

    payload = {"text": message}
    try:
        response = requests.post(webhook_url, json=payload)
        response.raise_for_status()
    except Exception as e:
        print(f"Slack bildirimi gönderilemedi: {e}")
# ---------------------------------------------------

# --- YENİ FONKSİYON: GitHub API'den Veri Çekme ---
def get_github_data():
    """GitHub GraphQL API'den son 24 saatteki güvenlik bildirilerini çeker."""
    print("GitHub Security Advisories çekiliyor...")
    
    # GraphQL sorgusu: son 24 saatteki JavaScript/TypeScript ekosistemine ait güvenlik bildirimlerini istiyoruz.
    # ISO 8601 formatında tarih bekler.
    time_ago = (datetime.now(timezone.utc) - timedelta(hours=HOURS_TO_LOOK_BACK)).isoformat()
    
    query = """
    query {
      securityAdvisories(
        first: 100, # Tek seferde en fazla 100 bildiri (Riskten kaçınmak için artırıldı)
        orderBy: {field: PUBLISHED_AT, direction: DESC}
      ) {
        nodes {
          summary
          description
          databaseId
          publishedAt
          identifiers { value }
          vulnerabilities(first: 10) {
            nodes {
              package {
                ecosystem
              }
            }
          }
        }
      }
    }
    """
    
    try:
        response = requests.post(GITHUB_GRAPHQL_URL, headers=GITHUB_HEADERS, json={'query': query})
        response.raise_for_status()
        data = response.json()
        
        # GraphQL Hatalarını Kontrol Et
        if 'errors' in data:
            print(f"HATA: GitHub GraphQL sorgusunda hata döndü: {data['errors']}")
            return []

        advisories = data.get('data', {}).get('securityAdvisories', {}).get('nodes', [])
        print(f"GitHub: Toplam {len(advisories)} ham veri çekildi.")
        
        # Filtreleme: Tarih ve Ekosistem (NPM)
        recent_advisories = []
        for adv in advisories:
            # 1. Tarih Kontrolü
            pub_date = datetime.fromisoformat(adv['publishedAt'].replace('Z', '+00:00'))
            limit_date = datetime.fromisoformat(time_ago.replace('Z', '+00:00'))
            
            if pub_date <= limit_date:
                continue

            # 2. Ekosistem Kontrolü (NPM mi?)
            is_npm = False
            vulns = adv.get('vulnerabilities', {}).get('nodes', [])
            for v in vulns:
                if v.get('package', {}).get('ecosystem') == 'NPM':
                    is_npm = True
                    break
            
            if is_npm:
                recent_advisories.append(adv)
        
        print(f"GitHub: Filtreleme sonrası (Son {HOURS_TO_LOOK_BACK} saat ve NPM) {len(recent_advisories)} kayıt kaldı.")
        return recent_advisories

    except requests.RequestException as e:
        if e.response is not None and e.response.status_code == 401:
            print("HATA: GitHub Token geçersiz veya yetkisiz (401). Lütfen .env dosyasındaki GITHUB_TOKEN değerini kontrol edin.")
        print(f"GitHub API hatası: {e}")
        # Hata durumunda boş liste döndürerek NVD verisinin çalışmasına izin ver
        return []
    except Exception as e:
        print(f"GitHub GraphQL verisi işlenirken hata: {e}")
        return []

# --- GÜNCELLENMİŞ FONKSİYON: NVD API'den Veri Çekme ---
def get_nvd_data():
    """NVD API'den son saatlerdeki güvenlik açıklarını çeker."""
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(hours=HOURS_TO_LOOK_BACK)
    start_str = start_date.isoformat().split('+')[0] + 'Z'
    end_str = end_date.isoformat().split('+')[0] + 'Z'

    NVD_URL = (f"https://services.nvd.nist.gov/rest/json/cves/2.0?"
           f"pubStartDate={start_str}&pubEndDate={end_str}")
    
    print(f"NVD'den veri çekiliyor: {start_str} - {end_str}")
    try:
        response = requests.get(NVD_URL)
        response.raise_for_status()
        return response.json().get('vulnerabilities', [])
    except requests.RequestException as e:
        print(f"NVD API hatası: {e}")
        return []

# --- GÜNCELLENMİŞ FONKSİYON: Filtreleme ve Hazırlama ---
def filter_and_process(nvd_vulnerabilities, github_advisories):
    """Verileri filtreler ve LLM'e hazırlar. İki kaynaktan gelenleri birleştirir."""
    
    new_cves = []
    reported_cves = load_reported_cves()

    # 1. NVD Verilerini İşleme
    for item in nvd_vulnerabilities:
        cve = item.get('cve', {})
        cve_id = cve.get('id')
        description = cve.get('descriptions', [{}])[0].get('value', '')
        
        if cve_id in reported_cves:
            continue
            
        is_relevant = any(keyword in description.lower() for keyword in KEYWORDS)
        
        if is_relevant:
            new_cves.append({'id': cve_id, 'source': 'NVD', 'description': description})
            reported_cves.add(cve_id) 

    # 2. GitHub Verilerini İşleme
    for adv in github_advisories:
        # CVE numarası varsa kullan, yoksa databaseId kullan (tekrarlamayı önlemek için)
        identifier = next((i['value'] for i in adv['identifiers'] if i['value'].startswith('CVE')), None)
        id_key = identifier if identifier else f"GH-{adv['databaseId']}"
        
        description = adv.get('description', adv.get('summary', ''))
        
        if id_key in reported_cves:
            continue

        is_relevant = any(keyword in description.lower() for keyword in KEYWORDS)

        if is_relevant:
            new_cves.append({'id': id_key, 'source': 'GitHub', 'description': description})
            reported_cves.add(id_key)

    save_reported_cves(reported_cves) 
    return new_cves
    
# --- LLM Analiz ve MAIN (Önceki Betikten) ---
def analyze_with_llm(cve_data):
    """Gemini API'sini kullanarak güvenlik açığını özetler ve analiz eder."""
    try:
        client = genai.Client()
    except Exception as e:
        return f"\n--- Analiz ({cve_data['id']}) ---\nGemini istemcisi başlatılırken hata: {e}"
        
    prompt = f"""
    Aşağıdaki teknik güvenlik açığı açıklamasını (Kaynak: {cve_data['source']}, ID: {cve_data['id']}):
    ---
    {cve_data['description']}
    ---
    Bir geliştiricinin hızlıca anlayabileceği 3 maddelik, kısa ve Türkçe özet haline getir. 
    Özetin hemen altında, açığın ciddiyetini (Düşük/Orta/Yüksek) ve Next.js/React projesi üzerindeki olası etkisini bir cümleyle belirt.
    Sadece özeti ve analizi yaz, başka hiçbir açıklama yapma.
    """
    
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return f"\n--- Analiz ({cve_data['id']} - {cve_data['source']}) ---\n{response.text.strip()}\n"
    except APIError as e:
        return f"\n--- Analiz ({cve_data['id']}) ---\nLLM Analiz Hatası: {e}"
    except Exception as e:
        return f"\n--- Analiz ({cve_data['id']}) ---\nGenel LLM Hatası: {e}"

def main():
    # Verileri Çek
    nvd_vulnerabilities = get_nvd_data()
    github_advisories = get_github_data()
    
    # Verileri Birleştir ve İşle
    relevant_cves = filter_and_process(nvd_vulnerabilities, github_advisories)
    
    if not relevant_cves:
        print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Yeni ve ilgili güvenlik açığı bulunamadı.")
        return

    print(f"\n--- {len(relevant_cves)} Yeni İlgili Güvenlik Açığı Bulundu ---")
    
    final_report = []
    for cve in relevant_cves:
        analysis = analyze_with_llm(cve)
        if analysis:
            final_report.append(analysis)

    print("\n--- Nihai Güvenlik Raporu ---")
    for report in final_report:
        print(report)
        print("----------------------------")
        # Slack Bildirimi Gönder
        if CONFIG["notifications"]["enabled"]:
            send_slack_notification(report)

if __name__ == "__main__":
    main()