# -*- coding: utf-8 -*-
"""
Sergiler.xlsx dosyasından src/data/sergiler.ts üretir.

Kullanım (proje kökünden):
    python scripts/sergiler-uret.py

Excel dosyası OneDrive'da tutulur (yedeklensin diye):
    OneDrive/Documents/İlknur/WebSitesi/Sergiler.xlsx

Yerini scripts/kaynak.py çözer; eski konum (deponun bir üstü) da destekleniyor.

'Göster/Gizle' sütunu 'Gizle' olan sergiler siteye çıkmaz; yalnızca sayılır
ve sayfada "çok sayıda karma sergi" ifadesiyle temsil edilir.

ÜRETİLEN DOSYA TARİHTEN BAĞIMSIZDIR. Her kayda 'baslangic' ve 'bitis' ISO
tarihleri yazılır; yaklaşan / devam eden / geçmiş ayrımını src/utils/sergiler.ts
her Astro derlemesinde yeniden hesaplar.

Önceden durum burada hesaplanıp dosyaya gömülüyordu. Sorun şuydu: site statik
olduğu için durumun değişmesi bir yayın gerektiriyordu, yayını tetikleyen tek
şey ise pazartesi haftalık kontrolüydü. Sergi Cuma başlarsa site üç gün
"Yaklaşan" diyordu. Artık GitHub Actions her gün yeniden derliyor ve kimsenin
bilgisayarı açık olmak zorunda değil.
"""
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from kaynak import excel_yolu   # aynı klasördeki yardımcı

# Windows konsolu varsayılan olarak cp1254 kullanır; Türkçe olmayan
# karakterlerde (→ gibi) çökmemesi için çıktıyı UTF-8'e sabitle.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

try:
    import openpyxl
except ImportError:
    sys.exit("openpyxl kurulu değil.  Kurulum:  pip install openpyxl")

KOK   = Path(__file__).resolve().parent.parent
XLSX  = excel_yolu("Sergiler.xlsx", KOK)
CIKTI = KOK / "src" / "data" / "sergiler.ts"

AY_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
AY_EN = ["January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"]

TUR_EN = {
    "Kişisel": "Solo Exhibition", "Karma": "Group Exhibition",
    "Fuar": "Art Fair", "Festival": "Festival", "Çalıştay": "Workshop",
}

# Sergi ve mekân adlarının İngilizce karşılıkları.
# Listede olmayan bir ad Türkçe hâliyle bırakılır.
AD_EN = {
    "Yılbaşı Sergisi": "New Year Exhibition",
    "İlknur Gürcan Kişisel Sergisi": "İlknur Gürcan Solo Exhibition",
    "12. Art Ankara Çağdaş Sanatlar Fuarı": "12th Art Ankara Contemporary Art Fair",
    "2. Art Ankara Çağdaş Sanatlar Fuarı": "2nd Art Ankara Contemporary Art Fair",
    "2. Uluslararası Bilkent Sanat Festivali": "2nd International Bilkent Art Festival",
    "7. Knidos'un Sır'ı Sanat Çalıştayı": '7th "Secret of Knidos" Art Workshop',
    "RC Sanat Galerisi — Bilkent Sanat Sokağı Açılış":
        "RC Art Gallery — Bilkent Art Street Opening",
    "Kişisel Sergi": "Solo Exhibition",
    "Sardunya Resim Atölyesi Açılış Sergisi": "Sardunya Painting Studio Opening Exhibition",
    "Bilkent 1. Sanat Buluşması": "Bilkent 1st Art Gathering",
}

MEKAN_EN = {
    "Sava Sanat Galerisi": "Sava Art Gallery",
    "ATO - Congresium Kongre ve Sergi Merkezi": "ATO Congresium",
    "RC Sanat Galerisi": "RC Art Gallery",
    "Atilla Sav Sanat Galerisi": "Atilla Sav Art Gallery",
    "Ankara Tenis Kulübü": "Ankara Tennis Club",
    "Sardunya Resim Atölyesi": "Sardunya Painting Studio",
    "Bilkent Sanat Sokağı": "Bilkent Art Street",
    # İngilizcede de aynı kalanlar (uyarı listesinden düşsün diye açıkça yazıldı)
    "Bilkent": "Bilkent",
    "UKKSA": "UKKSA",
}

NOT_EN = {
    "Mansiyon Ödülü": "Honourable Mention",
    "Açılış: 4 Aralık Cuma, 18.00 · Yıldızevler Mah. 724. Cadde 1/A, Çankaya · 0532 793 00 17":
        "Opening: Friday 4 December, 18.00 · Yıldızevler Mah. 724. Cadde 1/A, Çankaya · "
        "+90 532 793 00 17",
}

# Türkiye 2016'dan beri yıl boyu UTC+3; yaz saati uygulaması yok. Sabit ofset
# kullanmak zoneinfo/tzdata bağımlılığından kurtarıyor ve sonuç aynı.
TURKIYE = timezone(timedelta(hours=3))


def q(s: str) -> str:
    """TS string literal: kesme işareti varsa çift tırnak."""
    if '"' in s:
        return "'" + s.replace("'", "\\'") + "'"
    return f'"{s}"' if "'" in s else f"'{s}'"


def tarih_coz(deger, satir, alan):
    """'01.12.2026' veya 2018 -> (gun, ay, yil). Gün/ay yoksa None döner."""
    if deger is None:
        return None
    if isinstance(deger, datetime):
        return deger.day, deger.month, deger.year
    # Excel tarihi seri sayı olarak saklamış olabilir (hücre biçimi 'Genel' ise)
    if isinstance(deger, (int, float)) and 20000 < deger < 80000:
        d = datetime(1899, 12, 30) + timedelta(days=int(deger))
        print(f"  NOT: satır {satir}, {alan} seri sayı olarak saklanmış "
              f"({int(deger)}) → {d:%d.%m.%Y}. Hücre biçimi tarih yapılabilir.")
        return d.day, d.month, d.year
    s = str(deger).strip()
    if re.fullmatch(r"\d{4}", s):
        return None, None, int(s)
    m = re.fullmatch(r"(\d{1,3})\.(\d{1,2})\.(\d{4})", s)
    if not m:
        print(f"  UYARI: satır {satir}, {alan} okunamadı: {deger!r}")
        return None
    gun, ay, yil = m.groups()
    # Gün alanı üç haneliyse hangi günün kastedildiği belirsizdir
    # ('011' -> 1 mi 11 mi?). Tahmin etmek yerine durdur: yanlış tarih
    # siteye çıkarsa fark edilmesi zor olur.
    if len(gun) > 2:
        sys.exit(f"HATA: Sergiler.xlsx satır {satir}, {alan} = {s!r}\n"
                 f"       Gün alanı üç haneli. Hangi gün kastedildiği belirsiz.\n"
                 f"       Excel'de düzeltip betiği yeniden çalıştırın.")
    if not (1 <= int(gun) <= 31 and 1 <= int(ay) <= 12):
        sys.exit(f"HATA: Sergiler.xlsx satır {satir}, {alan} = {s!r} — geçersiz tarih.")
    return int(gun), int(ay), int(yil)


def tam_tarih(bas, bit, dil):
    """(1,12,2026) ve (31,12,2026) -> '1 Aralık — 31 Aralık 2026'"""
    aylar = AY_TR if dil == "tr" else AY_EN
    if not bas:
        return ""
    if not bas[0]:                          # yalnızca yıl
        return str(bas[2])
    bd, ba, by = bas
    if not bit or not bit[0]:
        return f"{bd} {aylar[ba-1]} {by}"
    ed, ea, ey = bit
    ayrac = " — "
    if by == ey:
        return f"{bd} {aylar[ba-1]}{ayrac}{ed} {aylar[ea-1]} {by}"
    return f"{bd} {aylar[ba-1]} {by}{ayrac}{ed} {aylar[ea-1]} {ey}"


def iso(t) -> str:
    """(4, 12, 2026) -> '2026-12-04'. Gün/ay yoksa boş döner (eski kayıtlar)."""
    if not t or not t[0]:
        return ""
    return f"{t[2]:04d}-{t[1]:02d}-{t[0]:02d}"


def bugun_turkiye() -> date:
    """
    Türkiye'deki bugün.

    SERGI_BUGUN ortam değişkeni verilirse (YYYY-AA-GG) onu kullanır — aşağıdaki
    rapor satırlarını test edebilmek için. Üretilen dosyanın içeriğini
    ETKİLEMEZ; durum artık Astro derleme anında hesaplanıyor
    (src/utils/sergiler.ts).
    """
    s = os.environ.get("SERGI_BUGUN", "").strip()
    if not s:
        return datetime.now(TURKIYE).date()
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        sys.exit(f"HATA: SERGI_BUGUN geçersiz: {s!r}. Biçim: YYYY-AA-GG")


def sergi_durumu(bas, bit) -> str:
    """
    'yaklasan' | 'devam' | 'gecmis' — YALNIZCA bu betiğin konsol raporu ve
    Excel'deki 'Durum' sütunuyla uyuşmazlık uyarısı için.

    Sitenin kullandığı durum buradan GELMİYOR. Üretilen sergiler.ts tarihten
    bağımsızdır; durumu src/utils/sergiler.ts her derlemede yeniden hesaplar.
    Böylece GitHub Actions'taki günlük derleme, kimsenin bilgisayarı açık
    olmasa da sergi durumunu güncel tutuyor.

    Kurallar (TS tarafındaki sergiDurumu() ile aynı):
      - Yalnızca yıl yazılmışsa (2018, eski kayıtların tamamı) → geçmiş
      - Bitiş boşsa tek günlük sayılır, bitiş = başlangıç
    """
    if not bas or not bas[0]:
        return "gecmis"
    baslangic = date(bas[2], bas[1], bas[0])
    bitis = date(bit[2], bit[1], bit[0]) if (bit and bit[0]) else baslangic
    bugun = bugun_turkiye()
    if bugun < baslangic:
        return "yaklasan"
    if bugun <= bitis:
        return "devam"
    return "gecmis"


def donem(bas, dil):
    aylar = AY_TR if dil == "tr" else AY_EN
    if not bas:
        return ""
    if not bas[0]:
        return str(bas[2])
    return f"{aylar[bas[1]-1]} {bas[2]}"


def main() -> int:
    if not XLSX.exists():
        sys.exit(f"Excel bulunamadı: {XLSX}")

    ws = openpyxl.load_workbook(XLSX).active
    sut = {}
    for c in range(1, ws.max_column + 1):
        ad = ws.cell(row=1, column=c).value
        if ad and str(ad).strip() not in sut:
            sut[str(ad).strip()] = c

    oku = lambda r, ad: (ws.cell(row=r, column=sut[ad]).value if ad in sut else None)

    # Tek liste, Excel satır sırasında. Yaklaşan/devam/geçmiş ayrımını ve
    # sıralamayı TS tarafı yapıyor; burada yapılsa dosya tarihe bağlı olurdu.
    kayitlar: list[dict] = []
    sayim = {"yaklasan": 0, "devam": 0, "gecmis": 0}
    gizli = {}
    uyusmayan = []          # Excel'deki 'Durum' ile hesaplanan durum farklıysa

    for r in range(2, ws.max_row + 1):
        baslik = oku(r, "Sergi Adı")
        if not baslik:
            continue
        baslik = str(baslik).strip()

        if str(oku(r, "Göster/Gizle") or "").strip().lower().startswith("gizle"):
            tur = str(oku(r, "Tür") or "").strip()
            gizli[tur] = gizli.get(tur, 0) + 1
            continue

        bas = tarih_coz(oku(r, "Başlangıç Tarihi"), r, "Başlangıç Tarihi")
        bit = tarih_coz(oku(r, "Bitiş Tarihi"), r, "Bitiş Tarihi")
        tur = str(oku(r, "Tür") or "").strip()
        mekan = str(oku(r, "Mekan") or "").strip()
        sehir = str(oku(r, "Şehir") or "").strip()
        notu = str(oku(r, "Notlar") or "").strip()

        # Görüntülenecek yıl: "2011–12" gibi aralıklar için Dönem sütunu
        kisaDonem = str(oku(r, "Dönem (kısa)") or "").strip()
        yil = kisaDonem if re.fullmatch(r"\d{4}(–\d{2,4})?", kisaDonem) else str(bas[2] if bas else "")

        kayit = {
            "baslik": baslik,
            "baslik_en": AD_EN.get(baslik, baslik),
            "tur": tur,
            "tur_en": TUR_EN.get(tur, tur),
            "mekan": mekan,
            "mekan_en": MEKAN_EN.get(mekan, mekan),
            "sehir": sehir,
            "tarih": tam_tarih(bas, bit, "tr"),
            "tarih_en": tam_tarih(bas, bit, "en"),
            "donem": donem(bas, "tr"),
            "donem_en": donem(bas, "en"),
            "yil": yil,
            # Durumun tek kaynağı bu iki alan. Boşsa (eski, yalnızca yıllı
            # kayıtlar) TS tarafı geçmiş sayar.
            "baslangic": iso(bas),
            "bitis": iso(bit),
            "not": notu,
            "not_en": NOT_EN.get(notu, notu),
        }
        kayitlar.append(kayit)

        durum = sergi_durumu(bas, bit)
        sayim[durum] += 1

        # Excel'deki 'Durum' sütunu artık kullanılmıyor ama sessizce
        # eskimesin diye uyuşmazlık bildiriliyor.
        yazili = str(oku(r, "Durum") or "").strip().lower()
        beklenen = {"yaklasan": "yaklaş", "devam": "devam", "gecmis": "geçmiş"}[durum]
        if yazili and not yazili.startswith(beklenen):
            uyusmayan.append((baslik, str(oku(r, "Durum")).strip(), durum))

    def blok(ad, liste):
        satirlar = []
        for s in liste:
            alanlar = ", ".join(
                f"{k}: {q(v)}" for k, v in s.items() if v
            )
            satirlar.append(f"  {{ {alanlar} }},")
        return f"export const {ad}: Sergi[] = [\n" + "\n".join(satirlar) + "\n];\n"

    toplamGizli = sum(gizli.values())

    icerik = f"""export interface Sergi {{
  baslik: string;
  baslik_en: string;
  tur: string;
  tur_en: string;
  mekan?: string;
  mekan_en?: string;
  sehir?: string;
  tarih: string;      // "4 Aralık — 31 Aralık 2026"
  tarih_en: string;
  donem: string;      // "Aralık 2026"
  donem_en: string;
  yil: string;        // "2018" veya "2011–12"
  baslangic?: string; // "2026-12-04" — durumun tek kaynağı
  bitis?: string;     // "2026-12-31"
  not?: string;
  not_en?: string;
}}

// ---------------------------------------------------------------------------
// BU DOSYA OTOMATİK ÜRETİLİR — elle düzenlemeyin.
// Kaynak: Sergiler.xlsx    Üretim: python scripts/sergiler-uret.py
// ---------------------------------------------------------------------------
//
// Bu dosya TARİHTEN BAĞIMSIZDIR: hangi gün üretilirse aynı çıkar. Yaklaşan /
// devam eden / geçmiş ayrımını src/utils/sergiler.ts her DERLEMEDE yeniden
// hesaplıyor. Sayfalar durumu oradan alır, buradan değil.
//
// Kayıtlar Excel satır sırasındadır; sıralamayı da TS tarafı yapar.

{blok("sergiler", kayitlar)}
/** Listeye alınmayan ('Gizle' işaretli) sergi sayısı. */
export const gizliSergiSayisi = {toplamGizli};

/**
 * 'Gizle' işaretli sergilerin türe göre sayısı. Listede görünmezler ama
 * sayılırlar: Hakkında sayfasındaki "N karma" gibi toplamlar bunu da katar.
 */
export const gizliTurSayilari: Record<string, number> = {json.dumps(dict(sorted(gizli.items())), ensure_ascii=False)};
"""
    CIKTI.write_text(icerik, encoding="utf-8")

    print(f"{CIKTI.relative_to(KOK)} yazıldı — {len(kayitlar)} sergi, tarihten bağımsız.")
    print(f"  Gizlenen : {toplamGizli}  {gizli if gizli else ''}")
    print(f"\n  {bugun_turkiye():%d.%m.%Y} (Türkiye) itibarıyla site şöyle görünür:")
    print(f"    Devam eden: {sayim['devam']}")
    print(f"    Yaklaşan  : {sayim['yaklasan']}")
    print(f"    Geçmiş    : {sayim['gecmis']}")
    print("  (Bu yalnızca bilgi; dosyaya yazılmıyor. Durum her derlemede yeniden")
    print("   hesaplanır, GitHub Actions günlük derliyor.)")

    if uyusmayan:
        print(f"  NOT: Excel'deki 'Durum' sütunu {len(uyusmayan)} satırda hesaplananla "
              f"uyuşmuyor. Sütun artık okunmuyor, site tarihe göre çalışıyor; "
              f"isterseniz Excel'i düzeltebilirsiniz:")
        for ad, yazan, hesaplanan in uyusmayan:
            print(f"       {ad}: Excel'de '{yazan}', hesaplanan '{hesaplanan}'")

    # İngilizce karşılığı bulunamayanlar Türkçe kalır; sessizce geçmesin
    cevrilmemis = sorted({s["baslik"] for s in kayitlar if s["baslik"] not in AD_EN})
    cevrilmemisMekan = sorted({s["mekan"] for s in kayitlar
                               if s["mekan"] and s["mekan"] not in MEKAN_EN})
    cevrilmemisNot = sorted({s["not"] for s in kayitlar
                             if s["not"] and s["not"] not in NOT_EN})
    if cevrilmemis:
        print(f"  UYARI: İngilizce adı olmayan sergi ({len(cevrilmemis)}): {cevrilmemis}")
        print("         Betikteki AD_EN sözlüğüne eklenmeli; şimdilik Türkçe görünecek.")
    if cevrilmemisMekan:
        print(f"  UYARI: İngilizce adı olmayan mekân ({len(cevrilmemisMekan)}): {cevrilmemisMekan}")
    if cevrilmemisNot:
        print(f"  UYARI: İngilizce karşılığı olmayan not ({len(cevrilmemisNot)}):")
        for n in cevrilmemisNot:
            print(f"         {n!r}")
        print("         Betikteki NOT_EN sözlüğüne eklenmeli; şimdilik İngilizce")
        print("         sayfada Türkçe görünecek.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
