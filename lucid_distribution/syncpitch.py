"""Sync pitch tracking.

This module tracks pitches. It does not submit anything anywhere:
submission happens through each target's own system, outside this
codebase, and a pitch here only changes status when that external fact
is recorded. A pitch carrying open blockers cannot be marked submitted,
so the record cannot get ahead of reality.

The first dataset is the prepared Crucial Music batch of 2026-12-06,
ingested from data/sync_pitches.json with its blockers intact.
"""

import itertools
import json
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Optional


class PitchStatus(Enum):
    PREPARED = "PREPARED"
    READY_TO_SUBMIT = "READY_TO_SUBMIT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    PLACED = "PLACED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class PitchCapExceededError(ValueError):
    pass


class SubmissionBlockedError(RuntimeError):
    pass


@dataclass
class PitchTarget:
    name: str
    non_exclusive: bool
    artist_keeps_ownership: bool
    license_fee_share_to_artist_percent: int
    publishing_kept_by_artist_percent: int
    cap_per_review_cycle: Optional[int]
    route: str
    payment_terms: str
    catalog_policy: str


@dataclass
class Pitch:
    pitch_id: str
    track_title: str
    release_title: Optional[str]
    target_name: str
    status: PitchStatus
    prepared_date: date
    is_alternate: bool = False
    submitted_date: Optional[date] = None
    rationale: Optional[str] = None
    blockers: list = field(default_factory=list)


class PitchBook:
    def __init__(self):
        self._targets: dict[str, PitchTarget] = {}
        self._pitches: dict[str, Pitch] = {}
        self._seq = itertools.count(1)

    def add_target(self, target: PitchTarget) -> PitchTarget:
        self._targets[target.name] = target
        return target

    def target(self, name: str) -> PitchTarget:
        return self._targets[name]

    def add_pitch(
        self,
        track_title: str,
        release_title: Optional[str],
        target_name: str,
        prepared_date: date,
        is_alternate: bool = False,
        rationale: Optional[str] = None,
        blockers=(),
        status: PitchStatus = PitchStatus.PREPARED,
        submitted_date: Optional[date] = None,
    ) -> Pitch:
        target = self._targets[target_name]
        if not is_alternate and target.cap_per_review_cycle is not None:
            current = len(self.pitches_for(target_name))
            if current >= target.cap_per_review_cycle:
                raise PitchCapExceededError(
                    f"{target_name} caps a review cycle at {target.cap_per_review_cycle} songs"
                )
        pitch = Pitch(
            pitch_id=f"pitch-{next(self._seq):03d}",
            track_title=track_title,
            release_title=release_title,
            target_name=target_name,
            status=status,
            prepared_date=prepared_date,
            is_alternate=is_alternate,
            submitted_date=submitted_date,
            rationale=rationale,
            blockers=list(blockers),
        )
        self._pitches[pitch.pitch_id] = pitch
        return pitch

    def pitches_for(self, target_name: str) -> list:
        return [p for p in self._pitches.values() if p.target_name == target_name and not p.is_alternate]

    def alternates_for(self, target_name: str) -> list:
        return [p for p in self._pitches.values() if p.target_name == target_name and p.is_alternate]

    def mark_submitted(self, pitch_id: str, on_date: date) -> Pitch:
        pitch = self._pitches[pitch_id]
        if pitch.blockers:
            raise SubmissionBlockedError(
                f"pitch {pitch_id} has open blockers and cannot be marked submitted: "
                + "; ".join(pitch.blockers)
            )
        pitch.status = PitchStatus.SUBMITTED
        pitch.submitted_date = on_date
        return pitch


def load_pitch_book(path) -> PitchBook:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    book = PitchBook()
    t = data["target"]
    book.add_target(
        PitchTarget(
            name=t["name"],
            non_exclusive=t["non_exclusive"],
            artist_keeps_ownership=t["artist_keeps_ownership"],
            license_fee_share_to_artist_percent=t["license_fee_share_to_artist_percent"],
            publishing_kept_by_artist_percent=t["publishing_kept_by_artist_percent"],
            cap_per_review_cycle=t["cap_per_review_cycle"],
            route=t["route"],
            payment_terms=t["payment_terms"],
            catalog_policy=t["catalog_policy"],
        )
    )
    blockers = list(data.get("blockers", []))
    for raw in data.get("pitches", []):
        book.add_pitch(
            track_title=raw["track_title"],
            release_title=raw.get("release_title"),
            target_name=t["name"],
            prepared_date=date.fromisoformat(raw["prepared_date"]),
            is_alternate=raw.get("is_alternate", False),
            rationale=raw.get("rationale"),
            blockers=blockers,
            status=PitchStatus(raw.get("status", "PREPARED")),
            submitted_date=(
                date.fromisoformat(raw["submitted_date"]) if raw.get("submitted_date") else None
            ),
        )
    for raw in data.get("alternates", []):
        book.add_pitch(
            track_title=raw["track_title"],
            release_title=raw.get("release_title"),
            target_name=t["name"],
            prepared_date=date(2026, 12, 6),
            is_alternate=True,
            rationale=raw.get("theme"),
            status=PitchStatus(raw.get("status", "PREPARED")),
        )
    return book
