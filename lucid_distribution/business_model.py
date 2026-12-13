"""Proposed business model, Dec 13, 2026: supplier bridge, then independence.

Source terms: ToneGrid written answer Dec 13, 2026 (150+ stores, Pro
$399/mo plus 5.5 percent net royalty fee, custom domain, production API,
no setup or per-release fees, Content ID 15 percent replacing the
distribution fee, payout 60 to 90 days with a $100 platform minimum,
termination takedown within 60 days). No supplier is signed. This module
encodes what the service must offer for those terms to be feasible inside
the founding constitution, and the phased route off the bridge:

- The artist-facing share stays one number inside the 10 to 20 percent
  band. The supplier percentage comes out of the service share, never on
  top of the artist share, and the subscription is a pool cost, never a
  per-artist fee or balance.
- Human-only distribution, AI research separation: attested human
  releases are distributable; Kindling/research output is flagged
  non-distributable and has no path to a submission queue.
- Catalogue survival is a reserve plus a migration window, because a
  bridge supplier termination takes releases down. Ownership, model,
  and earnings are absolute; store presence is backend-dependent until
  direct licensing (Merlin, then direct DSP deals) makes it ours.
- Evolution phases are gated by measured volume: bridge, own DDEX
  standards layer, Merlin membership at 1.5 percent admin, direct DSP
  deals, supplier as optional commodity.

All money is integer cents. Rates are basis points validated against
the founding band in principles.py; this module adds no second band.
"""

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from .principles import BAND_MAX_BPS, validate_rate_bps

# ToneGrid written terms, Dec 13, 2026. Quoted, not signed.
TONEGRID_PLANS = {
    "starter": {"monthly_cents": 14900, "retention_bps": 750,
                "release_cap": 2000, "api": False, "white_label": False},
    "pro": {"monthly_cents": 39900, "retention_bps": 550,
            "release_cap": 10000, "api": True, "white_label": True},
    "scale": {"monthly_cents": 79900, "retention_bps": 550,
              "release_cap": None, "api": True, "white_label": True},
}
CONTENT_ID_SUPPLIER_BPS = 1500  # replaces distribution fee, human only
PAYOUT_MINIMUM_CENTS = 10000    # platform balance, pooled, not per artist
PAYOUT_LAG_DAYS = (60, 90)
TERMINATION_TAKEDOWN_DAYS = 60
MERLIN_ADMIN_BPS = 150          # with trade association membership


@dataclass(frozen=True)
class BridgeEconomics:
    """One month of bridge economics at a stated gross and service rate."""

    plan: str
    service_rate_bps: int
    gross_cents: int
    artist_cents: int
    supplier_fee_cents: int
    subscription_cents: int
    pool_retained_cents: int  # after supplier fee and subscription


def bridge_economics(plan: str, service_rate_bps: int,
                     gross_cents: int) -> BridgeEconomics:
    """Split gross so the supplier fee comes out of the service share.

    Artist keeps (100 - service rate) percent. Supplier retention and
    the flat subscription are paid from the service share. The pool
    retained figure may be negative in early phases; that shortfall is
    founder-funded infrastructure subsidy, never artist debt, and no
    field anywhere records it against an artist.
    """
    validate_rate_bps(service_rate_bps)
    terms = TONEGRID_PLANS[plan]
    if terms["retention_bps"] > service_rate_bps:
        raise ValueError(
            "supplier retention exceeds the service share; the fee would "
            "have to come out of the artist share, which the constitution "
            "forbids"
        )
    artist = gross_cents * (10000 - service_rate_bps) // 10000
    supplier_fee = gross_cents * terms["retention_bps"] // 10000
    service_share = gross_cents - artist
    pool = service_share - supplier_fee - terms["monthly_cents"]
    return BridgeEconomics(
        plan=plan, service_rate_bps=service_rate_bps,
        gross_cents=gross_cents, artist_cents=artist,
        supplier_fee_cents=supplier_fee,
        subscription_cents=terms["monthly_cents"],
        pool_retained_cents=pool,
    )


def break_even_gross_cents(plan: str, service_rate_bps: int) -> int:
    """Monthly gross where retained share exactly covers subscription."""
    validate_rate_bps(service_rate_bps)
    terms = TONEGRID_PLANS[plan]
    retained_bps = service_rate_bps - terms["retention_bps"]
    if retained_bps <= 0:
        raise ValueError("retained share is zero or negative; no break-even")
    exact = Fraction(terms["monthly_cents"] * 10000, retained_bps)
    return -(-exact.numerator // exact.denominator)  # ceil to the cent


def content_id_rate_bps() -> int:
    """Disclosed Content ID sub-rate: band ceiling, supplier inside it.

    Supplier takes 15 points replacing its distribution fee. Pricing the
    artist total at the 20 percent ceiling leaves 5 points to the pool.
    Stacking supplier 15 on top of service 15 would break the band and
    cannot be constructed here.
    """
    if CONTENT_ID_SUPPLIER_BPS > BAND_MAX_BPS:
        raise ValueError("supplier Content ID rate alone breaks the band")
    return validate_rate_bps(BAND_MAX_BPS)


def continuity_reserve_cents(plan: str, months: int = 12) -> int:
    """Reserve held before first external artist: subscription runway.

    An individual artist lapsing never touches the backend payment,
    because the backend is paid by the platform. The reserve plus the
    60-day termination window is the migration guarantee behind store
    presence while it is backend-dependent.
    """
    return TONEGRID_PLANS[plan]["monthly_cents"] * months


class ReleasePlane(Enum):
    DISTRIBUTION = "DISTRIBUTION"  # attested human releases only
    RESEARCH = "RESEARCH"          # Kindling/AI output, never distributed


@dataclass(frozen=True)
class ReleaseAttestation:
    """Ingestion gate: human authorship declared before submission."""

    human_authored: bool
    provenance_declared: bool
    plane: ReleasePlane

    def distributable(self) -> bool:
        return (
            self.plane is ReleasePlane.DISTRIBUTION
            and self.human_authored
            and self.provenance_declared
        )


# Evolution phases: each removes one dependency, gated by measurement.
PHASES = (
    ("0 bridge", "supplier monthly only, fee inside service share, "
     "continuity reserve, continuous catalogue export, migration "
     "playbook rehearsed"),
    ("1 standards layer", "own DDEX ERN generation and DSR ingestion, "
     "ISRC registrant and GS1 prefixes, QC and fraud screening"),
    ("2 Merlin", "collective licensing at 1.5 percent admin with trade "
     "association membership; supplier percentage disappears"),
    ("3 direct DSP", "volume-gated direct deals and direct Content ID, "
     "evidence-based applications"),
    ("4 optional supplier", "delivery vendor competing on price; "
     "catalogue survival fully ours to guarantee"),
)

# Claims as revised Dec 13, 2026. Absolute only where we control it.
CLAIMS = {
    "ownership": "absolute: catalog, model, and earnings are the "
                 "artist's, lapse never touches them",
    "store_presence": "backend-dependent during bridge phases, "
                      "protected by continuity reserve and migration "
                      "inside the supplier termination window; "
                      "absolute only from Phase 4",
    "distribution_scope": "human-authored music only; artist AI is "
                          "built for research and creation support and "
                          "is not distributed through the platform",
    "payout": "60 to 90 day supplier lag disclosed with dated "
              "statements; $100 minimum is platform-level and pooled, "
              "no per-artist minimum, no advances",
    "content_id": "disclosed sub-rate at the 20 percent band ceiling, "
                  "supplier fee inside it, attested human releases only",
    "pricing": "one percentage inside the 10 to 20 percent band; "
               "supplier fee and subscription come out of the service "
               "share, never billed to artists",
    "cloud_backup": "a copy of every song and its metadata is held "
                    "manually in cloud storage not connected to the "
                    "delivery supplier; on non-renewal it remains the "
                    "artist non-commercial backup, and port-out "
                    "delivers audio, metadata, and hashed manifest at "
                    "zero charge with no balance created",
    "port_out": "port-out passes the artist their last recorded "
                "data and ends our handling: no further metadata "
                "updates, corrections, or delivery management; the "
                "artist finds a new distributor if needed; "
                "non-payment opens the last recorded portable "
                "snapshot and is never a debt trap",
    "account_deletion": "deleting the entire account is a separate "
                        "explicit artist request, distinct from "
                        "non-payment; only that request deletes the "
                        "artist songs and metadata from the backup "
                        "cloud",
}


@dataclass(frozen=True)
class LapseTransition:
    """Artist non-renewal: non-commercial switch, never takedown.

    Stopping payment stops commercial distribution, new submissions,
    and Kindling evolution. The catalog switches to non-commercial
    status where the backend allows it: releases stay present,
    monetization and Content ID claiming pause, ownership, model, and
    accrued earnings are untouched and payable. Reactivation restores
    commercial status on the same releases and ISRCs. This is a
    negotiation claim with the bridge supplier: a priced
    non-commercial retention tier instead of the 60-day termination
    takedown, so lapse never becomes deletion.
    """

    commercial_distribution: bool = False
    new_submissions: bool = False
    kindling_evolution: bool = False
    catalog_present: bool = True
    monetization: bool = False
    content_id_claiming: bool = False
    ownership_retained: bool = True
    model_retained: bool = True
    accrued_earnings_payable: bool = True
    takedown: bool = False
    reactivatable_same_isrcs: bool = True


def lapse_transition() -> LapseTransition:
    return LapseTransition()


# Negotiation claim put to the bridge supplier, Dec 13, 2026.
NON_COMMERCIAL_RETENTION_CLAIM = (
    "On artist non-renewal or platform subscription lapse, releases "
    "switch to a priced non-commercial retention status instead of "
    "takedown: catalog remains present and reactivatable on the same "
    "ISRCs, monetization and Content ID claiming pause, no new "
    "submissions, ownership and accrued earnings unaffected."
)
