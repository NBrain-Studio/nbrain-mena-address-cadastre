/**
 * nbrain-mena-address-cadastre — Zero-dependency JS/TS SDK (parity-tested with Python & PHP).
 * Exact BigInt rational arithmetic for Egyptian Feddan/Qirat/Sahm (25205/6 m^2 per Feddan).
 */
"use strict";

const SA_REGIONS = {"R": {"code": "SA-01", "en": "Riyadh", "ar": "الرياض", "postal_digit": "1"}, "M": {"code": "SA-02", "en": "Makkah", "ar": "مكة المكرمة", "postal_digit": "2"}, "J": {"code": "SA-02", "en": "Makkah (Jeddah)", "ar": "مكة المكرمة - جدة", "postal_digit": "2"}, "L": {"code": "SA-03", "en": "Madinah", "ar": "المدينة المنورة", "postal_digit": "4"}, "Q": {"code": "SA-04", "en": "Qassim", "ar": "القصيم", "postal_digit": "5"}, "E": {"code": "SA-05", "en": "Eastern Province", "ar": "المنطقة الشرقية", "postal_digit": "3"}, "D": {"code": "SA-05", "en": "Eastern Province (Dammam)", "ar": "المنطقة الشرقية - الدمام", "postal_digit": "3"}, "A": {"code": "SA-14", "en": "Asir", "ar": "عسير", "postal_digit": "6"}, "T": {"code": "SA-07", "en": "Tabuk", "ar": "تبوك", "postal_digit": "4"}, "H": {"code": "SA-06", "en": "Hail", "ar": "حائل", "postal_digit": "5"}, "Z": {"code": "SA-08", "en": "Northern Borders", "ar": "الحدود الشمالية", "postal_digit": "7"}, "S": {"code": "SA-09", "en": "Jazan", "ar": "جازان", "postal_digit": "8"}, "N": {"code": "SA-10", "en": "Najran", "ar": "نجران", "postal_digit": "6"}, "B": {"code": "SA-11", "en": "Al-Baha", "ar": "الباحة", "postal_digit": "6"}, "G": {"code": "SA-12", "en": "Al-Jawf", "ar": "الجوف", "postal_digit": "7"}};
const EG_POSTAL_PREFIX = {"11": {"en": "Cairo", "ar": "القاهرة"}, "12": {"en": "Giza", "ar": "الجيزة"}, "13": {"en": "Qalyubia", "ar": "القليوبية"}, "21": {"en": "Alexandria", "ar": "الإسكندرية"}, "22": {"en": "Beheira", "ar": "البحيرة"}, "31": {"en": "Gharbia", "ar": "الغربية"}, "35": {"en": "Dakahlia", "ar": "الدقهلية"}, "41": {"en": "Ismailia", "ar": "الإسماعيلية"}, "42": {"en": "Port Said", "ar": "بورسعيد"}, "43": {"en": "Suez", "ar": "السويس"}, "44": {"en": "Sharqia", "ar": "الشرقية"}, "61": {"en": "Minya", "ar": "المنيا"}, "71": {"en": "Assiut", "ar": "أسيوط"}, "81": {"en": "Aswan", "ar": "أسوان"}, "83": {"en": "Qena", "ar": "قنا"}, "84": {"en": "Red Sea", "ar": "البحر الأحمر"}, "85": {"en": "Luxor", "ar": "الأقصر"}};

function normDigits(s) {
  return String(s || "").replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (d) => String(d.charCodeAt(0) - 0x06F0)).trim();
}

function parseSaudiShortAddress(shortAddr) {
  const clean = normDigits(shortAddr).replace(/[\s-]+/g, "").toUpperCase();
  if (!/^[A-Z]{4}\d{4}$/.test(clean)) return { valid: false, normalized: clean };
  const reg = SA_REGIONS[clean[0]];
  const bldg = Number(clean.slice(4));
  if (!reg || bldg < 2000) return { valid: false, normalized: clean };
  return {
    valid: true,
    normalized: clean,
    prefix: clean.slice(0, 4),
    building_number: clean.slice(4),
    region_iso: reg.code,
    region_en: reg.en,
    region_ar: reg.ar,
    expected_postal_first_digit: reg.postal_digit,
  };
}

function validateUaeMakani(makani) {
  const clean = normDigits(makani).replace(/[\s-]+/g, "");
  if (!/^[1-9]\d{9}$/.test(clean)) return { valid: false, normalized: clean };
  return { valid: true, normalized: `${clean.slice(0, 5)} ${clean.slice(5)}`, easting_index: Number(clean.slice(0, 5)), northing_index: Number(clean.slice(5)) };
}

function resolveEgyptPostalCode(postalCode) {
  const clean = normDigits(postalCode);
  if (!/^(\d{5}|\d{7})$/.test(clean)) return { valid: false, normalized: clean };
  const gov = EG_POSTAL_PREFIX[clean.slice(0, 2)];
  if (!gov) return { valid: false, normalized: clean };
  return { valid: true, normalized: clean, governorate_en: gov.en, governorate_ar: gov.ar };
}

function parseCenti(val) {
  const s = normDigits(val);
  const parts = s.split(".");
  const ip = BigInt(parts[0] || "0");
  const fp = BigInt(((parts[1] || "") + "00").slice(0, 2));
  return ip * 100n + fp;
}

function fqsToM2(feddan = 0, qirat = 0, sahm = 0) {
  // 1 sahm = 25205 / 3456 m^2; in centi-sahm: m2 = centi_sahm * 25205 / 345600
  const cs = BigInt(feddan) * 57600n + BigInt(qirat) * 2400n + parseCenti(sahm);
  // Scale to 10^-4 m^2 ( * 10000 ) with HALF_UP: (cs * 25205 * 10000 + 172800) / 345600
  const scaled4 = (cs * 25205n * 10000n + 172800n) / 345600n;
  const ip = scaled4 / 10000n;
  const fp = String(scaled4 % 10000n).padStart(4, "0");
  return { m2: `${ip}.${fp}` };
}

function m2ToFqs(squareMeters) {
  const s = normDigits(squareMeters);
  const parts = s.split(".");
  const decLen = (parts[1] || "").length;
  const scale = 10n ** BigInt(decLen);
  const num = BigInt((parts[0] || "0") + (parts[1] || ""));
  // centi_sahm = m2 / (25205 / 3456) * 100 = (num * 345600) / (25205 * scale)
  const denom = 25205n * scale;
  const cs = (num * 345600n + denom / 2n) / denom;
  const feddan = Number(cs / 57600n);
  const rem = cs % 57600n;
  const qirat = Number(rem / 2400n);
  const sahmCs = rem % 2400n;
  const sahmStr = `${sahmCs / 100n}.${String(sahmCs % 100n).padStart(2, "0")}`;
  return { feddan, qirat, sahm: sahmStr, deed_ar: `${feddan} فدان و${qirat} قيراط و${sahmStr} سهم` };
}

module.exports = { parseSaudiShortAddress, validateUaeMakani, resolveEgyptPostalCode, fqsToM2, m2ToFqs };
