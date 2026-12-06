# `nbrain-mena-address-cadastre` — Saudi SPL National Short Address, UAE Makani, Egyptian Exact Rational Cadastre (`Feddan / Qirat / Sahm`) & WGS84/MTRF-2000 UTM Geodesy SDK

Engineered by **[Eng. Nadeem Mohamed Badr El-Din](https://nadeembadr.com)** ([ORCID `0009-0005-5836-2631`](https://orcid.org/0009-0005-5836-2631)) — Founder of **[NBrain (`nbra.in`)](https://nbra.in)**.

PropTech, Saudi ZATCA Phase 2 UBL 2.1 invoicing (`cac:PostalAddress`), Ejar lease contracts, logistics routing, and Egyptian agricultural/real-estate deeds (`عقود الشهر العقاري والمساحة`) require regional addressing and cadastral math that general GIS libraries omit:

1. **Saudi Post (SPL) National Short Address (`RRRD2929`) & 8-Component Validator:** Resolves all 13 Saudi administrative regions (`SA-01` Riyadh through `SA-14` Asir), checks 4-digit Building (`2000–9999`), 5-digit Postal Zone region digit, and 4-digit Additional Number, and emits escaped **ZATCA Phase 2 UBL 2.1 `<cac:PostalAddress>` XML**.
2. **UAE Makani 10-Digit Smart Address & Egypt ENPO Governorate Resolver:** Normalizes Arabic-Indic digits (`٠-٩` / `۰-۹`) and validates Dubai/UAE Makani (`30198 94821`) and Egyptian postal prefixes (`11xxx` Cairo, `12xxx` Giza, `21xxx` Alexandria, etc.).
3. **Exact Statutory Egyptian Cadastral Surveying (`فدان / قيراط / سهم`):** Uses the exact statutory Kassaba rational identity (`1 قصبة = 3.55 m = 71/20 m` → `1 Feddan = (1000/3) × (71/20)² = 25205/6 m² = 4200.8333… m²`, `24 Qirat/Feddan`, `24 Sahm/Qirat`) via `Fraction` / `BigInt` / 64-bit integer arithmetic — zero binary float drift on deed addition or round-trips!
4. **Pure-Math Geodesy (`WGS84 / KSA MTRF-2000 ↔ UTM Zones 35N–40N` + Vincenty Distance):** Forward/inverse Transverse Mercator across Cairo (`36N`), Jeddah (`37N`), Riyadh (`38N`), Dammam (`39N`), and Dubai (`40N`) plus sub-millimeter Vincenty ellipsoidal distance.

Parity-verified across **Python**, **JavaScript/TypeScript**, and **PHP 8 (Composer `nbrain/mena-address-cadastre`)**.

License: MIT
