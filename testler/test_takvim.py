"""Takvim, konu tekrarı ve saat denetimi. Video üretmez, paylaşım yapmaz: python testler/test_takvim.py"""
import datetime as dt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import isg_bot as b

ayar = b.oku("ayarlar.json")
bas = dt.date.fromisoformat(ayar["baslangic_tarihi"])

# iki yıl boyunca aynı tedbir konusu 60 günden önce yinelenmez
son, liste = {}, []
for i in range(1, 244, 2):
    g = bas + dt.timedelta(days=3 * i)
    ad = b.konu_sec(i // 2, g)["baslik"]
    assert ad not in son or (g - son[ad]).days > 60, (g, son.get(ad), ad)
    son[ad] = g
    liste.append((g, ad))
for ad in ("Yılın İSG Değerlendirmesi", "Soğuk Havada Çalışma", "Sıcak Havada Çalışma"):
    print(ad, [f"{g:%d.%m.%y}" for g, a in liste if a == ad])
print("sıradakiler:", [f"{g:%d.%m} {a}" for g, a in liste[3:9]])

# saat: GitHub'ın ölçülen gecikmeleri (3,5-20 saat) ve %20 düşen işle 60 gün
def yuru(tohum, enaz, encok):
    r, yapilan, saatler = random.Random(tohum), [dt.date(2026, 12, 25)], []
    isler = sorted(dt.datetime(2026, 12, 28, h, 23) + dt.timedelta(days=d, hours=r.uniform(enaz, encok))
                   for d in range(60) for h in range(24) if r.random() > 0.2)
    mesgul = dt.datetime.min
    for t in isler:
        t = max(t, mesgul)
        evet, bekle = b.karar(t, ayar, yapilan)
        if evet:
            c = t + dt.timedelta(seconds=bekle)
            mesgul = c + dt.timedelta(minutes=8)
            yapilan.append(c.date()); saatler.append(c)
    return saatler

for enaz, encok in ((0, 0.5), (3.5, 8), (3.5, 20), (12, 20)):
    hepsi = [s for q in range(20) for s in yuru(q, enaz, encok)]
    tam = sum(s.time() < dt.time(19, 0) for s in hepsi)
    gunluk = [len(yuru(q, enaz, encok)) for q in range(20)]
    print(f"gecikme {enaz}-{encok} sa: {len(hepsi)} paylaşımın {tam} tanesi 18:55-19:00 arasında başladı, en geç {max(s.time() for s in hepsi):%H:%M}, 60 günde {min(gunluk)}-{max(gunluk)} paylaşım")
    assert all(dt.time(18, 54) <= s.time() <= dt.time(22, 0) for s in hepsi) and min(gunluk) >= 19 and max(gunluk) <= 21      # 60. günün gecikmiş işi bir fazla sayılabilir
    for q in range(20):
        dilim = [(s.date() - bas).days // 3 for s in yuru(q, enaz, encok)]
        assert len(dilim) == len(set(dilim))      # aynı paylaşım iki kez yapılmaz

K = lambda *a: b.karar(dt.datetime(*a), ayar, [dt.date(2026, 12, 25)])
assert K(2026, 12, 28, 14, 59) == (False, 0) and K(2026, 12, 28, 15, 0) == (True, 14100) and K(2026, 12, 28, 21, 0) == (True, 0) and K(2026, 12, 28, 22, 1) == (False, 0)
assert K(2026, 12, 27, 19, 0) == (False, 0) and K(2026, 12, 29, 19, 0) == (True, 0)      # kaçırılan gün ertesi akşam tamamlanır
assert b.karar(dt.datetime(2026, 12, 28, 20, 0), ayar, [dt.date(2026, 12, 28)]) == (False, 0)
print("TAMAM")
