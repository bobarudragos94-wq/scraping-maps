"""Helpere geografice: gasirea limitelor unui judet si generarea unei grile
de celule patrate care acopera acea zona."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "scraping-maps-vetdent/1.0 (county clinic phone collector)"

_METERS_PER_DEG_LAT = 111_320.0


@dataclass
class BBox:
    """Dreptunghi geografic (grade zecimale)."""

    south: float
    west: float
    north: float
    east: float

    @property
    def center(self) -> tuple[float, float]:
        return (self.south + self.north) / 2, (self.west + self.east) / 2


@dataclass
class Cell:
    """Celula patrata definita prin centru si jumatatea laturii (in metri)."""

    lat: float
    lon: float
    half_m: float

    @property
    def radius_m(self) -> float:
        """Raza cercului care circumscrie patratul (acopera complet celula)."""
        return self.half_m * math.sqrt(2)


def geocode_county(judet: str, country: str = "Romania",
                   session: requests.Session | None = None) -> BBox:
    """Returneaza bounding box-ul unui judet folosind Nominatim (gratuit)."""
    sess = session or requests.Session()
    params = {
        "q": f"{judet}, {country}",
        "format": "json",
        "limit": 1,
        "featuretype": "state",  # judetele RO sunt admin_level 4 ~ "state"
        "polygon_geojson": 0,
    }
    resp = sess.get(NOMINATIM_URL, params=params,
                    headers={"User-Agent": USER_AGENT}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data:
        # reincercam fara featuretype, mai permisiv
        params.pop("featuretype")
        resp = sess.get(NOMINATIM_URL, params=params,
                        headers={"User-Agent": USER_AGENT}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    if not data:
        raise ValueError(f"Nu am gasit judetul '{judet}' in Nominatim.")

    # Nominatim boundingbox: [south, north, west, east]
    bb = data[0]["boundingbox"]
    time.sleep(1)  # politete fata de Nominatim
    return BBox(south=float(bb[0]), north=float(bb[1]),
                west=float(bb[2]), east=float(bb[3]))


def meters_to_lat_deg(m: float) -> float:
    return m / _METERS_PER_DEG_LAT


def meters_to_lon_deg(m: float, at_lat: float) -> float:
    return m / (_METERS_PER_DEG_LAT * math.cos(math.radians(at_lat)))


def make_grid(bbox: BBox, cell_size_m: float) -> list[Cell]:
    """Imparte bbox-ul intr-o grila de celule patrate de latura cell_size_m."""
    half = cell_size_m / 2.0
    lat_step = meters_to_lat_deg(cell_size_m)
    cells: list[Cell] = []

    lat = bbox.south + lat_step / 2
    while lat < bbox.north + lat_step / 2:
        lon_step = meters_to_lon_deg(cell_size_m, lat)
        lon = bbox.west + lon_step / 2
        while lon < bbox.east + lon_step / 2:
            cells.append(Cell(lat=lat, lon=lon, half_m=half))
            lon += lon_step
        lat += lat_step
    return cells


def subdivide(cell: Cell) -> list[Cell]:
    """Imparte o celula in 4 sub-celule (pentru zone dense)."""
    q = cell.half_m / 2.0
    dlat = meters_to_lat_deg(q)
    dlon = meters_to_lon_deg(q, cell.lat)
    return [
        Cell(cell.lat + dlat, cell.lon - dlon, q),
        Cell(cell.lat + dlat, cell.lon + dlon, q),
        Cell(cell.lat - dlat, cell.lon - dlon, q),
        Cell(cell.lat - dlat, cell.lon + dlon, q),
    ]
