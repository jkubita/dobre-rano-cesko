# Ranní výhled dne – postup pro naplánovanou úlohu v Claude

Cíl: každé ráno do 5:50 uložit do repozitáře soubor `vyhled/YYYY-MM-DD.json` (dnešní datum podle
pražského času) se seznamem událostí, které se v daný den teprve **stanou**. Pipeline ho v 6:00 použije
jako hlavní zdroj pro rubriky Česko dnes, Ekonomika a finance, Svět dnes, Technologie a Sport.

## Co hledat (jen dnešní plánované události)

Prohledej weby a vyhledávání. Ber jen události, které se podle zdroje konají DNES; nic, co už proběhlo.

**Česko**
- Vláda: program dnešní schůze vlády a hlavní body (vlada.gov.cz – schůze vlády, očekávané události).
- Prezident: program prezidenta (hrad.cz).
- Sněmovna a Senát: schůze, hlasování, výbory s celostátním dopadem (psp.cz, senat.cz).
- Ministerstva a úřady: tiskové konference, NKÚ, ČHMÚ, SÚJB apod.
- Soudy: jednání v mediálně sledovaných kauzách.
- Praha a velká města jen s celostátním významem.
- Kultura: významné premiéry, koncerty, výstavy, festivaly, ceny.
- Přehled ČT24 „O čem plánujeme informovat“ (ct24.ceskatelevize.cz, téma Očekávané dění), pokud už je na dnešek venku.

**Ekonomika a finance**
- ČNB (cnb.cz/cs/cnb-news/kalendar): bankovní rada, zveřejňované statistiky a zprávy.
- ČSÚ (csu.gov.cz, kalendář Rychlých informací): co dnes vychází.
- Ministerstvo financí (např. maximální ceny pohonných hmot), Finanční správa (daňové termíny),
  účinnost nových předpisů (e-Sbírka), burza (BCPP), výsledky velkých firem.
- Svět: ECB, Fed, Eurostat a hlavní makrodata USA/eurozóny/Číny.

**Svět** (přednost EU)
- Rada EU, Evropský parlament (plénum, výbory), Evropská komise, summity, volby, NATO, OSN, G7/G20.

**Technologie** – jen skutečně technologická témata (AI, IT, internet, vesmír, velké tech akce).

**Sport** – zápasy a závody dne s českou účastí nebo světového významu (reprezentace, Liga mistrů,
extraliga, NHL s Čechy, světové poháry). Žádné výsledky.

## Pravidla
- Každou událost ověř aspoň v jednom zdroji, nejlépe oficiálním. Bez zdroje ji nezapisuj.
- Piš česky, vlastními slovy, jedna až dvě krátké věty, bez odkazů v textu.
- 15–35 událostí celkem je běžné; drobné lokální akce vynech.
- Pokud čas začátku není jistý, nech `cas` prázdný.

## Formát souboru `vyhled/YYYY-MM-DD.json`

```json
{
  "datum": "2026-12-15",
  "sestaveno": "2026-12-15T05:40:00+01:00",
  "udalosti": [
    {"rubrika": "domaci", "cas": "10:00", "text": "Vláda projedná…", "zdroj": "https://vlada.gov.cz/…"}
  ]
}
```

`rubrika` je jedna z: `domaci`, `ekonomika`, `zahranici`, `technologie`, `sport`.

## Uložení
Commitni jen tento jeden soubor do větve `main` se zprávou „Výhled YYYY-MM-DD“ a pushni.
Ničeho jiného v repozitáři se nedotýkej. Když push selže kvůli novějšímu stavu, udělej
`git pull --rebase` a zkus znovu.
