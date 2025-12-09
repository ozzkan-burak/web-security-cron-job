#!/bin/bash

# Proje dizinini ve Python yolunu bul
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_EXEC="$PROJECT_DIR/venv/bin/python3"
SCRIPT_PATH="$PROJECT_DIR/security_explorer.py"
LOG_FILE="$PROJECT_DIR/cron.log"

# Virtualenv kontrolü
if [ ! -f "$PYTHON_EXEC" ]; then
    echo "HATA: Virtualenv bulunamadı ($PYTHON_EXEC)"
    exit 1
fi

# Çalıştırılacak komut şablonu
BASE_CMD="cd $PROJECT_DIR && $PYTHON_EXEC $SCRIPT_PATH >> $LOG_FILE 2>&1"

# 1. Her gün saat 22:00'da çalışacak komut
DAILY_CRON="0 22 * * * $BASE_CMD"

# 2. Bilgisayar açıldığında (reboot) çalışacak komut
REBOOT_CRON="@reboot $BASE_CMD"

# Mevcut crontab'ı güncelle (önce bu script ile ilgili eski kayıtları temizle, sonra yenileri ekle)
# Grep -v ile önceki kayıtları filtreliyoruz
(crontab -l 2>/dev/null | grep -v "$SCRIPT_PATH"; echo "$DAILY_CRON"; echo "$REBOOT_CRON") | crontab -

echo "✅ Cron job başarıyla güncellendi!"
echo "📅 Zamanlama 1: Her gün 22:00"
echo "🔄 Zamanlama 2: Sistem başlangıcında (@reboot)"
echo "📂 Log Dosyası: $LOG_FILE"
