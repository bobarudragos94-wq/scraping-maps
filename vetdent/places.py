"""Client pentru Google Places API (New) - cautare 'Nearby' cu grila adaptiva.

Places API New intoarce maxim 20 rezultate per apel 'searchNearby'. Pentru a
acoperi complet un judet, impartim zona intr-o grila de celule, iar daca o
celula intoarce numarul maxim de rezultate (semn ca mai sunt) o subdivizam
recursiv. Astfel prindem si orasele dense, nu doar primele 20 de cabinete."""

from __future__ import annotations

import time

import requests

from .geo import Cell, subdivide
from .models import CATEGORY_DENTAL, CATEGORY_VET, Clinic

SEARCH_NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"
MAX_RESULTS = 20  # limita Places API New per apel

# tip Google Places -> categoria noastra interna
TYPE_TO_CATEGORY = {
    "veterinary_care": CATEGORY_VET,
    "dentist": CATEGORY_DENTAL,
}

FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.formattedAddress",
    "places.location",
    "places.primaryType",
    "places.types",
    "places.websiteUri",
])


class PlacesClient:
    def __init__(self, api_key: str, min_cell_m: float = 350.0,
                 sleep_s: float = 0.1, verbose: bool = True) -> None:
        self.api_key = api_key
        self.min_cell_m = min_cell_m
        self.sleep_s = sleep_s
        self.verbose = verbose
        self.session = requests.Session()
        self.call_count = 0

    def _request(self, place_type: str, cell: Cell) -> list[dict]:
        body = {
            "includedTypes": [place_type],
            "maxResultCount": MAX_RESULTS,
            "rankPreference": "DISTANCE",
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": cell.lat, "longitude": cell.lon},
                    "radius": min(cell.radius_m, 50_000.0),
                }
            },
        }
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": FIELD_MASK,
        }
        resp = self.session.post(SEARCH_NEARBY_URL, json=body,
                                 headers=headers, timeout=30)
        self.call_count += 1
        if resp.status_code != 200:
            raise RuntimeError(
                f"Places API a returnat {resp.status_code}: {resp.text[:400]}")
        time.sleep(self.sleep_s)
        return resp.json().get("places", [])

    def _search_adaptive(self, place_type: str, cell: Cell,
                         out: dict[str, Clinic]) -> None:
        places = self._request(place_type, cell)
        for p in places:
            clinic = _to_clinic(p)
            if clinic and clinic.source_id not in out:
                out[clinic.source_id] = clinic

        # Daca celula e plina, probabil mai sunt rezultate -> subdivizam.
        if len(places) >= MAX_RESULTS and cell.half_m / 2 >= self.min_cell_m:
            for sub in subdivide(cell):
                self._search_adaptive(place_type, sub, out)

    def search(self, place_types: list[str], cells: list[Cell]) -> list[Clinic]:
        out: dict[str, Clinic] = {}
        total = len(place_types) * len(cells)
        done = 0
        for place_type in place_types:
            for cell in cells:
                self._search_adaptive(place_type, cell, out)
                done += 1
                if self.verbose:
                    print(f"  [google] {place_type}: celula {done}/{total} "
                          f"-> {len(out)} cabinete, {self.call_count} apeluri",
                          end="\r", flush=True)
        if self.verbose:
            print()
        return list(out.values())


def _to_clinic(p: dict) -> Clinic | None:
    pid = p.get("id")
    if not pid:
        return None
    types = p.get("types", [])
    primary = p.get("primaryType")
    category = TYPE_TO_CATEGORY.get(primary or "")
    if category is None:
        for t in types:
            if t in TYPE_TO_CATEGORY:
                category = TYPE_TO_CATEGORY[t]
                break
    if category is None:
        return None

    loc = p.get("location", {})
    return Clinic(
        name=(p.get("displayName") or {}).get("text", "(fara nume)"),
        category=category,
        phone_raw=p.get("internationalPhoneNumber") or p.get("nationalPhoneNumber"),
        address=p.get("formattedAddress"),
        lat=loc.get("latitude"),
        lon=loc.get("longitude"),
        source="google",
        source_id=pid,
        website=p.get("websiteUri"),
    )
