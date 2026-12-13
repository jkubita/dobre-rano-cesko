# Dobré ráno, Česko

Ranní newsletter, který každý den v 6:30 přináší:

- **Co se stalo, když jste spali** – krátký text o dění mezi 23:00 a 6:00,
- očekávané události dne: Česko (domácí, kultura), Evropa a svět, ekonomika a finance, technologie, sport,
- stručnou předpověď počasí.

Stručně, textově, bez odkazů. Nekomerční projekt, provoz zdarma.

## Jak to funguje

Workflow `.github/workflows/vydani.yml` běží denně v 6:00 pražského času:

1. `scripts/collect.py` – stáhne RSS, kalendáře a počasí podle `sources.json`,
2. `scripts/write.py` – vydání napíše a zkontroluje Gemini API (bezplatný tarif),
3. `scripts/render.py` – sestaví e-mail a web (`docs/`, GitHub Pages),
4. `scripts/send.py` – odešle kampaň přes Brevo (bezplatný tarif) z adresy rano@novinarna.cz.

## Nastavení

Repository secrets: `GEMINI_API_KEY`, `BREVO_API_KEY`.
Repository variable `REZIM`: `test` (výchozí, jen editorovi) nebo `ostry` (všem odběratelům).
