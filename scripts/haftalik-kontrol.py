# -*- coding: utf-8 -*-
"""
Haftalık kaynak kontrolü.

Üç iş yapar:

  1. Excel dosyalarında değişiklik olmuş mu diye bakar. Olmuşsa neyin
     değiştiğini eser eser özetler ve mantık kontrollerinden geçirir.
  2. Eksik eser fotoğraflarını OneDrive'daki 'Resimler' klasöründe arar;
     tek eşleşme varsa public/images'a otomatik kopyalar (bkz. aşağı).
  3. Fiyatı uzun süredir (varsayılan 90 gün) değişmemiş, satıştaki
     eserleri listeler.

Kullanım (proje kökünden):

    python scripts/haftalik-kontrol.py             # yalnızca bakar, hiçbir şeyi değiştirmez
    python scripts/haftalik-kontrol.py --yayinla   # kontrollerden geçerse derler ve yayına alır

DEĞİŞİKLİK YAPMAZ: --yayinla verilmediğinde üretilen src/data/*.ts dosyaları
geri alınır, çalışma dizini betik çalışmadan önceki hâline döner. Yayına
alma ayrı ve bilinçli bir adımdır; Excel'de yapılmış bir hatanın kimse
bakmadan siteye çıkmasını istemiyoruz (Ağustos 2026'da Excel'deki çift
'Durum' sütunu yüzünden 21 satılmış eser satıştaymış gibi üretilmişti).

BUNUN TEK İSTİSNASI eksik fotoğraf kopyalama adımıdır: OneDrive'da bulunup
public/images'a kopyalanan bir görsel, --yayinla verilmese bile çalışma
dizininde kalır (geri alınmaz). Excel verisinin aksine görsel dosyası
yeniden üretilebilir bir çıktı değil; bir daha aratmamak için yerinde
bırakılıyor. Commit'lenmesi yine yalnızca --yayinla ile olur.

Çıkış kodları:
    0  değişiklik yok
   10  değişiklik var, kontroller geçti — onay bekliyor
   20  değişiklik var ama mantık kontrolü takıldı
    1  hata

SERGİ DURUMU ARTIK BURADA DEĞİL. Yaklaşan / devam eden / geçmiş ayrımı Astro
derleme anında hesaplanıyor (src/utils/sergiler.ts) ve GitHub Actions her gün
siteyi yeniden derliyor. Dolayısıyla takvimin ilerlemesi üretilen dosyayı
değiştirmiyor; bu betik yalnızca Excel'de gerçekten değişen veriye bakıyor.
(Eskiden 15 numaralı bir çıkış kodu vardı: "değişikliğin tek sebebi takvim".
Artık öyle bir durum oluşmuyor, kod kaldırıldı.)
"""
import argparse
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from kaynak import excel_yolu, resimler_klasoru   # aynı klasördeki yardımcı

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

KOK = Path(__file__).resolve().parent.parent
VERI = ["src/data/eserler.ts", "src/data/sergiler.ts"]

# Fiyatı bu kadar gündür değişmemiş eserler için uyar
ESKIME_GUN = 90

# Çıkış kodları
YOK, VAR, TAKILDI, HATA = 0, 10, 20, 1

# Türkiye yıl boyu UTC+3 (yaz saati yok). Durumu yalnızca rapor satırlarında
# göstermek için kullanılıyor; karşılaştırmaya girmiyor.
TURKIYE = timezone(timedelta(hours=3))


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------

def git(*args: str, kontrol: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=KOK, capture_output=True,
                       encoding="utf-8", errors="replace")
    if kontrol and r.returncode != 0:
        sys.exit(f"HATA: git {' '.join(args)}\n{r.stderr.strip()}")
    return r.stdout


def baslik(metin: str) -> None:
    print()
    print(metin)
    print("-" * len(metin))


def eserleri_coz(kaynak: str) -> dict[str, dict]:
    """
    Üretilmiş eserler.ts içindeki her satırdan slug, fiyat, durum ve başlığı
    çıkarır. Dosyayı betik üretiyor, biçimi sabit: her eser tek satır.
    """
    sonuc: dict[str, dict] = {}
    for satir in kaynak.splitlines():
        s = satir.strip()
        if not s.startswith("{ slug:"):
            continue

        def alan(ad: str) -> str | None:
            m = re.search(rf"\b{ad}:\s*('(?:[^']*)'|\"(?:[^\"]*)\"|[^,}}]+)", s)
            return m.group(1).strip() if m else None

        slug = alan("slug")
        if not slug:
            continue
        slug = slug.strip("'\"")

        ham = alan("fiyat")
        if ham is None:
            fiyat: int | str = ""
        elif ham[:1] in "'\"":
            fiyat = ham.strip("'\"")            # galeri notu gibi metin
        else:
            try:
                fiyat = int(ham)
            except ValueError:
                fiyat = ham

        sonuc[slug] = {
            "fiyat": fiyat,
            "durum": (alan("durum") or "").strip("'\""),
            "baslik": (alan("baslik") or slug).strip("'\""),
            "hero": "hero: true" in s,
            "secili": "secili: true" in s,
            "foto": (alan("ana_fotograf") or "").strip("'\""),
        }
    return sonuc


# Karşılaştırılan sergi alanları. 'durum' burada YOK: o tarihe bağlı, dosyada
# yazmıyor ve yalnızca rapor satırlarında gösteriliyor.
SERGI_ALANLARI = (("tur", "tür"), ("mekan", "mekan"), ("sehir", "şehir"),
                  ("tarih", "tarih"), ("baslangic", "başlangıç"),
                  ("bitis", "bitiş"), ("not", "not"))


def sergileri_coz(kaynak: str) -> dict[str, dict]:
    """
    Üretilmiş sergiler.ts'i okur. Sergilerin slug'ı yok, anahtar olarak başlık
    kullanılıyor: başlık değişirse fark 'çıkarıldı + yeni' olarak görünür.
    Yanıltıcı değil, sadece ayrıntısız.

    AYNI BAŞLIK BİRDEN FAZLA KEZ GEÇEBİLİR — "Kişisel Sergi" üç ayrı yıla
    (2009, 2012, 2013) ait. Düz başlık anahtarı bunları tek kayda çökertiyordu;
    12 serginin 10'u görünüyor, üçünden ikisinde olacak değişiklik haftalık
    kontrolden sessizce kaçıyordu. Tekrarlayan başlıklara Excel satır sırasına
    göre '#1', '#2' eki veriliyor.

    Ek olarak YIL anahtara KATILMIYOR: katılsaydı bir yıl hatası 'çıkarıldı +
    yeni' gibi görünür, sergi_kontrolleri() içindeki yıl kayması kontrolü hiç
    çalışmazdı. Sıra numarası, kontrol etmek istediğimiz alandan bağımsız.

    Dosya tek bir 'sergiler' dizisi içeriyor ve tarihten bağımsız; durum
    buradan okunmuyor, 'baslangic'/'bitis' alanlarından hesaplanıyor.
    """
    ham: list[tuple[str, dict]] = []
    for satir in kaynak.splitlines():
        s = satir.strip()
        if not s.startswith("{ baslik:"):
            continue

        def alan(ad: str) -> str:
            m = re.search(rf"\b{ad}:\s*('(?:[^']*)'|\"(?:[^\"]*)\")", s)
            return m.group(1).strip("'\"") if m else ""

        b = alan("baslik")
        if not b:
            continue
        kayit = {ad: alan(ad) for ad, _ in SERGI_ALANLARI}
        kayit["baslik"] = b
        kayit["yil"] = alan("yil")
        kayit["durum"] = sergi_durumu(kayit["baslangic"], kayit["bitis"])
        ham.append((b, kayit))

    adet = Counter(b for b, _ in ham)
    gorulen: dict[str, int] = {}
    sonuc: dict[str, dict] = {}
    for b, kayit in ham:
        if adet[b] > 1:
            gorulen[b] = gorulen.get(b, 0) + 1
            anahtar = f"{b} #{gorulen[b]}"
        else:
            anahtar = b
        sonuc[anahtar] = kayit
    return sonuc


def etiket(anahtar: str, kayit: dict) -> str:
    """Rapor satırı için ad. '#2' gibi sıra numaralı anahtarlara yılı ekler —
    anahtarın kendisine eklenmiyor, çünkü yıl kontrol edilen alanlardan biri."""
    return f"{anahtar} ({kayit['yil']})" if "#" in anahtar and kayit.get("yil") else anahtar


def sergi_durumu(baslangic: str, bitis: str) -> str:
    """
    'yaklaşan' | 'devam ediyor' | 'geçmiş' — yalnızca rapor satırları için.

    Sitenin gösterdiği durum buradan gelmiyor; onu src/utils/sergiler.ts her
    derlemede hesaplıyor. Kurallar o dosyadakiyle aynı tutulmalı.
    """
    if not baslangic:
        return "geçmiş"
    bugun = f"{datetime.now(TURKIYE).date():%Y-%m-%d}"
    son = bitis or baslangic
    if bugun < baslangic:
        return "yaklaşan"
    if bugun <= son:
        return "devam ediyor"
    return "geçmiş"


def sergi_farki(onceki: dict[str, dict], simdiki: dict[str, dict]) -> list[str]:
    satirlar: list[str] = []
    for b in sorted(simdiki.keys() - onceki.keys()):
        e = simdiki[b]
        satirlar.append(f"  YENİ      {etiket(b, e)} ({e['durum']}) — {e['tarih']}")
    for b in sorted(onceki.keys() - simdiki.keys()):
        satirlar.append(f"  ÇIKARILDI {etiket(b, onceki[b])} — Excel'de silinmiş "
                        f"ya da 'Gizle' yapılmış olabilir")
    for b in sorted(onceki.keys() & simdiki.keys()):
        a, y = onceki[b], simdiki[b]
        for ad, baslik_metni in SERGI_ALANLARI:
            if a[ad] != y[ad]:
                satirlar.append(f"  {baslik_metni:9} {etiket(b, y)}: "
                                f"{a[ad] or '—'} → {y[ad] or '—'}")
    return satirlar


def gun_sayisi(iso: str) -> int | None:
    """'2026-12-04' -> ordinal gün. Boş ya da bozuksa None."""
    try:
        return datetime.strptime(iso, "%Y-%m-%d").date().toordinal()
    except ValueError:
        return None


def sergi_kontrolleri(onceki: dict[str, dict], simdiki: dict[str, dict]) -> list[str]:
    uyari: list[str] = []

    if onceki and len(simdiki) < len(onceki) * 0.8:
        uyari.append(f"Sergi sayısı {len(onceki)} → {len(simdiki)}. Beşte birden fazlası "
                     f"kaybolmuş; Excel'de satır silinmiş ya da toplu 'Gizle' yapılmış olabilir.")

    for b, e in sorted(simdiki.items()):
        if not e["tarih"]:
            uyari.append(f"{etiket(b, e)}: tarih alanı boş.")

        # Bitiş başlangıçtan önce olamaz. Gün/ay karışması ya da yıl hatası.
        bas, bit = gun_sayisi(e["baslangic"]), gun_sayisi(e["bitis"])
        if bas is not None and bit is not None and bit < bas:
            uyari.append(f"{etiket(b, e)}: bitiş tarihi ({e['bitis']}) başlangıçtan "
                         f"({e['baslangic']}) önce. Excel'de gün/ay ya da yıl yanlış "
                         f"girilmiş olabilir.")

    # Bir serginin tarihi yıl ölçeğinde kayıyorsa büyük ihtimalle yıl hatası.
    # Eskiden bu, durum listeleri arası 'geriye gidiş' olarak yakalanıyordu;
    # durum artık dosyada yazmadığı için doğrudan tarihe bakılıyor.
    for b in sorted(onceki.keys() & simdiki.keys()):
        for ad, baslik_metni in (("baslangic", "başlangıç"), ("bitis", "bitiş")):
            a, y = gun_sayisi(onceki[b][ad]), gun_sayisi(simdiki[b][ad])
            if a is not None and y is not None and abs(y - a) > 300:
                uyari.append(f"{etiket(b, simdiki[b])}: {baslik_metni} tarihi "
                             f"{onceki[b][ad]} → {simdiki[b][ad]}. Bir yıldan fazla "
                             f"kaymış; yıl yanlış girilmiş olabilir.")

    return uyari


def fiyat_yaz(v) -> str:
    return f"{v:,} TL".replace(",", ".") if isinstance(v, int) else f'"{v}"'


# --------------------------------------------------------------------------
# 1. Değişiklik tespiti
# --------------------------------------------------------------------------

def calisma_dizini_temiz_mi() -> None:
    kirli = git("status", "--porcelain", "--", *VERI).strip()
    if kirli:
        print("DURDURULDU: üretilen veri dosyalarında kaydedilmemiş değişiklik var.")
        print(kirli)
        print("\nBetik bu dosyaları üretip karşılaştırıyor; üzerine yazarsa")
        print("kaydedilmemiş bir şey kaybolabilir. Önce bunları commit'leyin ya da")
        print("'git checkout -- src/data/' ile geri alın.")
        sys.exit(HATA)


def uret() -> None:
    for betik in ("eserler-uret.py", "sergiler-uret.py"):
        r = subprocess.run([sys.executable, f"scripts/{betik}"], cwd=KOK,
                           capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            # Excel dosyası Excel'de açıkken kilitli olur ve openpyxl okuyamaz.
            # Ham traceback yerine ne yapılacağını söyle; bu görev haftada bir
            # kendiliğinden çalışıyor ve dosya açık unutulmuş olabilir.
            if "PermissionError" in r.stderr or "Permission denied" in r.stderr:
                hangi = "Eserler.xlsx" if "eserler" in betik else "Sergiler.xlsx"
                print(f"DURDURULDU: {hangi} şu anda açık görünüyor (dosya kilitli).")
                print("Excel'de açıksa kaydedip kapatın, sonra kontrolü tekrar")
                print("çalıştırın. Hiçbir şey değiştirilmedi.")
                sys.exit(HATA)
            print(f"HATA: scripts/{betik} çalışmadı.\n{r.stdout}\n{r.stderr}")
            sys.exit(HATA)


def degisen_dosyalar() -> list[str]:
    return [s for s in git("diff", "--name-only", "--", *VERI).split() if s]


def eser_farki(onceki: dict[str, dict], simdiki: dict[str, dict]) -> list[str]:
    satirlar: list[str] = []

    for slug in simdiki.keys() - onceki.keys():
        satirlar.append(f"  YENİ      {simdiki[slug]['baslik']} — {fiyat_yaz(simdiki[slug]['fiyat'])}")
    for slug in onceki.keys() - simdiki.keys():
        satirlar.append(f"  ÇIKARILDI {onceki[slug]['baslik']}")

    for slug in sorted(onceki.keys() & simdiki.keys()):
        a, b = onceki[slug], simdiki[slug]
        for ad, etiket in (("fiyat", "fiyat"), ("durum", "durum"),
                           ("baslik", "ad"), ("hero", "hero"), ("secili", "seçili")):
            if a[ad] != b[ad]:
                eski = fiyat_yaz(a[ad]) if ad == "fiyat" else a[ad]
                yeni = fiyat_yaz(b[ad]) if ad == "fiyat" else b[ad]
                satirlar.append(f"  {etiket:9} {b['baslik']}: {eski} → {yeni}")
    return satirlar


# --------------------------------------------------------------------------
# 2. Mantık kontrolleri
# --------------------------------------------------------------------------

def eksik_fotolari_tamamla(simdiki: dict[str, dict]) -> tuple[list[str], list[str], list[str]]:
    """
    ana_fotograf alanı public/images altında karşılığı olmayan eserler için
    OneDrive'daki 'Resimler' klasöründe (tarihli alt klasörler dahil) aynı
    adlı dosyayı arar. Tam olarak bir eşleşme varsa public/images'a kopyalar.

    Bulunamayan ya da birden fazla eşleşen dosyalar kopyalanmaz; kontroller()
    bunları hâlâ eksik olarak yakalayıp yayınlamayı durdurur. Buradaki notlar
    sebebi netleştirir (klasör yok / eşleşme yok / belirsiz).

    Döner: (kopyalanan satırları, git'e eklenecek göreli yollar, ek notlar)
    """
    eksikler = [(e["baslik"], e["foto"]) for e in simdiki.values()
                if e.get("foto") and not (KOK / "public" / e["foto"].lstrip("/")).exists()]
    if not eksikler:
        return [], [], []

    klasor = resimler_klasoru()
    if klasor is None:
        return [], [], ["OneDrive'daki 'Resimler' klasörü bulunamadı; eksik fotoğraflar "
                        "otomatik aranamadı."]

    kopyalanan: list[str] = []
    yollar: list[str] = []
    notlar: list[str] = []

    for baslik_metni, foto in eksikler:
        dosya_adi = Path(foto).name
        adaylar = sorted(p for p in klasor.rglob(dosya_adi) if p.is_file())
        if not adaylar:
            continue                    # kontroller() genel uyarıyı basacak
        if len(adaylar) > 1:
            notlar.append(f"{baslik_metni}: '{dosya_adi}' Resimler klasöründe birden fazla "
                          f"yerde bulundu, hangisi doğru olduğu belirsiz olduğu için "
                          f"kopyalanmadı.")
            continue

        hedef = KOK / "public" / foto.lstrip("/")
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(adaylar[0].read_bytes())
        kopyalanan.append(f"  {baslik_metni}: {dosya_adi} → public/images/  "
                          f"(kaynak: {adaylar[0]})")
        yollar.append(str(hedef.relative_to(KOK)))

    return kopyalanan, yollar, notlar


def kontroller(onceki: dict[str, dict], simdiki: dict[str, dict]) -> list[str]:
    """
    Şüpheli görünen değişiklikleri döndürür. Boş liste = her şey olağan.
    Amaç hata yakalamak değil, 'bu kadarı elle yapılmış olamaz' demek.
    """
    uyari: list[str] = []

    if onceki and len(simdiki) < len(onceki) * 0.8:
        uyari.append(f"Eser sayısı {len(onceki)} → {len(simdiki)}. "
                     f"Beşte birden fazlası kaybolmuş; Excel'de satır silinmiş olabilir.")

    donen = [simdiki[s]["baslik"] for s in onceki.keys() & simdiki.keys()
             if onceki[s]["durum"] == "satildi" and simdiki[s]["durum"] == "satilabilir"]
    if len(donen) > 3:
        uyari.append(f"{len(donen)} eser 'satıldı'dan 'satılabilir'e döndü: "
                     f"{', '.join(donen[:5])}{'…' if len(donen) > 5 else ''}. "
                     f"Ağustos 2026'daki 'Durum' sütunu hatası tam olarak böyle görünmüştü.")

    for s in sorted(onceki.keys() & simdiki.keys()):
        a, b = onceki[s]["fiyat"], simdiki[s]["fiyat"]
        if isinstance(a, int) and isinstance(b, int) and a > 0 and b > 0:
            if b > a * 3 or b < a / 3:
                uyari.append(f"{simdiki[s]['baslik']}: fiyat {fiyat_yaz(a)} → {fiyat_yaz(b)}. "
                             f"Üç kattan fazla değişmiş, basamak hatası olabilir.")

    if simdiki and not any(e["hero"] for e in simdiki.values()):
        uyari.append("Hiç hero eseri yok; ana sayfanın arka planı boş kalır.")
    if simdiki and not any(e["secili"] for e in simdiki.values()):
        uyari.append("Hiç seçili eser yok; ana sayfadaki seçili eserler bölümü boşalır.")

    for s, e in sorted(simdiki.items()):
        if not e["baslik"] or e["baslik"] == s:
            uyari.append(f"{s}: başlık boş görünüyor.")

    eksik_foto = [f"{e['baslik']} ({e['foto']})" for e in simdiki.values()
                  if e["foto"] and not (KOK / "public" / e["foto"].lstrip("/")).exists()]
    if eksik_foto:
        uyari.append(
            f"{len(eksik_foto)} eserin fotoğraf dosyası public/images altında yok: "
            f"{', '.join(eksik_foto[:5])}{'…' if len(eksik_foto) > 5 else ''}. "
            f"Fotoğrafı public/images/ klasörüne koymayı unutmuş olabilirsiniz."
        )

    return uyari


# --------------------------------------------------------------------------
# 2b. Excel dosya yapısı
# --------------------------------------------------------------------------

def excel_filtre_kontrolu() -> list[str]:
    """
    Kaynak Excel dosyalarında otomatik filtre aralığı TÜM veriyi kapsıyor mu?

    NEDEN VAR: 1 Aralık 2026'da Eserler.xlsx'te filtre aralığı A1:N46 idi;
    O (İngilizce İsim) ve P (Açıklama) sütunları ile 47'den sonraki satırlar
    dışarıda kalıyordu. Sayfa 'Resim Adı'na göre sıralanınca A-N birlikte
    taşındı, O-P yerinde kaldı: 45 eserin 43'ünde İngilizce isim ve açıklama
    başka esere kaydı. Hiçbir uyarı çıkmadı, fark edilmesi tesadüf oldu.

    Aralık iki şekilde eskiyebiliyor:
      - Excel'de sütun eklenir ve aralık genişletilmez
      - Betikle satır eklenir (openpyxl insert_rows filtre aralığını
        güncellemez) -- yukarıdaki olayın asıl sebebi buydu

    Bu kontrol veriye değil dosyanın biçimine bakıyor, ama sessiz veri
    bozulmasına yol açabildiği için yayınlamayı durduracak kadar önemli.
    """
    try:
        import openpyxl
    except ImportError:
        return ["openpyxl kurulu değil; Excel filtre aralığı kontrol edilemedi."]

    uyari: list[str] = []
    for dosya in ("Eserler.xlsx", "Sergiler.xlsx"):
        try:
            yol = excel_yolu(dosya, KOK)
            ws = openpyxl.load_workbook(yol, data_only=True).active
        except SystemExit:
            uyari.append(f"{dosya} bulunamadı; filtre aralığı kontrol edilemedi.")
            continue
        except PermissionError:
            uyari.append(f"{dosya} açık görünüyor; filtre aralığı kontrol edilemedi.")
            continue

        ref = ws.auto_filter.ref
        if not ref:
            continue                      # filtre hiç yok: sıralama riski de yok

        # Başlığı olan son sütun.
        sutun = max((c for c in range(1, ws.max_column + 1)
                     if ws.cell(row=1, column=c).value), default=1)

        # Veri bloğu: 2. satırdan başlayıp İLK TAMAMEN BOŞ SATIRDA biter.
        # "dolu son satır" demek yanlış olurdu: bu dosyaların altında, araya
        # boş satır bırakılmış "Kategori seçenekleri: ..." gibi açıklama
        # satırları var ve onlar filtreye girmemeli.
        satir = 1
        for r in range(2, ws.max_row + 1):
            if all(ws.cell(row=r, column=c).value in (None, "")
                   for c in range(1, sutun + 1)):
                break
            satir = r

        from openpyxl.utils import range_boundaries, get_column_letter
        _, _, son_sutun, son_satir = range_boundaries(ref)
        if son_sutun < sutun or (son_satir or 0) < satir:
            gerekli = f"A1:{get_column_letter(sutun)}{satir}"
            eksikler = []
            if son_sutun < sutun:
                eksikler.append(f"{get_column_letter(son_sutun + 1)}-"
                                f"{get_column_letter(sutun)} sütunları")
            if (son_satir or 0) < satir:
                eksikler.append(f"{(son_satir or 0) + 1}-{satir} satırları")
            uyari.append(
                f"{dosya}: otomatik filtre aralığı {ref}, olması gereken {gerekli}. "
                f"{' ve '.join(eksikler)} dışarıda kalıyor. Bu dosyada sıralama "
                f"yapılırsa dışarıdaki hücreler yerinde kalır ve satırlar birbirine "
                f"karışır (1 Aralık 2026'da tam olarak bu oldu). Düzeltilmeden "
                f"yayına alınmamalı."
            )
    return uyari


# --------------------------------------------------------------------------
# 3. Fiyatı eskimiş eserler
# --------------------------------------------------------------------------

def son_fiyat_degisimleri() -> tuple[dict[str, date], date]:
    """
    eserler.ts'in git geçmişini eskiden yeniye tarayıp her eserin fiyatının
    en son ne zaman değiştiğini bulur.

    Deponun başladığı tarihten öncesi bilinmiyor. O tarihten beri hiç
    değişmemiş fiyatlar için döndürülen tarih bir ALT SINIRDIR — fiyat
    gerçekte daha eski olabilir. İkinci dönüş değeri bu sınırı verir.
    """
    ham = git("log", "--follow", "--reverse", "--format=%H %ad",
              "--date=short", "--", "src/data/eserler.ts").strip()
    if not ham:
        return {}, date.today()

    kayitlar = [s.split(None, 1) for s in ham.splitlines() if s.strip()]
    son: dict[str, date] = {}
    onceki: dict[str, int | str] = {}
    ilk_tarih = datetime.strptime(kayitlar[0][1], "%Y-%m-%d").date()

    for sha, tarih_metni in kayitlar:
        tarih = datetime.strptime(tarih_metni, "%Y-%m-%d").date()
        try:
            icerik = git("show", f"{sha}:src/data/eserler.ts", kontrol=False)
        except SystemExit:
            continue
        if not icerik:
            continue
        for slug, e in eserleri_coz(icerik).items():
            if slug not in onceki or onceki[slug] != e["fiyat"]:
                son[slug] = tarih
                onceki[slug] = e["fiyat"]

    return son, ilk_tarih


def eskimis_fiyatlar(simdiki: dict[str, dict]) -> tuple[list[str], list[str]]:
    son, ilk_tarih = son_fiyat_degisimleri()
    bugun = date.today()
    esik = bugun - timedelta(days=ESKIME_GUN)

    eskiyen: list[tuple[int, str]] = []
    atlanan: list[str] = []

    for slug, e in simdiki.items():
        if e["durum"] != "satilabilir":
            continue
        if not isinstance(e["fiyat"], int) or e["fiyat"] <= 0:
            atlanan.append(e["baslik"])          # galeri notu vb., sayısal fiyat yok
            continue
        d = son.get(slug)
        if d is None or d > esik:
            continue
        gun = (bugun - d).days
        alt_sinir = " (en az)" if d == ilk_tarih else ""
        eskiyen.append((gun, f"  {gun:>4} gün{alt_sinir}  {e['baslik']} — {fiyat_yaz(e['fiyat'])}"))

    eskiyen.sort(reverse=True)
    return [s for _, s in eskiyen], sorted(atlanan)


# --------------------------------------------------------------------------
# Yayına alma
# --------------------------------------------------------------------------

def yayinla(ozet: list[str], ekstra_yollar: list[str] | None = None) -> None:
    # Not: eskiden burada 'SAHTE TARIHLE URETILDI' işareti aranıyordu.
    # Üretilen dosyaya artık tarih gömülmediği için (durum derleme anında
    # hesaplanıyor) önizleme amaçlı üretilmiş bir dosya diye bir şey yok.
    r = subprocess.run(["npm", "run", "build"], cwd=KOK, capture_output=True,
                       encoding="utf-8", errors="replace", shell=True)
    if r.returncode != 0:
        print("HATA: npm run build başarısız. Yayına alınmadı.")
        print(r.stdout[-2000:])
        sys.exit(HATA)
    print("  npm run build tamam.")

    git("add", "--", *VERI, *(ekstra_yollar or []))
    mesaj = ("content: Excel'den güncelleme\n\n"
             + "\n".join(s.strip() for s in ozet[:20])
             + "\n\nscripts/haftalik-kontrol.py --yayinla ile üretildi.\n")
    r = subprocess.run(["git", "commit", "-m", mesaj], cwd=KOK,
                       capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("HATA: commit yapılamadı.\n" + r.stderr)
        sys.exit(HATA)
    git("push", "origin", "main")
    print("  GitHub'a gönderildi. Site 2-3 dakika içinde güncellenir.")


# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Haftalık kaynak kontrolü")
    ap.add_argument("--yayinla", action="store_true",
                    help="kontrollerden geçerse derle, commit'le ve GitHub'a gönder")
    args = ap.parse_args()

    calisma_dizini_temiz_mi()

    onceki = eserleri_coz(git("show", "HEAD:src/data/eserler.ts"))
    onceki_s = sergileri_coz(git("show", "HEAD:src/data/sergiler.ts"))

    uret()
    degisen = degisen_dosyalar()
    simdiki = eserleri_coz((KOK / "src/data/eserler.ts").read_text(encoding="utf-8"))
    simdiki_s = sergileri_coz((KOK / "src/data/sergiler.ts").read_text(encoding="utf-8"))

    print(f"Haftalık kontrol — {date.today():%d.%m.%Y}")

    # --- Değişiklik ---
    kopya_yollari: list[str] = []
    if not degisen:
        baslik("1. Kaynak dosyalar")
        print("  Değişiklik yok. Site Excel ile uyumlu.")
        sonuc = YOK
        ozet: list[str] = []
        uyarilar: list[str] = []
    else:
        eser_ozet = eser_farki(onceki, simdiki)
        sergi_ozet = sergi_farki(onceki_s, simdiki_s)
        ozet = eser_ozet + sergi_ozet

        kopyalanan, kopya_yollari, foto_notlari = eksik_fotolari_tamamla(simdiki)
        uyarilar = (kontroller(onceki, simdiki) + sergi_kontrolleri(onceki_s, simdiki_s)
                   + foto_notlari)

        baslik("1. Kaynak dosyalar — DEĞİŞİKLİK VAR")
        print("  Değişen: " + ", ".join(degisen))
        if eser_ozet:
            print("\n  Eserler.xlsx:")
            for s in eser_ozet:
                print(s)
        if kopyalanan:
            print("\n  Fotoğraf otomatik tamamlandı (Resimler klasöründen bulundu):")
            for s in kopyalanan:
                print(s)
        if sergi_ozet:
            print("\n  Sergiler.xlsx:")
            for s in sergi_ozet:
                print(s)
        if not ozet:
            print("\n  Üretilen dosya değişti ama içerik farkı çıkarılamadı;")
            print("  'git diff src/data/' ile bakın.")

        baslik("2. Mantık kontrolleri")
        if uyarilar:
            for u in uyarilar:
                print(f"  TAKILDI  {u}")
            sonuc = TAKILDI
        else:
            print("  Tümü geçti.")
            sonuc = VAR

    # --- Excel dosya yapısı (değişiklik olsun olmasın her zaman) ---
    filtre_uyarilari = excel_filtre_kontrolu()
    if filtre_uyarilari:
        baslik("2b. Excel dosya yapısı")
        for u in filtre_uyarilari:
            print(f"  TAKILDI  {u}")
        uyarilar = uyarilar + filtre_uyarilari
        sonuc = TAKILDI

    # --- Fiyat eskimesi ---
    eskiyen, atlanan = eskimis_fiyatlar(simdiki)
    baslik(f"3. {ESKIME_GUN} gündür fiyatı değişmemiş, satıştaki eserler")
    if eskiyen:
        for s in eskiyen:
            print(s)
        print(f"\n  Toplam {len(eskiyen)} eser. '(en az)' işareti, deponun başladığı")
        print("  tarihten beri değişmediğini gösterir; fiyat daha da eski olabilir.")
    else:
        print("  Yok.")
    if atlanan:
        print(f"\n  Sayısal fiyatı olmadığı için bakılmayan {len(atlanan)} eser: "
              + ", ".join(atlanan[:6]) + ("…" if len(atlanan) > 6 else ""))

    # --- Sonuç ---
    baslik("Sonuç")
    if sonuc == YOK:
        print("  Yapılacak bir şey yok.")
    elif sonuc == TAKILDI:
        print("  Değişiklik var ama mantık kontrolleri takıldı.")
        print("  Yukarıdaki uyarıları inceleyip Excel'i düzeltin, sonra tekrar çalıştırın.")
    elif args.yayinla:
        print("  Kontroller geçti, yayına alınıyor...")
        yayinla(ozet, kopya_yollari)
        return sonuc
    else:
        print("  Değişiklik yayına HAZIR ama alınmadı.")
        print("  Onaylıyorsanız:  python scripts/haftalik-kontrol.py --yayinla")

    # Yayınlanmadıysa üretilen dosyaları geri al: çalışma dizini
    # betik çalışmadan önceki hâline dönsün.
    if degisen:
        git("checkout", "--", *VERI)
        print("\n  (Üretilen dosyalar geri alındı; çalışma dizinine dokunulmadı.)")
    return sonuc


if __name__ == "__main__":
    sys.exit(main())
