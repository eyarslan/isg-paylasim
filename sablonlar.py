"""Dikey video (Instagram Reels / YouTube Shorts) sahne şablonları."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from PIL import Image

from tasarim import S, Katman, arka_plan, font, ikon_sec, logo_yaz, satirlara_bol

VW, VH = 1080, 1920   # video (9:16)


def _parilti(k: Katman, w: int, h: int, adet=7, tohum=1):
    rnd = random.Random(tohum)
    for i in range(adet):  # yalnızca yan boşluklara: yazıların üstüne düşmesin
        x = rnd.uniform(75, 145) if i % 2 else rnd.uniform(w - 145, w - 75)
        k.yildiz(x, rnd.uniform(110, h - 110), rnd.uniform(7, 15))


# ================================================================ VIDEO SAHNELERİ
@dataclass
class Oge:
    katman: Image.Image
    konum: tuple[int, int]
    gecikme: float = 0.0          # sahne başından itibaren saniye
    efekt: str = "yuksel"         # yuksel | buyu | sabit


@dataclass
class Sahne:
    seslendirme: str
    ogeler: list[Oge] = field(default_factory=list)
    en_az: float = 2.5
    geri_sayim: int = 0           # >0 ise ekranda sayaç gösterilir


def _oge(ciz, gecikme=0.0, efekt="yuksel") -> Oge:
    k = Katman(VW, VH)
    ciz(k)
    img, konum = k.render()
    return Oge(img, konum, gecikme, efekt)


def _sabit_cerceve(ayar) -> Oge:
    def c(k):
        k.cerceve(30, 90)
        k.yazi(VW / 2, VH - 150, ayar["instagram"].upper(), "etiket", 26, "altin", "orta", aralik=6)
        _parilti(k, VW, VH, 9, 5)
    return _oge(c, 0, "sabit")


def _cta_sahnesi(ayar, metin="Daha güvenli işyerleri için takip et, paylaş!") -> Sahne:
    """Kapanış: firma amblemi, slogan ve tüm iletişim bilgileri."""
    def iletisim(k):
        k.rozet(VW / 2, 830, "İLETİŞİM", 30)
        y = 960
        for etiket, deger in (("TELEFON", ayar["telefon"]), ("E-POSTA", ayar["eposta"]),
                              ("WEB", ayar["web"]), ("ADRES", ayar["adres"])):
            k.yazi(330, y + 9, etiket, "etiket", 26, "altin", "sag", aralik=3)
            k.elmas(360, y + 24, 5)
            y = k.paragraf(390, y, deger, 600, "govde", 40, "krem", "sol", 1.3) + 26

    def sosyal(k):
        k.yazi(VW / 2, 1440, f"Instagram {ayar['instagram']}   ·   YouTube {ayar['youtube']}", "govde", 34, "altin", "orta")
        k.kutu(VW / 2 - 300, 1530, VW / 2 + 300, 1630, 50, 2.6)
        k.yazi(VW / 2, 1557, "TAKİP ET · ABONE OL", "etiket", 38, "altin", "orta", aralik=5)

    return Sahne(
        f"{ayar['firma_adi']}. İş sağlığı ve güvenliği hizmetlerimiz için bize ulaşın. "
        "İletişim bilgilerimiz ekranda. Daha fazla video için takip etmeyi unutmayın.",
        [_oge(lambda k: logo_yaz(k, VW / 2, 250, 1.7), 0, "buyu"),
         _oge(lambda k: k.paragraf(VW / 2, 450, ayar["slogan"], 860, "italik", 50, "altin", "orta", 1.3), .3),
         _oge(lambda k: k.ayirici(VW / 2, 620, 460), .5),
         _oge(lambda k: k.paragraf(VW / 2, 670, metin, 860, "italik", 44, "krem", "orta", 1.3), .6),
         _oge(iletisim, 1.0),
         _oge(sosyal, 1.6, "buyu")],
        en_az=8)


def sahneler_ipucu(konu: dict, ayar: dict) -> list[Sahne]:
    ikon = ikon_sec(konu["baslik"])
    n = len(konu["maddeler"])
    s = [Sahne(
        f"{konu['baslik']}. Kazaları önleyen {n} kritik tedbir. Sonuna kadar izleyin!",
        [_oge(lambda k: k.rozet(VW / 2, 300, "KAZAYA KARŞI TEDBİR", 36), 0),
         _oge(lambda k: k.ikon_rozeti(VW / 2, 700, 200, ikon), .2, "buyu"),
         _oge(lambda k: k.paragraf(VW / 2, 990, konu["baslik"], 900, "baslik", 96, "altin", "orta", 1.15), .5),
         _oge(lambda k: k.yazi(VW / 2, 1330, f"{n} KRİTİK TEDBİR", "etiket", 40, "krem", "orta", aralik=10), .9)],
        en_az=3.2)]
    for i, madde in enumerate(konu["maddeler"], 1):
        s.append(Sahne(madde, [
            _oge(lambda k, i=i: k.yazi(VW / 2, 420, f"{i:02d}", "baslik", 300, "altin", "orta"), 0, "buyu"),
            _oge(lambda k: k.ayirici(VW / 2, 830, 420), .2),
            _oge(lambda k, m=madde: k.paragraf(VW / 2, 920, m, 880, "govde", 72, "krem", "orta", 1.28), .35)]))
    s.append(Sahne(konu["aciklama"], [
        _oge(lambda k: k.rozet(VW / 2, 420, "NEDEN ÖNEMLİ?", 36), 0),
        _oge(lambda k: k.ikon_rozeti(VW / 2, 720, 130, "uyari"), .2, "buyu"),
        _oge(lambda k: k.paragraf(VW / 2, 940, konu["aciklama"], 880, "italik", 60, "krem", "orta", 1.35), .4)]))
    s.append(_cta_sahnesi(ayar))
    return s


def sahneler_vaka(vaka: dict, ayar: dict) -> list[Sahne]:
    s = [Sahne(
        f"{vaka['kanca']} {vaka['baslik']}. Ne oldu, neden oldu, nasıl önlenirdi?",
        [_oge(lambda k: k.rozet(VW / 2, 300, "KAZA ANALİZİ", 36), 0),
         _oge(lambda k: k.ikon_rozeti(VW / 2, 680, 190, "uyari"), .2, "buyu"),
         _oge(lambda k: k.paragraf(VW / 2, 960, vaka["kanca"], 900, "italik", 62, "krem", "orta", 1.25), .5),
         _oge(lambda k: k.paragraf(VW / 2, 1170, vaka["baslik"], 900, "baslik", 84, "altin", "orta", 1.15), .9),
         _oge(lambda k: k.yazi(VW / 2, 1600, "Temsili senaryodur · Eğitim amaçlıdır", "govde", 28, "krem", "orta"), 1.2)],
        en_az=4)]
    bolumler = [("NE OLDU?", "uyari", [vaka["olay"]]), ("NEDEN OLDU?", "goz", vaka["nedenler"]),
                ("NASIL ÖNLENİRDİ?", "kalkan", vaka["onlemler"])]
    for baslik, ik, maddeler in bolumler:
        ogeler = [_oge(lambda k, b=baslik: k.rozet(VW / 2, 300, b, 36), 0),
                  _oge(lambda k, ik=ik: k.ikon_rozeti(VW / 2, 560, 110, ik), .15, "buyu")]
        y = 780
        for j, m in enumerate(maddeler):
            boyut = 58 if len(maddeler) == 1 else 50
            def c(k, m=m, y=y, tek=len(maddeler) == 1):
                if tek:
                    k.paragraf(VW / 2, y, m, 880, "govde", boyut, "krem", "orta", 1.32)
                else:
                    k.elmas(130, y + 30, 11)
                    k.paragraf(170, y, m, 790, "govde", boyut, "krem", "sol", 1.28)
            ogeler.append(_oge(c, .4 + j * .9))
            genislik = 880 if len(maddeler) == 1 else 790
            satir = len(satirlara_bol(m, font("govde", round(boyut * S)), genislik * S))
            y += satir * boyut * 1.3 + 55
        s.append(Sahne(f"{baslik.capitalize()} " + " ".join(maddeler), ogeler, en_az=3))
    s.append(_cta_sahnesi(ayar, "Bu videoyu ekibinle paylaş, bir kazayı önle!"))
    return s


def kapak_karesi(sahneler: list[Sahne], cerceve: Oge) -> Image.Image:
    """Videonun ilk sahnesinin son hali (kapak/thumbnail)."""
    img = arka_plan(VW, VH, 21)
    for o in [cerceve] + sahneler[0].ogeler:
        img.alpha_composite(o.katman, o.konum)
    return img.convert("RGB")
