"""Čítanie verejných stránok jobs.cz: výsledky hľadania (s filtrom dátumu) a detail ponuky.

ID ponúk majú predponu `jc-`, aby sa nebili s ID z Profesie.
"""

import html
import re
from urllib.parse import quote_plus

from stranky import text_bloku, text_od_nadpisu

ZAKLAD = "https://www.jobs.cz"
PREDPONA = "jc-"
PORTAL = "jobscz"

_KARTA = re.compile(r"<article\b[^>]*SearchResultCard[^>]*>.*?</article>", re.S)
_TAG = re.compile(r"<span\s+class=\"Tag\b[^\"]*\"[^>]*>(.*?)</span>", re.S)


def filter_datumu(od_dni: int) -> str:
    """jobs.cz pozná iba 24h, 3d a 7d."""
    return "24h" if od_dni <= 1 else "3d" if od_dni <= 3 else "7d"


def url_zdroja(zdroj: dict, strana: int, od_dni: int = 1) -> str:
    url = f"{ZAKLAD}/prace/?q%5B%5D={quote_plus(zdroj['q'])}&date={filter_datumu(od_dni)}"
    return url if strana == 1 else f"{url}&page={strana}"


def url_detailu(cislo: str) -> str:
    return f"{ZAKLAD}/rpd/{cislo}/"


def parse_zoznam(stranka: str) -> list[dict]:
    """Ponuky z výsledkov hľadania. Vek ponuky rieši filter dátumu v URL, preto `dni` = 0."""
    ponuky = []
    for karta in _KARTA.findall(stranka):
        cislo = re.search(r"data-jobad-id=\"(\d+)\"", karta)
        if not cislo:
            continue
        nazov = re.search(r"data-test-ad-title=\"([^\"]*)\"", karta)
        firma = re.search(r"<span\b[^>]*translate=\"no\"[^>]*>(.*?)</span>", karta[karta.find("SearchResultCard__footer"):], re.S)
        mesto = re.search(r"data-test=\"serp-locality\"[^>]*>(.*?)</li>", karta, re.S)
        tagy = [text_bloku(t) for t in _TAG.findall(karta)]
        plat = next((t for t in tagy if re.search(r"Kč|€|EUR", t)), None)
        rezim = next((t for t in tagy if re.search(r"(?i)domova|remote", t)), None)
        miesto = text_bloku(mesto.group(1)) if mesto else None
        if rezim:
            miesto = f"{miesto} ({rezim})" if miesto else rezim
        ponuky.append(
            {
                "id": PREDPONA + cislo.group(1),
                "nazov": html.unescape(nazov.group(1)).strip() if nazov else None,
                "firma": text_bloku(firma.group(1)) if firma else None,
                "miesto": miesto,
                "plat": plat,
                "dni": 0,
                "url": url_detailu(cislo.group(1)),
                "portal": PORTAL,
            }
        )
    return ponuky


def ma_dalsiu_stranu(stranka: str) -> bool:
    return "Pagination__button--next" in stranka


def je_prazdny_vysledok(stranka: str) -> bool:
    return "SearchResultCard" not in stranka and "Nenašli jsme" in html.unescape(stranka)


def parse_detail(stranka: str) -> dict:
    """Detail má na jobs.cz rôzne šablóny firiem, preto iba text od nadpisu."""
    detail = dict.fromkeys(("miesto", "pomer", "plat", "napln", "poziadavky", "velkost_firmy", "kontakt", "datum"))
    detail["text"] = text_od_nadpisu(stranka)
    return detail
