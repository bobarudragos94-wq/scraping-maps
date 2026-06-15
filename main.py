#!/usr/bin/env python3
"""Colecteaza numerele de telefon ale cabinetelor veterinare si stomatologice
dintr-un judet, din Google Places API si OpenStreetMap.

Exemple:
    python main.py --judet "Arges"
    python main.py --judet "Cluj" --types vet --out cluj_vet.csv
    python main.py --judet "Timis" --no-google        # doar OSM (gratuit)
"""

from __future__ import annotations

import argparse
import os
import sys

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from vetdent import counties, geo, osm
from vetdent.merge import merge
from vetdent.models import CATEGORY_DENTAL, CATEGORY_VET, Clinic
from vetdent.output import write_csv, write_json

CATEGORY_ARG = {"vet": CATEGORY_VET, "dental": CATEGORY_DENTAL}
GOOGLE_TYPE = {CATEGORY_VET: "veterinary_care", CATEGORY_DENTAL: "dentist"}


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Numere de telefon cabinete veterinare/stomatologice pe judet.")
    p.add_argument("--judet", required=True,
                   help="Numele judetului, ex: Arges, Cluj, Timis")
    p.add_argument("--types", default="vet,dental",
                   help="Categorii: vet, dental sau vet,dental (implicit ambele)")
    p.add_argument("--out", default="rezultate.csv", help="Fisierul de iesire")
    p.add_argument("--format", choices=["csv", "json"], default="csv")
    p.add_argument("--grid-size", type=float, default=6000.0,
                   help="Latura celulei de cautare Google, in metri (implicit 6000)")
    p.add_argument("--min-cell", type=float, default=350.0,
                   help="Sub aceasta latura (m) nu mai subdivizam o celula densa")
    p.add_argument("--no-google", action="store_true",
                   help="Nu folosi Google Places (doar OSM, gratuit)")
    p.add_argument("--no-osm", action="store_true",
                   help="Nu folosi OpenStreetMap")
    p.add_argument("--only-with-phone", action="store_true",
                   help="Pastreaza doar cabinetele care au numar de telefon")
    return p.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    try:
        judet = counties.resolve(args.judet)
    except ValueError as exc:
        print(exc)
        return 2
    if judet != args.judet:
        print(f"Judet recunoscut: '{args.judet}' -> '{judet}'\n")

    categories = []
    for token in args.types.split(","):
        token = token.strip().lower()
        if token not in CATEGORY_ARG:
            print(f"Categorie necunoscuta: '{token}'. Foloseste vet si/sau dental.")
            return 2
        categories.append(CATEGORY_ARG[token])

    use_google = not args.no_google
    use_osm = not args.no_osm
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY")

    if use_google and not api_key:
        print("AVERTISMENT: GOOGLE_MAPS_API_KEY nu este setat. "
              "Continui doar cu OpenStreetMap.\n"
              "Seteaza cheia in fisierul .env sau ca variabila de mediu "
              "pentru a folosi Google Places.\n")
        use_google = False

    if not use_google and not use_osm:
        print("Nicio sursa activa. Activeaza Google sau OSM.")
        return 2

    all_clinics: list[Clinic] = []

    if use_google:
        from vetdent.places import PlacesClient
        print(f"[1] Caut limitele judetului '{judet}' (Nominatim)...")
        bbox = geo.geocode_county(judet)
        cells = geo.make_grid(bbox, args.grid_size)
        print(f"    bbox={bbox}  ->  {len(cells)} celule de "
              f"{args.grid_size:.0f} m")
        place_types = [GOOGLE_TYPE[c] for c in categories]
        client = PlacesClient(api_key, min_cell_m=args.min_cell)
        print("[2] Caut pe Google Places (grila adaptiva)...")
        g = client.search(place_types, cells)
        print(f"    Google: {len(g)} cabinete, {client.call_count} apeluri API")
        all_clinics.extend(g)

    if use_osm:
        print(f"[3] Caut pe OpenStreetMap (Overpass)...")
        try:
            o = osm.fetch_osm(judet, categories)
            all_clinics.extend(o)
        except Exception as exc:  # noqa: BLE001
            print(f"    OSM a esuat: {exc}")

    print("[4] Combin si elimin duplicatele...")
    clinics = merge(all_clinics)
    if args.only_with_phone:
        clinics = [c for c in clinics if c.has_phone]

    clinics.sort(key=lambda c: (c.category, c.name.lower()))

    if args.format == "json":
        write_json(clinics, args.out)
    else:
        write_csv(clinics, args.out)

    with_phone = sum(c.has_phone for c in clinics)
    print("\n=== REZULTAT ===")
    for cat in categories:
        n = sum(1 for c in clinics if c.category == cat)
        np = sum(1 for c in clinics if c.category == cat and c.has_phone)
        print(f"  {cat:12s}: {n:4d} cabinete, {np:4d} cu telefon")
    print(f"  TOTAL       : {len(clinics):4d} cabinete, {with_phone:4d} cu telefon")
    print(f"\nSalvat in: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
