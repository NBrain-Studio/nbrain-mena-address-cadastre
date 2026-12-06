import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import nbrain_mena_cadastre as cad


class CadastreTests(unittest.TestCase):
    def test_saudi_spl_and_zatca_ubl(self):
        sp = cad.parse_saudi_short_address("RRRD2929")
        self.assertTrue(sp["valid"])
        self.assertEqual(sp["region_iso"], "SA-01")
        na = cad.validate_saudi_national_address("2929", "13321", "8118", "RRRD2929")
        self.assertTrue(na["valid"])
        xml = cad.zatca_ubl_postal_address_xml("King Fahd Rd & Olaya", "2929", "8118", "Al Olaya", "Riyadh", "13321")
        self.assertIn("<cbc:StreetName>King Fahd Rd &amp; Olaya</cbc:StreetName>", xml)
        self.assertIn("<cbc:IdentificationCode>SA</cbc:IdentificationCode>", xml)

    def test_uae_makani_and_egypt_postal(self):
        mk = cad.validate_uae_makani("٣٠١٩٨ ٩٤٨٢١")
        self.assertTrue(mk["valid"])
        self.assertEqual(mk["normalized"], "30198 94821")
        eg = cad.resolve_egypt_postal_code("11511")
        self.assertTrue(eg["valid"])
        self.assertEqual(eg["governorate_en"], "Cairo")

    def test_exact_rational_feddan_qirat_sahm_and_deed_addition(self):
        # 1 Feddan = 25205/6 = 4200.8333 m^2; 6 Feddans = exact 25205.0000 m^2!
        self.assertEqual(cad.fqs_to_m2(1, 0, 0)["m2"], "4200.8333")
        self.assertEqual(cad.fqs_to_m2(6, 0, 0)["m2"], "25205.0000")
        m2_3_12_6 = cad.fqs_to_m2(3, 12, 6)["m2"]
        self.assertEqual(m2_3_12_6, "14746.6753")
        back = cad.m2_to_fqs(m2_3_12_6)
        self.assertEqual((back["feddan"], back["qirat"], back["sahm"]), (3, 12, "6.00"))
        # Deed carry: (1F, 20Q, 18S) + (2F, 5Q, 10S) = (4F, 2Q, 4.00S)
        summed = cad.add_fqs_deeds((1, 20, 18), (2, 5, 10))
        self.assertEqual(summed, {"feddan": 4, "qirat": 2, "sahm": "4.00"})

    def test_wgs84_utm_roundtrip_cairo_riyadh_dubai_and_vincenty(self):
        for lat, lon, expected_zone in [(30.0444, 31.2357, 36), (24.7136, 46.6753, 38), (25.2048, 55.2708, 40)]:
            u = cad.wgs84_to_utm(lat, lon)
            self.assertEqual(u["zone"], expected_zone)
            inv = cad.utm_to_wgs84(u["zone"], u["hemisphere"], u["easting_m"], u["northing_m"])
            self.assertAlmostEqual(inv["lat"], lat, places=5)
            self.assertAlmostEqual(inv["lon"], lon, places=5)
        # Cairo to Riyadh geodesic distance ~ 1633-1636 km
        dist = cad.vincenty_distance_m(30.0444, 31.2357, 24.7136, 46.6753)
        self.assertTrue(1630000.0 < dist < 1640000.0)


if __name__ == "__main__":
    unittest.main()
