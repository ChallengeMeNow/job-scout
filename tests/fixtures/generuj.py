"""Generátor syntetických fixtures pre testy parserov.

Vytvorí minimálne HTML/XML s rovnakou štruktúrou, akú čítajú parsery
(profesia.py, jobscz.py, startupjobs.py), podľa stavu portálov v novembri 2026.
Firmy, ľudia, ID aj texty inzerátov sú vymyslené. Výstup je deterministický,
test_fixtures.py overuje, že uložené súbory zodpovedajú generátoru.

Použitie (z koreňa repa): python3 tests/fixtures/generuj.py
"""

from pathlib import Path

SLOZKA = Path(__file__).resolve().parent
POZNAMKA = "Syntetická fixture z tests/fixtures/generuj.py: štruktúra portálu, vymyslené firmy, ľudia a texty."

FIRMY = (
    "Alfa", "Beta", "Gama", "Delta", "Epsilon", "Zeta", "Eta", "Theta", "Iota", "Kappa",
    "Lambda", "My", "Ny", "Xi", "Omikron", "Pi", "Rho", "Sigma", "Tau", "Ypsilon",
)


def firma(i: int) -> str:
    return f"Firma {FIRMY[i % len(FIRMY)]} {'a.s.' if i % 3 == 1 else 's.r.o.'}"


def slug_firmy(i: int) -> str:
    return f"firma-{FIRMY[i % len(FIRMY)].lower()}"


def entity(text: str) -> str:
    """Kódovanie ako v atribútoch Profesie: okrem písmen, číslic a , . - _ všetko ako &#x..;"""
    return "".join(
        c if c.isascii() and (c.isalnum() or c in ",.-_") else f"&#x{ord(c):02X};" if ord(c) < 0x100 else f"&#x{ord(c):04X};"
        for c in text
    )


def suma(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# --- Profesia: zoznam -------------------------------------------------------------------------

POZICIE_SK = (
    "Inžinier prevádzky aplikácií",
    "Backend vývojár (Python)",
    "IT administrátor / IT administrátorka",
    "Vedúci IT oddelenia",
    "Analytik dát",
    "Frontend vývojár (React)",
    "Správca siete",
    "Projektový manažér IT",
    "Tester softvéru",
    "Konzultant ERP systémov",
    "Technický riaditeľ",
    "Vývojár integrácií",
    "Špecialista podpory používateľov",
    "Databázový špecialista",
    "Architekt riešení",
    "Mobilný vývojár",
    "Produktový vlastník",
    "Bezpečnostný analytik",
    "Junior programátor",
    "Špecialista automatizácie procesov",
)
MESTA_SK = ("Bratislava", "Košice", "Žilina", "Nitra", "Banská Bystrica", "Prešov", "Trnava", "Martin", "Poprad", "Zvolen")

SVG_PENIAZE = "<svg   class='icon money green' viewbox=\"0 0 20 20\"><use xlink:href='/images/svg/money.svg#Layer_1'></use></svg>"
SVG_HVIEZDA = "<svg   class='icon star ' viewbox=\"0 0 20 20\"><use xlink:href='/images/svg/star.svg#Layer_1'></use></svg>"


def plat_sk(i: int) -> str:
    zaklad = 2900 - 50 * i
    return (
        f"Od {suma(zaklad)} EUR/mesiac",
        f"{suma(zaklad)} EUR/mesiac",
        f"{suma(zaklad)} - {suma(zaklad + 800)} EUR/mesiac",
        f"Od {12 + i} EUR/hod.",
    )[i % 4]


def vek_text(dni: int) -> str:
    return "Pred 2 hodinami" if dni == 0 else "Včera" if dni == 1 else f"Pred {dni} dňami"


def riadok_profesia(id_: int, i: int, poradie: int, miesto: str, dni: int, logo: bool) -> str:
    slug = slug_firmy(i)
    hladanie = f"00000000-0000-4000-8000-{poradie:012d}"
    odkaz = f"/praca/{slug}/O{id_}?search_id={hladanie}"
    logo_html = (
        f'\n<a href="{entity(f"/praca/{slug}/C{1000 + i}")}" class="offer-company-logo-link"><picture>'
        f'<img src="{entity(f"/images/logo/{1000 + i}.png")}" class="toplogo" width="120" height="50" '
        f'alt="{entity("Logo " + firma(i))}" data-dimension8="Logo"/></picture></a>'
        if logo
        else ""
    )
    return (
        f'<li class="list-row" >{logo_html}<h2><a  id="offer{id_}" href="{entity(odkaz)}">'
        f"<span class='title'>{POZICIE_SK[poradie % len(POZICIE_SK)]}</span></a></h2>"
        f"<span class='employer'>{firma(i)}</span>"
        f"<span title=\"{entity(miesto)}\" class='job-location'>{miesto}</span>"
        f"<span class='label-group'><a\n"
        f'    href="{odkaz}"\n'
        f'    class="half-margin-on-right"\n'
        f'    data-dimension7="Salary label"\n'
        f"    >\n"
        f'    <span class="label label-bordered green half-margin-on-top">\n'
        f"        {SVG_PENIAZE}\n"
        f"        {plat_sk(poradie)}\n"
        f"    </span></a>\n"
        f"</span><div class='list-footer'><div class='row'><div class='col-sm-6 col-sm-push-6 list-footer-right'>"
        f"<span  data-dimension13=\"d{dni}\" data-dimension14=\"d{dni}\" class='info'> <strong>{vek_text(dni)}</strong></span></div> "
        f"<div class='col-sm-6 col-sm-pull-6 list-footer-left'><span class='actions'> "
        f'<a id="S{id_}" data-bookmark-url="/bookmark-offer/{id_}?_locale=sk" data-offer-id="{id_}" class="star action" '
        f'href="{entity("/prihlasenie?redirect_uri=/praca/")}">{SVG_HVIEZDA}<span class="hidden-xs">Uložiť ponuku</span></a>'
        f"</span></div> </div> </div> </li>"
    )


REKLAMA_PROFESIA = """<li class="list-row native-agent">
    <span class="title">Pracovné ponuky e-mailom: Informačné technológie, Práca iba z domu</span>
    <p class="half-margin-on-top">Dostávajte na e-mail nové pracovné ponuky:</p>
    <form class="form-horizontal" action="/agent" method="post">
        <input name="backurl" type="hidden" value="/praca/informacne-technologie/?remote_work=1&amp;sort_by=date">
        <input placeholder="Zadajte e-mail" name="e_mail" class="form-control" type="text" value="" aria-label="Zadajte&#x20;e-mail">
        <div class="agreement-text margin-on-bottom">Aktivovaním posielania ponúk súhlasím s <a href="/podmienky-pouzivania">podmienkami služby</a>.</div>
        <button type="submit" class="btn btn-primary">Aktivovať</button>
    </form>
</li>"""


def stranka_profesia(nadpis: str, obsah: str, sidebar: str = "") -> str:
    return f"""<!DOCTYPE html>
<!-- {POZNAMKA} -->
<html lang="sk">
<head>
<meta charset="utf-8">
<title>{nadpis} | Profesia.sk</title>
<script>window.dataLayer = window.dataLayer || [];</script>
</head>
<body>
<header><nav><ul class="nav"><li><a href="/praca/">Ponuky práce</a></li><li><a href="/firmy/">Firmy</a></li><li><a href="/prihlasenie">Prihlásiť sa</a></li></ul></nav></header>
<div id="content"><div class="container"><div class="row">
<aside class="col-sm-3 sidebar-left">{sidebar}</aside>
<main class="col-sm-6">
{obsah}
</main>
</div></div></div>
<footer><p>Pracovný portál</p></footer>
</body>
</html>
"""


def zoznam_profesia(nadpis: str, url_zdroja: str, ids: range, firma_od: int, dni: list[int], miesta: list[str], logo, reklama_na: int | None = None) -> str:
    riadky = [riadok_profesia(id_, firma_od + n, n, miesta[n], dni[n], logo(n)) for n, id_ in enumerate(ids)]
    if reklama_na is not None:
        riadky.insert(reklama_na, REKLAMA_PROFESIA)
    dalsia = "&amp;".join(entity(cast) for cast in f"{url_zdroja}&page_num=2".split("&"))
    strankovanie = (
        '<ul class="pagination"><li class="active"><span>1</span></li>'
        f'<li><a href="{dalsia}">2</a></li><li><a href="{dalsia}" class="next">Ďalšia</a></li></ul>'
    )
    obsah = f"<h1>{nadpis}</h1>\n<ul class=\"list\">\n" + "\n".join(riadky) + "\n</ul>\n" + strankovanie
    return stranka_profesia(nadpis, obsah)


def profesia_kategoria() -> str:
    dni = [0, 0, 0, 0, 15, 0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 5, 6, 6, 7]
    miesta = [f"{MESTA_SK[n % len(MESTA_SK)]}, Slovensko" + (" (Pozícia umožňuje občasnú prácu z domu)" if n % 3 == 0 else "") for n in range(20)]
    return zoznam_profesia("Informačné technológie", "/praca/informacne-technologie/?sort_by=date", range(5900101, 5900121), 0, dni, miesta, lambda n: n % 5 == 2)


def profesia_hladanie() -> str:
    dni = [5, 25, 17, 13, 10, 26, 4, 16, 3, 20, 4, 7, 3, 12, 30, 31, 9, 13, 2, 24]
    miesta = [f"{MESTA_SK[(n + 3) % len(MESTA_SK)]}, Slovensko" + (" (Práca vyžaduje cestovanie)" if n % 4 == 1 else "") for n in range(20)]
    return zoznam_profesia("Ponuky práce: automatizácia", "/praca/?search_anywhere=automatizacia&sort_by=date", range(5900201, 5900221), 5, dni, miesta, lambda n: n % 3 == 1)


def profesia_remote() -> str:
    dni = [2] * 10 + [18, 18, 3, 4, 4, 4, 4, 4, 4, 6]
    miesta = ["Práca z domu" if n % 4 else "Bratislava, Slovensko (Práca z domu)" for n in range(20)]
    return zoznam_profesia(
        "Informačné technológie – práca z domu", "/praca/informacne-technologie/?remote_work=1&sort_by=date", range(5900301, 5900321), 10, dni, miesta, lambda n: n % 2 == 1, reklama_na=10
    )


def profesia_prazdny() -> str:
    sidebar = """<div class="card search-card margin-on-bottom no-result">
    <svg   class='icon no-result icon-lg icon-center' viewbox="0 0 20 20"><use xlink:href='/images/svg/no-result.svg#Layer_1'></use></svg>
    <h1>Ľutujeme, ale nenašli sme ponuky vyhovujúce Vašim kritériám.</h1> Pozrite si podobné ponuky práce alebo <a href="/search_offers.php" rel="nofollow">upravte kritériá hľadania</a>.
</div>"""
    obsah = """<div id="recommendations-offers-similar"></div>
<script>
    document.addEventListener('DOMContentLoaded', function () { /* podobné ponuky sa načítajú dodatočne */ });
</script>"""
    return stranka_profesia("Ponuky práce: Supabase", obsah, sidebar)


# --- Profesia: detail -------------------------------------------------------------------------


def pole_profesia(ikona: str, popisok: str, hodnota: str) -> str:
    return f"""                    <div class="col-sm-6 margin-on-bottom">
                        <div class="row">
                            <div class="col-xs-1 col-sm-2"><svg   class='icon {ikona} gray' viewbox="0 0 20 20"><use xlink:href='/images/svg/{ikona}.svg#Layer_1'></use></svg></div>
                            <div class="col-xs-11 col-sm-10">
                                <strong>{popisok}</strong>
                                <br>
                                {hodnota}
                            </div>
                        </div>
                    </div>"""


def zoznam_html(polozky: list[str]) -> str:
    return "<ul>" + "".join(f"<li><p>{p}</p></li>" for p in polozky) + "</ul>"


def suhrn_profesia(id_: int, datum: str, iso: str, lokalita: str, pozicia: str, firma_: str, plat: str) -> str:
    return f"""<div class="padding-on-bottom overall-info">
    <strong>ID: </strong>{id_}&nbsp;
    <strong> Dátum zverejnenia: </strong> <span>{datum}</span>&nbsp;

    <span class="hidden" itemprop="datePosted">{iso}</span>
    <span class='hidden-xs'><strong>lokalita: </strong>{lokalita} &nbsp; <strong>Pozícia: </strong><a href="{entity("/praca/pozicia/")}">{pozicia}</a> &nbsp; <strong>Spoločnosť: </strong>{firma_} &nbsp; <strong>Základná zložka mzdy (brutto): </strong>{plat}</span>
</div>"""


def profesia_detail_plny() -> str:
    nazov = "Vývojár interných nástrojov / Vývojárka interných nástrojov"
    f = firma(0)
    polia = "\n".join(
        [
            '<div class="row">',
            pole_profesia(
                "1-location",
                "Miesto práce",
                '<span itemprop="jobLocation" itemscope itemtype="http://schema.org/Place">\n'
                '                                    <span itemprop="address">Priemyselná, Žilina</span>\n'
                "                                </span>",
            ),
            pole_profesia("1-contract-type", "Druh pracovného pomeru", '<span itemprop="employmentType">plný úväzok</span>'),
            "</div>",
            '<div class="row">',
            pole_profesia("1-calendar", "Termín nástupu", "<span>DOHODA</span>"),
            pole_profesia(
                "1-salary",
                "Základná zložka mzdy (brutto)",
                '<span class="salary-range d-block">3 000 EUR/mesiac</span>'
                '<span class="salary-desc">Ponúknutá základná mzda závisí od skúseností a kvalifikácie kandidáta.</span>',
            ),
            "</div>",
        ]
    )
    napln = "<p>Vo firme budeš mať na starosti vývoj interných nástrojov pre obchod, sklad a fakturáciu, od zadania po nasadenie.</p>" + zoznam_html(
        [
            "Zber požiadaviek od kolegov z jednotlivých oddelení",
            "Návrh dátového modelu a používateľského rozhrania",
            "Vývoj, testovanie a nasadenie nových funkcií",
            "Napojenie na účtovný systém a e-shop",
            "Údržba existujúcich aplikácií a riešenie chýb",
            "Dokumentácia a zaškolenie používateľov",
        ]
    )
    benefity = zoznam_html(
        [
            "Stravné lístky nad rámec zákona",
            "Príspevok na šport",
            "Notebook a mobilný telefón",
            "Vzdelávanie hradené zamestnávateľom",
            "Pružný začiatok pracovného času",
        ]
    )
    poziadavky = (
        "<h4>Minimálne dosiahnuté vzdelanie</h4><div class='details-desc'>stredoškolské s maturitou</div> "
        '<h4>Jazykové znalosti</h4><div class="details-desc">Anglický jazyk - Pokročilý (C1)</div>'
        "<h4>Ostatné znalosti</h4><div class='details-desc'>Python - Pokročilý<br />SQL - Pokročilý</div>"
        "<h4>Prax na pozícii/v oblasti</h4><div class='details-desc'>min. 3 roky vo vývoji softvéru</div>"
        "<h4>Osobnostné predpoklady a zručnosti</h4><div class='details-desc'>"
        + zoznam_html(["Samostatnosť pri riešení úloh", "Ochota vysvetľovať technické veci zrozumiteľne", "Záujem o procesy vo firme"])
        + "</div>"
    )
    obsah = f"""<div class="card card-content">
<script type="application/ld+json">{{"@type": "JobPosting", "title": "{nazov}"}}</script>
<picture><img src="{entity("/images/logo/1000.png")}" class="logo-offer" width="240" height="100" alt="{entity("Logo " + f)}"/></picture>
<h1 class="no-margin-on-bottom" itemprop="title">{nazov}</h1><h2 itemprop="hiringOrganization"><span>{f}</span></h2><div class="clearfix"></div>
<div class="panel panel-default">
    <div class="panel-body">
{polia}
    </div>
</div>
<div class="details" itemprop="description"><div class='job-info details-section'><div class='subtitle-line'><h3>Informácie o pracovnom mieste</h3></div> <h4>Náplň práce, právomoci a zodpovednosti</h4><div class='details-desc'>{napln}</div> <h4>Zamestnanecké výhody, benefity</h4><div class='details-desc'>{benefity}</div></div> <div class='job-requirements details-section'><div class='subtitle-line'><h3>Požiadavky na zamestnanca</h3></div> {poziadavky}</div> </div><div class='company-info details-section'><div class='subtitle-line'><h3>Inzerujúca spoločnosť</h3></div> <h4>Stručná charakteristika spoločnosti</h4><div class='details-desc'>{f} je vymyslená firma pre testy. Predáva kancelárske potreby firmám aj domácnostiam.</div> <h4>Počet zamestnancov</h4><div class='details-desc'>50-99 zamestnancov</div> <h4>Kontakt</h4><div class='details-desc'>Kontaktná osoba: Jana Vzorová<br />E-mail: <a rel="nofollow" id="offer-reaction-email" href="{entity("/job-application-redirect/5900001")}">poslať životopis</a></div></div>
<div class="actions"><a class="btn btn-primary" href="{entity("/job-application-redirect/5900001")}">Reagovať na ponuku</a></div>
{suhrn_profesia(5900001, "12.11.2026", "2026-11-12", "Žilina", "Programátor / programátorka", f, "3 000 EUR/mesiac")}
</div>"""
    return stranka_profesia(nazov, obsah).replace("<main class=\"col-sm-6\">", '<main id="detail" class="col-sm-8">')


def box_firemna_sablona(popisok: str, hodnota: str) -> str:
    return f"""                <div class="col-md-4 upper-info-box">
                    <div class="row">
                        <div class="col-xs-2"><img src="/images/icons/info.svg" width="42" height="42" alt="" /></div>
                        <div class="col-xs-10 upper-info-box-desc">
                            <div class="upper-info-box-title bold">
                                {popisok}
                            </div>
                            <span class="upper-info-box-content">
                            {hodnota}
                        </span>
                        </div>
                    </div>
                </div>"""


def profesia_detail_remote() -> str:
    nazov = "Technical Support Engineer (home office)"
    f = firma(2)
    boxy = "\n".join(
        [
            box_firemna_sablona("Place of work", "Remote work"),
            box_firemna_sablona(
                "Basic salary (gross)",
                '<span class="salary-range d-block">From 1 800 EUR/month</span>'
                '<span class="salary-desc">*Annual bonus up to 10 % of the basic salary.</span>',
            ),
            box_firemna_sablona("Contract type", "full-time"),
        ]
    )
    obsah = f"""<div class="card card-content"><div class="maintextearea"><section class="firma-design">
<header class="firma-header"><nav><ul><li><a href="#o-nas">O nás</a></li><li><a href="#pozicie">Voľné pozície</a></li><li><a href="#benefity">Benefity</a></li><li><a href="?lang=en">EN</a></li><li><a href="?lang=sk">SK</a></li></ul></nav>
<p class="hero">Pomáhame malým kanceláriám, aby im systémy bežali bez výpadkov</p></header>
<a href="{entity("/praca/" + slug_firmy(2) + "/")}" class="back">späť na voľné pracovné miesta</a>
<h1>{nazov}</h1>
<div class="row upper-info">
{boxy}
</div>
<div class="description">
<p>Join our support team of twelve and help customers solve problems with our software for small offices.</p>
<p>You can work from home anywhere in Slovakia; the team meets in person once a quarter.</p>
<p><strong>As our Technical Support Engineer, you will:</strong></p>
<ul><li>answer tickets from customers and partners by e-mail and phone</li><li>reproduce reported problems and hand them over to developers with clear findings</li><li>search application and system logs for the root cause</li><li>keep the internal knowledge base up to date</li></ul>
<p><strong>Ideal candidate has:</strong></p>
<ul><li>at least 1 year of experience in technical support</li><li>English at B2 level, written and spoken</li><li>basic knowledge of Linux and Windows Server</li><li>basic knowledge of networking and SQL</li></ul>
</div>
<div class="contact"><p class="label">Kontaktná osoba</p><p>Petra Ukážková</p><a id="offer-reaction-custom" href="{entity("/job-application-redirect/5900002")}">Poslať životopis</a></div>
</section></div></div>
<div class="share"><ul><li><a href="#">Apply for a job</a></li><li><a href="#">Recommend job to a friend</a></li></ul></div>
{suhrn_profesia(5900002, "20.11.2026", "2026-11-20", "Remote work", "IT/Technical Support Specialist", f, "1 800 EUR/month")}"""
    return stranka_profesia(nazov, obsah).replace("<main class=\"col-sm-6\">", '<main id="detail" class="col-sm-8">')


# --- jobs.cz ----------------------------------------------------------------------------------

SVG_FIRMA = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" id="ikona-firma" aria-hidden="true">\n<path d="M4 20h8V4H4zM14 20h6v-8h-6z" fill="currentColor"/>\n</svg>'
SVG_MIESTO = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" id="ikona-miesto" aria-hidden="true">\n<path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7z" fill="currentColor"/>\n</svg>'
SVG_HVIEZDA_CZ = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">\n<path d="M12 2l3 7h7l-6 5 2 8-6-4-6 4 2-8-6-5h7z" fill="currentColor"/>\n</svg>'

# (názov v atribúte, firma, lokalita, tagy, plat (od, do) alebo None, logo)
KARTY_JOBSCZ = (
    ("Technický ředitel/ka", 0, "Brno", ("Odpověď do 2 týdnů", "Možnost občasné práce z domova", "Odpovězte teď a budete mezi prvními"), None, True),
    ("Head of IT", 1, "Praha", (), (80000, 100000), False),
    ("Asistent/ka technického ředitele", 2, "Praha", (), (50000, 70000), False),
    ("Vedoucí IT &amp; digitalizace", 3, "Ostrava – Vítkovice + 1 další lokalita", ("Možnost občasné práce z domova",), (60000, 70000), True),
    ("Solution architect", 4, "Plzeň", ("Práce převážně z domova",), (90000, 130000), False),
    ("AI engineer", 5, "Praha – Karlín", ("Odpověď do 2 týdnů",), None, True),
    ("Fractional CTO", 6, "Olomouc", (), None, False),
    ("IT manažer/ka", 7, "Hradec Králové", (), (70000, 90000), False),
    ("Vývojář/ka automatizací", 8, "Liberec", ("Možnost občasné práce z domova",), None, True),
    ("Spoluzakladatel/ka – technologie", 9, "Zlín", ("Odpovězte teď a budete mezi prvními",), None, False),
)


def tag_jobscz(text: str, druh: str = "neutral") -> str:
    return f'                    <span   class="Tag Tag--{druh} Tag--small Tag--subtle"\n>{text}</span>'


def karta_jobscz(n: int, nazov: str, i: int, lokalita: str, tagy, plat, logo: bool) -> str:
    cislo = 2009000001 + n
    f = firma(i)
    telo = []
    if plat:
        telo.append(tag_jobscz(f"                                        \n\n    {suma(plat[0]).replace(' ', chr(0xA0))} &zwj;–&zwj; {suma(plat[1]).replace(' ', chr(0xA0))} Kč\n                            ", "success"))
    telo += [tag_jobscz(t) for t in tagy]
    logo_html = (
        f"""                    <div


    class="SearchResultCard__logo"

>
    <figure class="CompanyLogo CompanyLogo--center CompanyLogo--medium">
    <img
        class="Image"
        alt="{f}"
        src="https://www.jobs.cz/static/logo/{cislo}.png"
        loading="lazy"
    />
</figure>
</div>
"""
        if logo
        else ""
    )
    return f"""<article


    class="SearchResultCard"

>
        <header


    class="SearchResultCard__header"

>
            <h2
     data-test-ad-title="{nazov}"

    class="SearchResultCard__title"

>
<a
     data-jobad-id="{cislo}" data-link="jd-detail" data-jobad-index="{n}" data-jobad-recruitment-process-id="{cislo}"
    href="https://www.jobs.cz/rpd/{cislo}/?searchId=00000000-0000-4000-8000-000000000000&amp;rps=233"

    class="link-primary SearchResultCard__titleLink"

>                {nazov}
            </a>
        </h2>
{logo_html}                <div
     data-test-ad-status="default"

    class="SearchResultCard__status SearchResultCard__status--default"

>
                {18 + n % 6}. listopadu
        </div>
                    <a  data-ad-id="{cislo}" data-serp-ad-favorite-link="0"  class="SearchResultCard__favoriteLink"
 href="/prihlasit-se/?ref=https://www.jobs.cz/prace/%3FaddToFavorite%3D{cislo}" title="Přidat do Uložených nabídek" rel="nofollow">
	{SVG_HVIEZDA_CZ}

</a>
            </header>
    <div


    class="SearchResultCard__body"

>
{chr(10).join(telo)}
            </div>
    <footer


    class="SearchResultCard__footer"

>
    <ul class="SearchResultCard__footerList">
                <li


    class="SearchResultCard__footerItem"

>
                {SVG_FIRMA}

                            <span translate="no">{f}</span>
                    </li>
        <li
     data-test="serp-locality"

    class="SearchResultCard__footerItem"

>
                {SVG_MIESTO}

                            {lokalita}
                    </li>
                </ul>
</footer>
</article>"""


def stranka_jobscz(nadpis: str, obsah: str) -> str:
    return f"""<!DOCTYPE html>
<!-- {POZNAMKA} -->
<html lang="cs">
<head>
<meta charset="utf-8">
<title>{nadpis} | Jobs.cz</title>
<script>window.__STATE__ = {{}};</script>
</head>
<body>
<header class="Header"><nav class="Navigation"><a href="/prihlasit-se/">Přihlásit</a> <button type="button">Menu</button>
<ul><li><a href="/prace/">Nabídky práce</a></li><li><a href="/brigady/">Brigády</a></li><li><a href="/zivotopis/">Vytvořit si životopis</a> <span class="Badge">Nové</span></li><li><a href="/pro-firmy/">Pro firmy</a></li></ul>
</nav></header>
<main>
{obsah}
</main>
<footer class="Footer"><ul><li><a href="/zivotopis/">Vytvořit si životopis</a></li><li><a href="/pro-firmy/">Pro firmy</a></li></ul></footer>
</body>
</html>
"""


def jobscz_zoznam() -> str:
    karty = "\n".join(karta_jobscz(n, *k) for n, k in enumerate(KARTY_JOBSCZ))
    strankovanie = (
        '<nav class="Pagination"><ul class="Pagination__list">'
        '<li class="Pagination__item"><span class="Pagination__link Pagination__link--active">1</span></li>'
        '<li class="Pagination__item"><a class="Pagination__link" href="/prace/?q%5B0%5D=CTO&page=2" aria-label="Přejít na stránku 2">2</a></li>'
        '<li class="Pagination__item"><a class="Button Button--secondary Button--square Pagination__button--next" href="/prace/?q%5B0%5D=CTO&page=2" '
        'aria-label="Přejít na stránku 2"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewbox="0 0 24 24" aria-hidden="true">'
        '<path d="M9 6l6 6-6 6" fill="none" stroke="currentColor"/></svg></a></li></ul></nav>'
    )
    return stranka_jobscz("Nabídky práce: CTO", f'<h1>Nabídky práce: CTO</h1>\n<div class="SearchResults">\n{karty}\n</div>\n{strankovanie}')


def jobscz_prazdny() -> str:
    obsah = """<h1>Nabídky práce: Supabase</h1>
<div class="EmptyState">
<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" aria-hidden="true">
<path d="M3 3h18v18H3z" fill="currentColor"/>
</svg>

  <div>                            Nenašli jsme <strong><span class="text--warning">žádné nabídky</span></strong> práce odpovídající zadání
                    </div>
</div>

    <p   class="typography-body-small-text-regular text-secondary text-center mt-600 mb-800"
>                    Zkuste upravit zadání hledání.</p>"""
    return stranka_jobscz("Nabídky práce: Supabase", obsah)


def jobscz_detail() -> str:
    f = firma(0)
    obsah = f"""<nav class="Breadcrumbs"><a href="/prace/">Nabídky práce</a> <span>Detail nabídky</span></nav>
<div class="JobDescriptionHeading"><h1   class="typography-heading-medium-text"
>Technický ředitel/ka</h1></div><div


    class="IconWithText"

>{SVG_FIRMA}<span>Společnost</span> <a href="/firma/{slug_firmy(0)}/">{f}</a></div>
<div class="IconWithText">{SVG_MIESTO}<span>Brno</span></div>
<div class="RichContent">
<p>Hledáme technického ředitele nebo ředitelku, který/á povede malý vývojový tým a bude odpovídat za interní systémy firmy.</p>
<p><strong>Co vás čeká:</strong></p>
<ul><li>vedení týmu pěti vývojářů</li><li>návrh architektury interních nástrojů</li><li>spolupráce s vedením na technologické strategii</li><li>výběr dodavatelů a hlídání rozpočtu na IT</li></ul>
<p><strong>Co očekáváme:</strong></p>
<ul><li>zkušenost s vedením týmu</li><li>znalost cloudových služeb a databází</li><li>schopnost vysvětlit technická rozhodnutí vedení</li></ul>
<p><strong>Co nabízíme:</strong></p>
<ul><li>možnost občasné práce z domova</li><li>5 týdnů dovolené</li><li>příspěvek na vzdělávání</li></ul>
</div>"""
    return stranka_jobscz(f"Technický ředitel/ka – {f}", obsah)


# --- StartupJobs ------------------------------------------------------------------------------

SJ_NABIDKY = (
    (41001, "python-vyvojar-ka-interni-nastroje"),
    (41007, "fractional-cto"),
    (41015, "ai-engineer-automatizace"),
    (41022, "head-of-technology"),
    (41030, "spoluzakladatel-ka-cto"),
)
SJ_LI = (
    '<li class="inline-flex shrink-0 flex-nowrap label-sm whitespace-nowrap not-first:before:px-2 '
    "not-first:before:content-[&#39;●&#39;] text-neutral-400\n          md:text-neutral-500\">"
)


def startupjobs_sitemap() -> str:
    polozky = "\n".join(f"    <url>\n        <loc>https://www.startupjobs.cz/nabidka/{c}/{s}</loc>\n    </url>" for c, s in SJ_NABIDKY)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!-- {POZNAMKA} -->
<urlset xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{polozky}
</urlset>
"""


def startupjobs_detail() -> str:
    nazov = "Python vývojář/ka – interní nástroje"
    f = "Firma Omega a.s."
    hlavicka = "".join(
        f"{SJ_LI}<!--[-->{polozka}<!--]--></li>"
        for polozka in ("80–150 tis. Kč", "On-site, Hybrid", "Praha <!---->", "Full-time", "Aktualizováno 25. 11. 2026")
    )
    return f"""<!DOCTYPE html>
<!-- {POZNAMKA} -->
<html lang="cs">
<head>
<meta charset="utf-8">
<title>{nazov} | StartupJobs.cz</title>
<script type="application/ld+json">{{"@type": "JobPosting", "title": "{nazov}"}}</script>
</head>
<body><div id="__nuxt"><!--[-->
<header><nav><a href="/nabidky">Nabídky</a> <a href="/firmy">Firmy</a> <a href="/testy">Testy</a> <a href="/profil">Profil</a></nav></header>
<main>
<nav class="breadcrumbs"><ol><li><a href="/nabidky">Pracovní nabídky</a></li><li><a href="/nabidky/vyvoj">Vývoj</a></li><li><a href="/nabidky/vyvoj/python">Python vývojář</a></li></ol></nav>
<section class="offer-header">
<div class="company-card"><p>{nazov}</p><p><a href="/firma/firma-omega">{f}</a></p><p>Technologie</p></div>
<h1 class="mb-4 display-3xl md:display-3.5xl">{nazov}</h1>
<ul class="flex w-min py-2 leading-tight font-semibold"><!--[-->{hlavicka}<!--]--></ul>
</section>
<article class="offer-body">
<p>Jsme menší technologická firma, která vyvíjí software pro plánování výroby.</p>
<p>Do týmu hledáme <strong>Python vývojáře/ku</strong>, který/á bude stavět a udržovat naše interní nástroje.</p>
<p>Co budete dělat:</p>
<ul><li>vývoj backendu interních aplikací v Pythonu</li><li>napojení na účetní a skladový systém</li><li>automatizace ručních úkolů kolegů</li></ul>
<p>Co očekáváme:</p>
<ul><li>alespoň 3 roky praxe s Pythonem</li><li>znalost SQL a REST API</li><li>chuť mluvit s uživateli</li></ul>
<p>Eva Příkladová, HR {f}</p>
</article>
</main>
<footer><p>Přihlaste se k newsletteru</p><p>Kontakt</p></footer>
<!--]--></div></body>
</html>
"""


def vygeneruj() -> dict[str, str]:
    return {
        "zoznam_kategoria.html": profesia_kategoria(),
        "zoznam_hladanie.html": profesia_hladanie(),
        "zoznam_remote.html": profesia_remote(),
        "zoznam_prazdny.html": profesia_prazdny(),
        "detail_plny.html": profesia_detail_plny(),
        "detail_remote.html": profesia_detail_remote(),
        "jobscz_zoznam.html": jobscz_zoznam(),
        "jobscz_prazdny.html": jobscz_prazdny(),
        "jobscz_detail.html": jobscz_detail(),
        "startupjobs_sitemap.xml": startupjobs_sitemap(),
        "startupjobs_detail.html": startupjobs_detail(),
    }


def main() -> None:
    for nazov, obsah in vygeneruj().items():
        (SLOZKA / nazov).write_text(obsah, encoding="utf-8", newline="\n")
        print(f"{nazov}: {len(obsah.encode('utf-8'))} B")


if __name__ == "__main__":
    main()
