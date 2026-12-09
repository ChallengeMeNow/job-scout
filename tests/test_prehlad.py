import unittest

from prehlad import md_na_html

MD = """# Ponuky z Profesie – po 23. 11. (1 pre teba, 0 leady)

Úvod & <tag>

## Pre teba

### 1. CTO · Firma · skóre 8
https://www.profesia.sk/praca/firma/O123
- **Forma:** remote
- druhá

> Dobrý deň,
>
> text reakcie.

---
"""


class MdNaHtmlTest(unittest.TestCase):
    def setUp(self):
        self.predmet, self.html = md_na_html(MD)

    def test_predmet_z_prveho_nadpisu(self):
        self.assertEqual(self.predmet, "Ponuky z Profesie – po 23. 11. (1 pre teba, 0 leady)")
        self.assertNotIn("<h1>", self.html)

    def test_nadpisy_odrazky_a_tucne(self):
        self.assertIn("<h2>Pre teba</h2>", self.html)
        self.assertIn("<h3>1. CTO · Firma · skóre 8</h3>", self.html)
        self.assertIn("<ul>\n<li><b>Forma:</b> remote</li>\n<li>druhá</li>\n</ul>", self.html)

    def test_odkaz_na_profesiu(self):
        self.assertIn('<a href="https://www.profesia.sk/praca/firma/O123">https://www.profesia.sk/praca/firma/O123</a>', self.html)

    def test_odkazy_na_ceske_portaly(self):
        _, html = md_na_html("# P\n\nhttps://www.jobs.cz/rpd/2009000001/ a https://www.startupjobs.cz/nabidka/41001/kam\n")
        self.assertIn('<a href="https://www.jobs.cz/rpd/2009000001/">', html)
        self.assertIn('<a href="https://www.startupjobs.cz/nabidka/41001/kam">', html)

    def test_citat_je_blok_na_kopirovanie(self):
        self.assertIn("white-space:pre-wrap", self.html)
        self.assertIn(">Dobrý deň,\n\ntext reakcie.</div>", self.html)

    def test_escapuje_html(self):
        self.assertIn("Úvod &amp; &lt;tag&gt;", self.html)
        self.assertIn("<hr>", self.html)


if __name__ == "__main__":
    unittest.main()
