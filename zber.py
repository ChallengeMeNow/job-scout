"""Zber nových ponúk (Profesia, jobs.cz, StartupJobs) a evidencia prezretých.

Použitie (z koreňa repa):
    python3 zber.py zoznam                       -> beh/nove.json (zmaže staré súbory behu)
    python3 zber.py agent beh/agent.json         -> beh/z_agenta.json (ponuky z mailu agenta, ktoré zber nenašiel)
    python3 zber.py detaily beh/kandidati.json   -> beh/detaily.json
    python3 zber.py uloz beh/hodnotenie.json     -> videne.json, stav.json
    python3 zber.py vypis nove|detaily           -> úsporný výpis na čítanie
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

import jobscz
import profesia
import startupjobs

PORTALY = {"profesia": profesia, "jobscz": jobscz, "startupjobs": startupjobs}
SJ_LIMIT = 120

SLOZKA = Path(__file__).resolve().parent
PAUZA_S = 1.5
PAUZA_OPAKOVANIA_S = 10
MAX_STRAN = 60
MAX_BEH_S = 25 * 60
PRVY_BEH_DNI = 7
MAX_DNI = 14
MAX_POKUSOV_DETAILU = 3
MAX_VEK_ZBERU = timedelta(hours=12)
USER_AGENT = "Mozilla/5.0 (Macintosh) job-scout/1.0"
SUBORY_BEHU = ("nove", "kandidati", "detaily", "hodnotenie", "agent", "z_agenta")
POLIA_ZOZNAMU = ("id", "nazov", "firma", "miesto", "plat", "dni", "url", "portal")

Stiahni = Callable[[str], str]


class ChybaBehu(Exception):
    """Stav behu nedovoľuje pokračovať (napr. uloženie bez čerstvého zberu)."""


def rozsah_dni(stav: dict, teraz: datetime) -> int:
    """Koľko kalendárnych dní dozadu pozerať (Profesia počíta vek ponuky v kalendárnych dňoch)."""
    posledny = stav.get("posledny_beh")
    if not posledny:
        return PRVY_BEH_DNI
    dni = (teraz.date() - datetime.fromisoformat(posledny).date()).days
    return max(1, min(dni, MAX_DNI))


def nazov_zdroja(zdroj: dict) -> str:
    portal = zdroj.get("portal", "profesia")
    if portal == "startupjobs":
        return "startupjobs"
    meno = f"kategoria:{zdroj['slug']}" if zdroj["typ"] == "kategoria" else f"hladanie:{zdroj['q']}"
    return meno if portal == "profesia" else f"{portal}:{meno}"


def _portal_ponuky(id_: str, ponuka: dict) -> str:
    if ponuka.get("portal"):
        return ponuka["portal"]
    if id_.startswith(jobscz.PREDPONA):
        return "jobscz"
    if id_.startswith(startupjobs.PREDPONA):
        return "startupjobs"
    return "profesia"


def _url_detailu(id_: str) -> str:
    if id_.startswith(jobscz.PREDPONA):
        return jobscz.url_detailu(id_[len(jobscz.PREDPONA):])
    if id_.startswith(startupjobs.PREDPONA):
        return startupjobs.url_detailu(id_[len(startupjobs.PREDPONA):])
    return f"{profesia.ZAKLAD}/praca/ponuka/O{id_}"


def zber_startupjobs(zdroj: dict, videne: set[str], stiahni: Stiahni, limit: int = SJ_LIMIT) -> tuple[list[dict], str | None, int]:
    """Nové ponuky zo sitemapy StartupJobs (od najvyššieho čísla), každá s detailom.

    Ponuka, ktorej detail sa nepodarí stiahnuť, nie je vo výsledku ani vo videne, takže ju ďalší beh skúsi znova.
    """
    try:
        vsetky = startupjobs.parse_sitemap(stiahni(startupjobs.URL_SITEMAP))
    except Exception as e:
        return [], f"sitemap: {e}", 1
    if not vsetky:
        return [], "0 ponúk v sitemape StartupJobs – zmenil sa formát?", 1
    nove = sorted(((c, u) for c, u in vsetky if startupjobs.PREDPONA + c not in videne), key=lambda x: -int(x[0]))[:limit]
    ponuky = []
    for cislo, url in nove:
        try:
            detail = startupjobs.parse_detail(stiahni(url))
        except Exception:
            continue
        ponuky.append({**detail, "id": startupjobs.PREDPONA + cislo, "url": url, "dni": 0, "portal": startupjobs.PORTAL})
    if nove and not ponuky:
        return [], "detaily StartupJobs sa nepodarilo stiahnuť", 1 + len(nove)
    if ponuky and all(p["nazov"] is None for p in ponuky):
        return [], "nečitateľné detaily StartupJobs – zmenil sa formát?", 1 + len(nove)
    return ponuky, None, 1 + len(nove)


def zber_zdroja(zdroj: dict, od_dni: int, videne: set[str], stiahni: Stiahni) -> tuple[list[dict], str | None, int]:
    """Stránkuje zdroj od najnovších cez celé okno `od_dni`.

    Strana končí zber, keď neprinesie žiadnu čerstvú ponuku, ktorá v tomto zdroji ešte nepadla
    (topované staré ponuky sa opakujú na každej strane), alebo keď nemá odkaz na ďalšiu stranu.
    `videne` iba filtruje výsledok, stránkovanie neskracuje — po výpadku sa tak dobehnú aj staršie dni.
    """
    portal = zdroj.get("portal", "profesia")
    if portal == "startupjobs":
        return zber_startupjobs(zdroj, videne, stiahni)
    modul = PORTALY[portal]
    ponuky: dict[str, dict] = {}
    v_zdroji: set[str] = set()
    for strana in range(1, MAX_STRAN + 1):
        try:
            stranka = stiahni(modul.url_zdroja(zdroj, strana, od_dni))
        except Exception as e:  # sieť, 429, timeout: zdroj skončí, ostatné idú ďalej
            return list(ponuky.values()), f"strana {strana}: {e}", strana
        polozky = modul.parse_zoznam(stranka)
        if strana == 1 and not polozky and not modul.je_prazdny_vysledok(stranka):
            # Portál občas vráti inú stránku (napr. pri rýchlom slede požiadaviek): jeden pokus navyše.
            time.sleep(PAUZA_OPAKOVANIA_S)
            try:
                stranka = stiahni(modul.url_zdroja(zdroj, strana, od_dni))
            except Exception as e:
                return [], f"strana 1: {e}", 1
            polozky = modul.parse_zoznam(stranka)
        if strana == 1 and not polozky:
            if modul.je_prazdny_vysledok(stranka):
                return [], None, 1
            return [], "0 ponúk na 1. strane – zmenilo sa HTML portálu?", 1
        necitatelne = sum(1 for p in polozky if p["nazov"] is None or p["dni"] is None)
        if necitatelne * 2 > len(polozky):
            return list(ponuky.values()), f"nečitateľná strana {strana} – zmenilo sa HTML portálu?", strana
        cerstve = [p for p in polozky if (p["dni"] or 0) <= od_dni and p["id"] not in v_zdroji]
        for p in cerstve:
            v_zdroji.add(p["id"])
            if p["id"] not in videne:
                ponuky[p["id"]] = p
        if not cerstve or not modul.ma_dalsiu_stranu(stranka):
            return list(ponuky.values()), None, strana
    return list(ponuky.values()), f"dosiahnutý limit {MAX_STRAN} strán – zdroj je neúplný", MAX_STRAN


def _citaj(cesta: Path, predvolene):
    if not cesta.exists():
        return predvolene
    return json.loads(cesta.read_text(encoding="utf-8"))


def _zapis(cesta: Path, data) -> None:
    """Zápis cez dočasný súbor, aby po páde neostal rozpísaný JSON."""
    cesta.parent.mkdir(parents=True, exist_ok=True)
    docasny = cesta.with_name(cesta.name + ".tmp")
    docasny.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(docasny, cesta)


def prikaz_zoznam(slozka: Path, stiahni: Stiahni, teraz: datetime, hodiny: Callable[[], float] = time.monotonic) -> dict:
    beh = slozka / "beh"
    for nazov in SUBORY_BEHU:
        (beh / f"{nazov}.json").unlink(missing_ok=True)

    zdroje = _citaj(slozka / "hladania.json", {"zdroje": []})["zdroje"]
    videne = _citaj(slozka / "videne.json", {})
    stav = _citaj(slozka / "stav.json", {})
    od_dni = rozsah_dni(stav, teraz)

    ponuky: dict[str, dict] = {}
    chyby = []
    strany_spolu = 0
    zaciatok = hodiny()
    for zdroj in zdroje:
        meno = nazov_zdroja(zdroj)
        if hodiny() - zaciatok > MAX_BEH_S:
            chyby.append({"zdroj": meno, "chyba": "nestihnuté – vypršal časový limit behu"})
            continue
        portal = zdroj.get("portal", "profesia")
        predpona = getattr(PORTALY[portal], "PREDPONA", "")
        # Portál, z ktorého ešte nič nie je vo videne, začne týždňom dozadu.
        dni_zdroja = PRVY_BEH_DNI if predpona and not any(i.startswith(predpona) for i in videne) else od_dni
        najdene, chyba, strany = zber_zdroja(zdroj, max(od_dni, dni_zdroja), set(videne), stiahni)
        strany_spolu += strany
        if chyba:
            chyby.append({"zdroj": meno, "chyba": chyba})
        for p in najdene:
            ponuky.setdefault(p["id"], {**p, "zdroje": []})["zdroje"].append(meno)

    for p in stav.get("na_doplnenie", []):
        if p["id"] not in videne and p["id"] not in ponuky:
            ponuky[p["id"]] = {**{k: p.get(k) for k in POLIA_ZOZNAMU}, "zdroje": ["na_doplnenie"]}

    vysledok = {
        "od_dni": od_dni,
        "zozbierane": teraz.isoformat(timespec="seconds"),
        "ponuky": list(ponuky.values()),
        "chyby": chyby,
        "prezrete_strany": strany_spolu,
    }
    _zapis(beh / "nove.json", vysledok)
    return vysledok


def _normalizuj(text: str | None) -> str:
    return " ".join((text or "").casefold().split())


def prikaz_agent(slozka: Path, vstup: Path, presmeruj: Callable[[str], str]) -> list[dict]:
    """Ponuky z mailu agenta Profesie, ktoré zber nenašiel. Vstup číta zo súboru, nič neskladá do shellu."""
    znamenie = lambda p: (_normalizuj(p.get("nazov")), _normalizuj(p.get("firma")))  # noqa: E731
    nove = _citaj(slozka / "beh" / "nove.json", {"ponuky": []})["ponuky"]
    videne = _citaj(slozka / "videne.json", {})
    zname = {znamenie(p) for p in nove} | {znamenie(v) for v in videne.values()}
    zname_id = {p["id"] for p in nove} | set(videne)

    chybajuce = []
    for polozka in _citaj(vstup, []):
        if znamenie(polozka) in zname:
            continue
        try:
            m = re.search(r"/O(\d+)", presmeruj(polozka["odkaz"]))
        except Exception as e:
            print(f"CHYBA {polozka.get('nazov')!r}: {e}")
            continue
        if m and m.group(1) not in zname_id:
            chybajuce.append({"id": m.group(1), "nazov": polozka.get("nazov"), "firma": polozka.get("firma")})
            zname_id.add(m.group(1))
    _zapis(slozka / "beh" / "z_agenta.json", [c["id"] for c in chybajuce])
    return chybajuce


def prikaz_detaily(slozka: Path, vstup: Path, stiahni: Stiahni) -> dict:
    ids = [str(i) for i in _citaj(vstup, [])]
    zo_zoznamu = {p["id"]: p for p in _citaj(slozka / "beh" / "nove.json", {"ponuky": []})["ponuky"]}
    ponuky, chyby = {}, []
    for id_ in ids:
        zaklad = zo_zoznamu.get(id_) or {"id": id_, "url": _url_detailu(id_)}
        if zaklad.get("text"):  # StartupJobs: detail už stiahol zber
            ponuky[id_] = zaklad
            continue
        try:
            detail = PORTALY[_portal_ponuky(id_, zaklad)].parse_detail(stiahni(zaklad["url"]))
            ponuky[id_] = {**zaklad, **{k: v for k, v in detail.items() if v is not None}}
        except Exception as e:
            chyby.append({"id": id_, "url": zaklad["url"], "chyba": str(e)})
    vysledok = {"ponuky": ponuky, "chyby": chyby}
    _zapis(slozka / "beh" / "detaily.json", vysledok)
    return vysledok


def prikaz_uloz(slozka: Path, vstup: Path, teraz: datetime) -> dict:
    """Zapíše prezreté ponuky do videne.json a posunie stav. Odmietne zastarané alebo chýbajúce súbory behu."""
    subor_nove = slozka / "beh" / "nove.json"
    nove = _citaj(subor_nove, None)
    if nove is None:
        raise ChybaBehu("chýba beh/nove.json – najprv spusti `zber.py zoznam`")
    zozbierane = datetime.fromisoformat(nove["zozbierane"])
    if not timedelta(0) <= teraz - zozbierane <= MAX_VEK_ZBERU:
        raise ChybaBehu(f"beh/nove.json je zo {nove['zozbierane']} – nie je z tohto behu")
    if not vstup.exists():
        raise ChybaBehu(f"chýba {vstup} – najprv ohodnoť kandidátov")
    if vstup.stat().st_mtime < subor_nove.stat().st_mtime:
        raise ChybaBehu(f"{vstup} je starší ako beh/nove.json – nie je z tohto behu")

    hodnotenie = _citaj(vstup, {})
    kandidati = [str(i) for i in _citaj(slozka / "beh" / "kandidati.json", [])]
    stav = _citaj(slozka / "stav.json", {})
    predosle = {p["id"]: p for p in stav.get("na_doplnenie", [])}
    zo_zoznamu = {p["id"]: p for p in nove["ponuky"]}
    videne = _citaj(slozka / "videne.json", {})
    datum = teraz.date().isoformat()

    na_doplnenie = []
    for id_ in dict.fromkeys([*zo_zoznamu, *kandidati, *hodnotenie]):
        p = zo_zoznamu.get(id_) or predosle.get(id_) or {"id": id_}
        zaklad = {"datum": datum, "nazov": p.get("nazov"), "firma": p.get("firma")}
        if id_ in hodnotenie:
            videne[id_] = {**zaklad, **hodnotenie[id_]}
        elif id_ in kandidati:
            pokusy = predosle.get(id_, {}).get("pokusy", 0) + 1
            if pokusy >= MAX_POKUSOV_DETAILU:
                videne[id_] = {**zaklad, "zaradenie": "detail_zlyhal"}
            else:
                na_doplnenie.append({**{k: p.get(k) for k in POLIA_ZOZNAMU}, "id": id_, "pokusy": pokusy})
        else:
            videne[id_] = {**zaklad, "zaradenie": "vyradene_krok1"}

    novy_stav = {"posledny_zber": nove["zozbierane"], "na_doplnenie": na_doplnenie}
    # Pri chybe zdroja ostane starý posledný beh, ďalší zber tak pokryje aj zmeškané dni.
    posledny = stav.get("posledny_beh") if nove["chyby"] else nove["zozbierane"]
    if posledny:
        novy_stav["posledny_beh"] = posledny
    _zapis(slozka / "videne.json", videne)
    _zapis(slozka / "stav.json", novy_stav)
    return videne


def vypis_nove(data: dict) -> str:
    """Jeden riadok na ponuku pre prvé triedenie: id | názov | firma | miesto | plat | zdroje."""
    riadky = []
    for p in data["ponuky"]:
        polia = [p["id"], p.get("nazov"), p.get("firma"), p.get("miesto"), p.get("plat"), ",".join(p.get("zdroje", []))]
        riadky.append(" | ".join(str(x) if x else "–" for x in polia))
    return "\n".join(riadky)


def vypis_detaily(data: dict, max_text: int = 4000) -> str:
    """Detaily kandidátov: hlavička, požiadavky (vždy celé do 2000 znakov) a skrátený text inzerátu."""
    bloky = []
    for id_, p in data["ponuky"].items():
        text = p.get("text") or ""
        if len(text) > max_text:
            text = text[:max_text] + "…"
        polia = (
            f"miesto: {p.get('miesto') or '–'} | pomer: {p.get('pomer') or '–'} | plat: {p.get('plat') or '–'} | "
            f"firma: {p.get('velkost_firmy') or '–'} | zverejnené: {p.get('datum') or '–'}"
        )
        poziadavky = f"POŽIADAVKY:\n{p['poziadavky'][:2000]}\n" if p.get("poziadavky") else ""
        bloky.append(f"=== {id_} | {p.get('nazov') or '–'} | {p.get('firma') or '–'}\n{p.get('url')}\n{polia}\n{poziadavky}TEXT:\n{text}")
    for c in data.get("chyby", []):
        bloky.append(f"=== {c['id']} | CHYBA: {c['chyba']} | {c.get('url', '')}")
    return "\n\n".join(bloky)


class StiahniHttp:
    """HTTP GET s pauzou medzi požiadavkami a jedným opakovaním."""

    def __init__(self, pauza_s: float = PAUZA_S):
        self.pauza_s = pauza_s
        self._posledna = 0.0

    def _otvor(self, url: str):
        cakaj = self._posledna + self.pauza_s - time.monotonic()
        if cakaj > 0:
            time.sleep(cakaj)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        return urllib.request.urlopen(req, timeout=20)

    def __call__(self, url: str) -> str:
        for pokus in (1, 2):
            try:
                with self._otvor(url) as odpoved:
                    return odpoved.read().decode("utf-8", errors="ignore")
            except Exception:
                if pokus == 2:
                    raise
                time.sleep(5)
            finally:
                self._posledna = time.monotonic()
        raise RuntimeError("nedosiahnuteľné")

    def presmeruj(self, url: str) -> str:
        """Konečná URL po presmerovaniach (sledovacie odkazy z mailov Profesie)."""
        try:
            with self._otvor(url) as odpoved:
                return odpoved.geturl()
        finally:
            self._posledna = time.monotonic()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pod = parser.add_subparsers(dest="prikaz", required=True)
    pod.add_parser("zoznam")
    pod.add_parser("agent").add_argument("vstup", type=Path)
    pod.add_parser("detaily").add_argument("vstup", type=Path)
    pod.add_parser("uloz").add_argument("vstup", type=Path)
    pod.add_parser("vypis").add_argument("co", choices=["nove", "detaily"])
    args = parser.parse_args(argv)

    teraz = datetime.now().replace(microsecond=0)
    try:
        if args.prikaz == "zoznam":
            v = prikaz_zoznam(SLOZKA, StiahniHttp(), teraz)
            print(f"od_dni={v['od_dni']} nove={len(v['ponuky'])} strany={v['prezrete_strany']} chyby={len(v['chyby'])}")
            for c in v["chyby"]:
                print(f"CHYBA {c['zdroj']}: {c['chyba']}")
        elif args.prikaz == "agent":
            chybajuce = prikaz_agent(SLOZKA, args.vstup, StiahniHttp().presmeruj)
            print(f"chybajuce={len(chybajuce)}")
            for c in chybajuce:
                print(f"{c['id']} | {c['nazov']} | {c['firma']}")
        elif args.prikaz == "detaily":
            v = prikaz_detaily(SLOZKA, args.vstup, StiahniHttp())
            print(f"detaily={len(v['ponuky'])} chyby={len(v['chyby'])}")
            for c in v["chyby"]:
                print(f"CHYBA {c['id']}: {c['chyba']}")
        elif args.prikaz == "uloz":
            v = prikaz_uloz(SLOZKA, args.vstup, teraz)
            print(f"videne={len(v)}")
        else:
            subor = SLOZKA / "beh" / f"{args.co}.json"
            data = _citaj(subor, {"ponuky": {} if args.co == "detaily" else []})
            print(vypis_nove(data) if args.co == "nove" else vypis_detaily(data))
    except ChybaBehu as e:
        print(f"CHYBA BEHU: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
