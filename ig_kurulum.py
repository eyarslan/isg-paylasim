"""Instagram bağlantısını kurar: Meta erişim anahtarını (token) gizli olarak alır,
Instagram işletme hesabı ID'sini bulur, izinleri kontrol eder ve ikisini de
GitHub Secrets'a kaydeder. Token ekranda görünmez, hiçbir dosyaya yazılmaz.

  python ig_kurulum.py
"""
import getpass
import json
import shutil
import subprocess
import sys

import requests

sys.stdout.reconfigure(encoding="utf-8")
DEPO = "eyarslan/isg-paylasim"
API = "https://graph.facebook.com/" + json.load(open("ayarlar.json", encoding="utf-8")).get("graph_api_surumu", "v23.0")
GEREKLI = {"instagram_basic", "instagram_content_publish", "pages_show_list", "pages_read_engagement"}

token = getpass.getpass("Meta erişim anahtarını (token) yapıştırın ve Enter'a basın (ekranda görünmez): ").strip()
if not token:
    raise SystemExit("Token girilmedi.")

izin = requests.get(f"{API}/me/permissions", params={"access_token": token}, timeout=30).json()
if "error" in izin:
    raise SystemExit(f"Token geçersiz görünüyor: {izin['error'].get('message')}")
verilen = {p["permission"] for p in izin.get("data", []) if p.get("status") == "granted"}
eksik = GEREKLI - verilen
if eksik:
    print("⚠ Eksik izinler:", ", ".join(sorted(eksik)), "\n  Token'ı bu izinlerle yeniden oluşturun.")

sayfalar = requests.get(f"{API}/me/accounts", params={
    "fields": "name,instagram_business_account{id,username}", "access_token": token}, timeout=30).json()
if "error" in sayfalar:
    raise SystemExit(f"Sayfalar okunamadı: {sayfalar['error'].get('message')}")

hesaplar = [(s["name"], s["instagram_business_account"]) for s in sayfalar.get("data", []) if s.get("instagram_business_account")]
if not hesaplar:
    raise SystemExit("Bu token ile bağlı bir Instagram işletme hesabı bulunamadı. "
                     "Sistem kullanıcısına Facebook Sayfası ve Instagram hesabı varlık olarak atanmış mı?")
for i, (sayfa, ig) in enumerate(hesaplar, 1):
    print(f"  {i}) Facebook: {sayfa}  →  Instagram: @{ig.get('username')}  (ID {ig['id']})")
secim = next((ig for _, ig in hesaplar if ig.get("username") == "eyarslan.osgb"), None)
if secim is None:
    secim = hesaplar[int(input("Hangisi? Numara: ")) - 1][1]
print(f"Seçilen hesap: @{secim.get('username')}")

gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
for ad, deger in (("IG_USER_ID", secim["id"]), ("IG_ACCESS_TOKEN", token)):
    subprocess.run([gh, "secret", "set", ad, "-R", DEPO], input=deger, text=True, check=True)
print("\n✓ IG_USER_ID ve IG_ACCESS_TOKEN GitHub'a gizli olarak kaydedildi." + (" (Eksik izinleri tamamlayın!)" if eksik else ""))
