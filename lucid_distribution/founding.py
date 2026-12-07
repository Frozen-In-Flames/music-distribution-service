"""Founding catalog seed: the founding artist's evidenced record, loaded.

Every value in data/founding_catalog.json carries its evidence with it.
Titles and counts come from the distributor's own live notices in the
artist's mail; earnings come from the distributor's own support ledger
and its app Bank record, kept as two snapshots labeled by their windows.
Codes the record does not carry stay null. Nothing is reconstructed by
guessing.
"""

import json
from datetime import date
from pathlib import Path

from .catalog import Artist, Catalog, Release, ReleaseType, Track
from .royalties import EarningEvent


def default_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data"


def load_founding_catalog(path=None):
    path = Path(path) if path else default_data_dir() / "founding_catalog.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    raw_artist = data["artist"]
    artist = Artist(
        artist_id=raw_artist["id"],
        legal_name=raw_artist["legal_name"],
        display_name=raw_artist["display_name"],
        label=raw_artist.get("label"),
        akas=list(raw_artist.get("akas", [])),
        pro_affiliation=raw_artist.get("pro_affiliation"),
        pro_writer_account=raw_artist.get("pro_writer_account"),
    )
    catalog = Catalog()
    catalog.add_artist(artist)
    for raw in data["releases"]:
        tracks = [
            Track(title=t["title"], isrc=t.get("isrc")) for t in raw.get("tracks", [])
        ]
        catalog.add_release(
            Release(
                release_id=raw["id"],
                artist_id=artist.artist_id,
                title=raw["title"],
                release_type=ReleaseType(raw["release_type"]),
                label=artist.label,
                upc=raw.get("upc"),
                catalog_track_count=raw.get("catalog_track_count"),
                evidence=raw.get("evidence"),
                tracks=tracks,
            )
        )
    return artist, catalog


def load_founding_events(artist_id: str, path=None) -> list:
    path = Path(path) if path else default_data_dir() / "founding_catalog.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    events = []
    for i, raw in enumerate(data.get("earning_events", []), start=1):
        events.append(
            EarningEvent(
                event_id=f"ev-founding-{i:02d}",
                artist_id=artist_id,
                source=raw["source"],
                amount_cents=raw["amount_cents"],
                activity_date=date.fromisoformat(raw["activity_date"]),
                reported_date=date.fromisoformat(raw["reported_date"]),
                scope=raw.get("scope", "CATALOG"),
                evidence=raw.get("evidence"),
            )
        )
    return events
