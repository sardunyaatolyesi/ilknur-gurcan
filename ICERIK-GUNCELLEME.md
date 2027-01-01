# İçerik Güncelleme Rehberi

Bu belge, siteyi güncel tutmak için gereken işleri anlatır. Çoğu iş Excel
üzerinden yapılır; kod yazmak gerekmez.

---

## Dosyalar nerede

İki klasör var. Ayrı durmalarının nedeni aşağıda.

**Kaynak dosyalar — OneDrive'da** (`Belgeler\İlknur\WebSitesi\`)

| | |
| :-- | :-- |
| `Eserler.xlsx` | Eser listesi |
| `Sergiler.xlsx` | Sergi listesi |
| `Yapılacaklar-WebSitesi.xlsx` | İş listesi |
| `Depo\` | Excel'in eski sürümleri |
| `Resimler` (kısayol) | Eserlerin yüksek çözünürlüklü asılları |
| `Web Sitesi Kodu` (kısayol) | Aşağıdaki klasöre gider |

Bunlar OneDrive'da çünkü başka hiçbir yerde kopyaları yok. OneDrive
otomatik yedekliyor.

**Kod — yerel diskte** (`Belgeler\Burak\SardunyaWebPage\ilknur-gurcan\`)

Kodun yedeği GitHub'da; ayrıca sürüm geçmişi de orada tutuluyor, yani
OneDrive'dan daha iyi korunuyor. OneDrive'a taşınmıyor çünkü klasör 11
binden fazla dosya içeriyor (`node_modules`, `.git`) ve OneDrive bunları
her kurulumda yeniden senkronlamaya çalışıp hem yavaşlıyor hem de dosya
kilidi çakışması üretiyor.

İki klasörde de diğerine giden bir kısayol var; hangisinden başlarsanız
başlayın ötekine ulaşırsınız.

> Betikler Excel'i OneDrive'da kendiliğinden bulur; yol yazmanız gerekmez.

---

## Haftalık otomatik kontrol

Her **pazartesi 09:00**'da bir görev kendiliğinden çalışır ve iki şeye bakar:

1. **Eserler.xlsx** ve **Sergiler.xlsx**'te değişiklik olmuş mu? Olmuşsa hangi
   eserin ya da serginin neyi değişmiş, eski ve yeni değeriyle tek tek listeler.
2. Fiyatı **90 gündür** değişmemiş, hâlâ satışta olan eser var mı?

**Kendiliğinden yayına almaz.** Değişiklik bulursa size özetini gösterir ve sorar;
siz "yayınla" derseniz yayına alır. Böyle olmasının nedeni şu: Ağustos 2026'da
Excel'deki iki ayrı "Durum" sütunu yüzünden 21 satılmış eser satıştaymış gibi
üretilmişti. Otomatik bir yayın bunu fark etmeden siteye çıkarırdı.

Yayına almadan önce ayrıca birkaç mantık kontrolünden geçer:

| Eserler için | Sergiler için |
| :-- | :-- |
| Eser sayısı aniden düştü mü | Sergi sayısı aniden düştü mü |
| Çok sayıda eser satıştan satışa döndü mü | Bitiş tarihi başlangıçtan önce mi |
| Bir fiyat üç kattan fazla değişti mi | Bir tarih bir yıldan fazla kaydı mı |
| Hero veya seçili eser kalmadı mı | Tarih alanı boş kalmış mı |

Şüpheli bir şey görürse yayınlamaz, size söyler.

> Bu görev **sergi durumuyla ilgilenmez.** Yaklaşan / devam eden / geçmiş
> ayrımını site her gece kendi güncelliyor (bkz. [Sergiler](#sergiler)).
> Haftalık kontrol yalnızca Excel'de sizin değiştirdiğiniz veriye bakar.

> Görev yalnızca **Claude uygulaması açıkken** çalışır. Pazartesi kapalıysa,
> uygulamayı açtığınızda çalışır.

Kontrolü istediğiniz zaman elle de çalıştırabilirsiniz. Hangi klasörde
olduğunuz önemli değil, betik kendi yerini bulur:

```
python "C:\Users\HP\Documents\Burak\SardunyaWebPage\ilknur-gurcan\scripts\haftalik-kontrol.py"
```

> Terminaliniz **PowerShell**. Orada `&&` çalışmaz; iki komutu arka arkaya
> çalıştırmak gerekirse `;` kullanın. Yukarıdaki tek komut olduğu için sorun yok.

---

## Eserler

Eserlerin tek kaynağı OneDrive'daki `WebSitesi\Eserler.xlsx` dosyasıdır.
Site verisi (`src/data/eserler.ts`) bu dosyadan **otomatik üretilir**;
o dosyayı elle düzenlemeyin, yaptığınız değişiklik bir sonraki üretimde silinir.

> ### ⚠ Sıralama yaparken dikkat
>
> **1 Aralık 2026'da başımıza geldi:** filtre oku ile sıralama yapıldığında
> sayfanın bir kısmı taşındı, İngilizce İsim ve Açıklama sütunları yerinde
> kaldı. 45 eserin 43'ünde açıklama ve İngilizce isim başka esere kaydı.
> Excel hiçbir uyarı vermedi. Düzeltildi ve bir daha olmaması için önlem
> alındı, ama şunları bilmekte fayda var:
>
> - Sıralamadan önce **filtre okunun en sağdaki sütunda da olduğundan**
>   emin olun. Yoksa aralık eksik demektir; sıralamayın, haber verin.
> - Yeni satırları **mevcut satırların hemen altına** ekleyin; aradaki
>   boşluğun altına değil. Excel aralığı ancak bitişik satırlarda genişletir.
> - Haftalık kontrol artık her pazartesi bu aralığı denetliyor ve bozuksa
>   yayınlamayı durdurup size haber veriyor.
>
> Bir şeyin karıştığından şüphelenirseniz: dosyayı **kaydetmeden kapatın**
> ve söyleyin. OneDrive sürüm geçmişinden eski hâli geri alınabilir.

**A sütunundaki eser adına tıklayınca fotoğrafı açılır.** Bu bağlantılar
`OneDrive\Documents\İlknur\Resimler\WebSayfasıResimler\` klasörünü gösterir;
klasörün adı değişirse bağlantıların da güncellenmesi gerekir.

### Excel sütunları

| Sütun | Açıklama |
| :-- | :-- |
| **Resim Adı** | `Resim60` gibi. Numarası eser sırasını belirler — aşağıya bakın |
| **Dosya Adı** | `public/images/` içindeki dosya (ör. `Resim12.jpeg`) |
| **Boyutlar** | `40 x 60` biçiminde, santimetre |
| **Yıl** | Dört haneli |
| **Kategori** | `kafeler`, `sokaklar`, `figur`, `portre`, `diger` — küçük harf |
| **Fiyat (TL)** | Sayı yazın. `0` = satıldı. Metin de yazılabilir (ör. galeri notu) |
| **Durum** (G) | `Satılabilir` veya `Satıldı` |
| Seçili Resim mi? | `Seçili Resim` yazarsanız ana sayfada çıkabilir |
| Hero Resmi mi? | `Hero` yazarsanız ana sayfa arka planında çıkabilir |
| **Yayınlansın mı?** | `Evet` değilse eser siteye hiç girmez |
| Durum (K) | Serbest not alanı, siteye yansımaz |
| Önerilen İsim | Öneri sütunu |
| Alternatifler | Öneri sütunu |
| **Onaylanan İsim** | Sitede görünen Türkçe ad. Boş bırakılamaz |
| **İngilizce İsim** | Sitede görünen İngilizce ad |
| Açıklama | Eser sayfasındaki metin |
| Sergiler | Eserin yer aldığı sergi(ler) — aşağıya bakın |

> **Not:** G ve K sütunlarının ikisi de "Durum" başlığını taşıyor.
> Betik soldakini (G) kullanır. Karışıklığı önlemek için K sütununun
> başlığını "Notlar" olarak değiştirebilirsiniz; betik yine çalışır.

### Eserler hangi sırayla görünüyor

Önce **yıl**, yeniden eskiye. Aynı yıl içinde **Resim numarası büyük olan
önce** — yani en son eklediğiniz eser kendi yılının başına geçer.

Bu yüzden **yeni esere her zaman en büyük numaranın bir fazlasını verin.**
Şu an en büyüğü `Resim60`, sıradaki `Resim61` olmalı. Boşta kalan eski
numaralar var (10, 15, 22, 24, 36); bunlardan birini kullanırsanız eser
listede aşağıda kalır.

Sıra artık Excel'in **satır** sırasına bağlı değil. Sayfayı istediğiniz gibi
sıralayabilirsiniz, sitedeki görünüm değişmez.

### "Sergiler" sütunu

Eseri bir sergiye bağlar. Eserler sayfasındaki açılır filtre listesi bundan
üretiliyor.

Sergi adını **`Sergiler.xlsx`'teki "Sergi Adı" ile birebir aynı** yazın:

```
Yılbaşı Sergisi
```

Bir eser birden fazla sergide yer alıyorsa **noktalı virgülle** ayırın:

```
Yılbaşı Sergisi; İlknur Gürcan Kişisel Sergisi
```

Filtredeki etiket (ör. "Yılbaşı Sergisi — Aralık 2026") sergi verisinden
kendiliğinden kuruluyor. **Yeni bir sergi için kod değişikliği gerekmez** —
ilgili eserlerin satırına serginin adını yazmanız yeterli, seçenek listeye
kendiliğinden düşer.

Ad tutmazsa betik uyarı basar; seçenek oluşmaz ama site çalışmaya devam eder.

> **Sergi başlamadan filtrede görünmez.** Sergi bilgisini şimdiden
> girebilirsiniz; seçenek, serginin açıldığı gün kendiliğinden listeye düşer.
> Böylece henüz kesinleşmemiş bir seçki erkenden duyurulmuş olmuyor — eser
> ekleyip çıkarabilir, fotoğrafları yenileyebilirsiniz. Sergi bittikten sonra
> seçenek listede kalır.

Galeri seçeneği ("Sava Sanat Galerisi'nde Satışta") ayrıca girilmez —
`Fiyat (TL)` alanındaki metinden türetilir.

### Yeni eser ekleme

1. Fotoğrafı `public/images/` klasörüne koyun (`Resim50.jpeg` gibi)
2. Excel'e yeni satır ekleyin, yukarıdaki **kalın** sütunları doldurun
3. `Yayınlansın mı?` sütununa `Evet` yazın
4. Excel'i **kaydedin ve kapatın** (açıkken betik yazamaz)
5. Aşağıdaki "Değişikliği yayına alma" adımlarını izleyin

### Fiyat veya satış durumu değiştirme

Excel'de ilgili hücreyi değiştirin, kaydedin, "Değişikliği yayına alma"yı izleyin.
Bir eser satıldığında: `Durum` → `Satıldı`, `Fiyat` → `0`.

### Eseri siteden kaldırma

Satırı silmeyin — `Yayınlansın mı?` sütununu `Hayır` yapın.
Böylece kayıt durur ama sitede görünmez.

---

## Sergiler

Sergilerin kaynağı OneDrive'daki `WebSitesi\Sergiler.xlsx` dosyasıdır.

### Yaklaşan / Devam eden / Geçmiş — elle güncellemeyin

Serginin hangi başlık altında görüneceği **başlangıç ve bitiş tarihinden
kendiliğinden hesaplanır**:

| Tarih durumu | Sitede |
| :-- | :-- |
| Başlangıç henüz gelmemiş | Yaklaşan Sergiler |
| Bugün başlangıç ile bitiş arasında | **Devam Eden Sergiler** |
| Bitiş geçmiş | Geçmiş Sergiler |
| Bitiş boş bırakılmış | Tek günlük sayılır |
| Sadece yıl yazılmış (2018 gibi) | Geçmiş Sergiler |

Excel'deki **"Durum" sütunu artık okunmuyor.** Silmeyin — betik, sizin
yazdığınızla hesapladığını karşılaştırıp uyuşmazsa haber veriyor.

"Bugün"ün hangi gün olduğu **Türkiye saatine göre** belirlenir — siz ya da
site nerede olursanız olun.

> **Ne zaman güncellenir?** Site her gece **00:20'de (Türkiye saati)**
> kendiliğinden yeniden üretiliyor. Yani bir sergi başladığı ya da bittiği gün
> sitede doğru görünür; bilgisayarınızın açık olması gerekmez.
>
> *Aralık 2026'ya kadar bunu yalnızca pazartesi çalışan haftalık kontrol
> yapıyordu. Yılbaşı Sergisi Cuma başlayınca fark edildi: site açılış gecesi ve
> ilk hafta sonu boyunca "Yaklaşan" diyecekti. Artık günlük çalışıyor.*

`src/data/sergiler.ts` bundan otomatik üretilir; elle düzenlemeyin.

### Excel sütunları

| Sütun | Açıklama |
| :-- | :-- |
| **Sergi Adı** | Sitede görünen ad |
| **Tür** | `Kişisel`, `Karma`, `Fuar`, `Festival`, `Çalıştay` |
| Mekan | Galeri/kurum adı |
| Şehir | |
| **Başlangıç Tarihi** | `11.12.2026` biçiminde, ya da yalnızca yıl: `2018` |
| Bitiş Tarihi | Aynı biçim; tek günlükse boş bırakın |
| Dönem (kısa) | `2011–12` gibi yıl aralıkları için |
| **Durum** | `Yaklaşan` veya `Geçmiş` — okunmuyor, yalnızca karşılaştırılıyor |
| Notlar | Açılış saati, adres, telefon, ödül… Sitede altın renkli görünür |
| **Göster/Gizle** | `Gizle` yazarsanız sergi listeye çıkmaz |

**Notlar sütunu** artık yaklaşan ve devam eden sergi kartlarında da görünüyor
(önceden yalnızca geçmiş sergilerde çıkıyordu). Yılbaşı Sergisi'nde şöyle
kullanıldı:

    Açılış: 4 Aralık Cuma, 18.00 · Yıldızevler Mah. 724. Cadde 1/A, Çankaya · 0532 793 00 17

Ayraç olarak ` · ` kullanın; uzun metin kartta kendiliğinden alt satıra geçer.
İngilizce sayfada görünmesi için karşılığının `scripts/sergiler-uret.py`
içindeki `NOT_EN` sözlüğüne eklenmesi gerekir — eklenmezse betik uyarı basar
ve İngilizce sayfada Türkçesi görünür.

**Ana sayfadaki sergi rakamları bu dosyadan sayılır.** "Kişisel Sergi" rakamı
`Tür` sütunu `Kişisel` olan, "Fuar / Festival / Çalıştay" rakamı bu üç türden
olan sergilerin sayısıdır; Hakkında sayfasındaki "… kişisel" de aynı sayı.
Yalnızca **başlamış** sergiler sayılır: yeni bir kişisel sergi eklediğinizde
rakam açılış günü kendiliğinden bir artar, önceden değil. Rakam yanlış
görünüyorsa sayfayı değil, Excel'deki `Tür` sütununu düzeltin. (`Gizle`
işaretli satırlar sayılmaz.)

### Sık yapılan işler

**Yeni sergi:** Satır ekleyin, tarihleri yazın. Durum tarihten hesaplanır.

**Sergi bitti:** Hiçbir şey yapmanız gerekmez — bitiş tarihi geçtiği gece
site kendiliğinden güncellenir ve sergi alt listeye iner.

**Listeyi sadeleştirme:** `Göster/Gizle` sütununa `Gizle` yazın. Kayıt Excel'de
kalır, sitede görünmez. Şu an 9 karma sergi bu şekilde gizli; sayfada bunun
yerine "çok sayıda karma sergide eser sergilemiştir" ifadesi var.

**Sergi adının İngilizcesi:** `scripts/sergiler-uret.py` içindeki `AD_EN`
sözlüğünde tutulur. Yeni bir sergi eklerseniz betik uyarı verir ve İngilizce
sayfada Türkçe ad görünür — sözlüğe eklemek yeterli.

> Ay adları tarihten otomatik üretilir ve tam yazılır ("Aralık 2026").
> Tarih hücresinde `011.12.2026` gibi üç haneli gün olursa betik durur;
> hangi günün kastedildiği belirsiz olduğu için tahmin etmez.

---

## Diğer içerikler

| Ne | Nerede |
| :-- | :-- |
| Hero sloganı | `src/pages/index.astro` ve `en/index.astro` |
| Hakkında metni | `src/pages/hakkinda.astro` ve `en/about.astro` |
| Sanatçı fotoğrafı | `public/images/artist.jpg` (aynı adla değiştirin) |
| İletişim bilgileri | `src/pages/iletisim.astro`, `en/contact.astro`, `src/components/Footer.astro` |
| Menü ve buton metinleri | `src/i18n/ui.ts` |
| Paylaşım kapağı | `public/og-image.jpg` (1200×630) |

---

## Sayfanın istatistikleri

Üç ayrı kaynak var ve **hiçbiri tek başına resmin tamamını vermiyor.**

| Kaynak | Neyi ölçer | Neyi ölçmez |
| :-- | :-- | :-- |
| **Google Search Console** | Google aramasından gelenler (web + görsel) | Haritalar, doğrudan, sosyal medya |
| **Google İşletme Profili** | Haritalar: görüntülenme, yol tarifi, telefon, web sitesi tıklaması | Arama sonuçlarından gelenler |
| **Cloudflare Web Analytics** | **Herkesi** — ve nereden geldiğini | — |

Üçü de ücretsiz. Üçüncüsü 17.10.2026'da açıldı; **o tarihten öncesi için veri yok.**

### Google İşletme Profili

**business.google.com** → İlknur Hanım'ın hesabıyla giriş → Performans

Ya da Google'da `sardunya resim atölyesi` aratıp panelden girilir.

Sekmeler: Genel Bakış, Telefonla arama, Yol tarifi, **Web sitesi tıklamaları**.

Ölçüm (May–Eki 2026, 6 ay): yol tarifi **274**, web sitesi **17**, telefon **10**.
Etkileşimlerin %91'i yol tarifi — bu iş için ana kanal Haritalar, site değil.

**26.12.2026 — Tem–Ara 2026, aylık** (değerler grafikten okundu; toplamlar
ekrandaki sayıyla tutuyor). Aralık eksik: Google birkaç gün geriden veriyor.

| | Tem | Ağu | Eyl | Eki | Kas | Ara | Toplam |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| Etkileşim | ~39 | ~41 | ~82 | ~56 | ~61 | ~42 | 321 |
| Web sitesi tıklaması | 4 | 2 | 9 | 2 | 6 | 2 | 25 |

Karma sergi Haritalar'a yansımadı: Aralık, ay tamamlanınca ~55–60 ile Ekim–Kasım
düzeyinde kapanacak gibi. Beklenen sonuç — kayıt **atölyenin**, sergi ise Sava Sanat
Galerisi'nde; sergiyi duyan kişi siteyi ya da galeriyi arıyor. Aynı dönemde sitenin
Türkiye trafiği üç katına çıktı (bkz. Cloudflare, 26.12.2026). Haritalar'dan siteye
geçiş ayda 2–9 arasında kalıyor; site trafiğinde küçük bir pay.

### Cloudflare Web Analytics

**dash.cloudflare.com** → sol menü → **Web analytics** *("Account analytics" değil)*

Burada görülenler: ziyaretçi sayısı, hangi sayfaya bakıldığı ve **nereden gelindiği** —
Google mı, Instagram mı, LinkedIn mi, doğrudan adres yazarak mı.

Ölçüm betiği `src/layouts/Layout.astro` içinde, sayfanın sonunda. Çerez kullanmıyor,
bu yüzden çerez onayı bandı gerekmiyor. Reklam engelleyici kullanan ziyaretçiler
sayılmaz; gerçek sayı bir miktar yüksektir, eğilim yine de doğrudur.

> **Bu paneli ülke filtresi olmadan okumayın.** Genel toplamın büyük kısmı Çin'den
> gelen otomatik erişim; gerçek kitleyi görmek için **Turkey** filtresi koyun.
> Cloudflare düşük hacimde bütün sayıları **ona yuvarlıyor**, yani "30" gerçekte
> 25 de olabilir 34 de.

**Ölçüm geçmişi** (kurulum 17.10.2026):

| Tarih | Gün | Toplam | Çin (bot) | Türkiye | Instagram | Sayfa/ziyaret |
| :-- | --: | --: | --: | --: | --: | --: |
| 25.10.2026 | 8 | 110 | 50 | 30 | 10 | 1,18 |
| 07.11.2026 | 21 | 220 | 140 | 30 | 10 | 1,18 |

07.11.2026'daki kırılım, Çin trafiğinin otomatik olduğunu doğruladı: **Çin 140** ile
**tarayıcısı "Unknown" olan 140** birebir örtüşüyor; kalan 80 ziyaret gerçek
tarayıcılardan (Chrome 30, MobileSafari 30, Safari 20) ve diğer dört ülkeden
(Türkiye 30, Fransa 20, ABD 20, Kanada 10) geliyor — o da birebir örtüşüyor.

İki şey dikkat çekiyor: **Türkiye 13 günde hiç artmadı**, ve **Instagram'dan
13 günde tek ziyaret gelmedi** (biyografideki bağlantı kontrol edilmeli).

**26.12.2026 — son 30 gün (26 Kasım – 26 Aralık), botlar hariç filtresiyle.**
Karma serginin (Yılbaşı Sergisi, 4 Aralık'ta açıldı) etkisine bakmak için.

| | Ziyaret |
| :-- | --: |
| Toplam | 290 |
| Çin (bot) | 140 |
| **Türkiye** | **120** |
| Almanya / ABD / Venezuela | 10'ar |
| Kaynak: doğrudan / Google / Instagram | 270 / 10 / 10 |
| Cihaz: masaüstü / mobil | 210 / 80 |

- **Bot payı:** tarayıcısı ve işletim sistemi "Unknown" olan 130 ziyaret ile
  ana sayfaya (`/`) gelen 130 ziyaret örtüşüyor; Çin 140. Gerçek ziyaret
  **~160**, bunun ~120'si Türkiye.
- **Türkiye üç katına çıktı:** Ekim–Kasım'da ayda ~40 (21 günde 30), şimdi 30 günde 120.
- **En çok bakılan eser sayfaları ikisi de sergi eseri:** Günaydın Komşu 30
  (TR 20 + EN 10), Sonbahar Sohbeti 10. Günaydın Komşu, sergiler sayfası
  paylaşıldığında önizlemede çıkan görsel; paylaşımdan gelenler esere tıklamış.
- **"Doğrudan" görünen 270'in çoğu Instagram ve WhatsApp:** uygulama içi tarayıcı
  nereden gelindiğini bildirmiyor. MobileSafari (iPhone) 70 bunu destekliyor.
- **Günlük seyir:** 1 Aralık'ta tepe (30; Instagram duyurusu), açılış günü (4 Aralık)
  sıçrama yok, en hareketli hafta 16–21 Aralık (30 → 20 → 10 → 20 → 10 → 20).
  16 Aralık dalgasının sebebi bu veriden çıkmıyor.

Sonuç: sergi duyurusu siteye gerçek ziyaretçi getirdi. Kişisel sergi (8–23 Ocak
2027) duyurusundan sonra aynı ölçüm tekrarlanmalı.

### Hız ölçümü (Google PageSpeed)

**pagespeed.web.dev** → adresi yaz → **Mobil** sekmesi. Giriş gerektirmez.

| Tarih | Sayfa | Performans | Ana görsel (LCP) | Kayma (CLS) | Toplam boyut |
| :-- | :-- | --: | --: | --: | --: |
| 26.12.2026 | Ana sayfa | 78 | 5,7 sn | 0 | 3,4 MB |
| 26.12.2026 | Eserler | 57 | 5,7 sn | **0,528** | 4,2 MB |

Erişilebilirlik 94–95, iyi uygulamalar ve SEO 100. Kod hafif (ilk içerik 1,7 sn,
engelleme 0 ms); yavaşlığın sebebi görseller. Google'ın öngördüğü kazanç:
uygun boyut + WebP ile ana sayfada ~2,4 MB, eserler sayfasında ~3,4 MB.
Eserler sayfasındaki kayma, görsellere genişlik/yükseklik verilmemesinden;
fotoğraflar indikçe kartlar aşağı itiliyor. Ayrıntı ve işler:
Yapılacaklar 35–37 ve 42.

### Google Search Console

**Google Search Console → Performans → Arama sonuçları**

`search.google.com/search-console`

Sağ üstten tarih aralığını **Son 28 gün** yapın. Üstteki dört sayı:

| | Ne demek |
| :-- | :-- |
| **Toplam tıklama** | Google'dan siteye kaç kişi geldi |
| **Toplam gösterim** | Arama sonuçlarında kaç kez görünüldü |
| **Ortalama TO** | Görenlerin yüzde kaçı tıkladı |
| **Ortalama konum** | Sonuçlarda ortalama kaçıncı sıra (1–10 = birinci sayfa) |

Altındaki sekmelerden en işe yarayanlar: **Sorgular** (insanlar hangi kelimelerle
buluyor), **Sayfa sayısı** (hangi eserler ilgi çekiyor), **Ülkeler** (İngilizce
sayfalar işe yarıyor mu).

**Ölçüm geçmişi** — kıyaslamak için:

Hepsi **28 günlük** pencere; farklı aralıkları aynı tabloya koymayın.

| Tarih | Tıklama | Gösterim | TO | Konum |
| :-- | --: | --: | --: | --: |
| 06.09.2026 | 14 | 105 | %13,3 | 9,6 |
| 15.09.2026 | 17 | 196 | %8,7 | 8,1 |
| 26.09.2026 | 25 | 312 | %8,0 | 7,4 |
| 16.10.2026 | 17 | 338 | %5,0 | 9,0 |
| 07.11.2026 | 9 | 430 | %2,1 | 9,1 |

> **Tıklama neden düşüyor (25 → 17 → 9)?** Sıralama kaybı değil; konum üç ölçümdür
> 9 civarında sabit. İki şey aynı anda oluyor:
>
> 1. **Tıklanmayan gösterimler artıyor.** 07.11'de en çok gösterim alan sorgu
>    *"şapkalı kadın"* (53 gösterim, 0 tıklama) — Eylül'de eklenen eserin adı, ama
>    çok genel bir ifade olduğu için alakasız arayıcı çekiyor. Mekân adı aramaları
>    da sürüyor (akşamüstü sahaf 17, naftalin 12, diyojen sahaf 9 — hepsi 0 tıklama).
>    TO'nun %8'den %2,1'e düşmesinin başlıca sebebi bu.
>
> 2. **İsim aramaları çöktü.** Eylül'de 25 tıklamanın 24'ü Google'ın gizlediği
>    aramalardan (isim aramaları) geliyordu; 07.11'de 9 tıklamanın yalnızca 6'sı.
>    *"ilknur gürcan"* 2 gösterim, *"ilknur"* 3 gösterim almış. Sebebi: 1 Eylül
>    duyurusundan beri yeni bir şey olmaması.
>
> **Çıkarım:** site tarafında yapılacak bir şey yok — teknik sorun da görünürlük
> sorunu da yok. Eksik olan, insanlara adını hatırlatacak etkinlik. Trafiği
> sergiler ve sosyal medya paylaşımları belirliyor.

> **Tıklama neden düştü (26.09 → 16.10)?** Pencere kayıyor. 26 Eylül ölçümü
> 28.08–24.09 aralığını kapsıyordu ve içinde **1 Eylül duyurusu** vardı; 16 Ekim
> ölçümü (17.09–13.10) duyuruyu hiç içermiyor. Yani düşüş sitenin gerilemesi
> değil, tek seferlik bir olayın pencereden çıkması. Asıl bakılacak sayı
> **gösterim**: 312'den 338'e çıkmış, yani duyurudan bağımsız taban görünürlük
> büyümeye devam ediyor.
>
> **Ortalama konum neden kötüleşti?** Bu sayı tüm sorguların ağırlıklı
> ortalaması. Gösterimlerin giderek daha büyük kısmı, sitenin daha aşağıda
> çıktığı mekân adı aramalarından geliyor (aşağıya bakın) ve ortalamayı aşağı
> çekiyor. Marka aramalarındaki sıra düşmedi, tersine iyileşti.

> **İki tuzak.** (1) Sorgu listesi toplamı üstteki sayılara eşit çıkmaz: Google,
> çok az kişinin yaptığı aramaları gizlilik gereği gizler. (2) TO'nun düşmesi
> her zaman kötü değildir — gösterim hızlı artarken tıklama yavaş artıyorsa oran
> matematik gereği düşer.

### Görsel araması (Arama türü: Görsel)

17.10.2026'da eser görsellerinin alt metni zenginleştirildi. Etkisi izleniyor:

| Tarih | Gösterim | Tıklama | Konum |
| :-- | --: | --: | --: |
| 16.10.2026 | 454 | 0 | 34,8 |
| 07.11.2026 | 784 | 0 | 35,6 |

*(ikisi de 3 aylık pencere)*

Üç haftada sıralama oynamadı. Gösterim artıyor ama 35. sıra, görsel ızgarasında
kimsenin kaydırmadığı derinlik. **Aralık ortasında tekrar ölçülecek** — o zaman
alt metninin üzerinden iki ay geçmiş olur. Sıralama 25'in altına inmezse bu kanal
kapatılıp emek Haritalar ve Instagram'a verilmeli; görsel aramaları zaten mekân
adı aramaları (naftalin cafe, diyojen, kitap kokusu) ve satın alma niyeti taşımıyor.

### "sardunya resim atölyesi" sorgusu

06.09.2026'da ana sayfa ve İletişim başlıklarına atölye adı eklendi. O güne
kadar bu ifade sitedeki hiçbir başlıkta geçmiyordu. Değişikliğin etkisini
izlemenin en doğrudan yolu bu tek sorgu:

Sayılar **Performans → Sorgular** sekmesinden, sıralama **gizli sekmede**
Google'da aratarak bakılır.

| Tarih | Gösterim | Tıklama | Aramada sıra |
| :-- | --: | --: | :-- |
| 06.09.2026 | listede yok | — | 4. |
| 15.09.2026 | 5 | 0 | 2. |
| 26.09.2026 | 21 | 1 | bakılmadı |
| 07.11.2026 | 36 | 3 | bakılmadı |
| 16.10.2026 | 18 | **3** | bakılmadı |

Önündeki tek sonuç atölyenin **kendi Instagram hesabı**. Onu geçmek kısa vadede
gerçekçi değil (720+ takipçi, yıllardır aktif, Instagram alan adı çok güçlü) ve
marka aramasında kendi sosyal hesabının önde olması kayıp sayılmaz.

> **Not:** Cloudflare panelindeki **"HTTP Traffic"** ekranı ücretsiz planda boştur;
> aradığınız yer orası değil, yukarıdaki **Web analytics**.

Arama sonucunda sitenin kaçıncı sırada olduğunu kendiniz kontrol edecekseniz
**gizli sekme** kullanın. Normal pencerede Google size özel sonuç gösterir ve
site olduğundan yukarıda görünür.

---

## Değişikliği yayına alma

Excel'i kaydedip **kapattıktan** sonra, proje klasöründe sırayla:

```bash
python scripts/eserler-uret.py
```

```bash
python scripts/sergiler-uret.py
```

(Yalnızca değiştirdiğiniz dosyanın betiğini çalıştırmanız yeterli.)

Çıktıda eser/sergi sayıları ve dağılımlar görünür. Beklediğinizle uyuşuyor mu
bakın. Uyarı satırı varsa okuyun.

```bash
npm run build
```

Hata vermemeli. "98 page(s) built" gibi bir satırla biter.

```bash
git add -A
git commit -m "Eser güncellemesi"
git push
```

Push'tan 2–3 dakika sonra site güncellenir.
Durumu şuradan izleyebilirsiniz:
[github.com/sardunyaatolyesi/ilknur-gurcan/actions](https://github.com/sardunyaatolyesi/ilknur-gurcan/actions)

Tarayıcıda eski hali görüyorsanız **Ctrl+Shift+R** ile yenileyin.

---

## Dikkat edilecekler

**Silinmemesi gerekenler**
`public/googlec519ece89d05b7c4.html` — Google Search Console doğrulaması.
Silinirse site sahipliği düşer.

**Görsel boyutu**
Fotoğraflar 500 KB'ın altında olsun. Şu an bir dosya 1.1 MB ve sayfa
ağırlığını artırıyor. Uzun kenarı 1600 pikseli geçmesin.

**Eser adı değiştirmek adresi değiştirir**
`Onaylanan İsim` değişirse eserin adresi de değişir
(`Akşam Servisi` → `/eserler/aksam-servisi`). Eser yayındayken adını
değiştirirseniz eski bağlantı kırılır. Gerekirse `astro.config.mjs`
içindeki `redirects` bölümüne eski adresi ekleyin.

**Excel açıkken betik çalışmaz**
"Permission denied" hatası alırsanız Excel'i kapatıp tekrar deneyin.
