"""Prevod prehľadu z Markdownu (prehlady/RRRR-MM-DD.md) na predmet a HTML telo mailu.

Použitie: python3 prehlad.py prehlady/2026-11-23.md
  -> 1. riadok výstupu je predmet, zvyšok HTML pre send_message.htmlBody
Podporuje iba to, čo prehľad používa: # predmet, ## a ### nadpisy, odrážky „- “,
citáty „> “ (bloky reakcií na skopírovanie), --- a **tučné**.
"""

import html
import re
import sys

_BLOK = (
    '<div style="background:#f4f4f4;padding:10px;white-space:pre-wrap;'
    'font-family:Arial,sans-serif;font-size:14px;border-radius:4px">'
)
_OBAL = '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.45;max-width:680px">'


def _riadok(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"(https://www\.(?:profesia\.sk|jobs\.cz|startupjobs\.cz)/\S+)", r'<a href="\1">\1</a>', t)


def md_na_html(md: str) -> tuple[str, str]:
    riadky = md.splitlines()
    predmet = riadky[0].lstrip("# ").strip() if riadky and riadky[0].startswith("# ") else ""
    telo = riadky[1:] if predmet else riadky

    vystup: list[str] = []
    zoznam = False
    citat: list[str] = []

    def uzavri() -> None:
        nonlocal zoznam, citat
        if zoznam:
            vystup.append("</ul>")
            zoznam = False
        if citat:
            vystup.append(_BLOK + html.escape("\n".join(citat).strip(), quote=False) + "</div>")
            citat = []

    for r in telo:
        if r.startswith(">"):
            if zoznam:
                uzavri()
            citat.append(r[1:].lstrip())
            continue
        if r.startswith("- "):
            if citat:
                uzavri()
            if not zoznam:
                vystup.append("<ul>")
                zoznam = True
            vystup.append(f"<li>{_riadok(r[2:])}</li>")
            continue
        uzavri()
        if r.startswith("### "):
            vystup.append(f"<h3>{_riadok(r[4:])}</h3>")
        elif r.startswith("## "):
            vystup.append(f"<h2>{_riadok(r[3:])}</h2>")
        elif r.strip() == "---":
            vystup.append("<hr>")
        elif r.strip():
            vystup.append(f"<p>{_riadok(r)}</p>")
    uzavri()
    return predmet, _OBAL + "\n".join(vystup) + "</div>"


if __name__ == "__main__":
    predmet, telo = md_na_html(open(sys.argv[1], encoding="utf-8").read())
    print(predmet)
    print(telo)
