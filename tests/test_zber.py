import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import URLError

import zber
from startupjobs import URL_SITEMAP
from zber import (
    ChybaBehu,
    nazov_zdroja,
    zber_startupjobs,
    prikaz_agent,
    prikaz_detaily,
    prikaz_uloz,
    prikaz_zoznam,
    rozsah_dni,
    vypis_detaily,
    vypis_nove,
    zber_zdroja,
)

TERAZ = datetime(2026, 11, 23, 7, 30)
ZDROJ = {"typ": "kategoria", "slug": "informacne-technologie"}
FIXTURES = Path(__file__).parent / "fixtures"
DALSIA = '<a href="/praca/?page_num=2" class="next">ďalšia</a>'


def riadok(id_: str, dni: int | None, nazov: str | None = None) -> str:
    vek = f'<span data-dimension13="d{dni}" class=\'info\'></span>' if dni is not None else ""
    titul = f"<span class='title'>{nazov or f'Ponuka {id_}'}</span>"
    return (
        f'<li class="list-row" ><h2><a id="offer{id_}" href="/praca/firma/O{id_}?search_id=x">'
        f"{titul}</a></h2><span class='employer'>Firma {id_}</span>"
        f"<span class='job-location'>Bratislava</span>{vek}</li>"
    )


def strana(polozky, dalsia: bool = False) -> str:
    """Stránka zoznamu. `dalsia=True` pridá odkaz na ďalšiu stranu."""
    return "<html><body><ul>" + "".join(riadok(i, d) for i, d in polozky) + "</ul>" + (DALSIA if dalsia else "") + "</body></html>"


def plna_strana(prefix: str, dni: int, navyse=(), dalsia: bool = True) -> str:
    """Strana s 20 riadkami: `navyse` + doplnené ponuky `<prefix>NN` s daným vekom."""
    polozky = list(navyse)
    polozky += [(f"{prefix}{n:02d}", dni) for n in range(20 - len(polozky))]
    return strana(polozky, dalsia)


def setUpModule():
    zber.PAUZA_OPAKOVANIA_S = 0


class FalosnyWeb:
    """Vráti strany podľa poradia volania; zaznamená stiahnuté URL."""

    def __init__(self, strany):
        self.strany = list(strany)
        self.stiahnute = []

    def __call__(self, url: str) -> str:
        self.stiahnute.append(url)
        obsah = self.strany[len(self.stiahnute) - 1]
        if isinstance(obsah, Exception):
            raise obsah
        return obsah


class RozsahDniTest(unittest.TestCase):
    def test_rozsah_dni(self):
        self.assertEqual(rozsah_dni({}, TERAZ), 7)
        for pred, ocakavane in ((1, 1), (3, 3), (30, 14)):
            stav = {"posledny_beh": (TERAZ - timedelta(days=pred)).isoformat()}
            self.assertEqual(rozsah_dni(stav, TERAZ), ocakavane, pred)

    def test_beh_v_ten_isty_den_pozera_aspon_vcera(self):
        stav = {"posledny_beh": (TERAZ - timedelta(hours=2)).isoformat()}
        self.assertEqual(rozsah_dni(stav, TERAZ), 1)


class ZberZdrojaTest(unittest.TestCase):
    def test_strankovanie_konci_pri_starych(self):
        web = FalosnyWeb([plna_strana("1", 0), plna_strana("2", 9), plna_strana("3", 0)])
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertIsNone(chyba)
        self.assertEqual(strany, 2)
        self.assertEqual(len(ponuky), 20)
        self.assertTrue(web.stiahnute[1].endswith("page_num=2"))

    def test_topovana_ponuka_na_kazdej_strane_nezacykli(self):
        topovana = [("999", 6)]
        web = FalosnyWeb([plna_strana("1", 0, topovana), plna_strana("2", 20, topovana)] + [plna_strana("x", 0)] * 40)
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 7, set(), web)
        self.assertEqual(strany, 2)
        self.assertEqual(sum(1 for p in ponuky if p["id"] == "999"), 1)

    def test_videne_sa_preskakuju(self):
        web = FalosnyWeb([strana([("1", 0), ("2", 0), ("3", 0)])])
        ponuky, _, _ = zber_zdroja(ZDROJ, 1, {"2"}, web)
        self.assertEqual([p["id"] for p in ponuky], ["1", "3"])

    def test_strana_videnych_v_okne_nezastavi_zber(self):
        # po výpadku: strana 2 je už videná, ale strana 3 v okne ešte nie
        videne = {f"2{n:02d}" for n in range(20)}
        web = FalosnyWeb([plna_strana("1", 0), plna_strana("2", 1), plna_strana("3", 1), plna_strana("4", 5)])
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 1, videne, web)
        self.assertIsNone(chyba)
        self.assertEqual(strany, 4)
        self.assertEqual(len(ponuky), 40)
        self.assertFalse(videne & {p["id"] for p in ponuky})

    def test_bez_odkazu_na_dalsiu_stranu_konci(self):
        web = FalosnyWeb([plna_strana("1", 0, dalsia=False), plna_strana("3", 0)])
        _, _, strany = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertEqual(strany, 1)

    def test_mensia_strana_s_odkazom_pokracuje(self):
        web = FalosnyWeb([strana([("1", 0), ("2", 0)], dalsia=True), strana([("3", 0)])])
        ponuky, _, strany = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertEqual(strany, 2)
        self.assertEqual(len(ponuky), 3)

    def test_prazdna_prva_strana_je_chyba(self):
        web = FalosnyWeb(["<html><body>nová stránka bez zoznamu</body></html>"] * 2)
        ponuky, chyba, _ = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertEqual(ponuky, [])
        self.assertIn("0 ponúk", chyba)
        self.assertNotIn("Profesie", chyba)
        self.assertEqual(len(web.stiahnute), 2)

    def test_prazdna_prva_strana_skusi_znova(self):
        web = FalosnyWeb(["<html><body>dočasne iná stránka</body></html>", strana([("1", 0)])])
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertIsNone(chyba)
        self.assertEqual([p["id"] for p in ponuky], ["1"])

    def test_hladanie_bez_vysledkov_nie_je_chyba(self):
        prazdny = (FIXTURES / "zoznam_prazdny.html").read_text(encoding="utf-8")
        ponuky, chyba, strany = zber_zdroja({"typ": "hladanie", "q": "Supabase"}, 1, set(), FalosnyWeb([prazdny]))
        self.assertEqual((ponuky, chyba, strany), ([], None, 1))

    def test_necitatelna_strana_je_chyba(self):
        bez_veku = "<html><body><ul>" + "".join(riadok(f"{n}", None) for n in range(20)) + "</ul>" + DALSIA + "</body></html>"
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 1, set(), FalosnyWeb([bez_veku] * 40))
        self.assertIn("nečitateľná", chyba)
        self.assertEqual(strany, 1)

    def test_vynimka_siete(self):
        web = FalosnyWeb([plna_strana("1", 0), URLError("timeout")])
        ponuky, chyba, strany = zber_zdroja(ZDROJ, 1, set(), web)
        self.assertEqual(len(ponuky), 20)
        self.assertIn("timeout", chyba)
        self.assertEqual(strany, 2)

    def test_poistka_strán_je_chyba(self):
        strany_webu = [plna_strana(f"{n:02d}-", 0) for n in range(80)]
        _, chyba, strany = zber_zdroja(ZDROJ, 1, set(), FalosnyWeb(strany_webu))
        self.assertEqual(strany, 60)
        self.assertIn("limit 60 strán", chyba)


class PrikazyTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.slozka = Path(self._tmp.name)
        (self.slozka / "hladania.json").write_text(
            json.dumps({"zdroje": [{"typ": "kategoria", "slug": "informacne-technologie"}, {"typ": "hladanie", "q": "CTO"}]}),
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def citaj(self, nazov: str):
        return json.loads((self.slozka / nazov).read_text(encoding="utf-8"))

    def zapis(self, nazov: str, data) -> None:
        cesta = self.slozka / nazov
        cesta.parent.mkdir(parents=True, exist_ok=True)
        cesta.write_text(json.dumps(data), encoding="utf-8")

    def zoznam(self, *strany_zdrojov, teraz=TERAZ):
        return prikaz_zoznam(self.slozka, FalosnyWeb(strany_zdrojov), teraz)

    def test_duplicity_medzi_zdrojmi(self):
        vysledok = self.zoznam(strana([("1", 0), ("2", 0)]), strana([("2", 0), ("3", 0)]))
        self.assertEqual(vysledok["od_dni"], 7)
        nove = self.citaj("beh/nove.json")
        self.assertEqual(sorted(p["id"] for p in nove["ponuky"]), ["1", "2", "3"])
        dvojka = next(p for p in nove["ponuky"] if p["id"] == "2")
        self.assertEqual(dvojka["zdroje"], ["kategoria:informacne-technologie", "hladanie:CTO"])
        self.assertEqual(nove["chyby"], [])
        self.assertEqual(nove["prezrete_strany"], 2)

    def test_chyba_zdroja_nezastavi_ostatne(self):
        prikaz_zoznam(self.slozka, FalosnyWeb([URLError("429"), strana([("3", 0)])]), TERAZ)
        nove = self.citaj("beh/nove.json")
        self.assertEqual([p["id"] for p in nove["ponuky"]], ["3"])
        self.assertEqual(nove["chyby"][0]["zdroj"], "kategoria:informacne-technologie")

    def test_zoznam_zmaze_stare_subory_behu(self):
        for nazov in ("nove", "kandidati", "detaily", "hodnotenie"):
            self.zapis(f"beh/{nazov}.json", {"stare": True})
        prikaz_zoznam(self.slozka, FalosnyWeb([URLError("x"), URLError("y")]), TERAZ)
        for nazov in ("kandidati", "detaily", "hodnotenie"):
            self.assertFalse((self.slozka / f"beh/{nazov}.json").exists(), nazov)
        self.assertNotIn("stare", self.citaj("beh/nove.json"))

    def test_casovy_limit_behu(self):
        hodiny = iter([0.0, 0.0, 10_000.0])
        web = FalosnyWeb([strana([("1", 0)])])
        prikaz_zoznam(self.slozka, web, TERAZ, hodiny=lambda: next(hodiny))
        nove = self.citaj("beh/nove.json")
        self.assertEqual([p["id"] for p in nove["ponuky"]], ["1"])
        self.assertEqual(nove["chyby"], [{"zdroj": "hladanie:CTO", "chyba": "nestihnuté – vypršal časový limit behu"}])

    def test_detaily(self):
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        self.zapis("beh/kandidati.json", ["1", "777"])
        detail = (FIXTURES / "detail_plny.html").read_text(encoding="utf-8")
        web = FalosnyWeb([detail, URLError("404")])
        prikaz_detaily(self.slozka, self.slozka / "beh/kandidati.json", web)
        detaily = self.citaj("beh/detaily.json")
        self.assertEqual(detaily["ponuky"]["1"]["nazov"], "Ponuka 1")
        self.assertEqual(detaily["ponuky"]["1"]["pomer"], "plný úväzok")
        self.assertEqual(web.stiahnute[0], "https://www.profesia.sk/praca/firma/O1")
        self.assertEqual(web.stiahnute[1], "https://www.profesia.sk/praca/ponuka/O777")
        self.assertEqual(detaily["chyby"][0]["id"], "777")

    def test_uloz(self):
        self.zoznam(strana([("1", 0), ("2", 0)]), strana([("9", 0)]))
        self.zapis("beh/kandidati.json", ["1"])
        self.zapis("beh/hodnotenie.json", {"1": {"ty": 8, "rs": 3, "zaradenie": "ty"}, "555": {"ty": 7, "rs": 0, "zaradenie": "ty"}})
        prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ + timedelta(minutes=20))
        videne = self.citaj("videne.json")
        self.assertEqual(videne["1"]["zaradenie"], "ty")
        self.assertEqual(videne["1"]["ty"], 8)
        self.assertEqual(videne["2"]["zaradenie"], "vyradene_krok1")
        self.assertEqual(videne["2"]["nazov"], "Ponuka 2")
        self.assertEqual(videne["555"]["zaradenie"], "ty")
        self.assertEqual(videne["1"]["datum"], "2026-11-23")
        # posledný beh = čas zberu, nie čas uloženia
        self.assertEqual(self.citaj("stav.json")["posledny_beh"], "2026-11-23T07:30:00")

    def test_uloz_bez_zberu_zlyha(self):
        self.zapis("beh/hodnotenie.json", {})
        with self.assertRaises(ChybaBehu):
            prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)
        self.assertFalse((self.slozka / "videne.json").exists())

    def test_uloz_so_starym_zberom_zlyha(self):
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        self.zapis("beh/hodnotenie.json", {})
        with self.assertRaises(ChybaBehu):
            prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ + timedelta(days=1))

    def test_uloz_bez_hodnotenia_zlyha(self):
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        with self.assertRaises(ChybaBehu):
            prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)

    def test_uloz_so_starsim_hodnotenim_zlyha(self):
        self.zapis("beh/hodnotenie.json", {})
        stare = time.time() - 3600
        os.utime(self.slozka / "beh/hodnotenie.json", (stare, stare))
        # zoznam staré hodnotenie zmaže; simulujeme, že ho niekto vrátil späť so starým časom
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        self.zapis("beh/hodnotenie.json", {})
        os.utime(self.slozka / "beh/hodnotenie.json", (stare, stare))
        with self.assertRaises(ChybaBehu):
            prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)

    def test_uloz_pri_chybe_zdroja_neposunie_posledny_beh(self):
        self.zapis("stav.json", {"posledny_beh": "2026-11-20T07:30:00"})
        prikaz_zoznam(self.slozka, FalosnyWeb([URLError("429"), strana([("3", 0)])]), TERAZ)
        self.zapis("beh/hodnotenie.json", {})
        prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)
        stav = self.citaj("stav.json")
        self.assertEqual(stav["posledny_beh"], "2026-11-20T07:30:00")
        self.assertIn("3", self.citaj("videne.json"))

    def test_kandidat_bez_detailu_sa_vrati_v_dalsom_behu(self):
        self.zoznam(strana([("1", 0), ("2", 0)]), strana([("9", 0)]))
        self.zapis("beh/kandidati.json", ["1", "2"])
        self.zapis("beh/hodnotenie.json", {"1": {"ty": 8, "rs": 0, "zaradenie": "ty"}})
        prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)
        self.assertNotIn("2", self.citaj("videne.json"))
        zajtra = TERAZ + timedelta(days=1)
        self.zoznam(strana([("5", 0)]), strana([("9", 5)]), teraz=zajtra)
        nove = self.citaj("beh/nove.json")
        dvojka = next(p for p in nove["ponuky"] if p["id"] == "2")
        self.assertEqual(dvojka["zdroje"], ["na_doplnenie"])
        self.assertEqual(dvojka["nazov"], "Ponuka 2")

    def test_kandidat_po_troch_neuspechoch_skonci_vo_videnych(self):
        den = TERAZ
        self.zoznam(strana([("2", 0)]), strana([("9", 0)]), teraz=den)
        for _ in range(3):
            self.zapis("beh/kandidati.json", ["2"])
            self.zapis("beh/hodnotenie.json", {})
            prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", den)
            den += timedelta(days=1)
            self.zoznam(strana([("5", 9)]), strana([("9", 9)]), teraz=den)
        self.assertEqual(self.citaj("videne.json")["2"]["zaradenie"], "detail_zlyhal")
        self.assertNotIn("2", [p["id"] for p in self.citaj("beh/nove.json")["ponuky"]])

    def test_druhy_beh_preskoci_ulozene(self):
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        self.zapis("beh/hodnotenie.json", {})
        prikaz_uloz(self.slozka, self.slozka / "beh/hodnotenie.json", TERAZ)
        self.zoznam(strana([("1", 0), ("4", 0)]), strana([("9", 0)]))
        self.assertEqual([p["id"] for p in self.citaj("beh/nove.json")["ponuky"]], ["4"])

    def test_agent_najde_chybajuce_ponuky(self):
        self.zoznam(strana([("1", 0)]), strana([("9", 0)]))
        self.zapis("videne.json", {"7": {"nazov": "Senior Backend Developer", "firma": "Firma Beta a.s."}})
        self.zapis(
            "beh/agent.json",
            [
                {"nazov": "Ponuka 1", "firma": "Firma 1", "odkaz": "https://r.em.profesia.sk/tr/cl/a"},
                {"nazov": "senior backend developer ", "firma": "firma beta a.s.", "odkaz": "https://r.em.profesia.sk/tr/cl/b"},
                {"nazov": 'Nová "$(rm -rf ~)" ponuka', "firma": "X", "odkaz": "https://r.em.profesia.sk/tr/cl/c"},
            ],
        )
        presmerovane = []

        def presmeruj(url: str) -> str:
            presmerovane.append(url)
            return "https://www.profesia.sk/praca/x/O5555555?utm=1"

        chybajuce = prikaz_agent(self.slozka, self.slozka / "beh/agent.json", presmeruj)
        self.assertEqual(presmerovane, ["https://r.em.profesia.sk/tr/cl/c"])
        self.assertEqual([c["id"] for c in chybajuce], ["5555555"])
        self.assertEqual(self.citaj("beh/z_agenta.json"), ["5555555"])


SJ_XML = (
    "<urlset><url><loc>https://www.startupjobs.cz/nabidka/10/a</loc></url>"
    "<url><loc>https://www.startupjobs.cz/nabidka/30/c</loc></url>"
    "<url><loc>https://www.startupjobs.cz/nabidka/20/b</loc></url></urlset>"
)


def sj_detail(nazov: str) -> str:
    return f"<html><body><h1>{nazov}</h1><ul><li>Remote</li><li>Part-time</li></ul><p>Popis</p></body></html>"


class PortalyTest(unittest.TestCase):
    def test_nazov_zdroja(self):
        self.assertEqual(nazov_zdroja({"typ": "hladanie", "q": "CTO"}), "hladanie:CTO")
        self.assertEqual(nazov_zdroja({"portal": "jobscz", "typ": "hladanie", "q": "CTO"}), "jobscz:hladanie:CTO")
        self.assertEqual(nazov_zdroja({"portal": "startupjobs", "typ": "sitemap"}), "startupjobs")

    def test_jobscz_cez_zber_zdroja(self):
        web = FalosnyWeb([(FIXTURES / "jobscz_zoznam.html").read_text(encoding="utf-8"), (FIXTURES / "jobscz_prazdny.html").read_text(encoding="utf-8")])
        ponuky, chyba, strany = zber_zdroja({"portal": "jobscz", "typ": "hladanie", "q": "CTO"}, 1, {"jc-2009000001"}, web)
        self.assertIsNone(chyba)
        self.assertEqual(strany, 2)
        self.assertEqual(len(ponuky), 9)
        self.assertIn("date=24h", web.stiahnute[0])
        self.assertTrue(web.stiahnute[1].endswith("&page=2"))

    def test_startupjobs_nove_od_najnovsieho(self):
        web = FalosnyWeb([SJ_XML, sj_detail("Fractional CTO"), sj_detail("AI engineer")])
        ponuky, chyba, strany = zber_startupjobs({"portal": "startupjobs"}, {"sj-30"}, web)
        self.assertIsNone(chyba)
        self.assertEqual([p["id"] for p in ponuky], ["sj-20", "sj-10"])
        self.assertEqual(web.stiahnute, [URL_SITEMAP, "https://www.startupjobs.cz/nabidka/20/b", "https://www.startupjobs.cz/nabidka/10/a"])
        self.assertEqual(ponuky[0]["nazov"], "Fractional CTO")
        self.assertEqual(ponuky[0]["miesto"], "Remote")
        self.assertEqual(ponuky[0]["portal"], "startupjobs")
        self.assertIn("Popis", ponuky[0]["text"])
        self.assertEqual(strany, 3)

    def test_startupjobs_limit(self):
        ponuky, _, _ = zber_startupjobs({}, set(), FalosnyWeb([SJ_XML, sj_detail("X")]), limit=1)
        self.assertEqual([p["id"] for p in ponuky], ["sj-30"])

    def test_startupjobs_chyby(self):
        _, chyba, _ = zber_startupjobs({}, set(), FalosnyWeb([URLError("dns")]))
        self.assertIn("sitemap", chyba)
        _, chyba, _ = zber_startupjobs({}, set(), FalosnyWeb(["<urlset></urlset>"]))
        self.assertIn("0 ponúk", chyba)
        ponuky, chyba, _ = zber_startupjobs({}, set(), FalosnyWeb([SJ_XML, sj_detail("X"), URLError("x"), sj_detail("Y")]))
        self.assertEqual(len(ponuky), 2)
        self.assertIsNone(chyba)
        _, chyba, _ = zber_startupjobs({}, set(), FalosnyWeb([SJ_XML, "<html>nič</html>", "<html>nič</html>", "<html>nič</html>"]))
        self.assertIn("nečitateľné", chyba)

    def test_novy_portal_zacne_siedmimi_dnami(self):
        slozka = Path(tempfile.mkdtemp())
        (slozka / "hladania.json").write_text(json.dumps({"zdroje": [{"portal": "jobscz", "typ": "hladanie", "q": "CTO"}]}), encoding="utf-8")
        (slozka / "stav.json").write_text(json.dumps({"posledny_beh": (TERAZ - timedelta(days=1)).isoformat()}), encoding="utf-8")
        (slozka / "videne.json").write_text(json.dumps({"123": {}}), encoding="utf-8")
        web = FalosnyWeb([(FIXTURES / "jobscz_prazdny.html").read_text(encoding="utf-8")])
        prikaz_zoznam(slozka, web, TERAZ)
        self.assertIn("date=7d", web.stiahnute[0])
        (slozka / "videne.json").write_text(json.dumps({"jc-1": {}}), encoding="utf-8")
        web = FalosnyWeb([(FIXTURES / "jobscz_prazdny.html").read_text(encoding="utf-8")])
        prikaz_zoznam(slozka, web, TERAZ)
        self.assertIn("date=24h", web.stiahnute[0])

    def test_detaily_pre_portaly(self):
        slozka = Path(tempfile.mkdtemp())
        nove = {"ponuky": [{"id": "sj-5", "nazov": "Uložený", "url": "https://www.startupjobs.cz/nabidka/5", "text": "Uložený text", "portal": "startupjobs"}]}
        (slozka / "beh").mkdir()
        (slozka / "beh/nove.json").write_text(json.dumps(nove), encoding="utf-8")
        (slozka / "beh/kandidati.json").write_text(json.dumps(["sj-5", "jc-123", "sj-77"]), encoding="utf-8")
        web = FalosnyWeb(["<html><body><nav>Menu</nav><h1>Head of IT</h1><p>Popis</p></body></html>", sj_detail("Fractional CTO")])
        detaily = prikaz_detaily(slozka, slozka / "beh/kandidati.json", web)["ponuky"]
        self.assertEqual(web.stiahnute, ["https://www.jobs.cz/rpd/123/", "https://www.startupjobs.cz/nabidka/77"])
        self.assertEqual(detaily["sj-5"]["text"], "Uložený text")
        self.assertTrue(detaily["jc-123"]["text"].startswith("Head of IT"))
        self.assertEqual(detaily["sj-77"]["nazov"], "Fractional CTO")


class VypisTest(unittest.TestCase):
    def test_vypis_nove_jeden_riadok_na_ponuku(self):
        data = {"ponuky": [{"id": "1", "nazov": "CTO", "firma": "F", "miesto": "Remote", "plat": None, "dni": 0, "url": "u", "zdroje": ["hladanie:CTO"]}]}
        self.assertEqual(vypis_nove(data), "1 | CTO | F | Remote | – | hladanie:CTO")

    def test_vypis_detaily_skrati_text(self):
        data = {"ponuky": {"1": {"id": "1", "nazov": "CTO", "firma": "F", "url": "https://x/O1", "plat": "3 000 EUR", "text": "a" * 5000}}, "chyby": []}
        vystup = vypis_detaily(data, max_text=100)
        self.assertIn("=== 1 | CTO | F", vystup)
        self.assertIn("https://x/O1", vystup)
        self.assertIn("a" * 100 + "…", vystup)
        self.assertNotIn("a" * 101, vystup)

    def test_vypis_detaily_vzdy_ukaze_poziadavky(self):
        data = {"ponuky": {"1": {"id": "1", "nazov": "X", "url": "u", "poziadavky": "Anglický jazyk - C1", "text": "b" * 5000}}, "chyby": []}
        vystup = vypis_detaily(data, max_text=100)
        self.assertIn("POŽIADAVKY:\nAnglický jazyk - C1", vystup)
        self.assertLess(vystup.index("POŽIADAVKY"), vystup.index("b" * 100))


if __name__ == "__main__":
    unittest.main()
