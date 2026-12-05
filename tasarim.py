"""Gece mavisi + parlak altın tasarım motoru (görseller ve video sahneleri için)."""
from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KOK = Path(__file__).resolve().parent
S = 2  # süper örnekleme: 2x çizip küçült -> pürüzsüz kenarlar

LACIVERT_IC = (22, 51, 111)
LACIVERT_DIS = (4, 10, 30)
KOYU = (8, 20, 52)
KREM = (246, 238, 214)
ALTIN_PARILTI = (255, 205, 96)

FONTLAR = {
    "baslik": ["fonts/baslik.ttf", "C:/Windows/Fonts/georgiab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"],
    "italik": ["fonts/italik.ttf", "C:/Windows/Fonts/georgiaz.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"],
    "govde": ["fonts/govde.ttf", "C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "etiket": ["fonts/etiket.ttf", "C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


@lru_cache(maxsize=None)
def font(tur: str, boyut: int) -> ImageFont.FreeTypeFont:
    for aday in FONTLAR[tur]:
        yol = KOK / aday if not aday.startswith(("C:", "/")) else Path(aday)
        if yol.exists():
            f = ImageFont.truetype(str(yol), boyut)
            if tur == "etiket" and "bahnschrift" in str(yol).lower():
                try:
                    f.set_variation_by_name("Bold")
                except Exception:
                    pass
            return f
    raise SystemExit(f"'{tur}' için font bulunamadı (fonts/ klasörüne ekleyin).")


# ------------------------------------------------------------------ dokular
@lru_cache(maxsize=4)
def altin_doku(w: int, h: int) -> Image.Image:
    """Çapraz, parlama bantlı altın degrade."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = ((x * 0.8 + y * 0.6) / (w * 0.8 + h * 0.6) * 2.2) % 1.0
    duraklar = [0, .2, .42, .5, .58, .8, 1]
    renkler = np.array([(140, 104, 30), (201, 160, 62), (240, 207, 120), (255, 246, 205),
                        (240, 207, 120), (201, 160, 62), (140, 104, 30)], dtype=np.float32)
    kanal = [np.interp(t, duraklar, renkler[:, i]) for i in range(3)]
    return Image.fromarray(np.dstack(kanal).astype(np.uint8), "RGB")


def arka_plan(w: int, h: int, tohum: int = 7) -> Image.Image:
    """Radyal gece mavisi zemin + silik altın altıgen desen + yıldız tozları."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - w / 2) / w) ** 2 + ((y - h * 0.38) / h) ** 2) / 0.75
    d = np.clip(d, 0, 1) ** 1.3
    ic, dis = np.array(LACIVERT_IC, np.float32), np.array(LACIVERT_DIS, np.float32)
    img = Image.fromarray((ic + (dis - ic) * d[..., None]).astype(np.uint8), "RGB").convert("RGBA")

    desen = Katman(w, h)
    r = 70
    for sy, yy in enumerate(range(-r, h + r, int(r * 1.5))):
        for xx in range(-r, w + r, int(r * math.sqrt(3))):
            cx = xx + (r * math.sqrt(3) / 2 if sy % 2 else 0)
            desen.cokgen([(cx + r * math.cos(math.radians(60 * k + 30)),
                           yy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)], 1.2)
    katman, konum = desen.render(parlama=False, opaklik=0.07)
    img.alpha_composite(katman, konum)

    rnd = random.Random(tohum)
    toz = Katman(w, h)
    for _ in range(int(w * h / 9000)):
        toz.daire(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(0.6, 1.8), dolu=True, renk="krem")
    katman, konum = toz.render(parlama=False, opaklik=0.35)
    img.alpha_composite(katman, konum)
    return img


# ------------------------------------------------------------------ yardımcılar
def yumusat(noktalar, kapali=True, adim=12):
    """Catmull-Rom ile noktalardan yumuşak eğri üretir."""
    p = list(noktalar)
    if kapali:
        p = [p[-1]] + p + [p[0], p[1]]
    else:
        p = [p[0]] + p + [p[-1]]
    cikti = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for s in range(adim):
            t = s / adim
            t2, t3 = t * t, t * t * t
            cikti.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                      + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(2)))
    if not kapali:
        cikti.append(p[-2])
    return cikti


def satirlara_bol(metin: str, f: ImageFont.FreeTypeFont, genislik: float) -> list[str]:
    satirlar, satir = [], ""
    for kelime in metin.split():
        aday = f"{satir} {kelime}".strip()
        if f.getlength(aday) <= genislik:
            satir = aday
        else:
            if satir:
                satirlar.append(satir)
            satir = kelime
    if satir:
        satirlar.append(satir)
    return satirlar


# ------------------------------------------------------------------ katman
class Katman:
    """Altın / krem / koyu maskelere çizim yapıp tek RGBA katmana dönüştürür.
    Koordinatlar 1x ölçektedir; içeride S kat büyütülür."""

    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.maske = {r: Image.new("L", (w * S, h * S), 0) for r in ("altin", "krem", "koyu")}
        self.ciz = {r: ImageDraw.Draw(m) for r, m in self.maske.items()}

    # --- temel şekiller
    def cizgi(self, noktalar, kalinlik=3.0, renk="altin"):
        self.ciz[renk].line([(x * S, y * S) for x, y in noktalar], fill=255, width=max(1, round(kalinlik * S)), joint="curve")
        for x, y in (noktalar[0], noktalar[-1]):  # yuvarlak uçlar
            self.daire(x, y, kalinlik / 2, dolu=True, renk=renk)

    def cokgen(self, noktalar, kalinlik=3.0, renk="altin", dolu=False):
        pts = [(x * S, y * S) for x, y in noktalar]
        if dolu:
            self.ciz[renk].polygon(pts, fill=255)
        else:
            self.ciz[renk].line(pts + [pts[0], pts[1]], fill=255, width=max(1, round(kalinlik * S)), joint="curve")

    def daire(self, cx, cy, r, kalinlik=3.0, dolu=False, renk="altin"):
        kutu = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
        if dolu:
            self.ciz[renk].ellipse(kutu, fill=255)
        else:
            self.ciz[renk].ellipse(kutu, outline=255, width=max(1, round(kalinlik * S)))

    def yay(self, kutu, bas, son, kalinlik=3.0, renk="altin"):
        self.ciz[renk].arc([v * S for v in kutu], bas, son, fill=255, width=max(1, round(kalinlik * S)))

    def kutu(self, x0, y0, x1, y1, yaricap=0, kalinlik=3.0, dolu=False, renk="altin"):
        k = [x0 * S, y0 * S, x1 * S, y1 * S]
        if dolu:
            self.ciz[renk].rounded_rectangle(k, radius=yaricap * S, fill=255)
        else:
            self.ciz[renk].rounded_rectangle(k, radius=yaricap * S, outline=255, width=max(1, round(kalinlik * S)))

    def yildiz(self, cx, cy, r, renk="altin"):
        """Dört köşeli parıltı."""
        i = r * 0.22
        self.cokgen([(cx, cy - r), (cx + i, cy - i), (cx + r, cy), (cx + i, cy + i),
                     (cx, cy + r), (cx - i, cy + i), (cx - r, cy), (cx - i, cy - i)], dolu=True, renk=renk)

    def elmas(self, cx, cy, r, renk="altin", dolu=True, kalinlik=2):
        self.cokgen([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], kalinlik, renk, dolu)

    # --- yazı
    def yazi(self, x, y, metin, tur="govde", boyut=40, renk="krem", hiza="sol", aralik=0.0):
        """y = üst kenar. hiza='orta' ise x merkezdir. Döner: (genişlik, yükseklik)."""
        f = font(tur, round(boyut * S))
        if aralik:
            genislik = sum(f.getlength(c) for c in metin) + aralik * S * (len(metin) - 1)
        else:
            genislik = f.getlength(metin)
        bx = x * S - (genislik / 2 if hiza == "orta" else genislik if hiza == "sag" else 0)
        if aralik:
            for c in metin:
                self.ciz[renk].text((bx, y * S), c, font=f, fill=255)
                bx += f.getlength(c) + aralik * S
        else:
            self.ciz[renk].text((bx, y * S), metin, font=f, fill=255)
        return genislik / S, boyut * 1.2

    def paragraf(self, x, y, metin, genislik, tur="govde", boyut=40, renk="krem", hiza="sol", satir=1.3):
        f = font(tur, round(boyut * S))
        for s in satirlara_bol(metin, f, genislik * S):
            self.yazi(x, y, s, tur, boyut, renk, hiza)
            y += boyut * satir
        return y

    # --- süslemeler
    def cerceve(self, pay=34, kose=70):
        w, h = self.w, self.h
        self.kutu(pay, pay, w - pay, h - pay, kalinlik=1.6)
        self.kutu(pay + 12, pay + 12, w - pay - 12, h - pay - 12, kalinlik=0.8)
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            ox = pay if sx > 0 else w - pay
            oy = pay if sy > 0 else h - pay
            self.cizgi([(ox + sx * kose, oy - sy * 8), (ox - sx * 8, oy - sy * 8), (ox - sx * 8, oy + sy * kose)], 3.2)
            self.elmas(ox, oy, 9)

    def ayirici(self, cx, y, genislik=320):
        self.cizgi([(cx - genislik / 2, y), (cx - 22, y)], 2)
        self.cizgi([(cx + 22, y), (cx + genislik / 2, y)], 2)
        self.elmas(cx, y, 9)
        self.elmas(cx - genislik / 2 - 10, y, 4)
        self.elmas(cx + genislik / 2 + 10, y, 4)

    def rozet(self, cx, y, metin, boyut=26):
        """Altın dolgulu hap etiket, koyu yazı."""
        f = font("etiket", round(boyut * S))
        gen = (sum(f.getlength(c) for c in metin) + 4 * S * (len(metin) - 1)) / S
        self.kutu(cx - gen / 2 - 30, y, cx + gen / 2 + 30, y + boyut * 2.1, yaricap=boyut * 1.05, dolu=True)
        self.yazi(cx, y + boyut * 0.42, metin, "etiket", boyut, "koyu", "orta", aralik=4)

    def ikon_rozeti(self, cx, cy, r, ad):
        self.daire(cx, cy, r, 3)
        self.daire(cx, cy, r - 12, 1.2)
        for k in range(4):
            a = math.radians(45 + 90 * k)
            self.elmas(cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a), 6)
        ikon(self, ad, cx, cy, r * 1.05, max(3, r / 22))

    # --- çıktı
    def render(self, parlama=True, opaklik=1.0):
        """(RGBA katman, (x, y) konumu) döndürür; yalnızca dolu bölge kırpılır."""
        kutular = [m.getbbox() for m in self.maske.values()]
        kutular = [k for k in kutular if k]
        if not kutular:
            return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), (0, 0)
        pay = 30 * S if parlama else 2 * S
        x0 = max(0, min(k[0] for k in kutular) - pay)
        y0 = max(0, min(k[1] for k in kutular) - pay)
        x1 = min(self.w * S, max(k[2] for k in kutular) + pay)
        y1 = min(self.h * S, max(k[3] for k in kutular) + pay)
        x0, y0 = x0 - x0 % S, y0 - y0 % S
        x1, y1 = x1 + (-x1) % S, y1 + (-y1) % S
        x1, y1 = min(x1, self.w * S), min(y1, self.h * S)
        bolge = (x0, y0, x1, y1)
        m = {r: v.crop(bolge) for r, v in self.maske.items()}
        boyut = m["altin"].size
        sonuc = Image.new("RGBA", boyut, (0, 0, 0, 0))
        if parlama and m["altin"].getbbox():
            hale = m["altin"].filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * 0.6))
            sonuc.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", boyut, ALTIN_PARILTI).split(), hale)))
        doku = altin_doku(self.w * S, self.h * S).crop(bolge)
        for renk_adi, kaynak in (("altin", doku), ("krem", Image.new("RGB", boyut, KREM)), ("koyu", Image.new("RGB", boyut, KOYU))):
            if m[renk_adi].getbbox():
                sonuc.alpha_composite(Image.merge("RGBA", (*kaynak.split(), m[renk_adi])))
        sonuc = sonuc.resize((boyut[0] // S, boyut[1] // S), Image.LANCZOS)
        if opaklik < 1:
            a = sonuc.getchannel("A").point(lambda v: int(v * opaklik))
            sonuc.putalpha(a)
        return sonuc, (x0 // S, y0 // S)


# ------------------------------------------------------------------ ikonlar
IKON_ESLEME = [
    ("KKD|Koruyucu Donanım|Yeni Başlayan", "baret"), ("Merdiven|Yüksekte|İskele", "merdiven"),
    ("Elektrik", "simsek"), ("Yangın|Sıcak|Kaynak", "alev"), ("Kimyasal|Toz", "kimya"),
    ("Makine|Forklift|Kilitleme|Titreşim|El Aletleri|İş Makineleri", "disli"), ("Gürültü", "kulak"),
    ("Eğitim|Hak ve|Yükümlülük", "kitap"), ("İlk Yardım|Hekim|Meslek|Hijyen|Hamile", "arti"),
    ("Göz|Aydınlatma", "goz"), ("Taşıma|Depolama|Düzen", "kutu"), ("Gece|Vardiya|Yılın", "saat"),
    ("Stres|Ergonomi|Ofis|Alkol", "kalp"),
    ("Acil|Kapalı|Kaygan|Ramak|Basınçlı|Trafik|Deprem|Kazı|Kaza|İşaret", "uyari"),
]


def ikon_sec(baslik: str) -> str:
    for anahtar, ad in IKON_ESLEME:
        if any(k.lower() in baslik.lower() for k in anahtar.split("|")):
            return ad
    return "kalkan"


def ikon(k: Katman, ad: str, cx: float, cy: float, b: float, kal: float = 4):
    """b: ikonun yarı genişliği. Çizimler -1..1 koordinatında tanımlıdır."""
    def p(x, y):
        return (cx + x * b * 0.62, cy + y * b * 0.62)

    def ciz(pts, kapali=False, yumusak=False):
        pts = [p(*q) for q in pts]
        if yumusak:
            pts = yumusat(pts, kapali)
        if kapali:
            k.cokgen(pts, kal)
        else:
            k.cizgi(pts, kal)

    def kutu_(x0, y0, x1, y1, r=0):
        a, bb = p(x0, y0), p(x1, y1)
        k.kutu(a[0], a[1], bb[0], bb[1], r * b * 0.62, kal)

    s = b * 0.62
    if ad == "baret":
        k.yay([cx - .72 * s, cy - .62 * s, cx + .72 * s, cy + .82 * s], 180, 360, kal)
        kutu_(-.98, .16, .98, .36, .1)
        ciz([(-.16, .12), (-.16, -.48), (.16, -.48), (.16, .12)])
        ciz([(-.45, .12), (-.4, -.25)]); ciz([(.45, .12), (.4, -.25)])
    elif ad == "uyari":
        ciz([(0, -.88), (.95, .76), (-.95, .76)], kapali=True)
        ciz([(0, -.3), (0, .28)])
        k.daire(*p(0, .52), .08 * s, dolu=True)
    elif ad == "alev":
        ciz([(0, -.95), (.35, -.45), (.62, .02), (.58, .5), (.3, .82), (0, .9), (-.3, .82), (-.58, .5),
             (-.56, .05), (-.32, -.15), (-.18, -.45)], kapali=True, yumusak=True)
        ciz([(0, -.15), (.22, .2), (.25, .52), (0, .7), (-.25, .52), (-.2, .25)], kapali=True, yumusak=True)
    elif ad == "kalkan":
        ciz([(0, -.92), (.4, -.75), (.78, -.62), (.74, .1), (.45, .6), (0, .92), (-.45, .6), (-.74, .1),
             (-.78, -.62), (-.4, -.75)], kapali=True, yumusak=True)
        ciz([(-.32, 0), (-.06, .28), (.38, -.26)])
    elif ad == "simsek":
        k.daire(cx, cy, .98 * s, kal * .6)
        ciz([(.18, -.78), (-.38, .1), (0, .1), (-.16, .78), (.4, -.12), (.02, -.12)], kapali=True)
    elif ad == "goz":
        ciz([(-.98, 0), (0, -.58), (.98, 0), (0, .58)], kapali=True, yumusak=True)
        k.daire(cx, cy, .32 * s, kal)
        k.daire(cx, cy, .12 * s, dolu=True)
    elif ad == "arti":
        k.daire(cx, cy, .95 * s, kal * .6)
        a, c = .2, .58
        ciz([(-a, -c), (a, -c), (a, -a), (c, -a), (c, a), (a, a), (a, c), (-a, c), (-a, a), (-c, a), (-c, -a), (-a, -a)], kapali=True)
    elif ad == "disli":
        pts = []
        for i in range(10):
            for j, r in enumerate((.92, .92, .7, .7)):
                aci = math.radians(i * 36 + (-9, 9, 14, 31)[j])
                pts.append((r * math.cos(aci), r * math.sin(aci)))
        ciz(pts, kapali=True)
        k.daire(cx, cy, .3 * s, kal)
    elif ad == "kimya":
        ciz([(-.22, -.9), (.22, -.9), (.22, -.3), (.72, .78), (-.72, .78), (-.22, -.3)], kapali=True)
        ciz([(-.32, -.9), (.32, -.9)])
        ciz([(-.46, .3), (.46, .3)])
        k.daire(*p(-.12, .52), .07 * s, kal * .6); k.daire(*p(.18, .45), .05 * s, kal * .6)
    elif ad == "merdiven":
        ciz([(-.42, -.95), (-.6, .95)]); ciz([(.42, -.95), (.6, .95)])
        for t in (-.58, -.18, .22, .62):
            f = (t + .95) / 1.9
            ciz([(-.42 - .18 * f, t), (.42 + .18 * f, t)])
    elif ad == "kulak":
        k.yay([cx - .72 * s, cy - .85 * s, cx + .72 * s, cy + .6 * s], 180, 360, kal)
        kutu_(-.9, -.05, -.48, .7, .15); kutu_(.48, -.05, .9, .7, .15)
    elif ad == "kutu":
        ciz([(-.75, -.28), (.42, -.28), (.42, .82), (-.75, .82)], kapali=True)
        ciz([(-.75, -.28), (-.42, -.68), (.78, -.68), (.42, -.28)])
        ciz([(.78, -.68), (.78, .42), (.42, .82)])
        ciz([(-.2, -.28), (.12, -.68)])
    elif ad == "saat":
        k.daire(cx, cy, .9 * s, kal)
        for i in range(12):
            a = math.radians(i * 30)
            r0 = .7 if i % 3 else .62
            ciz([(r0 * math.cos(a), r0 * math.sin(a)), (.8 * math.cos(a), .8 * math.sin(a))])
        ciz([(0, -.52), (0, 0), (.38, .18)])
    elif ad == "kalp":
        ciz([(0, -.42), (.3, -.78), (.75, -.72), (.92, -.3), (.6, .25), (0, .85), (-.6, .25), (-.92, -.3),
             (-.75, -.72), (-.3, -.78)], kapali=True, yumusak=True)
        ciz([(-1.05, .05), (-.4, .05), (-.25, -.3), (-.05, .4), (.12, -.1), (.25, .05), (1.05, .05)])
    elif ad == "kitap":
        ciz([(0, -.55), (-.35, -.72), (-.9, -.7), (-.9, .65), (-.35, .62), (0, .8)])
        ciz([(0, -.55), (.35, -.72), (.9, -.7), (.9, .65), (.35, .62), (0, .8)])
        ciz([(0, -.55), (0, .8)])
        for t in (-.35, -.05, .25):
            ciz([(-.72, t), (-.2, t - .05)]); ciz([(.2, t - .05), (.72, t)])
    elif ad == "soru":
        k.daire(cx, cy, .95 * s, kal * .6)
        k.yazi(cx, cy - .72 * s, "?", "baslik", 1.3 * s, "altin", "orta")
    else:
        ikon(k, "kalkan", cx, cy, b, kal)


def logo_yaz(k: Katman, cx: float, y: float, olcek: float = 1.0):
    """Metin tabanlı EYARSLAN OSGB amblemi."""
    k.yazi(cx, y, "EYARSLAN", "baslik", 44 * olcek, "altin", "orta", aralik=6 * olcek)
    k.yazi(cx, y + 56 * olcek, "O S G B  ·  K A L İ T E  ·  M Ü H E N D İ S L İ K", "etiket", 15 * olcek, "krem", "orta")
