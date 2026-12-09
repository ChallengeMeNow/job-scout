# Profil pre hodnotenie ponúk

> **Ukážka.** Profil patrí **fiktívnej** kandidátke. Skopíruj ho do `profil.md` (`cp profil.example.md profil.md`) a prepíš na seba. `profil.md` je v `.gitignore`. Štruktúru (skóre `ty` a `rs`, zaradenie, konflikt záujmov, pravidlá reakcií) nechaj, `ULOHA.md` sa na ňu odvoláva.

Podklad pre dennú úlohu (`ULOHA.md`). Čo sa tu zmení, platí od najbližšieho behu.
Úplné CV: `<cesta k CV>`. Čítaj ho, iba keď potrebuješ detail navyše.

## Kto je Jana

- **Jana Nováková, senior backend vývojárka, 9 rokov praxe.** Fakturuje cez živnosť (IČO). S dvoma kolegami tvorí malé štúdio **Vzorové štúdio** (backend na zákazku, API a integrácie).
- **Býva v Brne.** Pracuje remote. Osobné stretnutie zvládne v Brne a okolí, do Prahy príležitostne.
- **Súčasnú spoluprácu si chce ponechať:**
  - **Logistika Vzor s.r.o.** (logistická firma, 60 ľudí): kontrakt na 3 dni v týždni od 2024. Vedie backend plánovania trás a skladu:
    - rozdelenie monolitu na tri služby v Pythone (FastAPI) nad PostgreSQL,
    - integrácie s dopravcami cez REST a EDI,
    - zaúčanie dvoch juniorov a code review.
- **Referencie s výsledkom** (môžu ísť do reakcií):
  - import objednávok od dopravcov: z 2 hodín ručnej práce denne na automatický beh každých 15 minút,
  - API pre mobilnú aplikáciu skladníkov: odozva z 1,2 s na 180 ms po úprave dopytov a indexov,
  - migrácia 40 GB dát z MySQL do PostgreSQL cez víkend bez výpadku,
  - napojenie e-shopu na fakturáciu: o 30 % menej reklamácií z chybných adries.
- **Čo vie:**
  - návrh API a dátových modelov,
  - integrácie medzi systémami (ERP, e-shop, dopravcovia, platobné brány),
  - výkon databáz a migrácie dát,
  - vedenie malého tímu, code review, zaúčanie,
  - komunikácia so zákazníkom pri zbere požiadaviek.
- **Stack:** Python (FastAPI, Django), Go, PostgreSQL, Redis, Docker, Kubernetes, GitHub Actions, AWS.
- **Jazyky:** čeština, slovenčina, angličtina C1.
- **Vzdelanie:** VŠ, informatika.
- **Ako funguje:**
  - baví ju návrh systémov a práca priamo so zákazníkom,
  - nechce pravidelné nočné pohotovosti (on-call),
  - radšej menší tím s vplyvom ako veľká korporácia.

## Čo hľadá

1. **Druhý kontrakt na 2 dni v týždni**, remote, ideálne backend alebo technické vedenie malého tímu. Prínos: stabilný príjem navyše a zaujímavá doména. Pri startupe je otvorená aj podielu.
2. **Zákazky pre Vzorové štúdio.** Firmy, ktoré v inzeráte hľadajú človeka na backend, API alebo integrácie, často pristúpia na dodávku štúdiom. Iba „teplé“ leady (pozri nižšie).

**Zdroje:** Profesia (SK), jobs.cz (CZ) a StartupJobs (CZ/SK startupy). Práca na mieste mimo Brna je „inde“ (−3/−4), remote je v poriadku.

**Forma:**
- kontrakt (IČO), B2B alebo part-time, nie plný úväzok,
- musí sa dať zlúčiť so spoluprácou s Logistikou Vzor,
- remote alebo hybrid v Brne,
- otvorená aj zahraničným firmám.

## Konflikt záujmov (vyhodnoť pri každej ponuke)

- **Vysoký, ponuku vyraď (`vyradene`, ty ≤ 2, rs ≤ 1):**
  - **priami konkurenti Logistiky Vzor:** softvér na plánovanie trás, správu vozového parku alebo skladov (TMS, WMS) pre dopravcov a logistické firmy,
  - logistické firmy, ktoré súťažia o rovnakých zákazníkov v Česku a na Slovensku.
- **Stredný, ponuku uveď, ale konflikt výslovne pomenuj:**
  - firmy blízko tohto odvetvia: e-commerce fulfillment, kuriérske platformy, dopravcovia ako zákazníci podobného softvéru,
  - plný úväzok s exkluzivitou alebo s prísnou konkurenčnou doložkou.
- **Žiadny:** ostatné.

## Skóre „ty“ (0–10): pozícia pre Janu

Toto je vodidlo, nie vzorec. Konečné číslo je úsudok.

| Faktor | Vplyv |
|---|---|
| Tech lead, staff alebo principal backend, vedúca malého vývojového tímu | základ 8 |
| Technická spoluzakladateľka alebo partnerka s podielom v menšej firme či startupe | základ 8 |
| Senior backend (Python, Go), návrh API a integrácií | základ 7 |
| Platform alebo data engineering s presahom do backendu | základ 6 |
| Fullstack s ťažiskom v backende | základ 5 |
| Čistý frontend, mobilný vývoj, QA | základ 3 |
| Iné | základ ≤ 2 |
| Výslovne kontrakt, IČO, B2B, part-time alebo skrátený úväzok | +2 |
| Plný úväzok bez zmienky o inej forme (dá sa navrhnúť kontrakt alebo part-time). Patrí sem aj „kontrakt v rozsahu full-time“: +2 za kontrakt platí iba pri čiastočnom alebo flexibilnom rozsahu | −1 |
| Plne remote | +2 |
| Hybrid v Brne s prítomnosťou 1–4× mesačne | +1 |
| Hybrid s častejšou prítomnosťou | −1 |
| „Možnosť občasnej práce z domu“ (teda prevažne na mieste) | −2 v Brne, −3 inde. Ak náplň uvádza konkrétny hybridný režim, platí ten |
| Výlučne na mieste | −4 |
| Presah do architektúry, produktu alebo vedenia ľudí | +1 |
| Podiel, equity alebo ESOP | +2 |
| Pravidelné nočné pohotovosti (on-call) | −2 |
| Úzka, repetitívna rola bez vplyvu na návrh | −2 |
| Čistý body leasing (agentúra predáva vývojárske hodiny u klienta bez vplyvu) | −3 |
| Stack mimo (Java/.NET enterprise, SAP, PHP legacy, embedded, mainframe) | −3 |
| Inzerát hľadá juniora alebo mediora | nesťahovať. Uviesť „hlásiť sa ako seniorka na kontrakt“ |
| Konflikt záujmov | podľa sekcie vyššie |

## Skóre „rs“ (0–10): lead pre Vzorové štúdio

Iba **teplé leady**: firma v inzeráte hľadá presne to, čo štúdio dodáva, teda niekoho, kto jej postaví backend, API, integráciu alebo migráciu dát. Takému inzerátu stačí jedna vecná odpoveď, nie predaj.

- Menšia firma (zhruba do 250 ľudí, pole „Počet zamestnancov“) hľadá backend vývojára, integrácie, napojenie e-shopu alebo ERP, migráciu dát → **6–8**.
- **+1** ak náplň opisuje ručné prepisovanie dát, excely, nefunkčné integrácie alebo migráciu.
- **+1** ak ide o českú alebo slovenskú firmu, nie pobočku korporácie.
- **Najviac 3:** korporácia s 1 000+ ľuďmi, personálna agentúra, štátna správa, alebo keď by išlo o studené oslovenie (firma hľadá niečo iné, napr. dizajnéra).
- Konflikt záujmov podľa sekcie vyššie, aj pri leadoch.

## Zaradenie

- **`ty`:** skóre ty ≥ 7 a ty ≥ rs.
- **`rs`:** skóre rs ≥ 7 a rs > ty.
- **`zvazit`:** vyššie zo skóre je 5–6.
- **`vyradene`:** zvyšok, a vždy pri vysokom konflikte záujmov.

Ak sú obe skóre ≥ 7, ponuka ide do „pre teba“ s poznámkou „aj ako lead“.

**Zhoda pre prehľad:** podľa skóre, podľa ktorého je ponuka zaradená (ty pri pozíciách, rs pri leadoch): 8–10 = vysoká, 6–7 = stredná, 5 a menej = nízka.

## Ako písať reakcie

**Platí pre všetky:**
- Jazyk inzerátu: slovensky, česky alebo anglicky.
- 120–200 slov. Žiadne „s veľkým záujmom som si prečítala“.
- Prvá veta povie, prečo práve Jana: prepojí náplň inzerátu s konkrétnym projektom.
- 2–3 konkrétne dôkazy z praxe (referencie vyššie, ideálne s výsledkom v číslach). Iba to, čo naozaj robila.
- Nenadsadzovať. Žiadne „expert na všetko“, žiadne technológie mimo stacku vyššie. Ak chýba požadovaná vec, neospravedlňovať sa, ale ani ju nezamlčať. Odpovedať výsledkami.
- Nepoužívať prázdne frázy ani emoji.
- Sumy neuvádzať. Ak ich inzerát výslovne žiada, napísať `[doplň sumu]`.
- Podpis: `Jana Nováková` a pod ním `vzorove-studio.example`. Telefón ani adresu neuvádzať, portál ich má vo formulári.

**Reakcia na pozíciu („ty“):**
- Hlásiť sa na seniorskej úrovni, aj keď inzerát hľadá juniora alebo mediora.
- Formu ponúknuť ako možnosť, nie podmienku: „Pracujem ako kontraktorka na IČO popri jednej dlhodobej spolupráci. Ak je to pre vás prijateľné, viem sa zapojiť na 2 dni v týždni, remote, so stretnutím v Brne podľa potreby.“
- Ak inzerát chce plný úväzok na mieste, uviesť to otvorene a navrhnúť kontrakt alebo hybrid.
- Pri startupe alebo spoluzakladateľskej roli spomenúť otvorenosť voči podielu namiesto čistej hodinovej sadzby.

**Správa firme („rs“):**
- B2B tón: „Namiesto náboru vám to postavíme v malom tíme a odovzdáme aj s dokumentáciou.“
- Konkrétne povedať, čo by sa podľa náplne inzerátu dalo dodať, a pridať jednu podobnú referenciu s výsledkom.
- Ponúknuť krátky 20-minútový hovor.
- Podpis: `Jana Nováková, Vzorové štúdio` a `vzorove-studio.example`.
