"""Catalog and release management.

Metadata fields are shaped to distribution standards: ISRC at track level,
UPC/EAN at release level, and a DDEX-informed field set (display artist,
label, genre, territory, P-line and C-line, structured writer credits) so
that credits travel with the release the way the DDEX supply chain expects.

Partial knowledge is represented honestly: a release may carry an evidenced
catalog_track_count larger than the number of individually seeded tracks.
Nothing fills the gap with invented titles or codes.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional

_ISRC_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{3}[0-9]{2}[0-9]{5}$")


def _normalize_code(code: str) -> str:
    return code.replace("-", "").replace(" ", "").upper()


def validate_isrc(code) -> bool:
    if not code:
        return False
    return bool(_ISRC_RE.match(_normalize_code(str(code))))


def _ean13_check_digit(digits: str) -> int:
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits[:12]))
    return (10 - (total % 10)) % 10


def _upca_check_digit(digits: str) -> int:
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(digits[:11]))
    return (10 - (total % 10)) % 10


def validate_upc(code) -> bool:
    if not code:
        return False
    digits = _normalize_code(str(code))
    if not digits.isdigit():
        return False
    if len(digits) == 13:
        return _ean13_check_digit(digits) == int(digits[12])
    if len(digits) == 12:
        return _upca_check_digit(digits) == int(digits[11])
    return False


@dataclass
class Writer:
    name: str
    role: str = "composer"
    pro_affiliation: Optional[str] = None
    ipi: Optional[str] = None
    share_percent: Optional[float] = None


@dataclass
class Artist:
    artist_id: str
    legal_name: str
    display_name: str
    label: Optional[str] = None
    akas: list = field(default_factory=list)
    pro_affiliation: Optional[str] = None
    pro_writer_account: Optional[str] = None


@dataclass
class Track:
    title: str
    isrc: Optional[str] = None
    duration_seconds: Optional[int] = None
    explicit: bool = False
    version: Optional[str] = None
    featured_artists: list = field(default_factory=list)
    writers: list = field(default_factory=list)
    p_line: Optional[str] = None
    c_line: Optional[str] = None

    def __post_init__(self):
        if not self.title or not self.title.strip():
            raise ValueError("a track requires a title")
        if self.isrc is not None and not validate_isrc(self.isrc):
            raise ValueError(f"malformed ISRC: {self.isrc}")


class ReleaseType(Enum):
    SINGLE = "SINGLE"
    EP = "EP"
    ALBUM = "ALBUM"


class ReleaseStatus(Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    LIVE = "LIVE"


@dataclass
class Release:
    release_id: str
    artist_id: str
    title: str
    release_type: ReleaseType
    label: Optional[str] = None
    upc: Optional[str] = None
    release_date: Optional[date] = None
    genre: Optional[str] = None
    territory: str = "Worldwide"
    status: ReleaseStatus = ReleaseStatus.LIVE
    tracks: list = field(default_factory=list)
    catalog_track_count: Optional[int] = None
    evidence: Optional[str] = None

    def __post_init__(self):
        if not self.title or not self.title.strip():
            raise ValueError("a release requires a title")
        if self.upc is not None and not validate_upc(self.upc):
            raise ValueError(f"malformed UPC/EAN: {self.upc}")
        if self.catalog_track_count is not None and self.catalog_track_count < len(self.tracks):
            raise ValueError("catalog_track_count cannot be smaller than the seeded track list")

    @property
    def seeded_track_count(self) -> int:
        return len(self.tracks)

    @property
    def unseeded_track_count(self) -> int:
        if self.catalog_track_count is None:
            return 0
        return self.catalog_track_count - len(self.tracks)


class DuplicateISRCError(ValueError):
    pass


class Catalog:
    """Registry of artists, releases, and tracks.

    An ISRC identifies one recording across the whole catalog; a second
    release carrying the same ISRC is rejected, because split identity is
    how streams and stats get lost when catalogs move.
    """

    def __init__(self):
        self._artists: dict[str, Artist] = {}
        self._releases: dict[str, Release] = {}
        self._isrc_index: dict[str, str] = {}

    def add_artist(self, artist: Artist) -> Artist:
        self._artists[artist.artist_id] = artist
        return artist

    def get_artist(self, artist_id: str) -> Artist:
        return self._artists[artist_id]

    def add_release(self, release: Release) -> Release:
        if release.artist_id not in self._artists:
            raise ValueError(f"unknown artist: {release.artist_id}")
        for track in release.tracks:
            if track.isrc:
                key = _normalize_code(track.isrc)
                if key in self._isrc_index:
                    raise DuplicateISRCError(
                        f"ISRC {track.isrc} already registered on release {self._isrc_index[key]}"
                    )
        self._releases[release.release_id] = release
        for track in release.tracks:
            if track.isrc:
                self._isrc_index[_normalize_code(track.isrc)] = release.release_id
        return release

    def get_release(self, release_id: str) -> Release:
        return self._releases[release_id]

    def releases(self) -> list:
        return list(self._releases.values())

    def releases_for_artist(self, artist_id: str) -> list:
        return [r for r in self._releases.values() if r.artist_id == artist_id]

    def find_track(self, title: str):
        for release in self._releases.values():
            for track in release.tracks:
                if track.title == title:
                    return release, track
        return None, None
