"""Client pentru OpenStreetMap prin Overpass API (gratuit, fara cont).

Cauta cabinetele veterinare si stomatologice in interiorul granitei
administrative a judetului si extrage numerele de telefon din tag-uri."""

from __future__ import annotations

import requests

from .models import CATEGORY_DENTAL, CATEGORY_VET, Clinic

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Filtrele Overpass pentru fiecare categorie.
_CATEGORY_FILTERS = {
    CATEGORY_VET: ['["amenity"="veterinary"]', '["healthcare"="veterinary"]'],
    CATEGORY_DENTAL: ['["amenity"="dentist"]', '["healthcare"="dentist"]'],
}


def _build_query(judet: str, categories: list[str]) -> str:
    selectors = []
    for cat in categories:
        for filt in _CATEGORY_FILTERS[cat]:
            # nwr = nodes + ways + relations
            selectors.append(f"  nwr{filt}(area.county);")
    body = "\n".join(selectors)
    # admin_level 4 = judet in Romania. Cautam dupa nume (cu sau fara diacritice
    # gestionat de apelant) in interiorul tarii.
    return f"""[out:json][timeout:180];
area["boundary"="administrative"]["admin_level"="4"]["name"="{judet}"]->.county;
(
{body}
);
out center tags;
"""


def fetch_osm(judet: str, categories: list[str],
              verbose: bool = True) -> list[Clinic]:
    query = _build_query(judet, categories)
    if verbose:
        print(f"  [osm] interoghez Overpass pentru judetul '{judet}'...")
    resp = requests.post(OVERPASS_URL, data={"data": query}, timeout=200,
                         headers={"User-Agent": "scraping-maps-vetdent/1.0"})
    if resp.status_code != 200:
        raise RuntimeError(
            f"Overpass a returnat {resp.status_code}: {resp.text[:400]}")
    elements = resp.json().get("elements", [])

    clinics: list[Clinic] = []
    for el in elements:
        clinic = _to_clinic(el)
        if clinic:
            clinics.append(clinic)
    if verbose:
        print(f"  [osm] {len(clinics)} cabinete gasite "
              f"({sum(c.has_phone for c in clinics)} cu telefon)")
    return clinics


def _category_of(tags: dict) -> str | None:
    if tags.get("amenity") == "veterinary" or tags.get("healthcare") == "veterinary":
        return CATEGORY_VET
    if tags.get("amenity") == "dentist" or tags.get("healthcare") == "dentist":
        return CATEGORY_DENTAL
    return None


def _to_clinic(el: dict) -> Clinic | None:
    tags = el.get("tags", {})
    category = _category_of(tags)
    if category is None:
        return None

    phone = (tags.get("phone") or tags.get("contact:phone")
             or tags.get("contact:mobile") or tags.get("mobile"))

    # nodes au lat/lon direct; ways/relations au "center".
    lat = el.get("lat") or (el.get("center") or {}).get("lat")
    lon = el.get("lon") or (el.get("center") or {}).get("lon")

    address = _format_address(tags)

    return Clinic(
        name=tags.get("name") or "(fara nume)",
        category=category,
        phone_raw=phone,
        address=address,
        lat=lat,
        lon=lon,
        source="osm",
        source_id=f"{el.get('type')}/{el.get('id')}",
        website=tags.get("website") or tags.get("contact:website"),
    )


def _format_address(tags: dict) -> str | None:
    parts = [
        tags.get("addr:street"),
        tags.get("addr:housenumber"),
        tags.get("addr:city"),
    ]
    parts = [p for p in parts if p]
    return ", ".join(parts) if parts else None
