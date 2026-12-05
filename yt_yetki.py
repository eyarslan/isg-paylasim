"""YouTube için BİR KEZ çalıştırılır: tarayıcıda Google hesabınızla izin verirsiniz,
GitHub Secrets'a girilecek üç değer ekrana yazılır.

  1) Google Cloud Console'dan indirdiğiniz OAuth istemci dosyasını bu klasöre client_secret.json adıyla koyun
  2) python yt_yetki.py
"""
import json
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

sys.stdout.reconfigure(encoding="utf-8")
dosya = Path(__file__).with_name("client_secret.json")
if not dosya.exists():
    raise SystemExit("client_secret.json bulunamadı (KURULUM.md, YouTube bölümü).")

akis = InstalledAppFlow.from_client_secrets_file(str(dosya), ["https://www.googleapis.com/auth/youtube.upload"])
kimlik = akis.run_local_server(port=0, access_type="offline", prompt="consent")
istemci = json.loads(dosya.read_text())["installed"]
print("\nGitHub > Settings > Secrets and variables > Actions bölümüne şu üç değeri ekleyin:\n")
print("YT_CLIENT_ID      =", istemci["client_id"])
print("YT_CLIENT_SECRET  =", istemci["client_secret"])
print("YT_REFRESH_TOKEN  =", kimlik.refresh_token)
print("\nBu değerleri kimseyle paylaşmayın. client_secret.json dosyasını GitHub'a YÜKLEMEYİN.")
