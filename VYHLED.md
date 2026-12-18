# Ranní výhled dne – postup pro naplánovanou úlohu v Claude

Cíl: každé ráno do 5:50 uložit do repozitáře soubor `vyhled/YYYY-MM-DD.json` (dnešní datum podle
pražského času) se seznamem událostí, které se v daný den teprve **stanou**. Pipeline ho v 6:00 použije
jako hlavní zdroj pro rubriky Česko, Svět, Ekonomika a finance, Technologie a Sport.

## Co hledat (jen dnešní plánované události)

Prohledej weby a vyhledávání. Ber jen události, které se podle zdroje konají DNES; nic, co už proběhlo.

**Česko** – rubrika má být nejbohatší (cíl 8–14 událostí). Projdi systematicky:
- Vláda: program dnešní schůze vlády a hlavní body, program premiéra a členů vlády
  (vlada.gov.cz – schůze vlády, očekávané události, „Program předsedy vlády“).
- Prezident: program prezidenta (hrad.cz), včetně přijetí zahraničních hostů a cest po krajích.
- Sněmovna a Senát: schůze, hlasování, výbory s celostátním dopadem (psp.cz, senat.cz),
  přijetí zahraničních delegací předsedy komor.
- **Zahraniční návštěvy v Česku**: státníci, ministři, eurokomisaři, šéfové mezinárodních
  organizací (hrad.cz, vlada.gov.cz, mzv.gov.cz – aktuality a pozvánky, mocr.army.cz, psp.cz, senat.cz)
  a cesty českých ústavních činitelů do zahraničí.
- Ministerstva a úřady: pozvánky pro média a tiskové konference ministerstev, NKÚ (kontrolní závěry),
  ČHMÚ, SÚJB, ÚOHS, ČTÚ, ombudsman, policejní prezidium.
- **Soudy a sledované kauzy**: Ústavní soud (usoud.cz – veřejná ústní jednání a vyhlašování nálezů),
  Nejvyšší soud a Nejvyšší správní soud (nsoud.cz, nssoud.cz – plánovaná jednání a rozhodnutí pro
  média), vrchní a krajské soudy (justice.cz – informace pro média / rozpisy jednání), Nejvyšší státní
  zastupitelství. Hledej také předběžné zprávy z předchozího dne typu „soud v úterý projedná…“,
  „pokračuje hlavní líčení…“, „soud vynese rozsudek…“ (ceskenoviny.cz, iROZHLAS, ČT24, Novinky, Seznam Zprávy).
- **Regiony**: zasedání krajských zastupitelstev a velkých měst s významnými body (rozpočty, nemocnice,
  doprava), velké stavby a jejich otevření či uzavírky (ŘSD, SŽ), stávky a protesty, oznámená
  shromáždění v Praze, velké kulturní a společenské akce v regionech. Zdroje: weby krajů a měst,
  regionální stanice ČRo (irozhlas.cz/zpravy-domov a regionální weby ČRo), regionální Deníky, ČT24 Regiony.
- Odbory, zaměstnavatelé, komory, nevládní organizace: tiskové konference a akce s celostátním dopadem.
- Kultura: významné premiéry, koncerty, výstavy, festivaly, ceny.
- **Civilní život, nejen politika** (cíl aspoň 3–5 bodů denně): oslavy a výročí (kulatá výročí
  osobností a událostí, výročí měst, firem, institucí), státní a významné dny, mezinárodní dny OSN,
  tradice a zvyky (adventní a vánoční trhy, rozsvěcení stromů, masopust, poutě, slavnosti),
  větší regionální akce (festivaly, sportovní akce pro veřejnost, otevření nové stavby, mostu,
  muzea, zoo, nemocnice), sbírky a dobročinné akce, zajímavosti z vědy a univerzit, změny pro
  běžné lidi (nové jízdní řády, uzavírky, změny otevírací doby, začátek prázdnin či svátečního
  provozu), astronomické úkazy. Zdroje: weby měst a krajů, turistické portály krajů, ceskenoviny.cz,
  regionální ČRo a Deníky, ČT24 Regiony, kalendáře výročí (např. ČTK „výročí dne“), Wikipedie
  (stránka dne, jen jako vodítko – ověř jinde).
- Přehled ČT24 „O čem plánujeme informovat“ (ct24.ceskatelevize.cz, téma Očekávané dění), pokud už je
  na dnešek venku, a ranní avíza ČTK na ceskenoviny.cz („Ve středu se…“, „Dnes…“).

**Svět** (přednost EU)
- Rada EU, Evropský parlament (plénum, výbory), Evropská komise, summity, volby, NATO, OSN, G7/G20.

**Ekonomika a finance**
- ČNB (cnb.cz/cs/cnb-news/kalendar): bankovní rada, zveřejňované statistiky a zprávy.
- ČSÚ (csu.gov.cz, kalendář Rychlých informací): co dnes vychází.
- Ministerstvo financí (např. maximální ceny pohonných hmot), Finanční správa (daňové termíny),
  účinnost nových předpisů (e-Sbírka), burza (BCPP), výsledky velkých firem.
- Svět: ECB, Fed, Eurostat a hlavní makrodata USA/eurozóny/Číny.

**Technologie** – jen skutečně technologická témata (AI, IT, internet, vesmír, velké tech akce).

**Sport** – zápasy a závody dne s českou účastí nebo světového významu (reprezentace, Liga mistrů,
extraliga, NHL s Čechy, světové poháry). Žádné výsledky.

**Kalendář dne** – do pole `kalendar` zapiš, kdo má podle českého občanského kalendáře svátek
(jméno přesně podle kalendáře, ověř), a 0–3 významné dny: státní svátek či významný den ČR,
mezinárodní den OSN, kulaté výročí známé osobnosti nebo události. Krátce, např.
„Mezinárodní den migrantů“, „Před 100 lety se narodil …“.

## Pravidla
- **Jedno téma = jeden bod.** Více akcí ke stejné osobě, výročí, kauze nebo události sluč do jednoho
  bodu (např. „Výročí úmrtí Václava Havla připomenou pietní akt na Vinohradském hřbitově, akce
  v Praze, Hradci Králové a premiéra v Brně.“). Žádné téma se nesmí opakovat ani napříč rubrikami.
- **Počasí nezapisuj** – má ve vydání vlastní blok.
- Na hledání máš čas do 5:40 – využij ho. Neukládej dřív, než projdeš všechny body výše.
- Každou událost ověř aspoň v jednom zdroji, nejlépe oficiálním. Bez zdroje ji nezapisuj.
- Piš česky, vlastními slovy, jedna až dvě krátké věty, bez odkazů v textu.
- 20–40 událostí celkem je běžné. Regionální událost zařaď, jen když má širší dopad nebo ji
  budou sledovat celostátní média; drobné lokální akce vynech.
- Pokud čas začátku není jistý, nech `cas` prázdný.

## Formát souboru `vyhled/YYYY-MM-DD.json`

```json
{
  "datum": "2026-12-15",
  "sestaveno": "2026-12-15T05:40:00+01:00",
  "kalendar": {"svatek": "Radana", "dny": ["Mezinárodní den…"]},
  "udalosti": [
    {"rubrika": "domaci", "cas": "10:00", "text": "Vláda projedná…", "zdroj": "https://vlada.gov.cz/…"}
  ]
}
```

`rubrika` je jedna z: `domaci`, `zahranici`, `ekonomika`, `technologie`, `sport`.

## Uložení
Commitni jen tento jeden soubor do větve `main` se zprávou „Výhled YYYY-MM-DD“ a pushni.
Ničeho jiného v repozitáři se nedotýkej. Když push selže kvůli novějšímu stavu, udělej
`git pull --rebase` a zkus znovu.
