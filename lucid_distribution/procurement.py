"""Procurement: the sourcing model the v1 core was missing.

v1 built the artist side of the service (catalog, royalty accounting,
Kindling registry, analytics, sync, social) and stated plainly that no
expense was mapped to any supplier and no delivery backend was signed.
This module is the supply side, built from published terms only:

- A supplier registry (data/procurement.json) mapping every expense line
  of running the service to its supplier, with the cost, its basis, the
  page it was read from, and the date checked. A line whose provider
  publishes no price is QUOTE_REQUESTED and carries no invented number.
  A line with no source and no quote status cannot be constructed: the
  registry refuses it, because an unsourced cost is how procurement
  models quietly become fiction.
- An expense model that prices a roster at stated catalog assumptions,
  selects the cheapest eligible published-price delivery backend at each
  scale, and computes the break-even gross royalty volume per artist at
  any service rate inside the founding band (principles.validate_rate_bps
  enforces the band; this module adds no second band).

Nothing here signs, contacts, or commits to any supplier. The model is
the map; the contracts are a separate, founder-gated step.
"""

import json
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
from pathlib import Path
from typing import Optional

from .money import format_cents
from .principles import validate_rate_bps

CHECKED_DATE = "2026-12-06"


class CostStatus(Enum):
    PUBLISHED_PRICE = "PUBLISHED_PRICE"
    QUOTED = "QUOTED"  # written supplier quote, dated, not signed
    QUOTE_REQUESTED = "QUOTE_REQUESTED"
    INCLUDED_IN_PLAN = "INCLUDED_IN_PLAN"
    FREE_PUBLISHED = "FREE_PUBLISHED"
    UNVERIFIED = "UNVERIFIED"


class CostBasis(Enum):
    PER_RELEASE = "PER_RELEASE"
    PER_TRACK_YEAR = "PER_TRACK_YEAR"
    PER_ARTIST_YEAR = "PER_ARTIST_YEAR"
    PER_PAYOUT = "PER_PAYOUT"
    PER_GB_MONTH = "PER_GB_MONTH"
    PER_GB_EGRESS = "PER_GB_EGRESS"
    PER_MONTH_FLAT = "PER_MONTH_FLAT"
    PER_YEAR_FLAT = "PER_YEAR_FLAT"
    PER_BLOCK_YEAR = "PER_BLOCK_YEAR"
    PERCENT_OF_PAYOUT = "PERCENT_OF_PAYOUT"
    ONE_TIME = "ONE_TIME"
    INCLUDED = "INCLUDED"
    NONE = "NONE"


_PRICED_BASES = {
    CostBasis.PER_RELEASE,
    CostBasis.PER_TRACK_YEAR,
    CostBasis.PER_ARTIST_YEAR,
    CostBasis.PER_PAYOUT,
    CostBasis.PER_GB_MONTH,
    CostBasis.PER_GB_EGRESS,
    CostBasis.PER_MONTH_FLAT,
    CostBasis.PER_YEAR_FLAT,
    CostBasis.PER_BLOCK_YEAR,
    CostBasis.ONE_TIME,
}


@dataclass
class SupplierEntry:
    """One expense line mapped to one supplier.

    cost_cents is the fixed price in integer cents where the price is at
    least a cent. cost_millicents (thousandths of a cent) exists for the
    one published rate that is a fraction of a cent (S3 storage per
    GB-month). rate_bps prices the percentage lines (payout rails).
    """

    entry_id: str
    expense: str
    category: str
    supplier: str
    basis: CostBasis
    status: CostStatus
    note: str
    plan: Optional[str] = None
    cost_cents: Optional[int] = None
    cost_millicents: Optional[int] = None
    rate_bps: Optional[int] = None
    currency: str = "USD"
    source_url: Optional[str] = None
    date_checked: Optional[str] = None
    group: Optional[str] = None
    optional: bool = False
    selectable: bool = False
    included_tracks: Optional[int] = None
    max_tracks: Optional[int] = None
    overage_cents_per_track_year: int = 0
    retention_bps: Optional[int] = None
    capacity: Optional[int] = None
    one_time_cents: Optional[int] = None

    def __post_init__(self):
        if self.status is CostStatus.QUOTE_REQUESTED:
            if (
                self.cost_cents is not None
                or self.cost_millicents is not None
                or self.rate_bps is not None
            ):
                raise ValueError(
                    f"{self.entry_id}: a QUOTE_REQUESTED line carries no cost; "
                    "a number here would be invented, not quoted"
                )
            return
        unpriced_internal = (
            self.status is CostStatus.UNVERIFIED
            and self.cost_cents is None
            and self.cost_millicents is None
            and self.rate_bps is None
        )
        if self.source_url is None and not unpriced_internal:
            raise ValueError(
                f"{self.entry_id}: every cost line needs a source page, or a "
                "QUOTE_REQUESTED status, or an explicitly unpriced UNVERIFIED "
                "status with no cost figures at all"
            )
        if self.status in (
            CostStatus.PUBLISHED_PRICE,
            CostStatus.QUOTED,
            CostStatus.FREE_PUBLISHED,
            CostStatus.INCLUDED_IN_PLAN,
        ) and self.date_checked is None:
            raise ValueError(f"{self.entry_id}: a sourced line needs its date checked")
        if self.status is CostStatus.PUBLISHED_PRICE and self.basis in _PRICED_BASES:
            if self.cost_cents is None and self.cost_millicents is None:
                raise ValueError(
                    f"{self.entry_id}: a published price on a priced basis needs "
                    "cost_cents or cost_millicents"
                )
        if self.basis is CostBasis.PERCENT_OF_PAYOUT:
            if self.rate_bps is None:
                raise ValueError(f"{self.entry_id}: a percentage line needs rate_bps")
            if self.cost_cents is not None:
                raise ValueError(
                    f"{self.entry_id}: a percentage line carries its price in "
                    "rate_bps, not cost_cents"
                )

    def annual_flat_cents(self) -> Optional[int]:
        """Annual cost of a flat-basis line, or None if not flat-priced."""
        if self.basis is CostBasis.PER_YEAR_FLAT:
            return self.cost_cents
        if self.basis is CostBasis.PER_MONTH_FLAT:
            return None if self.cost_cents is None else self.cost_cents * 12
        return None


class SupplierRegistry:
    def __init__(self, entries):
        self._entries = list(entries)
        self._by_id = {}
        for entry in self._entries:
            if entry.entry_id in self._by_id:
                raise ValueError(f"duplicate supplier entry id: {entry.entry_id}")
            self._by_id[entry.entry_id] = entry

    @classmethod
    def load(cls, path) -> "SupplierRegistry":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        entries = []
        for raw in data["entries"]:
            entries.append(
                SupplierEntry(
                    entry_id=raw["id"],
                    expense=raw["expense"],
                    category=raw["category"],
                    supplier=raw["supplier"],
                    basis=CostBasis(raw["basis"]),
                    status=CostStatus(raw["status"]),
                    note=raw["note"],
                    plan=raw.get("plan"),
                    cost_cents=raw.get("cost_cents"),
                    cost_millicents=raw.get("cost_millicents"),
                    rate_bps=raw.get("rate_bps"),
                    currency=raw.get("currency", "USD"),
                    source_url=raw.get("source_url"),
                    date_checked=raw.get("date_checked"),
                    group=raw.get("group"),
                    optional=bool(raw.get("optional", False)),
                    selectable=bool(raw.get("selectable", False)),
                    included_tracks=raw.get("included_tracks"),
                    max_tracks=raw.get("max_tracks"),
                    overage_cents_per_track_year=raw.get(
                        "overage_cents_per_track_year", 0
                    ),
                    retention_bps=raw.get("retention_bps"),
                    capacity=raw.get("capacity"),
                    one_time_cents=raw.get("one_time_cents"),
                )
            )
        return cls(entries)

    def entries(self) -> list:
        return list(self._entries)

    def get(self, entry_id: str) -> SupplierEntry:
        return self._by_id[entry_id]

    def by_group(self, group: str) -> list:
        return [e for e in self._entries if e.group == group]

    def by_category(self, category: str) -> list:
        return [e for e in self._entries if e.category == category]

    def quote_requested(self) -> list:
        return [e for e in self._entries if e.status is CostStatus.QUOTE_REQUESTED]

    def unpriced(self) -> list:
        """Lines with no usable price: quote-requested and unverified."""
        return [
            e
            for e in self._entries
            if e.status in (CostStatus.QUOTE_REQUESTED, CostStatus.UNVERIFIED)
        ]

    def selectable_backends(self) -> list:
        return [
            e
            for e in self.by_group("dsp_backend")
            if e.selectable and e.status is CostStatus.PUBLISHED_PRICE
        ]


@dataclass(frozen=True)
class CatalogAssumptions:
    """Stated catalog shape the expense model prices against.

    Storage uses centigigabytes (hundredths of a GB) so the arithmetic
    stays exact: a 60 MB master is 6 centigigabytes.
    """

    tracks_per_artist: int = 20
    releases_per_artist_per_year: int = 2
    tracks_per_release: int = 10
    payouts_per_artist_per_year: int = 12
    centigb_per_track: int = 6

    @property
    def new_tracks_per_artist_per_year(self) -> int:
        return self.releases_per_artist_per_year * self.tracks_per_release


@dataclass
class CostLine:
    entry_id: str
    description: str
    annual_cents: int


@dataclass
class ScenarioResult:
    artists: int
    total_tracks: int
    total_releases_per_year: int
    backend_entry_id: str
    backend_description: str
    backend_retention_bps: Optional[int]
    lines: list = field(default_factory=list)
    total_annual_cents: int = 0
    one_time_cents: int = 0
    unpriced_entry_ids: list = field(default_factory=list)

    @property
    def cost_per_artist(self) -> Fraction:
        return Fraction(self.total_annual_cents, self.artists)

    def cost_per_artist_cents(self) -> int:
        return _round_half_up(self.cost_per_artist)


def _round_half_up(value: Fraction) -> int:
    if value < 0:
        raise ValueError("costs cannot be negative")
    return (value.numerator * 2 + value.denominator) // (2 * value.denominator)


def _ceil_fraction(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


def backend_annual_cost(entry: SupplierEntry, total_tracks: int) -> Optional[int]:
    """Annual cost of one backend plan at a catalog size, or None when
    the plan cannot hold the catalog at published terms."""
    base = entry.annual_flat_cents()
    if base is None:
        return None
    if entry.max_tracks is not None and total_tracks > entry.max_tracks:
        return None
    overage_tracks = 0
    if entry.included_tracks is not None:
        overage_tracks = max(0, total_tracks - entry.included_tracks)
    return base + overage_tracks * entry.overage_cents_per_track_year


def select_backend(registry: SupplierRegistry, total_tracks: int):
    """Cheapest eligible published-price backend at a catalog size.

    Returns (entry, annual_cents). Selection is by cash cost; the chosen
    plan's royalty retention is reported alongside, because a cheaper
    plan that keeps more of the royalties is not automatically the
    better deal, and the model does not hide that trade.
    """
    best = None
    for entry in registry.selectable_backends():
        cost = backend_annual_cost(entry, total_tracks)
        if cost is None:
            continue
        if best is None or cost < best[1]:
            best = (entry, cost)
    if best is None:
        raise ValueError(f"no published-price backend holds {total_tracks} tracks")
    return best


def isrc_annual_cost(registry: SupplierRegistry, codes_per_year: int):
    """(entry, annual_cents) for the service's own ISRC Manager fee.

    Low volume: $200 per block of 1,000 codes, up to 10,000 codes a year.
    High volume: $2,000 per block of 100,000 codes (first-block rate).
    """
    if codes_per_year <= 0:
        return registry.get("isrc-manager-low-volume"), 0
    if codes_per_year <= 10000:
        entry = registry.get("isrc-manager-low-volume")
        blocks = -(-codes_per_year // 1000)
        return entry, blocks * entry.cost_cents
    entry = registry.get("isrc-manager-high-volume")
    blocks = -(-codes_per_year // 100000)
    return entry, blocks * entry.cost_cents


def gs1_prefix_for(registry: SupplierRegistry, product_count: int) -> SupplierEntry:
    """Smallest own-prefix GS1 tier whose capacity covers a catalog."""
    tiers = sorted(registry.by_group("gs1_prefix"), key=lambda e: e.capacity or 0)
    for tier in tiers:
        if tier.capacity is not None and product_count <= tier.capacity:
            return tier
    raise ValueError(f"no GS1 prefix tier covers {product_count} products")


class ExpenseModel:
    def __init__(self, registry: SupplierRegistry):
        self.registry = registry

    def scenario(
        self, artists: int, assumptions: CatalogAssumptions = CatalogAssumptions()
    ) -> ScenarioResult:
        if artists <= 0:
            raise ValueError("a scenario needs at least one artist")
        reg = self.registry
        total_tracks = artists * assumptions.tracks_per_artist
        total_releases = artists * assumptions.releases_per_artist_per_year

        lines: list[CostLine] = []
        one_time = 0

        backend, backend_cost = select_backend(reg, total_tracks)
        lines.append(
            CostLine(
                backend.entry_id,
                f"DSP delivery backend: {backend.supplier} {backend.plan or ''}".strip(),
                backend_cost,
            )
        )
        if backend.one_time_cents:
            one_time += backend.one_time_cents

        codes = artists * assumptions.new_tracks_per_artist_per_year
        isrc_entry, isrc_cost = isrc_annual_cost(reg, codes)
        lines.append(
            CostLine(
                isrc_entry.entry_id,
                f"ISRC Manager fee for {codes} new codes a year",
                isrc_cost,
            )
        )

        storage_entry = reg.get("aws-s3-storage")
        storage = (
            Fraction(total_tracks * assumptions.centigb_per_track, 100)
            * Fraction(storage_entry.cost_millicents, 1000)
            * 12
        )
        lines.append(
            CostLine(
                storage_entry.entry_id,
                f"Audio storage for {total_tracks} tracks",
                _round_half_up(storage),
            )
        )

        egress_entry = reg.get("aws-s3-egress")
        egress_gb = Fraction(
            total_releases
            * assumptions.tracks_per_release
            * assumptions.centigb_per_track,
            100,
        )
        egress = egress_gb * egress_entry.cost_cents
        lines.append(
            CostLine(
                egress_entry.entry_id,
                f"Delivery bandwidth for {total_releases} releases a year",
                _round_half_up(egress),
            )
        )

        account_entry = reg.get("stripe-connect-account-fee")
        lines.append(
            CostLine(
                account_entry.entry_id,
                "Payout rail active account fees (Stripe Connect)",
                account_entry.cost_cents * artists,
            )
        )
        payout_entry = reg.get("stripe-connect-payout-fixed")
        lines.append(
            CostLine(
                payout_entry.entry_id,
                "Payout rail fixed per-payout fees (Stripe Connect)",
                payout_entry.cost_cents
                * artists
                * assumptions.payouts_per_artist_per_year,
            )
        )

        for included_id, description in (
            ("upc-via-backend", "UPC issuance via the delivery backend"),
            (
                "ddex-implementation-licence",
                "DDEX ERN feed (free licence, backend generated)",
            ),
            (
                "content-id-via-backend",
                "Content ID administration via the delivery backend",
            ),
            (
                "royalty-ingestion-via-backend",
                "Royalty reporting ingestion via the delivery backend",
            ),
        ):
            lines.append(CostLine(included_id, description, 0))

        total = sum(line.annual_cents for line in lines)
        return ScenarioResult(
            artists=artists,
            total_tracks=total_tracks,
            total_releases_per_year=total_releases,
            backend_entry_id=backend.entry_id,
            backend_description=f"{backend.supplier} {backend.plan or ''}".strip(),
            backend_retention_bps=backend.retention_bps,
            lines=lines,
            total_annual_cents=total,
            one_time_cents=one_time,
            unpriced_entry_ids=[e.entry_id for e in reg.unpriced()],
        )

    def payout_percent_bps(self) -> int:
        return self.registry.get("stripe-connect-payout-percent").rate_bps

    def break_even_gross_cents(
        self,
        artists: int,
        rate_bps: int,
        assumptions: CatalogAssumptions = CatalogAssumptions(),
    ) -> int:
        """Gross royalty volume per artist per year at which the pool
        share covers the mapped cash costs, rounded up to the cent.

        The royalty flow, per artist, on gross G (what the DSPs report
        before any intermediary share):
          the backend retains its published share of G;
          the service pool takes rate_bps of what remains;
          the payout rail takes its percentage of the artist payout,
          which is what remains after the pool share.
        Break-even is the G where pool minus payout percentage fee
        equals the per-artist cash cost. Cash costs are the scenario
        total divided by the roster, because the pool is collective
        (founding principle 4): coverage is a roster question, not a
        per-head fee, and no artist is ever billed the difference
        (principle 1). The rate is validated against the founding band.
        """
        validate_rate_bps(rate_bps)
        result = self.scenario(artists, assumptions)
        retention = result.backend_retention_bps or 0
        keep = Fraction(10000 - retention, 10000)
        rate = Fraction(rate_bps, 10000)
        payout_rate = Fraction(self.payout_percent_bps(), 10000)
        net_per_gross = keep * (rate - (1 - rate) * payout_rate)
        if net_per_gross <= 0:
            raise ValueError("the pool share cannot cover costs at this rate")
        gross = result.cost_per_artist / net_per_gross
        return _ceil_fraction(gross)

    def covers(
        self,
        artists: int,
        rate_bps: int,
        gross_cents_per_artist: int,
        assumptions: CatalogAssumptions = CatalogAssumptions(),
    ) -> bool:
        """Exact coverage check at a stated gross, no rounding games."""
        validate_rate_bps(rate_bps)
        result = self.scenario(artists, assumptions)
        retention = result.backend_retention_bps or 0
        keep = Fraction(10000 - retention, 10000)
        rate = Fraction(rate_bps, 10000)
        payout_rate = Fraction(self.payout_percent_bps(), 10000)
        gross = Fraction(gross_cents_per_artist)
        pool = gross * keep * rate
        payout_fee = gross * keep * (1 - rate) * payout_rate
        return pool - payout_fee >= result.cost_per_artist


def summary_rows(
    model: ExpenseModel,
    scales=(1, 10, 100, 1000),
    rates_bps=(1000, 1500, 2000),
    assumptions: CatalogAssumptions = CatalogAssumptions(),
) -> list:
    """Human-readable scale table rows for reports and the demo."""
    rows = []
    for artists in scales:
        result = model.scenario(artists, assumptions)
        row = {
            "artists": artists,
            "tracks": result.total_tracks,
            "backend": result.backend_description,
            "total_annual": format_cents(result.total_annual_cents),
            "cost_per_artist": format_cents(result.cost_per_artist_cents()),
            "break_even": {
                rate: format_cents(
                    model.break_even_gross_cents(artists, rate, assumptions)
                )
                for rate in rates_bps
            },
        }
        rows.append(row)
    return rows
