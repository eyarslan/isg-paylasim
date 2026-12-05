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

def _temizle(t: str) -> str:
    """Birden çok kez yapıştırılmışsa tek kopyasını al (Meta token'ları 'EAA' ile başlar)."""
    t = "".join(t.split())
    parcalar = [p for p in t.split("EAA") if p]
    if len(parcalar) > 1 and len(set(parcalar)) == 1:
        return "EAA" + parcalar[0]
    return t


# Önce panoya bakılır: Meta'da 'Kopyala'ya basmak yeterli, hiçbir şey yapıştırmanız gerekmez.
pano = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                      capture_output=True, text=True).stdout or ""
token = _temizle(pano)
if token.startswith("EAA") and len(token) > 50:
    print("Panoda Meta token'ı bulundu (ekrana yazılmaz).")
else:
    token = _temizle(getpass.getpass("Panoda token yok. Meta'da 'Kopyala'ya basın, sonra buraya BİR KEZ yapıştırıp "
                                     "Enter'a basın (ekranda görünmez): "))
if not token.startswith("EAA") or len(token) < 50:
    raise SystemExit("Geçerli bir token alınamadı. Meta'da 'Kopyala'ya basıp tekrar deneyin.")


def _gizle(metin) -> str:
    return str(metin).replace(token, "[TOKEN]")

izin = requests.get(f"{API}/me/permissions", params={"access_token": token}, timeout=30).json()
if "error" in izin:
    raise SystemExit(f"Token geçersiz görünüyor: {_gizle(izin['error'].get('message'))}")
verilen = {p["permission"] for p in izin.get("data", []) if p.get("status") == "granted"}
eksik = GEREKLI - verilen
if eksik:
    print("⚠ Eksik izinler:", ", ".join(sorted(eksik)), "\n  Token'ı bu izinlerle yeniden oluşturun.")

sayfalar = requests.get(f"{API}/me/accounts", params={
    "fields": "name,instagram_business_account{id,username}", "access_token": token}, timeout=30).json()
if "error" in sayfalar:
    raise SystemExit(f"Sayfalar okunamadı: {_gizle(sayfalar['error'].get('message'))}")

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
