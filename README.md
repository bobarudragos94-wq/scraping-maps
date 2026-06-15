# vetdent — numere de telefon cabinete veterinare & stomatologice pe județ

Tool care colectează numele, adresa și **numărul de telefon** al tuturor
cabinetelor veterinare și stomatologice dintr-un județ, combinând două surse:

1. **Google Places API (New)** — sursa principală, completă și legală. Folosește
   căutarea „Nearby" cu o **grilă adaptivă**: împarte județul în celule, iar
   zonele aglomerate (orașe) sunt subdivizate automat ca să prindem tot, nu doar
   primele 20 de rezultate.
2. **OpenStreetMap (Overpass API)** — sursă gratuită, fără cont, care acoperă
   golurile. Acoperirea telefoanelor în RO este parțială, dar e gratis.

Rezultatele din cele două surse sunt **deduplicate** (după număr de telefon
normalizat sau nume + poziție) și salvate în CSV (sau JSON).

> De ce nu scraping direct de pe Google Maps? Pentru că încalcă termenii Google,
> se blochează cu CAPTCHA, e fragil la schimbările de interfață și nu garantează
> completitudinea. Places API face exact ce vrei tu, stabil și legal.

## Instalare

```bash
pip install -r requirements.txt
```

## Configurare cheie Google (pentru sursa principală)

1. Intră în [Google Cloud Console](https://console.cloud.google.com/).
2. Creează un proiect, activează **Places API (New)** și pornește **billing**.
3. La *APIs & Services → Credentials* generează un **API key**.
4. Copiază `.env.example` în `.env` și pune cheia:

```bash
cp .env.example .env
# editează .env și completează GOOGLE_MAPS_API_KEY=...
```

Fără cheie, tool-ul rulează automat **doar pe OpenStreetMap** (gratuit, dar
parțial).

## Utilizare

```bash
# Ambele categorii (veterinar + stomatologic), județul Argeș:
python main.py --judet "Arges"

# Doar cabinete veterinare, în Cluj, output JSON:
python main.py --judet "Cluj" --types vet --format json --out cluj_vet.json

# Doar sursa gratuită (fără Google):
python main.py --judet "Timis" --no-google

# Doar cabinetele care au număr de telefon:
python main.py --judet "Arges" --only-with-phone
```

### Argumente

| Argument           | Implicit         | Descriere                                              |
|--------------------|------------------|-------------------------------------------------------|
| `--judet`          | (obligatoriu)    | Numele județului, ex: `Arges`, `Cluj`, `Timis`        |
| `--types`          | `vet,dental`     | `vet`, `dental` sau ambele                            |
| `--out`            | `rezultate.csv`  | Fișierul de ieșire                                    |
| `--format`         | `csv`            | `csv` sau `json`                                      |
| `--grid-size`      | `6000`           | Latura celulei de căutare Google, în metri            |
| `--min-cell`       | `350`            | Sub această latură nu mai subdivizăm o celulă densă   |
| `--no-google`      | —                | Nu folosi Google (doar OSM)                           |
| `--no-osm`         | —                | Nu folosi OSM                                         |
| `--only-with-phone`| —                | Păstrează doar cabinetele cu telefon                  |

## Coloanele din CSV

`name, category, phone, address, website, lat, lon, sources, source_id`

- `phone` este normalizat în format `+40XXXXXXXXX`.
- `sources` arată de unde provine intrarea: `google`, `osm` sau `google+osm`.

## Despre cost (Google)

Plătești per apel `searchNearby`. Pentru un județ obișnuit sunt câteva sute de
apeluri (grila + subdivizările din orașe), adică tipic câțiva dolari — de regulă
acoperit de creditul lunar gratuit oferit de Google. La final, tool-ul afișează
câte apeluri API a făcut, ca să ai control.

## Structură

```
main.py            # CLI / orchestrare
vetdent/
  geo.py           # geocodare județ (Nominatim) + grilă adaptivă
  places.py        # client Google Places API (New)
  osm.py           # client Overpass / OpenStreetMap
  merge.py         # deduplicare între surse
  models.py        # modelul Clinic + normalizare telefon RO
  output.py        # scriere CSV / JSON
```
