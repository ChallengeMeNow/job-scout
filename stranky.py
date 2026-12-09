"""Spoločné čítanie textu z HTML stránok s ponukami."""

import html
import re

MAX_TEXT = 8000


def text_bloku(fragment: str) -> str:
    """Text HTML fragmentu na jednom riadku, bez komentárov a tagov."""
    t = re.sub(r"<!--.*?-->", "", fragment, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("‍", "")
    return re.sub(r"\s+", " ", t).strip()


def riadky(stranka: str) -> list[str]:
    """Neprázdne riadky viditeľného textu (bez skriptov a štýlov)."""
    s = re.sub(r"<(script|style|svg|template)[^>]*>.*?</\1>", "", stranka, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", s))
    return [r.strip() for r in t.split("\n") if r.strip()]


def text_od_nadpisu(stranka: str) -> str:
    """Text stránky od prvého <h1> (preskočí menu a hlavičku), max. MAX_TEXT znakov."""
    m = re.search(r"<h1\b", stranka)
    return "\n".join(riadky(stranka[m.start():] if m else stranka))[:MAX_TEXT]
