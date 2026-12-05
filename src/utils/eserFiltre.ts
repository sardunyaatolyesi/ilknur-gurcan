import type { Eser, Durum } from '../data/eserler';
import { sergiler as tumSergiler } from '../data/sergiler';
import { sergiDurumu } from './sergiler';

/**
 * Eserler sayfasındaki açılır filtre listesinin seçeneklerini üretir.
 *
 * İki tür seçenek var ve ikisi de VERİDEN türetilir, elle yazılmaz:
 *
 *   yer:…   Eser bir galeride satıştaysa. Bu bilgi Excel'de ayrı bir sütunda
 *           değil, 'Fiyat (TL)' alanında serbest metin olarak duruyor
 *           ("Sava Sanat Galerisi'nde Satışta"). Metnin kendisi seçeneğin
 *           anahtarı; İngilizce karşılığını formatFiyat() zaten biliyor.
 *           Başka bir galeri eklenirse seçenek kendiliğinden belirir.
 *
 *   sergi:… Eser bir sergide yer alıyorsa. Eserler.xlsx'teki 'Sergiler'
 *           sütunundan gelir; değerler Sergiler.xlsx'teki 'Sergi Adı' ile
 *           birebir aynıdır. Etiket (ad + dönem) sergi verisinden kurulur,
 *           böylece yeni bir sergi için KOD DEĞİŞİKLİĞİ GEREKMEZ: ilgili
 *           eserlerin satırına serginin adını yazmak yeterli.
 *
 * Anahtarların önüne tür eki konuyor ('yer:' / 'sergi:'); ikisi tek bir
 * <select> içinde olduğu için adların çakışma ihtimali kalmasın diye.
 */

export type FiltreSecenegi = { deger: string; etiket: string };

/** Satıştaki eserlerin galeri notlarından seçenek üretir. */
export function yerSecenekleri(
  eserler: Eser[],
  dil: 'tr' | 'en',
  bicimle: (f: number | string, d: Durum, dil: 'tr' | 'en') => string,
): FiltreSecenegi[] {
  const notlar = [...new Set(
    eserler
      .filter(e => typeof e.fiyat === 'string' && e.durum !== 'satildi')
      .map(e => e.fiyat as string),
  )].sort();
  return notlar.map(n => ({
    deger: `yer:${n}`,
    etiket: bicimle(n, 'satilabilir', dil),
  }));
}

/**
 * Eserlere bağlanmış sergilerden seçenek üretir; en yeni sergi başta.
 *
 * İki eleme var:
 *  - Hiç eseri bağlanmamış sergi listeye girmez.
 *  - HENÜZ BAŞLAMAMIŞ sergi listeye girmez. Eser listesi sergi açılmadan
 *    görünürse, daha kesinleşmemiş bir seçkiyi duyurmuş oluruz: eser
 *    eklenip çıkarılabilir, fotoğraflar yenilenebilir. Sergi açıldığı gün
 *    seçenek kendiliğinden belirir, sonra da listede kalır — geçmiş bir
 *    serginin hangi eserleri içerdiği bilgisi değerini yitirmiyor.
 *    (Burak'ın isteği, 05.12.2026: Ocak'taki kişisel sergi şimdilik
 *    görünmesin. Tarihe bağladık ki ayrıca bir şey yapmak gerekmesin.)
 */
export function sergiSecenekleri(eserler: Eser[], dil: 'tr' | 'en'): FiltreSecenegi[] {
  const kullanilan = new Set(eserler.flatMap(e => e.sergiler ?? []));
  return tumSergiler
    .filter(s => kullanilan.has(s.baslik) && sergiDurumu(s) !== 'yaklasan')
    .sort((a, b) => (b.baslangic || b.yil).localeCompare(a.baslangic || a.yil))
    .map(s => ({
      deger: `sergi:${s.baslik}`,
      etiket: dil === 'tr'
        ? `${s.baslik}${s.donem ? ` — ${s.donem}` : ''}`
        : `${s.baslik_en}${s.donem_en ? ` — ${s.donem_en}` : ''}`,
    }));
}

/** Başlamış sergilerin adları; filtre seçenekleriyle aynı eleme. */
const acilmisSergiler = new Set(
  tumSergiler.filter(s => sergiDurumu(s) !== 'yaklasan').map(s => s.baslik),
);

/**
 * Kartın data-filtre özniteliği: eserin uyduğu bütün seçenek anahtarları.
 *
 * Başlamamış serginin anahtarı YAZILMAZ. Seçeneği zaten listede olmadığı için
 * işe yaramıyor; yazılırsa serginin eser listesi sayfanın kaynağında okunabilir
 * hale gelir. Kesinleşmemiş bir seçkiyi gizlemenin anlamı, yalnızca açılır
 * listeden çıkarmak değil, sayfaya hiç koymamak.
 */
export function filtreAnahtarlari(eser: Eser): string {
  const anahtarlar: string[] = [];
  if (typeof eser.fiyat === 'string' && eser.durum !== 'satildi') {
    anahtarlar.push(`yer:${eser.fiyat}`);
  }
  for (const s of eser.sergiler ?? []) {
    if (acilmisSergiler.has(s)) anahtarlar.push(`sergi:${s}`);
  }
  return anahtarlar.join('|');
}
