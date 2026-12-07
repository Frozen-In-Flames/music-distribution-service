"""Account import and analytics: rebuilding the view the incumbent stopped showing.

The founding artist's report, 2026-12-06: DistroKid no longer surfaces
centralized per-app metadata (views and earnings per platform) in his
account. This module rebuilds that view externally, from sources the
account holder controls: report downloads from the distributor and the
email reports and support ledgers in the holder's own mail. No public
DistroKid API is assumed anywhere in this design, because none is
offered to account holders.

What the module produces is the normalized layer the account page lost:
per-platform and per-release earnings tables, usage metrics (views and
uses) carried with their basis labeled, and a statement view that puts
views and earnings per app per release on one page.

Basis labels are load-bearing. A figure DistroKid's own support itemized
is distributor-reported. A figure from the artist's own correspondence
is artist_reported and is rendered with that label, never upgraded.
"""

import calendar
import csv
import io
import json
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional

from .money import format_cents

HEADER_ALIASES = {
    "store": "storefront",
    "platform": "storefront",
    "dsp": "storefront",
    "storefront": "storefront",
    "release title": "release_title",
    "release": "release_title",
    "album": "release_title",
    "song": "track_title",
    "track": "track_title",
    "track title": "track_title",
    "song title": "track_title",
    "units": "units",
    "quantity": "units",
    "views": "views",
    "earnings": "earnings",
    "total earnings": "earnings",
    "earnings (usd)": "earnings",
    "total earnings (usd)": "earnings",
    "amount": "earnings",
    "sale month": "sale_month",
    "reporting date": "reporting_date",
    "sale date": "sale_date",
    "date": "sale_date",
}

_PLATFORM_PATTERNS = (
    ("youtube", "YouTube"),
    ("facebook", "Facebook"),
    ("instagram", "Instagram"),
    ("spotify", "Spotify"),
    ("apple", "Apple Music"),
    ("itunes", "Apple Music"),
    ("tiktok", "TikTok"),
    ("deezer", "Deezer"),
    ("iheartradio", "iHeartRadio"),
    ("amazon", "Amazon Music"),
    ("tidal", "Tidal"),
)


def normalize_platform(raw_store: str) -> str:
    lowered = (raw_store or "").lower()
    for needle, platform in _PLATFORM_PATTERNS:
        if needle in lowered:
            return platform
    return (raw_store or "Unknown").strip().title()


def _parse_money_cents(raw) -> int:
    if raw is None:
        return 0
    text = str(raw).strip().replace("$", "").replace(",", "")
    if not text:
        return 0
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    try:
        value = Decimal(text)
    except InvalidOperation:
        return 0
    cents = int((value * 100).to_integral_value())
    return -cents if negative else cents


def _parse_int(raw) -> Optional[int]:
    if raw is None:
        return None
    text = str(raw).strip().replace(",", "")
    if not text:
        return None
    try:
        return int(Decimal(text))
    except InvalidOperation:
        return None


def _month_window(raw) -> tuple[Optional[date], Optional[date]]:
    if not raw:
        return None, None
    text = str(raw).strip()
    try:
        year, month = int(text[:4]), int(text[5:7])
        last = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last)
    except (ValueError, IndexError):
        return None, None


@dataclass
class ImportRow:
    platform: str
    storefront: Optional[str]
    release_title: Optional[str]
    track_title: Optional[str]
    period_start: Optional[date]
    period_end: Optional[date]
    units: Optional[int]
    views: Optional[int]
    earnings_cents: int
    basis: str
    source_label: str


@dataclass
class UsageRow:
    platform: str
    track_title: Optional[str]
    metric: str
    value: int
    basis: str
    qualifier: Optional[str] = None


def parse_report_text(text: str, source_label: str, basis: str = "distributor_report") -> list:
    """Parse a distributor report download (tab or comma separated).

    The parser maps the header variants distributors actually emit onto
    one normalized row shape. It is deliberately tolerant: unknown
    columns are ignored, missing ones become None, and money is parsed
    to integer cents.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    delimiter = "\t" if "\t" in lines[0] else ","
    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    raw_rows = list(reader)
    headers = [HEADER_ALIASES.get(h.strip().lower(), h.strip().lower()) for h in raw_rows[0]]
    rows = []
    for raw in raw_rows[1:]:
        if not any(cell.strip() for cell in raw):
            continue
        record = dict(zip(headers, raw))
        storefront = record.get("storefront") or ""
        period_start, period_end = _month_window(record.get("sale_month"))
        rows.append(
            ImportRow(
                platform=normalize_platform(storefront),
                storefront=storefront.strip() or None,
                release_title=(record.get("release_title") or "").strip() or None,
                track_title=(record.get("track_title") or "").strip() or None,
                period_start=period_start,
                period_end=period_end,
                units=_parse_int(record.get("units")),
                views=_parse_int(record.get("views")),
                earnings_cents=_parse_money_cents(record.get("earnings")),
                basis=basis,
                source_label=source_label,
            )
        )
    return rows


def parse_report_file(path, source_label: Optional[str] = None, basis: str = "distributor_report") -> list:
    path = Path(path)
    return parse_report_text(
        path.read_text(encoding="utf-8"),
        source_label=source_label or path.name,
        basis=basis,
    )


@dataclass
class AnalyticsStatement:
    book: "AnalyticsBook"

    def render_text(self) -> str:
        book = self.book
        out = []
        out.append("PER-APP STATEMENT VIEW (rebuilt from account-holder reports)")
        out.append("Earnings and usage per platform, per release.")
        out.append("")
        by_platform = book.earnings_by_platform()
        for platform in sorted(by_platform):
            out.append(f"{platform}: {format_cents(by_platform[platform])} total earnings")
            for row in book.rows_for_platform(platform):
                scope = row.release_title or "catalog level (not attributed to one release)"
                storefront = f" via {row.storefront}" if row.storefront and row.storefront != platform else ""
                out.append(f"  {scope}{storefront}: {format_cents(row.earnings_cents)}")
        usage_platforms = sorted({row.platform for row in book.usage_rows()})
        if usage_platforms:
            out.append("")
            out.append("Usage metrics (basis labeled; these are not payment bases):")
            for platform in usage_platforms:
                for row in book.usage_rows_for_platform(platform):
                    basis_label = row.basis.replace("_", " ")
                    out.append(
                        f"  {platform}: {row.track_title or 'catalog'} "
                        f"{row.metric.replace('_', ' ')} {row.value:,} ({basis_label})"
                    )
        out.append("")
        out.append(f"Total earnings across platforms: {format_cents(book.total_earnings_cents())}")
        return "\n".join(out)


@dataclass
class AnalyticsBook:
    _rows: list = field(default_factory=list)
    _usage: list = field(default_factory=list)

    def add_rows(self, rows) -> None:
        self._rows.extend(rows)

    def add_usage(self, row: UsageRow) -> None:
        self._usage.append(row)

    def rows(self) -> list:
        return list(self._rows)

    def usage_rows(self) -> list:
        return list(self._usage)

    def rows_for_platform(self, platform: str) -> list:
        return [r for r in self._rows if r.platform == platform]

    def usage_rows_for_platform(self, platform: str) -> list:
        return [r for r in self._usage if r.platform == platform]

    def usage_rows_for_track(self, track_title: str) -> list:
        return [r for r in self._usage if r.track_title == track_title]

    def total_earnings_cents(self) -> int:
        return sum(r.earnings_cents for r in self._rows)

    def earnings_by_platform(self) -> dict:
        totals: dict[str, int] = {}
        for row in self._rows:
            totals[row.platform] = totals.get(row.platform, 0) + row.earnings_cents
        return totals

    def earnings_by_release(self) -> dict:
        totals: dict[str, int] = {}
        for row in self._rows:
            key = row.release_title or "Unattributed (catalog level)"
            totals[key] = totals.get(key, 0) + row.earnings_cents
        return totals

    def views_by_platform(self) -> dict:
        totals: dict[str, int] = {}
        for row in self._usage:
            if row.metric == "views":
                totals[row.platform] = totals.get(row.platform, 0) + row.value
        return totals

    def statement_view(self) -> AnalyticsStatement:
        return AnalyticsStatement(book=self)


def load_seed_import(path) -> AnalyticsBook:
    """Load the first import: the founding artist's DistroKid record,
    reconstructed from his own email reports and support ledgers."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    book = AnalyticsBook()
    rows = []
    for raw in data.get("earnings_rows", []):
        rows.append(
            ImportRow(
                platform=raw["platform"],
                storefront=raw.get("storefront"),
                release_title=raw.get("release_title"),
                track_title=raw.get("track_title"),
                period_start=date.fromisoformat(raw["period_start"]) if raw.get("period_start") else None,
                period_end=date.fromisoformat(raw["period_end"]) if raw.get("period_end") else None,
                units=raw.get("units"),
                views=raw.get("views"),
                earnings_cents=raw["earnings_cents"],
                basis=raw.get("basis", "distributor_report"),
                source_label=data.get("import_source", "seed import"),
            )
        )
    book.add_rows(rows)
    for raw in data.get("usage_rows", []):
        book.add_usage(
            UsageRow(
                platform=raw["platform"],
                track_title=raw.get("track_title"),
                metric=raw["metric"],
                value=raw["value"],
                basis=raw.get("basis", "artist_reported"),
                qualifier=raw.get("qualifier"),
            )
        )
    return book
