# EYARSLAN OSGB — Otomatik İSG İçerik Sistemi

**3 günde bir, saat 19:00'da (TR)** yalnızca **video** paylaşır: Instagram'a **Reels**, YouTube'a **Shorts** olarak.
İki format sırayla döner:

| Sıra | Format | İçerik |
|---|---|---|
| 1 | **İş Kazası Analizi** | Ne oldu? Neden oldu? Nasıl önlenirdi? |
| 2 | **Kazaya Karşı Tedbir** | Bir risk konusunda kazaları önleyen 4 kritik tedbir |

Her videonun sonunda firma amblemi, slogan, telefon, e-posta, web, adres ve sosyal medya hesapları yer alır.
Tasarım gece mavisi zemin üzerinde parlak altın çizimler, ikonlar, çerçeve ve parıltılardan oluşur.
Videolarda Türkçe yapay zekâ seslendirmesi ve telifsiz, sentezlenmiş fon müziği var.
Sistem ücretsiz **GitHub Actions** üzerinde çalışır, bilgisayarınızın açık olması gerekmez.

İçerik bankası: 30 kaza senaryosu (`vakalar.json`) ve 52 tedbir konusu (`icerik.json`).
Dosyaları düzenleyerek yenilerini ekleyebilirsiniz.

---

## Bilgisayarınızda önizleme

```powershell
pip install -r requirements.txt
```

```powershell
python isg_bot.py uret --tur vaka
```

Çıktı `gonderiler\<tarih>\` klasörüne kaydedilir: `video.mp4`, `kapak.jpg`, `meta.json` (açıklamalar).
`--tur rehber` ile tedbir videosunu görebilirsiniz. Firma bilgileri `ayarlar.json` dosyasında.

---

## 1. GitHub deposu

1. <https://github.com> → ücretsiz hesap → **New repository** → ad: `isg-paylasim` → **Public**.
   *(Instagram'ın görsel/videoyu indirebilmesi için gerekli. Şifreler depoda değil, gizli "Secrets" bölümünde durur.)*
2. Bu klasörün **içindeki her şeyi** (`.github` klasörü ve `.nojekyll` dahil) deponun köküne yükleyin (GitHub Desktop en kolayı).
3. **Settings → Actions → General → Workflow permissions → Read and write** → Save.
4. **Settings → Pages → Source: Deploy from a branch → main / (root)** → Save.

## 2. Instagram bağlantısı

1. Instagram hesabı **İşletme** hesabı olmalı ve Facebook Sayfanıza (facebook.com/eyarslanosgb) bağlı olmalı.
2. <https://developers.facebook.com> → **Uygulama oluştur** → *İşletme* türü → **Instagram Graph API** ürününü ekleyin.
3. **Meta Business Suite → İşletme Ayarları → Sistem Kullanıcıları** → yeni (Yönetici) kullanıcı → Sayfa, Instagram hesabı ve uygulamayı varlık olarak atayın.
4. **Token oluştur** → süre: **Hiçbir zaman** → izinler:
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, `business_management`
5. <https://developers.facebook.com/tools/explorer> üzerinde token ile:
   `me/accounts` → Sayfa ID'si → `<SAYFA_ID>?fields=instagram_business_account` → dönen **id** = `IG_USER_ID`
6. GitHub → **Settings → Secrets and variables → Actions → New repository secret**:
   - `IG_USER_ID`
   - `IG_ACCESS_TOKEN`

## 3. YouTube bağlantısı

1. <https://console.cloud.google.com> → yeni proje → **YouTube Data API v3**'ü etkinleştirin.
2. **OAuth izin ekranı** → *External* → uygulama adı girin → kapsam: `youtube.upload` → **Uygulamayı yayınla (In production)**.
   > *Testing* modunda kalırsa izin 7 günde sona erer ve yüklemeler durur.
3. **Kimlik bilgileri → OAuth istemci kimliği → Masaüstü uygulaması** → JSON'u indirip bu klasöre `client_secret.json` adıyla koyun.
4. Bilgisayarınızda:

```powershell
python yt_yetki.py
```

   Açılan tarayıcıda @eyarslan kanalının bağlı olduğu Google hesabını seçip izin verin. "Doğrulanmamış uygulama" uyarısında *Gelişmiş → devam et* deyin (uygulama sizin).
5. Ekrana yazılan üç değeri GitHub Secrets'a ekleyin: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.

> ⚠️ **Önemli:** Google, denetimden geçmemiş API projelerinden yüklenen videoları **"Gizli"** olarak kilitler.
> Videoların otomatik **herkese açık** olması için bir kerelik ücretsiz
> [YouTube API denetim formunu](https://support.google.com/youtube/contact/yt_api_form) doldurun (birkaç gün–birkaç hafta sürer).
> Onaya kadar videolar kanala gizli olarak yüklenir; YouTube Studio'dan tek tıkla "Herkese açık" yapabilirsiniz.

## 4. Test

GitHub → **Actions → İSG Paylaşımı → Run workflow** → **zorla** kutusunu işaretleyin → Run.
Yaklaşık 10 dakikada hem Instagram'da hem YouTube'da gönderi görünür. Sonrası tamamen otomatik.

---

## Ayarlar (`ayarlar.json`)

| Alan | Ne işe yarar |
|---|---|
| `baslangic_tarihi`, `paylasim_araligi_gun` | Takvim: bu tarihten itibaren her 3 günde bir |
| `seslendirme_sesi` | `tr-TR-AhmetNeural` (erkek) veya `tr-TR-EmelNeural` (kadın) |
| `seslendirme_hizi` | Örn. `+8%`, `+0%` |
| `arka_muzik` | `false` yaparsanız müzik kapanır (Instagram'dan trend bir müziği elle de ekleyebilirsiniz) |


## Hashtag ve keşfet metinleri (`etiketler.json`)

- **Instagram:** Platform gönderi başına en fazla **5 hashtag** kabul ediyor. Sistem 2 genel hashtag (#işgüvenliği, #iskazası/#isg), konuya göre 2 hashtag (ör. #yüksekteçalışma, #iskele) ve dönüşümlü 1 marka hashtag'i seçer.
- **Keşfet:** Instagram artık açıklamadaki anahtar kelimelere bakıyor. Bu yüzden ilk satır anahtar kelime ve merak unsuru taşır, giriş cümlesi her paylaşımda değişir. Altta "🔎 iş güvenliği · iş kazası · …" anahtar kelime satırı ve kaydet / paylaş / yorum çağrıları yer alır.
- **YouTube:** Açıklamaya 7-8 hashtag eklenir (ilk üçü başlığın üstünde görünür; 15'i aşarsa YouTube hepsini yok sayar). Ayrıca konuya özel arama etiketleri eklenir.

Yeni konu-hashtag eşleşmesi eklemek için `etiketler.json` içindeki `konu` listesine bir satır ekleyin.

Paylaşım saatini değiştirmek için `.github/workflows/haftalik-gonderi.yml` içindeki `cron` satırını düzenleyin (UTC; Türkiye = UTC+3).

## Sorun giderme

Actions sekmesinde kırmızı çarpılı çalıştırmaya tıklayın. "Instagram API hatası" veya "YouTube" satırı nedeni yazar.
En sık nedenler: süresi dolmuş/eksik izinli token, GitHub Pages'in kapalı olması, OAuth ekranının *Testing* modunda kalması.
Bir platform hata verse bile diğeri yine paylaşılır.

> İçerikler genel bilgilendirme amaçlıdır ve kaza senaryoları **temsilidir**. Yayına almadan önce metinleri İSG uzmanınızın gözden geçirmesi önerilir.
