import { sergiler, gizliTurSayilari, type Sergi } from '../data/sergiler';

/**
 * Sergi durumunu DERLEME ANINDA hesaplar ve sayfaların kullandığı üç listeyi
 * üretir. Sayfalar durumu buradan alır, src/data/sergiler.ts'ten değil.
 *
 * Neden burada: site statik. Durum üretim betiğinde hesaplanıp veri dosyasına
 * gömülürse, durumun değişmesi için birinin Excel'i okuyup yeniden üretmesi ve
 * yayına alması gerekir. Bu işi tek tetikleyen pazartesi haftalık kontrolüydü;
 * dolayısıyla Cuma başlayan bir sergi, açılış gecesi ve ilk hafta sonu boyunca
 * sitede "Yaklaşan" görünüyordu (Aralık 2026 Yılbaşı Sergisi'nde fark edildi).
 *
 * Durum artık yalnızca tarihlere bakıyor; tarihler veri dosyasında duruyor.
 * Böylece her derleme durumu kendiliğinden tazeler ve GitHub Actions'taki
 * günlük derleme (.github/workflows/deploy.yml) bunu kimsenin bilgisayarı açık
 * olmadan yapar.
 */

export type Durum = 'yaklasan' | 'devam' | 'gecmis';
export type SergiDurumlu = Sergi & { durum: Durum };

/**
 * Takvim Türkiye'ye göre. Derlemenin nerede yapıldığı önemli olmamalı:
 * GitHub Actions UTC'de, Burak'ın bilgisayarı ise zaman zaman ABD saat
 * diliminde çalışıyor. İkisinde de "bugün" Ankara'daki bugün olmalı, yoksa
 * sergi bir gün erken ya da geç açılmış görünür.
 */
const BICIM = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Europe/Istanbul',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
});

/** Türkiye'deki bugün, 'YYYY-AA-GG' biçiminde. */
export function bugunTurkiye(): string {
  // SERGI_BUGUN: sergi başladığında/bittiğinde sayfanın nasıl görüneceğine
  // önden bakmak için.  SERGI_BUGUN=2026-12-05 npm run dev
  // Yalnızca derleme anında okunur; üretilen HTML'e sızmaz.
  const elle =
    typeof process !== 'undefined' ? process.env?.SERGI_BUGUN?.trim() : undefined;
  if (elle) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(elle)) {
      throw new Error(`SERGI_BUGUN geçersiz: "${elle}". Biçim: YYYY-AA-GG`);
    }
    return elle;
  }

  const parcalar = new Map(
    BICIM.formatToParts(new Date()).map((p) => [p.type, p.value]),
  );
  return `${parcalar.get('year')}-${parcalar.get('month')}-${parcalar.get('day')}`;
}

/**
 * Serginin durumu. ISO tarihler sözlük sırasında karşılaştırılabildiği için
 * Date aritmetiğine gerek yok — saat dilimi kaynaklı bir gün kayması da olmaz.
 *
 * Kurallar (scripts/sergiler-uret.py içindeki sergi_durumu() ile aynı):
 *   - Başlangıç tarihi yoksa (yalnızca yıl yazılmış eski kayıtlar) → geçmiş
 *   - Bitiş boşsa tek günlük sayılır
 *   - Başlangıç ve bitiş günlerinin ikisi de serginin içinde
 */
export function sergiDurumu(s: Sergi, bugun: string = bugunTurkiye()): Durum {
  if (!s.baslangic) return 'gecmis';
  const bitis = s.bitis || s.baslangic;
  if (bugun < s.baslangic) return 'yaklasan';
  if (bugun <= bitis) return 'devam';
  return 'gecmis';
}

/** Sıralama anahtarı. Yalnızca yıllı kayıtlar o yılın başına düşer. */
function anahtar(s: Sergi): string {
  return s.baslangic || `${s.yil.slice(0, 4)}-00-00`;
}

const artan = (a: Sergi, b: Sergi) => (anahtar(a) < anahtar(b) ? -1 : anahtar(a) > anahtar(b) ? 1 : 0);
const azalan = (a: Sergi, b: Sergi) => artan(b, a);

const bugun = bugunTurkiye();
const tumu: SergiDurumlu[] = sergiler.map((s) => ({ ...s, durum: sergiDurumu(s, bugun) }));

/** Bugün açık olan sergiler; en erken başlayan önce. */
export const devamEdenSergiler: SergiDurumlu[] = tumu
  .filter((s) => s.durum === 'devam')
  .sort(artan);

/** Henüz başlamamış sergiler; en yakın tarihli önce. */
export const yaklasanSergiler: SergiDurumlu[] = tumu
  .filter((s) => s.durum === 'yaklasan')
  .sort(artan);

/** Bitmiş sergiler; en yeni önce. */
export const gecmisSergiler: SergiDurumlu[] = tumu
  .filter((s) => s.durum === 'gecmis')
  .sort(azalan);

/**
 * Gündemdeki sergiler: açık olanlar önce, sonra yaklaşanlar.
 * Event yapısal verisi (SergiSema.astro) bunlar için yazılır.
 */
export const gundemdekiSergiler: SergiDurumlu[] = [...devamEdenSergiler, ...yaklasanSergiler];

/**
 * Sayfa başlığında ve paylaşım önizlemesinde öne çıkarılacak sergi.
 * Açık bir sergi varsa o, yoksa en yakın tarihli olan. Hiçbiri yoksa null
 * ve sayfa genel başlığına döner.
 */
export const oneCikanSergi: SergiDurumlu | null = gundemdekiSergiler[0] ?? null;

/**
 * Ana sayfadaki rakam bandı ve Hakkında sayfası için sergi sayıları.
 *
 * Önceden sayfalara elle "5" yazılmıştı; Ocak 2027 kişisel sergisi açılınca
 * kimse hatırlamazsa eski kalacaktı. Artık Sergiler.xlsx'teki 'Tür' sütunundan
 * sayılıyor ve yalnızca BAŞLAMIŞ sergiler sayılıyor: sergi açıldığı gün günlük
 * derleme rakamı kendiliğinden bir artırır, önceden duyurulmuş olmaz.
 *
 * 'Gizle' işaretli satırlar listede görünmez ama SAYILIR: üretim betiği
 * türe göre sayılarını gizliTurSayilari olarak yazıyor (karmaların çoğu gizli).
 * Gizli satırların tarihi okunmadığı için hepsi geçmiş kabul edilir.
 */
function baslamisSay(turler: string[]): number {
  const listede = tumu.filter((s) => turler.includes(s.tur) && s.durum !== 'yaklasan').length;
  const gizli = turler.reduce((t, tur) => t + (gizliTurSayilari[tur] ?? 0), 0);
  return listede + gizli;
}

export const kisiselSergiSayisi: number = baslamisSay(['Kişisel']);
export const karmaSergiSayisi: number = baslamisSay(['Karma']);
export const fuarFestivalCalistaySayisi: number = baslamisSay(['Fuar', 'Festival', 'Çalıştay']);

export { gizliSergiSayisi, type Sergi } from '../data/sergiler';
