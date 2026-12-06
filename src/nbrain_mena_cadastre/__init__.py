"""nbrain-mena-address-cadastre: Saudi SPL National Short Address & ZATCA UBL PostalAddress,
UAE Makani, Egypt ENPO Postal & Exact Rational Feddan-Qirat-Sahm Cadastral Surveying, and
WGS84 <-> UTM (Zones 35N-40N / KSA MTRF-2000) Geodetic Engine.

Engineered by Eng. Nadeem Mohamed Badr El-Din (https://nadeembadr.com) at NBrain (https://nbra.in).
"""
from __future__ import annotations

import html
import math
import re
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from typing import Any, Dict, Tuple

__all__ = [
    "SA_REGIONS",
    "EG_POSTAL_PREFIX",
    "FEDDAN_M2_FRACTION",
    "parse_saudi_short_address",
    "validate_saudi_national_address",
    "zatca_ubl_postal_address_xml",
    "validate_uae_makani",
    "resolve_egypt_postal_code",
    "fqs_to_m2",
    "m2_to_fqs",
    "add_fqs_deeds",
    "wgs84_to_utm",
    "utm_to_wgs84",
    "vincenty_distance_m",
]

SA_REGIONS: Dict[str, Dict[str, str]] = {"R": {"code": "SA-01", "en": "Riyadh", "ar": "الرياض", "postal_digit": "1"}, "M": {"code": "SA-02", "en": "Makkah", "ar": "مكة المكرمة", "postal_digit": "2"}, "J": {"code": "SA-02", "en": "Makkah (Jeddah)", "ar": "مكة المكرمة - جدة", "postal_digit": "2"}, "L": {"code": "SA-03", "en": "Madinah", "ar": "المدينة المنورة", "postal_digit": "4"}, "Q": {"code": "SA-04", "en": "Qassim", "ar": "القصيم", "postal_digit": "5"}, "E": {"code": "SA-05", "en": "Eastern Province", "ar": "المنطقة الشرقية", "postal_digit": "3"}, "D": {"code": "SA-05", "en": "Eastern Province (Dammam)", "ar": "المنطقة الشرقية - الدمام", "postal_digit": "3"}, "A": {"code": "SA-14", "en": "Asir", "ar": "عسير", "postal_digit": "6"}, "T": {"code": "SA-07", "en": "Tabuk", "ar": "تبوك", "postal_digit": "4"}, "H": {"code": "SA-06", "en": "Hail", "ar": "حائل", "postal_digit": "5"}, "Z": {"code": "SA-08", "en": "Northern Borders", "ar": "الحدود الشمالية", "postal_digit": "7"}, "S": {"code": "SA-09", "en": "Jazan", "ar": "جازان", "postal_digit": "8"}, "N": {"code": "SA-10", "en": "Najran", "ar": "نجران", "postal_digit": "6"}, "B": {"code": "SA-11", "en": "Al-Baha", "ar": "الباحة", "postal_digit": "6"}, "G": {"code": "SA-12", "en": "Al-Jawf", "ar": "الجوف", "postal_digit": "7"}}
EG_POSTAL_PREFIX: Dict[str, Dict[str, str]] = {"11": {"en": "Cairo", "ar": "القاهرة"}, "12": {"en": "Giza", "ar": "الجيزة"}, "13": {"en": "Qalyubia", "ar": "القليوبية"}, "21": {"en": "Alexandria", "ar": "الإسكندرية"}, "22": {"en": "Beheira", "ar": "البحيرة"}, "31": {"en": "Gharbia", "ar": "الغربية"}, "35": {"en": "Dakahlia", "ar": "الدقهلية"}, "41": {"en": "Ismailia", "ar": "الإسماعيلية"}, "42": {"en": "Port Said", "ar": "بورسعيد"}, "43": {"en": "Suez", "ar": "السويس"}, "44": {"en": "Sharqia", "ar": "الشرقية"}, "61": {"en": "Minya", "ar": "المنيا"}, "71": {"en": "Assiut", "ar": "أسيوط"}, "81": {"en": "Aswan", "ar": "أسوان"}, "83": {"en": "Qena", "ar": "قنا"}, "84": {"en": "Red Sea", "ar": "البحر الأحمر"}, "85": {"en": "Luxor", "ar": "الأقصر"}}

# Statutory Egyptian Kassaba: 1 Kassaba = 3.55 m = 71/20 m -> 1 Feddan = (1000/3) * (71/20)^2 = 25205/6 m^2
FEDDAN_M2_FRACTION = Fraction(25205, 6)
QIRAT_M2_FRACTION = FEDDAN_M2_FRACTION / 24     # 25205 / 144 m^2
SAHM_M2_FRACTION = FEDDAN_M2_FRACTION / 576     # 25205 / 3456 m^2

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def _norm_digits(s: str) -> str:
    return str(s or "").translate(_ARABIC_DIGITS).strip()


def parse_saudi_short_address(short_addr: str) -> Dict[str, Any]:
    """Validates Saudi Post (SPL) 8-char Short Address (e.g. RRRD2929) and resolves region + building."""
    clean = re.sub(r"[\s-]+", "", _norm_digits(short_addr)).upper()
    if not re.fullmatch(r"[A-Z]{4}\d{4}", clean):
        return {"valid": False, "normalized": clean, "error": "Short address must match 4 uppercase letters + 4 digits"}
    reg = SA_REGIONS.get(clean[0])
    bldg = int(clean[4:])
    if reg is None or bldg < 2000:
        return {"valid": False, "normalized": clean, "error": "Unrecognized SPL region prefix or building < 2000"}
    return {
        "valid": True,
        "normalized": clean,
        "prefix": clean[:4],
        "building_number": clean[4:],
        "region_iso": reg["code"],
        "region_en": reg["en"],
        "region_ar": reg["ar"],
        "expected_postal_first_digit": reg["postal_digit"],
    }


def validate_saudi_national_address(building: str, postal_code: str, additional: str, short_addr: str = "") -> Dict[str, Any]:
    """Validates Saudi 8-component National Address (4d building, 5d postal, 4d additional, optional short address)."""
    b = _norm_digits(building)
    p = _norm_digits(postal_code)
    a = _norm_digits(additional)
    if not (re.fullmatch(r"[2-9]\d{3}", b) and re.fullmatch(r"[1-8]\d{4}", p) and re.fullmatch(r"[2-9]\d{3}", a)):
        return {"valid": False, "error": "Building (2000-9999), Postal (10000-89999), or Additional (2000-9999) invalid"}
    if short_addr:
        sp = parse_saudi_short_address(short_addr)
        if not sp["valid"] or sp["building_number"] != b or sp["expected_postal_first_digit"] != p[0]:
            return {"valid": False, "error": "Short address conflicts with building number or postal region"}
    return {"valid": True, "building": b, "postal_code": p, "additional": a, "formatted": f"{b}-{p}-{a}"}


def zatca_ubl_postal_address_xml(
    street: str, building: str, additional: str, district: str, city: str, postal_code: str, province: str = "Riyadh"
) -> str:
    """Generates escaped ZATCA Phase 2 UBL 2.1 <cac:PostalAddress> XML block (BT-35..BT-40 / KSA-10)."""
    chk = validate_saudi_national_address(building, postal_code, additional)
    if not chk["valid"]:
        raise ValueError(chk["error"])
    esc = lambda s: html.escape(str(s).strip(), quote=True)
    return (
        "<cac:PostalAddress>"
        f"<cbc:StreetName>{esc(street)}</cbc:StreetName>"
        f"<cbc:BuildingNumber>{chk['building']}</cbc:BuildingNumber>"
        f"<cbc:PlotIdentification>{chk['additional']}</cbc:PlotIdentification>"
        f"<cbc:CitySubdivisionName>{esc(district)}</cbc:CitySubdivisionName>"
        f"<cbc:CityName>{esc(city)}</cbc:CityName>"
        f"<cbc:PostalZone>{chk['postal_code']}</cbc:PostalZone>"
        f"<cbc:CountrySubentity>{esc(province)}</cbc:CountrySubentity>"
        "<cac:Country><cbc:IdentificationCode>SA</cbc:IdentificationCode></cac:Country>"
        "</cac:PostalAddress>"
    )


def validate_uae_makani(makani: str) -> Dict[str, Any]:
    """Validates Dubai/UAE 10-digit Makani smart coordinate number (XXXXX XXXXX)."""
    clean = re.sub(r"[\s-]+", "", _norm_digits(makani))
    if not re.fullmatch(r"[1-9]\d{9}", clean):
        return {"valid": False, "normalized": clean}
    return {"valid": True, "normalized": f"{clean[:5]} {clean[5:]}", "easting_index": int(clean[:5]), "northing_index": int(clean[5:])}


def resolve_egypt_postal_code(postal_code: str) -> Dict[str, Any]:
    """Validates Egyptian 5- or 7-digit ENPO postal code and resolves governorate."""
    clean = _norm_digits(postal_code)
    if not re.fullmatch(r"\d{5}|\d{7}", clean):
        return {"valid": False, "normalized": clean}
    gov = EG_POSTAL_PREFIX.get(clean[:2])
    if not gov:
        return {"valid": False, "normalized": clean}
    return {"valid": True, "normalized": clean, "governorate_en": gov["en"], "governorate_ar": gov["ar"]}


def fqs_to_m2(feddan: int = 0, qirat: int = 0, sahm: Any = 0) -> Dict[str, str]:
    """Exact rational Egyptian cadastral conversion (Feddan, Qirat, Sahm) -> square meters & metric dunams."""
    if feddan < 0 or qirat < 0 or Decimal(str(sahm)) < 0:
        raise ValueError("Land area components must be non-negative")
    sahm_frac = Fraction(Decimal(str(sahm)))
    total_sahm = Fraction(feddan * 576 + qirat * 24) + sahm_frac
    m2_frac = total_sahm * SAHM_M2_FRACTION
    m2_dec = (Decimal(m2_frac.numerator) / Decimal(m2_frac.denominator)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    dunam_dec = (m2_dec / Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return {
        "m2": str(m2_dec),
        "exact_rational_m2": f"{m2_frac.numerator}/{m2_frac.denominator}",
        "hectares": str((m2_dec / Decimal("10000")).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)),
        "metric_dunams": str(dunam_dec),
    }


def m2_to_fqs(square_meters: Any) -> Dict[str, Any]:
    """Exact rational square meters -> Egyptian (Feddan, Qirat, Sahm rounded to 0.01 sahm) with carry propagation."""
    m2 = Decimal(str(square_meters).strip())
    if m2 < 0:
        raise ValueError("Area cannot be negative")
    total_sahm_frac = Fraction(m2) / SAHM_M2_FRACTION
    # Quantize to centi-sahm (1/100 sahm) with HALF_UP and carry cleanly into qirat (24 sahm) and feddan (24 qirat)
    centi_sahm = int((Decimal(total_sahm_frac.numerator) * Decimal(100) / Decimal(total_sahm_frac.denominator)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    feddan, rem_cs = divmod(centi_sahm, 57600)
    qirat, sahm_cs = divmod(rem_cs, 2400)
    sahm_dec = (Decimal(sahm_cs) / Decimal(100)).quantize(Decimal("0.01"))
    return {
        "feddan": feddan,
        "qirat": qirat,
        "sahm": str(sahm_dec),
        "deed_ar": f"{feddan} فدان و{qirat} قيراط و{sahm_dec} سهم",
    }


def add_fqs_deeds(deed_a: Tuple[int, int, Any], deed_b: Tuple[int, int, Any]) -> Dict[str, Any]:
    """Exact deed addition in centi-sahm units without intermediate square-meter float drift."""
    cs_a = deed_a[0] * 57600 + deed_a[1] * 2400 + int((Decimal(str(deed_a[2])) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    cs_b = deed_b[0] * 57600 + deed_b[1] * 2400 + int((Decimal(str(deed_b[2])) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    total = cs_a + cs_b
    f, r = divmod(total, 57600)
    q, s = divmod(r, 2400)
    return {"feddan": f, "qirat": q, "sahm": str((Decimal(s) / Decimal(100)).quantize(Decimal("0.01")))}


# WGS84 / GRS80 (MTRF-2000 compatible at mm-cm level) Transverse Mercator UTM
_A = 6378137.0
_F = 1.0 / 298.257223563
_E2 = _F * (2.0 - _F)
_EP2 = _E2 / (1.0 - _E2)
_K0 = 0.9996


def wgs84_to_utm(lat_deg: float, lon_deg: float, force_zone: int = 0) -> Dict[str, Any]:
    """Projects WGS84/MTRF-2000 (lat, lon) to UTM Easting/Northing (Zones 35N-40N across MENA)."""
    if not (-80.0 <= lat_deg <= 84.0 and -180.0 <= lon_deg <= 180.0):
        raise ValueError("Coordinates out of UTM bounds")
    zone = force_zone or (int((lon_deg + 180.0) // 6.0) + 1)
    lon0 = math.radians((zone - 1) * 6 - 180 + 3)
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)

    sin_lat, cos_lat, tan_lat = math.sin(lat), math.cos(lat), math.tan(lat)
    n = _A / math.sqrt(1.0 - _E2 * sin_lat * sin_lat)
    t = tan_lat * tan_lat
    c = _EP2 * cos_lat * cos_lat
    a_lon = cos_lat * (lon - lon0)

    m = _A * (
        (1.0 - _E2 / 4.0 - 3.0 * _E2**2 / 64.0 - 5.0 * _E2**3 / 256.0) * lat
        - (3.0 * _E2 / 8.0 + 3.0 * _E2**2 / 32.0 + 45.0 * _E2**3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * _E2**2 / 256.0 + 45.0 * _E2**3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * _E2**3 / 3072.0) * math.sin(6.0 * lat)
    )

    easting = 500000.0 + _K0 * n * (
        a_lon + (1.0 - t + c) * a_lon**3 / 6.0 + (5.0 - 18.0 * t + t**2 + 72.0 * c - 58.0 * _EP2) * a_lon**5 / 120.0
    )
    northing = _K0 * (
        m + n * tan_lat * (
            a_lon**2 / 2.0
            + (5.0 - t + 9.0 * c + 4.0 * c**2) * a_lon**4 / 24.0
            + (61.0 - 58.0 * t + t**2 + 600.0 * c - 330.0 * _EP2) * a_lon**6 / 720.0
        )
    )
    hemisphere = "N" if lat_deg >= 0 else "S"
    if hemisphere == "S":
        northing += 10000000.0
    return {"zone": zone, "hemisphere": hemisphere, "easting_m": round(easting, 3), "northing_m": round(northing, 3)}


def utm_to_wgs84(zone: int, hemisphere: str, easting_m: float, northing_m: float) -> Dict[str, float]:
    """Inverse UTM projection back to WGS84 (lat, lon) in decimal degrees."""
    x = easting_m - 500000.0
    y = northing_m - (10000000.0 if hemisphere.upper() == "S" else 0.0)
    lon0 = math.radians((zone - 1) * 6 - 180 + 3)
    m = y / _K0
    mu = m / (_A * (1.0 - _E2 / 4.0 - 3.0 * _E2**2 / 64.0 - 5.0 * _E2**3 / 256.0))
    e1 = (1.0 - math.sqrt(1.0 - _E2)) / (1.0 + math.sqrt(1.0 - _E2))
    phi1 = (
        mu
        + (3.0 * e1 / 2.0 - 27.0 * e1**3 / 32.0) * math.sin(2.0 * mu)
        + (21.0 * e1**2 / 16.0 - 55.0 * e1**4 / 32.0) * math.sin(4.0 * mu)
        + (151.0 * e1**3 / 96.0) * math.sin(6.0 * mu)
    )
    sin1, cos1, tan1 = math.sin(phi1), math.cos(phi1), math.tan(phi1)
    n1 = _A / math.sqrt(1.0 - _E2 * sin1 * sin1)
    r1 = _A * (1.0 - _E2) / ((1.0 - _E2 * sin1 * sin1) ** 1.5)
    t1 = tan1 * tan1
    c1 = _EP2 * cos1 * cos1
    d = x / (n1 * _K0)

    lat = phi1 - (n1 * tan1 / r1) * (
        d**2 / 2.0
        - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1**2 - 9.0 * _EP2) * d**4 / 24.0
        + (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1**2 - 252.0 * _EP2 - 3.0 * c1**2) * d**6 / 720.0
    )
    lon = lon0 + (
        d - (1.0 + 2.0 * t1 + c1) * d**3 / 6.0 + (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1**2 + 8.0 * _EP2 + 24.0 * t1**2) * d**5 / 120.0
    ) / cos1
    return {"lat": round(math.degrees(lat), 7), "lon": round(math.degrees(lon), 7)}


def vincenty_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Vincenty inverse ellipsoidal geodesic distance on WGS84 in meters (<0.5mm accuracy)."""
    if abs(lat1 - lat2) < 1e-12 and abs(lon1 - lon2) < 1e-12:
        return 0.0
    b = _A * (1.0 - _F)
    u1 = math.atan((1.0 - _F) * math.tan(math.radians(lat1)))
    u2 = math.atan((1.0 - _F) * math.tan(math.radians(lat2)))
    l_diff = math.radians(lon2 - lon1)
    lam = l_diff
    sin_u1, cos_u1 = math.sin(u1), math.cos(u1)
    sin_u2, cos_u2 = math.sin(u2), math.cos(u2)

    for _ in range(200):
        sin_lam, cos_lam = math.sin(lam), math.cos(lam)
        sin_sigma = math.sqrt((cos_u2 * sin_lam) ** 2 + (cos_u1 * sin_u2 - sin_u1 * cos_u2 * cos_lam) ** 2)
        if sin_sigma == 0.0:
            return 0.0
        cos_sigma = sin_u1 * sin_u2 + cos_u1 * cos_u2 * cos_lam
        sigma = math.atan2(sin_sigma, cos_sigma)
        sin_alpha = cos_u1 * cos_u2 * sin_lam / sin_sigma
        cos2_alpha = 1.0 - sin_alpha * sin_alpha
        cos_2sm = cos_sigma - 2.0 * sin_u1 * sin_u2 / cos2_alpha if cos2_alpha != 0 else 0.0
        c = (_F / 16.0) * cos2_alpha * (4.0 + _F * (4.0 - 3.0 * cos2_alpha))
        lam_prev = lam
        lam = l_diff + (1.0 - c) * _F * sin_alpha * (sigma + c * sin_sigma * (cos_2sm + c * cos_sigma * (-1.0 + 2.0 * cos_2sm**2)))
        if abs(lam - lam_prev) < 1e-12:
            break
    u_sq = cos2_alpha * (_A**2 - b**2) / (b**2)
    a_coef = 1.0 + (u_sq / 16384.0) * (4096.0 + u_sq * (-768.0 + u_sq * (320.0 - 175.0 * u_sq)))
    b_coef = (u_sq / 1024.0) * (256.0 + u_sq * (-128.0 + u_sq * (74.0 - 47.0 * u_sq)))
    d_sigma = b_coef * sin_sigma * (
        cos_2sm + (b_coef / 4.0) * (cos_sigma * (-1.0 + 2.0 * cos_2sm**2) - (b_coef / 6.0) * cos_2sm * (-3.0 + 4.0 * sin_sigma**2) * (-3.0 + 4.0 * cos_2sm**2))
    )
    return round(b * a_coef * (sigma - d_sigma), 3)
