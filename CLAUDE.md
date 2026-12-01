# CLAUDE.md

Claude Code (claude.ai/code) bu depoda çalışırken bu dosyadaki notlara uyar.

## Komutlar

Tümü `ilknur-gurcan/` kökünden:

| Komut | Ne yapar |
| :-- | :-- |
| `npm install` | Bağımlılıkları kurar |
| `npm run dev` | Yerel sunucu, `localhost:4321` |
| `npm run build` | `dist/` üretir (98 sayfa) |
| `npm run preview` | Üretilmiş siteyi yerelde açar |
| `npm run astro check` | `.astro` dosyalarında tip denetimi |
| `python scripts/eserler-uret.py` | `Eserler.xlsx` → `src/data/eserler.ts` |
| `python scripts/haftalik-kontrol.py` | Excel değişmiş mi + fiyatı eskiyen eserler (yayına almaz) |
| `python scripts/haftalik-kontrol.py --yayinla` | Kontroller geçerse derler, commit'ler, push'lar |

Test paketi ve lint betiği yok. Node.js ≥ 22.12 gerekir (Astro 6 şartı).

**Dev sunucusu:** Yenisini başlatmadan önce çalışanı durdurun; birikirse
port 4321 dolar. Doğrulama için `preview_start` yerine mevcut sunucuya
`navigate` etmek yeterli.

## Mimari

Astro 6 statik site (SSG), Tailwind CSS 4 (`@tailwindcss/vite`, ayrı
`tailwind.config.js` yok — tema değişkenleri `src/styles/global.css` içindeki
`@theme` bloğunda: `ink`, `cream`, `gold`, `warm`, `muted`, `soft`).
Arayüz metinleri Türkçe ve İngilizce.

### Veri akışı

```
Eserler.xlsx   →  scripts/eserler-uret.py   →  src/data/eserler.ts
Sergiler.xlsx  →  scripts/sergiler-uret.py  →  src/data/sergiler.ts
                                                    ↓
                              src/utils/sergiler.ts (durumu derlemede hesaplar)
```

Kaynak Excel dosyaları **depoda değil, OneDrive'da**:
`%OneDrive%/Documents/İlknur/WebSitesi/`. Yerlerini `scripts/kaynak.py`
çözer (ortam değişkeninden; sabit yol yazılmaz). Depo yerel diskte kalır —
OneDrive'a konursa `node_modules` ve `.git` senkronizasyonu çakışma üretir;
kodun yedeği zaten GitHub'da.

`src/data/eserler.ts` **otomatik üretilir; elle düzenlemeyin.** İçerik
değişikliği Excel'de yapılır, betik yeniden çalıştırılır. Betik `Eser` tipini,
`eserler` dizisini ve `formatFiyat()` yardımcısını da yazar.

Excel'de **`Durum` başlığı iki sütunda** var (G: satış durumu, K: not).
Betik ilk sütunu (G) kullanır ve uyarı basar. Sütunları başlık adıyla bulur,
sıra değişebilir.

### Haftalık kontrol

`scripts/haftalik-kontrol.py` üretim betiklerini çalıştırır, çıktıyı git'teki
sürümle karşılaştırır, mantık kontrollerinden geçirir ve **ürettiği dosyaları
geri alır**. Çalışma dizinine dokunmaz; yayına alma `--yayinla` ile ayrı adımdır.

Her iki kaynağı da kapsar: `Eserler.xlsx` ve `Sergiler.xlsx`.

Eser kontrolleri (`kontroller()`): eser sayısında %20'den fazla düşüş, üçten
fazla satıldı→satılabilir dönüşü (Ağustos 2026'daki `Durum` sütunu hatasının
imzası), üç kattan fazla fiyat sıçraması, hero/seçili eserin sıfırlanması,
boş başlık, `ana_fotograf` alanı `public/images/` altında karşılığı olmayan
eser (Eylül 2026'da fotoğrafın `public/images/`'a kopyalanması unutulmuştu).

Bu son kontrolden önce `eksik_fotolari_tamamla()` devreye girer: eksik
fotoğrafı OneDrive'daki `Resimler` klasöründe (tarihli alt klasörler dahil)
dosya adıyla arar, tam olarak bir eşleşme varsa `public/images/`'a otomatik
kopyalar. Bulamazsa ya da birden fazla eşleşme varsa dokunmaz; kontroller()
yine eksik diye işaretleyip yayınlamayı durdurur. Kopyalanan görsel, betiğin
"çalışma dizinine dokunmaz" kuralının tek istisnasıdır — `--yayinla`
verilmese bile geri alınmaz, çünkü Excel'in aksine yeniden üretilebilir bir
çıktı değildir. Commit'lenmesi yine yalnızca `--yayinla` ile olur.

Sergi kontrolleri (`sergi_kontrolleri()`): sergi sayısında %20'den fazla düşüş
(toplu `Gizle` ya da silinmiş satır), bitişin başlangıçtan önce olması, bir
tarihin 300 günden fazla kayması (yıl hatası imzası), boş tarih. Sergilerin
slug'ı yok; fark başlık anahtarıyla çıkarılıyor, başlık değişirse
"çıkarıldı + yeni" olarak görünür.

Çıkış kodları: **0** değişiklik yok · **10** değişiklik var, kontroller geçti
(onay bekler) · **20** kontrol takıldı · **1** hata. *(Eskiden bir de 15 vardı:
"değişikliğin tek sebebi takvimin ilerlemesi". Sergi durumu artık üretilen
dosyada yazmadığı için takvim ilerlemesi dosyayı değiştirmiyor; kod kaldırıldı.)*

### Sergi durumu her DERLEMEDE hesaplanır

**`src/data/sergiler.ts` tarihten bağımsızdır** — hangi gün üretilirse aynı
çıkar. Tek bir `sergiler` dizisi ve her kayıtta `baslangic` / `bitis` ISO
tarihleri bulunur; Excel satır sırasını korur.

Durumu `src/utils/sergiler.ts` hesaplar (`sergiDurumu()`) ve sayfaların
kullandığı `devamEdenSergiler` / `yaklasanSergiler` / `gecmisSergiler`
listelerini oradan üretir. **Sayfalar durumu bu dosyadan alır, `src/data`'dan
değil.** Excel'in `Durum` sütunu okunmuyor (uyuşmazlık yalnızca üretim
betiğinin konsol çıktısında bildiriliyor).

"Bugün" her iki tarafta da **Türkiye saatiyle** belirlenir (TS'de
`Intl` + `Europe/Istanbul`, Python'da sabit UTC+3 — Türkiye'de yaz saati yok).
Derlemenin nerede yapıldığı önemli olmamalı: GitHub Actions UTC'de, Burak'ın
bilgisayarı zaman zaman ABD saat diliminde çalışıyor.

**Neden derleme anında:** site statik. Durum veri dosyasına gömülürse,
değişmesi için birinin Excel'i okuyup yeniden üretmesi ve yayına alması gerekir;
bunu tetikleyen tek şey pazartesi haftalık kontrolüydü. Aralık 2026 Yılbaşı
Sergisi Cuma başlıyordu — site açılış gecesi ve ilk hafta sonu boyunca
"Yaklaşan" diyecekti. Artık GitHub Actions her gün yeniden derliyor
(bkz. **Yayın**) ve kimsenin bilgisayarı açık olmak zorunda değil.

`SERGI_BUGUN=YYYY-AA-GG` ile başka bir güne göre önizlenebilir:

    SERGI_BUGUN=2026-12-05 npm run build

Yalnızca derleme anında okunur; **üretilen `.ts` dosyasını etkilemez**, o
yüzden kazara commit'lenecek "sahte" bir veri dosyası artık oluşmuyor.
(Eski `SAHTE TARIHLE URETILDI` koruması bu yüzden kaldırıldı.)

Fiyat geçmişi ayrı bir dosyada tutulmaz; `eserler.ts`'in git geçmişinden
çıkarılır. Deponun başlangıcı (2026-08-24) öncesi bilinmediği için o tarihe
dayanan süreler **alt sınırdır** ve raporda "(en az)" diye işaretlenir.

Zamanlanmış görev: `sardunya-haftalik-kontrol`, pazartesi 09:00, yerelde çalışır
(Excel OneDrive'da olduğu için bulut ajanı bu işi yapamaz).

### Çoklu dil

- Türkçe kök dizinde (`/eserler`), İngilizce `/en/` altında (`/en/works`)
- Astro'nun i18n eklentisi **kullanılmıyor** — düz klasör yapısı tercih edildi
- `src/i18n/ui.ts`: metin sözlüğü, `dilBul()`, `ceviri()`, `digerDilYolu()`
- Eser slug'ları iki dilde **aynı**; dil değiştirici böylece aynı sayfada kalır
- Eser adları `baslik` (TR) ve `baslik_en` (EN) alanlarında
- Yeni sayfa eklerken her iki dilde de eklenmeli, `SAYFA_ESLESME` güncellenmeli

### Bileşenler

- `Layout.astro` — sayfa iskeleti; title/description/og/twitter/canonical/hreflang.
  `og:image` **mutlak URL** olmalı (göreli verilirse sosyal ağlar görsel göstermez).
- `Nav.astro` — kaydırmaya duyarlı menü, TR/EN geçişi
- `Footer.astro`, `EserKart.astro` — ikisi de dil duyarlı
- `EserSema.astro` — JSON-LD (VisualArtwork + Offer + BreadcrumbList).
  Fiyat yalnızca gerçek sayıysa `Offer`'a yazılır; galeri notu gibi metinler yazılmaz.

### Yapı kararları

- **Büyüteç** yalnızca `(hover: hover) and (pointer: fine)` olan cihazlarda
  çalışır. Ekran genişliğine göre değil — dokunmatik tablet ile dar penceredeki
  fareli kullanıcı ayırt edilebilsin diye.
- **Ana sayfada seçili eserler**: rastgele 6, en fazla 1 satılmış.
- **İlgili eserler**: satıştakiler önce; kategori 3'e yetmezse diğerlerinden tamamlanır.
- **Filtre butonları** Tailwind sınıfı değiştirilerek değil, `data-active`
  özniteliğiyle yönetilir (`global.css` içinde stillenir) — hover çakışmasını önler.
- İstemci tarafı etkileşim düz `<script>` ve `data-*` öznitelikleriyle;
  JS çerçevesi yok.

## Yayın

GitHub Pages + Actions. `main` dalına push → otomatik yayın (2–3 dk).
Alan adı `ilknurgurcan.com`, DNS Cloudflare'de.

**Günlük yeniden derleme:** `.github/workflows/deploy.yml` içinde
`schedule: cron: '20 21 * * *'` (= 00:20 Türkiye saati). Sergi durumu derleme
anında hesaplandığı için gereklidir; bu olmadan tarih sınırı geçtiğinde site
eski durumda kalır. Depoyu değiştirmez, yalnızca yeniden derler.
*GitHub, 60 gün hiç hareket görmeyen depolarda zamanlanmış iş akışlarını
devre dışı bırakır; öyle olursa Actions sekmesinden yeniden etkinleştirin.*

- `astro.config.mjs` içinde `site` **doğru olmalı**; sitemap ve mutlak URL'ler
  buna dayanır. `base` ayarı yok (site kök dizinde).
- Eser adı değişirse slug da değişir; eski adres için `redirects` bölümüne
  giriş eklenmeli.
- `public/googlec519ece89d05b7c4.html` **silinmemeli** — Search Console doğrulaması.
- `*.xlsx` dosyaları `.gitignore`'da; kaynak Excel depoya girmez.

## Belgeler

- `README.md` — projeye genel bakış
- `ICERIK-GUNCELLEME.md` — içerik güncelleme rehberi (kod bilmeyenler için)
- `ROADMAP.md` — yapılanlar ve bekleyenler
- `%OneDrive%/Documents/İlknur/WebSitesi/Yapılacaklar-WebSitesi.xlsx` —
  madde madde iş listesi ve gerekçeler
