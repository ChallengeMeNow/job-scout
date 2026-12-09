"""Čítanie verejných stránok StartupJobs.cz.

Zoznam ponúk sa na webe načítava až v prehliadači, preto zdroj je verejná sitemapa
(`/sitemap/offers.xml`, robots.txt povoľuje všetko) a z nej detail každej novej ponuky.
ID ponúk majú predponu `sj-`.
"""

import re

from stranky import riadky, text_bloku, text_od_nadpisu

ZAKLAD = "https://www.startupjobs.cz"
URL_SITEMAP = f"{ZAKLAD}/sitemap/offers.xml"
PREDPONA = "sj-"
PORTAL = "startupjobs"

_DATUM = re.compile(r"(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})")


def url_detailu(cislo: str) -> str:
    return f"{ZAKLAD}/nabidka/{cislo}"


def parse_sitemap(xml: str) -> list[tuple[str, str]]:
    """(číslo ponuky, URL) pre každú ponuku v sitemape, v poradí súboru."""
    najdene = re.findall(r"<loc>\s*(https://www\.startupjobs\.cz/nabidka/(\d+)/[^<\s]*)\s*</loc>", xml)
    return [(cislo, url) for url, cislo in najdene]


def _hlavicka(stranka: str, koniec_h1: int) -> list[str]:
    """Položky zoznamu hneď pod nadpisom: plat, režim, mesto, úväzok, dátum."""
    ul = re.search(r"<ul\b.*?</ul>", stranka[koniec_h1:], re.S)
    return [text_bloku(li) for li in re.findall(r"<li\b[^>]*>(.*?)</li>", ul.group(0), re.S)] if ul else []


def parse_detail(stranka: str) -> dict:
    detail = dict.fromkeys(("nazov", "firma", "miesto", "pomer", "plat", "napln", "poziadavky", "velkost_firmy", "kontakt", "datum"))
    h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", stranka, re.S)
    detail["text"] = text_od_nadpisu(stranka)
    if not h1:
        return detail
    nazov = text_bloku(h1.group(1))
    detail["nazov"] = nazov

    pred = riadky(stranka[: h1.start()])
    if nazov in pred:
        i = len(pred) - 1 - pred[::-1].index(nazov)
        if i + 1 < len(pred):
            detail["firma"] = pred[i + 1]

    mesto = rezim = None
    for polozka in _hlavicka(stranka, h1.end()):
        if re.search(r"Kč|€|EUR", polozka):
            detail["plat"] = polozka
        elif re.search(r"(?i)remote|hybrid|on-site", polozka):
            rezim = polozka
        elif re.search(r"(?i)full-time|part-time|freelance|brigád|internship|stáž|contract", polozka):
            detail["pomer"] = polozka
        elif re.match(r"(?i)aktualizováno|přidáno", polozka):
            d = _DATUM.search(polozka)
            if d:
                detail["datum"] = f"{d.group(3)}-{int(d.group(2)):02d}-{int(d.group(1)):02d}"
        elif mesto is None:
            mesto = polozka
    detail["miesto"] = f"{mesto} ({rezim})" if mesto and rezim else mesto or rezim
    return detail
