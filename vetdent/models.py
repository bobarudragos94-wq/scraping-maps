"""Modelul de date pentru un cabinet si helperele de normalizare."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Categoriile pe care le cautam. Cheia interna -> eticheta afisata.
CATEGORY_VET = "veterinar"
CATEGORY_DENTAL = "stomatologic"


@dataclass
class Clinic:
    """Un cabinet, indiferent de sursa din care provine."""

    name: str
    category: str               # CATEGORY_VET sau CATEGORY_DENTAL
    phone: str | None = None    # format normalizat +40...
    phone_raw: str | None = None
    address: str | None = None
    lat: float | None = None
    lon: float | None = None
    source: str = ""            # "google" sau "osm"
    source_id: str | None = None
    website: str | None = None
    sources: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if self.source:
            self.sources.add(self.source)
        if self.phone_raw and not self.phone:
            self.phone = normalize_phone_ro(self.phone_raw)

    @property
    def has_phone(self) -> bool:
        return bool(self.phone)


def normalize_phone_ro(raw: str | None) -> str | None:
    """Aduce un numar de telefon romanesc la forma canonica +40XXXXXXXXX.

    Returneaza None daca nu pare un numar valid. Tolerant la spatii, paranteze,
    cratime si la mai multe numere despartite prin "/" sau "," (ia primul)."""
    if not raw:
        return None

    # Daca sunt mai multe numere, luam primul.
    candidate = re.split(r"[\/,;]| sau | or ", raw, maxsplit=1)[0]

    digits = re.sub(r"[^\d+]", "", candidate)
    if not digits:
        return None

    # Normalizam prefixul international.
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    if digits.startswith("+"):
        national = digits[1:]
        if national.startswith("40"):
            national = national[2:]
        else:
            return None  # numar dintr-o alta tara, il ignoram
    elif digits.startswith("40") and len(digits) >= 11:
        national = digits[2:]
    elif digits.startswith("0"):
        national = digits[1:]
    else:
        national = digits

    national = national.lstrip("0")
    # Numerele nationale din RO (fix + mobil) au 9 cifre dupa prefix.
    if len(national) != 9:
        return None
    return "+40" + national


def dedup_key(clinic: Clinic) -> str:
    """Cheie pentru deduplicare intre surse."""
    if clinic.phone:
        return f"phone:{clinic.phone}"
    name = re.sub(r"[^a-z0-9]", "", (clinic.name or "").lower())
    if clinic.lat is not None and clinic.lon is not None:
        return f"geo:{name}:{round(clinic.lat, 3)}:{round(clinic.lon, 3)}"
    return f"name:{name}"
