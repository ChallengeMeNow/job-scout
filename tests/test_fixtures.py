import importlib.util
import unittest
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"


def nacitaj_generator():
    spec = importlib.util.spec_from_file_location("generuj", FIXTURES / "generuj.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


class FixturesTest(unittest.TestCase):
    def test_subory_zodpovedaju_generatoru(self):
        """Fixtures sa needitujú ručne: zmena patrí do generuj.py a súbory sa pregenerujú."""
        vygenerovane = nacitaj_generator().vygeneruj()
        ulozene = {p.name for p in FIXTURES.iterdir() if p.suffix in (".html", ".xml")}
        self.assertEqual(ulozene, set(vygenerovane))
        for nazov, obsah in vygenerovane.items():
            with self.subTest(nazov):
                self.assertEqual((FIXTURES / nazov).read_text(encoding="utf-8"), obsah)


if __name__ == "__main__":
    unittest.main()
