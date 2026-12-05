"""Sahnelerden seslendirmeli, müzikli dikey MP4 (Instagram Reels + YouTube Shorts) üretir."""
from __future__ import annotations

import asyncio
import subprocess
import tempfile
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

from sablonlar import VH, VW, Oge, Sahne, _oge, _sabit_cerceve
from tasarim import arka_plan

FPS = 30
SR = 48000
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


# ---------------------------------------------------------------- ses
def _seslendir(metin: str, ses: str, hiz: str, klasor: Path, i: int) -> np.ndarray | None:
    try:
        import edge_tts
        mp3 = klasor / f"s{i}.mp3"
        asyncio.run(edge_tts.Communicate(metin, ses, rate=hiz).save(str(mp3)))
        wav = klasor / f"s{i}.wav"
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), str(wav)], check=True)
        with wave.open(str(wav)) as w:
            return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    except Exception as e:  # internet yoksa veya servis değişirse: sessiz devam
        print(f"  ! Seslendirme yapılamadı ({e.__class__.__name__}); yalnızca müzik kullanılacak.")
        return None


def _muzik(sure: float) -> np.ndarray:
    """Telifsiz, sentezlenmiş yumuşak ambiyans (Am - F - C - G)."""
    t = np.arange(int(sure * SR)) / SR
    akorlar = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 261.63, 329.63), (196.0, 246.94, 293.66)]
    cikti = np.zeros_like(t)
    uzunluk = 4.0
    for i in range(int(sure / uzunluk) + 1):
        bas, son = int(i * uzunluk * SR), min(len(t), int((i + 1) * uzunluk * SR + SR))
        if bas >= len(t):
            break
        tt = t[bas:son] - i * uzunluk
        zarf = np.minimum(1, tt / 1.2) * np.clip((uzunluk + 1 - tt) / 1.5, 0, 1)
        for f in akorlar[i % 4]:
            cikti[bas:son] += zarf * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2 * tt)) / 3
        cikti[bas:son] += zarf * 0.4 * np.sin(2 * np.pi * akorlar[i % 4][0] / 2 * tt)
    giris_cikis = np.minimum(1, np.minimum(t / 1.5, (sure - t) / 2))
    return cikti * giris_cikis * 0.05


def _bip(frekans=880.0, sure=0.12) -> np.ndarray:
    t = np.arange(int(sure * SR)) / SR
    return np.sin(2 * np.pi * frekans * t) * np.exp(-t * 25) * 0.25


# ---------------------------------------------------------------- görüntü
def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _alfa(img: Image.Image, oran: float) -> Image.Image:
    if oran >= 0.999:
        return img
    kopya = img.copy()
    kopya.putalpha(img.getchannel("A").point(lambda v: int(v * oran)))
    return kopya


def _sayac_katmanlari(n: int) -> dict[int, Oge]:
    def c(k, s):
        k.daire(VW / 2, 1290, 110, 4)
        k.daire(VW / 2, 1290, 96, 1.2)
        k.yazi(VW / 2, 1290 - 92, str(s), "baslik", 150, "altin", "orta")
    return {s: _oge(lambda k, s=s: c(k, s), 0, "buyu") for s in range(1, n + 1)}


def video_uret(sahneler: list[Sahne], ayar: dict, hedef: Path) -> float:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    zemin = arka_plan(VW, VH, 21)
    cerceve = _sabit_cerceve(ayar)
    zemin.alpha_composite(cerceve.katman, cerceve.konum)

    with tempfile.TemporaryDirectory() as gecici:
        gecici = Path(gecici)
        # 1) seslendirme ve sahne süreleri
        sesler, sureler, sayac_baslangic = [], [], []
        for i, s in enumerate(sahneler):
            ses = _seslendir(s.seslendirme, ayar["seslendirme_sesi"], ayar["seslendirme_hizi"], gecici, i)
            ses_sure = len(ses) / SR if ses is not None else len(s.seslendirme) / 15
            sure = max(s.en_az, ses_sure + 0.9)
            if s.geri_sayim:
                sayac_baslangic.append(ses_sure + 0.5)
                sure = ses_sure + 0.5 + s.geri_sayim + 0.3
            else:
                sayac_baslangic.append(None)
            sesler.append(ses)
            sureler.append(sure)
        toplam = sum(sureler)

        # 2) ses karışımı
        mix = _muzik(toplam) if ayar.get("arka_muzik", True) else np.zeros(int(toplam * SR))
        mix = np.concatenate([mix, np.zeros(SR)])
        bas = 0.0
        for s, ses, sure, sb in zip(sahneler, sesler, sureler, sayac_baslangic):
            if ses is not None:
                i0 = int((bas + 0.3) * SR)
                mix[i0:i0 + len(ses)] += ses * 0.95
            if sb is not None:
                for k in range(s.geri_sayim):
                    i0 = int((bas + sb + k) * SR)
                    b = _bip(660 if k < s.geri_sayim - 1 else 990)
                    mix[i0:i0 + len(b)] += b
            bas += sure
        mix = mix[: int(toplam * SR)]
        mix = mix / max(1.0, np.abs(mix).max() / 0.95)
        wav_yol = gecici / "ses.wav"
        with wave.open(str(wav_yol), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((mix * 32767).astype(np.int16).tobytes())

        # 3) kareler -> ffmpeg
        komut = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}",
                 "-r", str(FPS), "-i", "-", "-i", str(wav_yol), "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                 "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-shortest",
                 "-movflags", "+faststart", str(hedef)]
        islem = subprocess.Popen(komut, stdin=subprocess.PIPE)
        sayaclar = {n: _sayac_katmanlari(n) for n in {s.geri_sayim for s in sahneler if s.geri_sayim}}
        for s, sure, sb in zip(sahneler, sureler, sayac_baslangic):
            for f in range(round(sure * FPS)):
                t = f / FPS
                kare = zemin.copy()
                cikis = _ease((sure - t) / 0.3) if t > sure - 0.3 else 1.0
                for o in s.ogeler:
                    a = _ease((t - o.gecikme) / 0.55)
                    if a <= 0:
                        continue
                    img, (x, y) = o.katman, o.konum
                    if o.efekt == "buyu" and a < 1:
                        olcek = 0.82 + 0.18 * a
                        yeni = (max(1, int(img.width * olcek)), max(1, int(img.height * olcek)))
                        x += (img.width - yeni[0]) // 2
                        y += (img.height - yeni[1]) // 2
                        img = img.resize(yeni, Image.BILINEAR)
                    elif o.efekt == "yuksel":
                        y += int((1 - a) * 45)
                    kare.alpha_composite(_alfa(img, a * cikis), (x, y))
                if sb is not None and sb <= t < sb + s.geri_sayim:
                    o = sayaclar[s.geri_sayim][s.geri_sayim - int(t - sb)]
                    a = _ease((t - sb) % 1 / 0.25)
                    kare.alpha_composite(_alfa(o.katman, a), o.konum)
                islem.stdin.write(kare.convert("RGB").tobytes())
        islem.stdin.close()
        if islem.wait() != 0:
            raise SystemExit("ffmpeg video kodlaması başarısız oldu.")
    return toplam
