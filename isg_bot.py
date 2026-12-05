"""EYARSLAN OSGB — Instagram + YouTube otomatik İSG içerik sistemi.

3 günde bir, yalnızca VİDEO paylaşır (Instagram Reels + YouTube Shorts); iki format sırayla döner:
  vaka   : Kaza analizi — ne oldu, neden oldu, nasıl önlenirdi?
  rehber : Kazalara karşı alınacak tedbirler
Her videonun sonunda firma iletişim bilgileri yer alır.

Komutlar:
  python isg_bot.py plan     [--tarih T]             bugün paylaşım günü mü?
  python isg_bot.py uret     [--tarih T] [--tur X]   gonderiler/<tarih>/ içine her şeyi üretir
  python isg_bot.py yayinla  [--tarih T] [--sadece instagram|youtube]
  python isg_bot.py temizle  [--gun 21]              eski gönderi klasörlerini siler
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
CIKTI = KOK / "gonderiler"
TURLER = ["vaka", "rehber"]


def oku(ad: str):
    return json.loads((KOK / ad).read_text(encoding="utf-8"))


def gh_cikti(**kv):
    if yol := os.environ.get("GITHUB_OUTPUT"):
        with open(yol, "a", encoding="utf-8") as f:
            for k, v in kv.items():
                f.write(f"{k}={v}\n")


# ---------------------------------------------------------------- takvim
def plan(tarih: dt.date, ayar: dict) -> tuple[bool, int]:
    gun = (tarih - dt.date.fromisoformat(ayar["baslangic_tarihi"])).days
    aralik = ayar.get("paylasim_araligi_gun", 3)
    return gun >= 0 and gun % aralik == 0, max(0, gun) // aralik


def konu_sec(sira: int, tarih: dt.date) -> dict:
    """Mevsimlik konular ('hafta' alanı) kendi haftalarında öne alınır; diğerleri sırayla döner."""
    konular = oku("icerik.json")
    hafta = tarih.isocalendar()[1]
    for k in konular:
        if "hafta" in k and abs(k["hafta"] - hafta) <= 1:
            return k
    serbest = [k for k in konular if "hafta" not in k]
    return serbest[sira % len(serbest)]


# ---------------------------------------------------------------- açıklamalar
def _iletisim(a):
    return f"📞 {a['telefon']}\n✉️ {a['eposta']}\n🌐 {a['web']}\n📍 {a['konum']}"


# Keşfet için: ilk satır (kesilmeden görünen ~125 karakter) anahtar kelime + merak unsuru taşır.
# Aynı kalıbın tekrarı erişimi düşürdüğü için giriş cümleleri her paylaşımda döner.
GIRIS = {
    "vaka": [
        "⚠️ {baslik}: bu iş kazası {n} basit tedbirle önlenebilirdi 👇",
        "🚨 İş kazası analizi | {baslik} — {kanca}",
        "👀 Bu hata sizin işyerinizde de yapılıyor mu? {baslik} kaza analizi",
        "❗ {kanca} {baslik}: iş kazası nasıl önlenir?",
    ],
    "rehber": [
        "🦺 {baslik}: iş kazalarını önleyen {n} kritik tedbir 👇",
        "⛑️ {baslik} için bu {n} kuralı unutma! İş güvenliği rehberi",
        "💡 İş kazası olmadan önce: {baslik} konusunda {n} hayati tedbir",
        "✅ {baslik} | İş güvenliği uzmanından {n} pratik tedbir",
    ],
}
SORU = {
    "vaka": ["Sizce bu kazada en büyük hata neydi? 👇", "İşyerinizde bu riski gördünüz mü? Yorumlara yazın 👇",
             "Bu kaza sizin sektörünüzde olabilir mi? 👇", "Hangi tedbir bu kazayı kesin önlerdi? 👇"],
    "rehber": ["Bu tedbirlerden hangisi işyerinizde eksik? 👇", "Eklemek istediğiniz bir kural var mı? 👇",
               "Ekibinizde bu kurallara kim en çok dikkat ediyor? Etiketleyin 👇", "Kaçını uyguluyorsunuz? 1-4 yazın 👇"],
}


def _konu_bilgisi(baslik: str, et: dict) -> dict:
    for k in et["konu"]:
        if any(a.lower() in baslik.lower() for a in k["anahtar"].split("|")):
            return k
    return et["konu_varsayilan"]


def metinler(tur: str, veri, ayar: dict, sira: int = 0) -> dict:
    et = oku("etiketler.json")
    konu = _konu_bilgisi(veri["baslik"], et)
    marka = et["instagram_marka"][sira % len(et["instagram_marka"])]
    ig_hashtag = list(dict.fromkeys(et["instagram_genel"][tur] + konu["etiket"] + [marka]))[:5]
    yt_hashtag = list(dict.fromkeys(et["youtube_hashtag"][:3] + konu["etiket"] + et["youtube_hashtag"][3:]))[:8]
    n = len(veri["maddeler"] if tur == "rehber" else veri["onlemler"])
    giris = GIRIS[tur][sira % len(GIRIS[tur])].format(baslik=veri["baslik"], n=n, kanca=veri.get("kanca", ""))
    soru = SORU[tur][sira % len(SORU[tur])]
    anahtar = f"🔎 iş güvenliği · iş kazası · {konu['kelime']} · İSG eğitimi · OSGB İstanbul"

    if tur == "rehber":
        m = "\n".join(f"✅ {x}" for x in veri["maddeler"])
        govde = (f"{veri['baslik']} konusunda iş sağlığı ve güvenliği (İSG) uzmanlarımızın önerdiği tedbirler:\n\n{m}\n\n"
                 f"💡 {veri['aciklama']}")
        yt_b = f"{veri['baslik']}: Kazaları Önleyen {n} Tedbir | İş Güvenliği"
    else:
        nd = "\n".join(f"❌ {x}" for x in veri["nedenler"])
        on = "\n".join(f"✅ {x}" for x in veri["onlemler"])
        govde = (f"📌 Ne oldu?\n{veri['olay']}\n\n🔍 Neden oldu?\n{nd}\n\n🛡️ Nasıl önlenirdi?\n{on}\n\n"
                 f"ℹ️ Temsili senaryodur; iş kazalarının önlenmesi için eğitim amaçlı hazırlanmıştır.")
        yt_b = f"{veri['baslik']} | İş Kazası Analizi ve Önlemler"

    eylem = (f"💬 {soru}\n📌 Kaydet: iş güvenliği toplantınızda kullanın\n"
             f"📤 Paylaş: bir iş arkadaşına gönder, belki bir kazayı önlersin\n"
             f"➕ Her 3 günde yeni iş güvenliği videosu için {ayar['instagram']} takip et")
    hizmet = (f"🏢 {ayar['firma_adi']}: iş güvenliği uzmanı, işyeri hekimi, risk analizi, acil durum planı ve İSG eğitimleri. "
              f"{ayar['konum'].split('/')[0].strip()} merkezli, tüm İstanbul'a hizmet.")
    ig = f"{giris}\n\n{govde}\n\n{eylem}\n\n{hizmet}\n{_iletisim(ayar)}\n\n{anahtar}\n\n{' '.join(ig_hashtag)}"

    yt_a = (f"{giris}\n\n{govde}\n\n🔔 Her 3 günde yeni iş güvenliği videosu için abone olun: "
            f"https://www.youtube.com/{ayar['youtube']}?sub_confirmation=1\n"
            f"📸 Instagram: https://www.instagram.com/{ayar['instagram'].lstrip('@')}\n\n"
            f"{hizmet}\n{_iletisim(ayar)}\n\n{' '.join(yt_hashtag)}")
    yt_etiket = list(dict.fromkeys([veri["baslik"].lower(), konu["kelime"]] + et["youtube_etiket"]))
    return {"instagram_aciklama": ig[:2200], "youtube_baslik": yt_b[:100],
            "youtube_aciklama": yt_a[:4900], "youtube_etiketleri": yt_etiket}


# ---------------------------------------------------------------- üretim
def uret(tarih: dt.date, tur: str | None, ayar: dict) -> Path:
    from sablonlar import kapak_karesi, sahneler_ipucu, sahneler_vaka, _sabit_cerceve
    from video import video_uret

    _, sira = plan(tarih, ayar)
    tur = tur or TURLER[sira % len(TURLER)]
    dongu = sira // len(TURLER)
    klasor = CIKTI / tarih.isoformat()
    klasor.mkdir(parents=True, exist_ok=True)
    for eski in klasor.glob("*"):  # yeniden üretimde eski dosyaları temizle
        if eski.is_file():
            eski.unlink()

    if tur == "rehber":
        veri = konu_sec(dongu, tarih)
        sahneler = sahneler_ipucu(veri, ayar)
    else:
        vakalar = oku("vakalar.json")
        veri = vakalar[dongu % len(vakalar)]
        sahneler = sahneler_vaka(veri, ayar)

    print(f"[{tarih}] tür={tur} — video hazırlanıyor...")
    sure = video_uret(sahneler, ayar, klasor / "video.mp4")
    kapak_karesi(sahneler, _sabit_cerceve(ayar)).save(klasor / "kapak.jpg", "JPEG", quality=90)
    dosyalar = {"video": "video.mp4", "kapak": "kapak.jpg"}

    meta = {"tarih": tarih.isoformat(), "tur": tur, "video_suresi": round(sure, 1),
            "dosyalar": dosyalar, **metinler(tur, veri, ayar, dongu)}
    (klasor / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Hazır: {klasor}  ({sure:.0f} sn video)")
    gh_cikti(klasor=f"gonderiler/{tarih.isoformat()}")
    return klasor


def temizle(gun: int):
    sinir = dt.date.today() - dt.timedelta(days=gun)
    for k in CIKTI.glob("*"):
        try:
            if k.is_dir() and dt.date.fromisoformat(k.name) < sinir:
                shutil.rmtree(k)
                print("silindi:", k.name)
        except ValueError:
            pass


# ---------------------------------------------------------------- CLI
def main():
    p = argparse.ArgumentParser(description="EYARSLAN OSGB İSG içerik botu")
    alt = p.add_subparsers(dest="komut", required=True)
    for ad in ("plan", "uret", "yayinla"):
        a = alt.add_parser(ad)
        a.add_argument("--tarih", help="YYYY-AA-GG (varsayılan: bugün, Türkiye saati)")
        if ad == "uret":
            a.add_argument("--tur", choices=TURLER)
        if ad == "yayinla":
            a.add_argument("--sadece", choices=["instagram", "youtube"])
    alt.add_parser("temizle").add_argument("--gun", type=int, default=21)
    a = p.parse_args()

    ayar = oku("ayarlar.json")
    bugun = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).date()
    tarih = dt.date.fromisoformat(a.tarih) if getattr(a, "tarih", None) else bugun

    if a.komut == "plan":
        evet, sira = plan(tarih, ayar)
        print(f"{tarih}: {'PAYLAŞIM GÜNÜ — ' + TURLER[sira % len(TURLER)] if evet else 'paylaşım yok'}")
        gh_cikti(paylas=str(evet).lower())
    elif a.komut == "uret":
        uret(tarih, a.tur, ayar)
    elif a.komut == "yayinla":
        from yayinla import yayinla
        yayinla(CIKTI / tarih.isoformat(), ayar, a.sadece)
    else:
        temizle(a.gun)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
