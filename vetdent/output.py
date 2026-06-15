"""Scrierea rezultatelor in CSV sau JSON."""

from __future__ import annotations

import csv
import json

from .models import Clinic

FIELDS = ["name", "category", "phone", "address", "website",
          "lat", "lon", "sources", "source_id"]


def _row(clinic: Clinic) -> dict:
    return {
        "name": clinic.name,
        "category": clinic.category,
        "phone": clinic.phone or "",
        "address": clinic.address or "",
        "website": clinic.website or "",
        "lat": clinic.lat if clinic.lat is not None else "",
        "lon": clinic.lon if clinic.lon is not None else "",
        "sources": "+".join(sorted(clinic.sources)),
        "source_id": clinic.source_id or "",
    }


def write_csv(clinics: list[Clinic], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for clinic in clinics:
            writer.writerow(_row(clinic))


def write_json(clinics: list[Clinic], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump([_row(c) for c in clinics], f, ensure_ascii=False, indent=2)
