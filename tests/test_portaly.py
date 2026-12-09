import unittest
from pathlib import Path

import jobscz
import startupjobs

FIXTURES = Path(__file__).parent / "fixtures"


def nacitaj(nazov: str) -> str:
    return (FIXTURES / nazov).read_text(encoding="utf-8", errors="ignore")


class JobsCzTest(unittest.TestCase):
    def test_zoznam(self):
        polozky = jobscz.parse_zoznam(nacitaj("jobscz_zoznam.html"))
        self.assertEqual(len(polozky), 10)
        prva = polozky[0]
        self.assertEqual(prva["id"], "jc-2009000001")
        self.assertEqual(prva["nazov"], "Technický ředitel/ka")
        self.assertEqual(prva["firma"], "Firma Alfa s.r.o.")
        self.assertEqual(prva["miesto"], "Brno (Možnost občasné práce z domova)")
        self.assertEqual(prva["url"], "https://www.jobs.cz/rpd/2009000001/")
        self.assertEqual(prva["dni"], 0)
        self.assertEqual(prva["portal"], "jobscz")
        self.assertEqual(len({p["id"] for p in polozky}), 10)
        # plat bez neviditeľných znakov (zero-width joiner) a s obyčajnými medzerami
        self.assertEqual(polozky[2]["plat"], "50 000 – 70 000 Kč")

    def test_strankovanie_a_prazdny_vysledok(self):
        self.assertTrue(jobscz.ma_dalsiu_stranu(nacitaj("jobscz_zoznam.html")))
        prazdny = nacitaj("jobscz_prazdny.html")
        self.assertEqual(jobscz.parse_zoznam(prazdny), [])
        self.assertTrue(jobscz.je_prazdny_vysledok(prazdny))
        self.assertFalse(jobscz.ma_dalsiu_stranu(prazdny))
        self.assertFalse(jobscz.je_prazdny_vysledok("<html><body>iná stránka</body></html>"))

    def test_url_zdroja_s_filtrom_datumu(self):
        z = {"portal": "jobscz", "typ": "hladanie", "q": "AI engineer"}
        self.assertEqual(jobscz.url_zdroja(z, 1, 1), "https://www.jobs.cz/prace/?q%5B%5D=AI+engineer&date=24h")
        self.assertEqual(jobscz.url_zdroja(z, 1, 3), "https://www.jobs.cz/prace/?q%5B%5D=AI+engineer&date=3d")
        self.assertEqual(jobscz.url_zdroja(z, 2, 9), "https://www.jobs.cz/prace/?q%5B%5D=AI+engineer&date=7d&page=2")

    def test_detail_zacina_nazvom(self):
        d = jobscz.parse_detail(nacitaj("jobscz_detail.html"))
        self.assertTrue(d["text"].startswith("Technický ředitel/ka"))
        self.assertNotIn("Vytvořit si životopis", d["text"][:200])
        self.assertIsNone(d["plat"])

    def test_detail_bez_nadpisu(self):
        self.assertEqual(jobscz.parse_detail("<html><body>nič</body></html>")["text"], "nič")


class StartupJobsTest(unittest.TestCase):
    def test_sitemap(self):
        ponuky = startupjobs.parse_sitemap(nacitaj("startupjobs_sitemap.xml"))
        self.assertEqual(len(ponuky), 5)
        self.assertEqual(ponuky[0], ("41001", "https://www.startupjobs.cz/nabidka/41001/python-vyvojar-ka-interni-nastroje"))

    def test_detail(self):
        d = startupjobs.parse_detail(nacitaj("startupjobs_detail.html"))
        self.assertEqual(d["nazov"], "Python vývojář/ka – interní nástroje")
        self.assertEqual(d["firma"], "Firma Omega a.s.")
        self.assertEqual(d["plat"], "80–150 tis. Kč")
        self.assertEqual(d["miesto"], "Praha (On-site, Hybrid)")
        self.assertEqual(d["pomer"], "Full-time")
        self.assertEqual(d["datum"], "2026-11-25")
        self.assertTrue(d["text"].startswith("Python vývojář/ka – interní nástroje"))
        self.assertIn("Python vývojáře/ku", d["text"])

    def test_detail_remote_bez_mesta_a_platu(self):
        stranka = (
            "<html><body><h1 class='x'>Fractional CTO</h1><ul>"
            "<li class='a'><!--[-->Remote<!--]--></li><li class='a'>Part-time, Freelance</li>"
            "<li class='a'>Přidáno 3. 11. 2026</li></ul><p>Text</p></body></html>"
        )
        d = startupjobs.parse_detail(stranka)
        self.assertEqual(d["nazov"], "Fractional CTO")
        self.assertEqual(d["miesto"], "Remote")
        self.assertEqual(d["pomer"], "Part-time, Freelance")
        self.assertIsNone(d["plat"])
        self.assertEqual(d["datum"], "2026-11-03")

    def test_detail_cudzej_stranky(self):
        d = startupjobs.parse_detail("<html><body>nič</body></html>")
        self.assertIsNone(d["nazov"])


if __name__ == "__main__":
    unittest.main()
