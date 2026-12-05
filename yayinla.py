"""Instagram (Graph API) ve YouTube (Data API v3) yayınlayıcı."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests


def _yayin_tabani(ayar: dict) -> str:
    """Dosyaların herkese açık adresi (GitHub Pages)."""
    if ayar.get("yayin_url"):
        return ayar["yayin_url"].rstrip("/")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" not in repo:
        raise SystemExit("Herkese açık adres bilinmiyor: ayarlar.json'a 'yayin_url' ekleyin.")
    sahip, ad = repo.split("/")
    return f"https://{sahip.lower()}.github.io/{ad}"


def _erisilene_kadar_bekle(url: str, dakika: int = 12):
    """GitHub Pages yeni dosyayı yayınlayana kadar bekler."""
    son = time.time() + dakika * 60
    while time.time() < son:
        try:
            if requests.head(url, timeout=20, allow_redirects=True).status_code == 200:
                return
        except requests.RequestException:
            pass
        time.sleep(15)
    raise SystemExit(f"Dosyaya erişilemedi (GitHub Pages açık mı?): {url}")


# ================================================================ INSTAGRAM
class Instagram:
    def __init__(self, surum: str):
        self.id = os.environ.get("IG_USER_ID")
        self.token = os.environ.get("IG_ACCESS_TOKEN")
        if not self.id or not self.token:
            raise SystemExit("IG_USER_ID / IG_ACCESS_TOKEN tanımlı değil.")
        self.api = f"https://graph.facebook.com/{surum}"

    def _istek(self, yontem, yol, **veri):
        veri["access_token"] = self.token
        r = requests.request(yontem, f"{self.api}/{yol}", **({"params": veri} if yontem == "GET" else {"data": veri}), timeout=120)
        j = r.json()
        if r.status_code != 200 or "error" in j:
            raise SystemExit(f"Instagram API hatası: {j}")
        return j

    def _hazir_bekle(self, kap_id: str, dakika: int = 10):
        son = time.time() + dakika * 60
        while time.time() < son:
            durum = self._istek("GET", kap_id, fields="status_code,status").get("status_code")
            if durum == "FINISHED":
                return
            if durum in ("ERROR", "EXPIRED"):
                raise SystemExit(f"Instagram medyayı işleyemedi: {self._istek('GET', kap_id, fields='status')}")
            time.sleep(10)
        raise SystemExit("Instagram medya hazırlığı zaman aşımına uğradı.")

    def reels(self, video_url: str, kapak_url: str, aciklama: str) -> str:
        kap = self._istek("POST", f"{self.id}/media", media_type="REELS", video_url=video_url,
                          cover_url=kapak_url, caption=aciklama, share_to_feed="true")["id"]
        self._hazir_bekle(kap, 15)
        return self._istek("POST", f"{self.id}/media_publish", creation_id=kap)["id"]


# ================================================================ YOUTUBE
def youtube_yukle(video: Path, baslik: str, aciklama: str, etiketler: list[str]) -> str:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    gerekli = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    if not all(os.environ.get(k) for k in gerekli):
        raise SystemExit("YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN tanımlı değil.")
    kimlik = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                         client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                         scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=kimlik, cache_discovery=False)
    govde = {"snippet": {"title": baslik, "description": aciklama, "tags": etiketler, "categoryId": "27",
                         "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
             "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    istek = yt.videos().insert(part="snippet,status", body=govde,
                               media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=-1, resumable=True))
    yanit = None
    while yanit is None:
        _, yanit = istek.next_chunk()
    return yanit["id"]


# ================================================================ ana akış
def yayinla(klasor: Path, ayar: dict, sadece: str | None = None):
    meta_yol = klasor / "meta.json"
    if not meta_yol.exists():
        raise SystemExit(f"Önce üretim yapılmalı: {meta_yol} yok.")
    meta = json.loads(meta_yol.read_text(encoding="utf-8"))
    hatalar = []

    if sadece in (None, "instagram"):
        try:
            taban = f"{_yayin_tabani(ayar)}/gonderiler/{klasor.name}"
            ig = Instagram(ayar.get("graph_api_surumu", "v23.0"))
            vurl = f"{taban}/{meta['dosyalar']['video']}"
            _erisilene_kadar_bekle(vurl)
            mid = ig.reels(vurl, f"{taban}/{meta['dosyalar']['kapak']}", meta["instagram_aciklama"])
            print(f"Instagram Reels yayınlandı: {mid}")
        except SystemExit as e:
            hatalar.append(f"Instagram: {e}")

    if sadece in (None, "youtube"):
        try:
            vid = youtube_yukle(klasor / meta["dosyalar"]["video"], meta["youtube_baslik"],
                                meta["youtube_aciklama"], meta.get("youtube_etiketleri", []))
            print(f"YouTube'a yüklendi: https://youtube.com/shorts/{vid}")
        except SystemExit as e:
            hatalar.append(f"YouTube: {e}")

    if hatalar:
        raise SystemExit("\n".join(hatalar))
