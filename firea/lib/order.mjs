// Harga & postage Firea (mesti sama dengan CONFIG dalam firea.html dan shop.html).
export const PACKAGES = { 1: 35, 2: 55, 3: 69 };
export const EAST_SHIPPING = 15; // Sabah, Sarawak, Labuan. Semenanjung percuma.
export const STATES = ["Johor", "Kedah", "Kelantan", "Melaka", "Negeri Sembilan", "Pahang", "Perak", "Perlis", "Pulau Pinang", "Selangor", "Terengganu", "WP Kuala Lumpur", "WP Putrajaya", "Sabah", "Sarawak", "WP Labuan"];
export const isEast = negeri => /Sabah|Sarawak|Labuan/.test(negeri);

// Voucher pembelian kedua (dicetak pada flyer dalam parcel, untuk order di website). Diskaun ikut pakej.
// FIREAMUSK: flyer A6 / poster WhatsApp. FIREAKEDUA: kad "Terima Kasih" lama (RM5 semua pakej).
export const VOUCHERS = { FIREAMUSK: { 1: 6, 2: 6, 3: 10 }, FIREAKEDUA: { 1: 5, 2: 5, 3: 5 } };
export const normKod = kod => String(kod || "").trim().toUpperCase().replace(/\s+/g, "");
export const kodSah = kod => normKod(kod) in VOUCHERS;

// Satu order = satu jenis pakej x bilangan set (cth. 3 botol x 2 set = 6 botol). Harga & voucher dikira setiap set,
// postage Sabah/Sarawak/Labuan sekali setiap order. Lebih dari MAX_SET: pelanggan WhatsApp dulu.
export const MAX_SET = 5;

export function quote(pakej, negeri, kod, set = 1) {
  const unit = PACKAGES[pakej];
  if (!unit || !STATES.includes(negeri) || !Number.isInteger(set) || set < 1 || set > MAX_SET) return null;
  const qty = pakej * set, price = unit * set;
  const pos = isEast(negeri) ? EAST_SHIPPING : 0;
  const k = normKod(kod), diskaun = kodSah(k) ? (VOUCHERS[k][pakej] || 0) * set : 0;
  return { qty, pakej, set, price, pos, diskaun, voucher: diskaun ? k : "", jumlah: price - diskaun + pos };
}
// "6 botol: 3 botol x 2 set" untuk Telegram. "(6 botol)" mesti di depan: CRM baca jumlah botol dari situ.
export const pakejText = q => `Firea (${q.qty} botol)` + (q.set > 1 ? ` = ${q.pakej} botol x ${q.set} set` : "");
const SUMBER = { shop: "fireadeodorant.com/shop", repeat: "fireadeodorant.com/repeat" };
export const sumberLabel = s => SUMBER[s] || "fireadeodorant.com";
export const sumberKey = s => (s in SUMBER ? s : "website");

export function normMobile(t) {
  let d = String(t || "").replace(/\D/g, "");
  if (d.startsWith("0")) d = "6" + d;
  else if (d && !d.startsWith("6")) d = "60" + d;
  return d;
}

// Nombor order + token bertandatangan supaya resit yang dimuat naik boleh dipadankan dengan order sebenar.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
const key = () => process.env.ORDER_SECRET || process.env.TELEGRAM_BOT_TOKEN || "firea";
const CHARS = "ACDEFGHJKMNPQRTUVWXY34679";

export function newOrderId(now = new Date()) {
  const my = new Date(now.getTime() + 8 * 3600e3); // waktu Malaysia
  const d = my.toISOString().slice(2, 10).replace(/-/g, "");
  const r = [...randomBytes(4)].map(b => CHARS[b % CHARS.length]).join("");
  return `FIR-${d}-${r}`;
}
export function signOrder(o) {
  const payload = Buffer.from(JSON.stringify(o)).toString("base64url");
  return payload + "." + createHmac("sha256", key()).update(payload).digest("base64url");
}
export function readOrder(token) {
  const [payload, sig] = String(token || "").split(".");
  if (!payload || !sig) return null;
  const want = Buffer.from(createHmac("sha256", key()).update(payload).digest("base64url")), got = Buffer.from(sig);
  if (want.length !== got.length || !timingSafeEqual(want, got)) return null;
  try { return JSON.parse(Buffer.from(payload, "base64url").toString()); } catch (_) { return null; }
}
