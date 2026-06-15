"""Combina rezultatele din Google si OSM, eliminand duplicatele."""

from __future__ import annotations

from .models import Clinic, dedup_key


def merge(clinics: list[Clinic]) -> list[Clinic]:
    """Deduplica o lista de cabinete venite din surse diferite.

    Doua intrari sunt acelasi cabinet daca au acelasi numar de telefon
    normalizat sau acelasi nume + aceeasi pozitie aproximativa. La duplicate,
    pastram prima intrare dar imbogatim campurile lipsa din cealalta si
    marcam toate sursele."""
    merged: dict[str, Clinic] = {}
    for clinic in clinics:
        key = dedup_key(clinic)
        if key not in merged:
            merged[key] = clinic
        else:
            _enrich(merged[key], clinic)
    return list(merged.values())


def _enrich(keep: Clinic, other: Clinic) -> None:
    keep.sources.update(other.sources)
    if not keep.phone and other.phone:
        keep.phone = other.phone
        keep.phone_raw = other.phone_raw
    if not keep.address and other.address:
        keep.address = other.address
    if not keep.website and other.website:
        keep.website = other.website
    if (keep.lat is None or keep.lon is None) and other.lat is not None:
        keep.lat, keep.lon = other.lat, other.lon
    # Preferam un nume mai descriptiv daca al nostru e gol.
    if keep.name in ("", "(fara nume)") and other.name not in ("", "(fara nume)"):
        keep.name = other.name
