import unittest
from pathlib import Path

from profesia import je_prazdny_vysledok, ma_dalsiu_stranu, parse_detail, parse_zoznam, url_zdroja

FIXTURES = Path(__file__).parent / "fixtures"


def nacitaj(nazov: str) -> str:
    return (FIXTURES / nazov).read_text(encoding="utf-8", errors="ignore")


class ParseZoznamTest(unittest.TestCase):
    def test_zoznam_kategoria(self):
        polozky = parse_zoznam(nacitaj("zoznam_kategoria.html"))
        self.assertEqual(len(polozky), 20)
        prva = polozky[0]
        self.assertEqual(prva["id"], "5900101")
        self.assertEqual(prva["nazov"], "Inžinier prevádzky aplikácií")
        self.assertEqual(prva["firma"], "Firma Alfa s.r.o.")
        self.assertEqual(prva["plat"], "Od 2 900 EUR/mesiac")
        self.assertEqual(prva["dni"], 0)
        self.assertIn("Bratislava", prva["miesto"])
        self.assertEqual(prva["url"], "https://www.profesia.sk/praca/firma-alfa/O5900101")

    def test_zoznam_hladanie(self):
        polozky = parse_zoznam(nacitaj("zoznam_hladanie.html"))
        self.assertEqual(len(polozky), 20)
        for p in polozky:
            self.assertTrue(p["id"].isdigit())
            self.assertTrue(p["nazov"])
            self.assertTrue(p["url"].startswith("https://www.profesia.sk/praca/"))
            self.assertNotIn("search_id", p["url"])

    def test_zoznam_preskoci_riadky_bez_ponuky(self):
        # stránka má 21 riadkov list-row, jeden je reklamný blok bez ID ponuky
        polozky = parse_zoznam(nacitaj("zoznam_remote.html"))
        self.assertEqual(len(polozky), 20)
        self.assertEqual(len({p["id"] for p in polozky}), 20)

    def test_zoznam_cudzie_html(self):
        self.assertEqual(parse_zoznam("<html><body>nič</body></html>"), [])


class StrankovanieTest(unittest.TestCase):
    def test_ma_dalsiu_stranu(self):
        self.assertTrue(ma_dalsiu_stranu(nacitaj("zoznam_kategoria.html")))
        self.assertFalse(ma_dalsiu_stranu("<html><body><ul class='pagination'></ul></body></html>"))

    def test_prazdny_vysledok_hladania(self):
        stranka = nacitaj("zoznam_prazdny.html")
        self.assertEqual(parse_zoznam(stranka), [])
        self.assertTrue(je_prazdny_vysledok(stranka))
        self.assertFalse(je_prazdny_vysledok("<html><body>nová stránka bez zoznamu</body></html>"))


class ParseDetailTest(unittest.TestCase):
    def test_detail_plny(self):
        d = parse_detail(nacitaj("detail_plny.html"))
        self.assertEqual(d["miesto"], "Priemyselná, Žilina")
        self.assertEqual(d["pomer"], "plný úväzok")
        self.assertEqual(d["plat"], "3 000 EUR/mesiac")
        self.assertEqual(d["velkost_firmy"], "50-99 zamestnancov")
        self.assertEqual(d["datum"], "2026-11-12")
        self.assertEqual(d["kontakt"], "Jana Vzorová")
        self.assertIn("interných nástrojov", d["napln"])
        self.assertNotIn("Príspevok na šport", d["napln"])
        self.assertIn("C1", d["poziadavky"])
        self.assertIn("Vývojár interných nástrojov", d["text"])

    def test_detail_firemna_sablona_v_anglictine(self):
        d = parse_detail(nacitaj("detail_remote.html"))
        self.assertEqual(d["miesto"], "Remote work")
        self.assertEqual(d["pomer"], "full-time")
        self.assertTrue(d["plat"].startswith("From 1 800 EUR/month"))
        self.assertIn("Technical Support", d["text"])

    def test_detail_prazdna_stranka(self):
        d = parse_detail("<html><body><main>nič</main></body></html>")
        for pole in ("miesto", "pomer", "plat", "napln", "poziadavky", "velkost_firmy", "kontakt", "datum"):
            self.assertIsNone(d[pole], pole)


class UrlZdrojaTest(unittest.TestCase):
    def test_kategoria(self):
        z = {"typ": "kategoria", "slug": "informacne-technologie"}
        self.assertEqual(url_zdroja(z, 1), "https://www.profesia.sk/praca/informacne-technologie/?sort_by=date")
        self.assertEqual(url_zdroja(z, 3), "https://www.profesia.sk/praca/informacne-technologie/?sort_by=date&page_num=3")

    def test_hladanie(self):
        z = {"typ": "hladanie", "q": "umelá inteligencia"}
        self.assertEqual(
            url_zdroja(z, 1),
            "https://www.profesia.sk/praca/?search_anywhere=umel%C3%A1+inteligencia&sort_by=date",
        )
        self.assertEqual(
            url_zdroja(z, 3),
            "https://www.profesia.sk/praca/?search_anywhere=umel%C3%A1+inteligencia&sort_by=date&page_num=3",
        )


if __name__ == "__main__":
    unittest.main()
