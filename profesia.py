"""Čítanie verejných stránok profesia.sk: zoznam ponúk a detail inzerátu."""

import html
import re
from urllib.parse import quote_plus

ZAKLAD = "https://www.profesia.sk"

_RIADOK = re.compile(r'<li class="list-row[^"]*".*?</li>', re.S)
_ODKAZ_PONUKY = re.compile(r'href="(/praca/[^"/?]+/O(\d+))[^"]*"')
_DNI = re.compile(r'data-dimension13="d(\d+)"')
_ISO_DATUM = re.compile(r"\d{4}-\d{2}-\d{2}")

# Popisky polí v detaile: štandardná slovenská šablóna aj firemné/anglické šablóny.
_POPISKY = {
    "miesto": ("Miesto práce", "Place of work"),
    "pomer": ("Druh pracovného pomeru", "Contract type", "Type of employment"),
    "plat": ("Základná zložka mzdy (brutto)", "Basic salary (gross)"),
    "velkost_firmy": ("Počet zamestnancov", "Number of employees"),
}
_SEKCIE = {
    "napln": ("Náplň práce, právomoci a zodpovednosti", "Job description, responsibilities and duties"),
    "poziadavky": ("Požiadavky na zamestnanca", "Job requirements"),
}
_KONCE_SEKCII = (
    "Zamestnanecké výhody, benefity",
    "Požiadavky na zamestnanca",
    "Informácie o výberovom konaní",
    "Inzerujúca spoločnosť",
    "Employee benefits",
    "Job requirements",
    "Information about the selection process",
    "Advertiser",
)
_MAX_TEXT = 8000


def _text(fragment: str | None) -> str | None:
    if fragment is None:
        return None
    t = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    t = re.sub(r"\s+", " ", t).strip()
    return t or None


def _trieda(riadok: str, trieda: str) -> str | None:
    m = re.search(r"class=['\"]" + trieda + r"['\"][^>]*>(.*?)</span>", riadok, re.S)
    return _text(m.group(1)) if m else None


def parse_zoznam(stranka: str) -> list[dict]:
    """Ponuky zo stránky zoznamu. Riadky bez odkazu na ponuku (reklama) preskočí."""
    ponuky = []
    for riadok in _RIADOK.findall(stranka):
        odkaz = _ODKAZ_PONUKY.search(html.unescape(riadok))
        if not odkaz:
            continue
        plat = re.search(r'class="label[^"]*"[^>]*>(.*?)</span>', riadok, re.S)
        dni = _DNI.search(riadok)
        ponuky.append(
            {
                "id": odkaz.group(2),
                "nazov": _trieda(riadok, "title"),
                "firma": _trieda(riadok, "employer"),
                "miesto": _trieda(riadok, "job-location"),
                "plat": _text(plat.group(1)) if plat else None,
                "dni": int(dni.group(1)) if dni else None,
                "url": ZAKLAD + odkaz.group(1),
                "portal": "profesia",
            }
        )
    return ponuky


def ma_dalsiu_stranu(stranka: str) -> bool:
    """Má stránka zoznamu odkaz na ďalšiu stranu (stránkovanie Profesie, `class="next"`)?"""
    return re.search(r"<a\b[^>]*\bclass=[\"']next[\"']", stranka) is not None


def je_prazdny_vysledok(stranka: str) -> bool:
    """Profesia hlási, že hľadaniu nevyhovuje žiadna ponuka (na rozdiel od zmeneného HTML)."""
    return "nenašli sme ponuky" in html.unescape(stranka).lower()


def _riadky(stranka: str) -> list[str]:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", stranka, flags=re.S)
    m = re.search(r"<main.*?</main>", s, re.S) or re.search(r"<body.*", s, re.S)
    obsah = m.group(0) if m else s
    t = html.unescape(re.sub(r"<[^>]+>", "\n", obsah))
    return [r.strip() for r in t.split("\n") if r.strip()]


def _hodnota_za(riadky: list[str], popisky: tuple[str, ...]) -> str | None:
    for i, r in enumerate(riadky):
        if r in popisky and i + 1 < len(riadky):
            return riadky[i + 1]
    return None


def _sekcia(riadky: list[str], popisky: tuple[str, ...]) -> str | None:
    for i, r in enumerate(riadky):
        if r in popisky:
            obsah = []
            for dalsi in riadky[i + 1 :]:
                if dalsi in _KONCE_SEKCII:
                    break
                obsah.append(dalsi)
            return "\n".join(obsah) or None
    return None


def _kontakt(riadky: list[str]) -> str | None:
    for r in riadky:
        for popisok in ("Kontaktná osoba:", "Contact person:"):
            if r.startswith(popisok):
                return r[len(popisok) :].strip() or None
    return None


def _datum(riadky: list[str]) -> str | None:
    for i, r in enumerate(riadky):
        if r.startswith(("Dátum zverejnenia", "Date of publication")):
            for dalsi in riadky[i : i + 4]:
                m = _ISO_DATUM.search(dalsi)
                if m:
                    return m.group(0)
    return None


def parse_detail(stranka: str) -> dict:
    """Polia z detailu inzerátu. Chýbajúce pole je None; `text` je celý text inzerátu."""
    riadky = _riadky(stranka)
    detail = {pole: _hodnota_za(riadky, popisky) for pole, popisky in _POPISKY.items()}
    detail.update({pole: _sekcia(riadky, popisky) for pole, popisky in _SEKCIE.items()})
    detail["kontakt"] = _kontakt(riadky)
    detail["datum"] = _datum(riadky)
    detail["text"] = "\n".join(riadky)[:_MAX_TEXT]
    return detail


def url_zdroja(zdroj: dict, strana: int, od_dni: int = 1) -> str:
    """URL stránky zdroja zoradenej od najnovších. `od_dni` Profesia nepotrebuje, stránkuje sa podľa veku ponúk."""
    if zdroj["typ"] == "kategoria":
        url = f"{ZAKLAD}/praca/{zdroj['slug']}/?sort_by=date"
    elif zdroj["typ"] == "hladanie":
        url = f"{ZAKLAD}/praca/?search_anywhere={quote_plus(zdroj['q'])}&sort_by=date"
    else:
        raise ValueError(f"neznámy typ zdroja: {zdroj['typ']}")
    return url if strana == 1 else f"{url}&page_num={strana}"
