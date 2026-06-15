"""Cele 41 de judete + Bucuresti, cu numele canonic (cu diacritice) folosit in
OpenStreetMap / Nominatim. Permite utilizatorului sa scrie numele oricum
(cu sau fara diacritice, cu orice litere mari/mici)."""

from __future__ import annotations

import unicodedata

# Numele canonice asa cum apar in OSM (tag name pe relatia admin_level=4).
CANONICAL = [
    "Alba", "Arad", "Argeș", "Bacău", "Bihor", "Bistrița-Năsăud", "Botoșani",
    "Brașov", "Brăila", "Buzău", "Caraș-Severin", "Călărași", "Cluj",
    "Constanța", "Covasna", "Dâmbovița", "Dolj", "Galați", "Giurgiu", "Gorj",
    "Harghita", "Hunedoara", "Ialomița", "Iași", "Ilfov", "Maramureș",
    "Mehedinți", "Mureș", "Neamț", "Olt", "Prahova", "Satu Mare", "Sălaj",
    "Sibiu", "Suceava", "Teleorman", "Timiș", "Tulcea", "Vaslui", "Vâlcea",
    "Vrancea", "București",
]


def strip_diacritics(text: str) -> str:
    # Tratam separat ș/ț cu sedila (U+0219/U+021B) si cu virgula -> s/t.
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(c for c in normalized if not unicodedata.combining(c))


def _key(name: str) -> str:
    return strip_diacritics(name).lower().replace("-", " ").strip()


_LOOKUP = {_key(name): name for name in CANONICAL}
# alias uzual
_LOOKUP["bucuresti"] = "București"
_LOOKUP["bucharest"] = "București"


def resolve(user_input: str) -> str:
    """Returneaza numele canonic OSM al judetului. Ridica ValueError daca nu
    recunoaste judetul."""
    key = _key(user_input)
    if key in _LOOKUP:
        return _LOOKUP[key]
    raise ValueError(
        f"Judet necunoscut: '{user_input}'. Judete valide: "
        + ", ".join(CANONICAL))
