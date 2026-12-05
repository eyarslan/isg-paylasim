"""YouTube için BİR KEZ çalıştırılır: tarayıcıda @eyarslan kanalının Google hesabıyla izin verirsiniz,
gerekli üç değer doğrudan GitHub Secrets'a gizli olarak kaydedilir (ekrana yazılmaz).

  1) Google Cloud Console'dan indirdiğiniz OAuth istemci dosyasını bu klasöre client_secret.json adıyla koyun
  2) python yt_yetki.py
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

sys.stdout.reconfigure(encoding="utf-8")
DEPO = "eyarslan/isg-paylasim"
dosya = Path(__file__).with_name("client_secret.json")
if not dosya.exists():  # Google Cloud'dan indirilen en yeni client_secret_*.json dosyasını İndirilenler'de ara
    adaylar = sorted((Path.home() / "Downloads").glob("client_secret*.json"), key=lambda p: p.stat().st_mtime)
    if not adaylar:
        raise SystemExit("client_secret.json bulunamadı (KURULUM.md, YouTube bölümü).")
    dosya = adaylar[-1]
print("OAuth istemci dosyası:", dosya.name)

akis = InstalledAppFlow.from_client_secrets_file(str(dosya), ["https://www.googleapis.com/auth/youtube.upload"])
kimlik = akis.run_local_server(port=0, access_type="offline", prompt="consent")
if not kimlik.refresh_token:
    raise SystemExit("Google yenileme anahtarı vermedi; tekrar deneyin.")
istemci = json.loads(dosya.read_text())["installed"]

gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
for ad, deger in (("YT_CLIENT_ID", istemci["client_id"]), ("YT_CLIENT_SECRET", istemci["client_secret"]),
                  ("YT_REFRESH_TOKEN", kimlik.refresh_token)):
    subprocess.run([gh, "secret", "set", ad, "-R", DEPO], input=deger, text=True, check=True)
print("\n✓ YouTube bağlantısı GitHub'a gizli olarak kaydedildi. client_secret.json dosyasını GitHub'a yüklemeyin.")
