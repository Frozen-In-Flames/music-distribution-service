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
# ToneGrid official email, Dec 13, 2026, point 4, states only this:
# Content ID is open on every plan for releases with no AI-generated
# music, the fee is 15 percent of Content ID revenue replacing the
# Standard Distribution Fee on that revenue and only if used, policy
# is per release, and claims, revenue, and analytics are not in the
# API or a dashboard. Point 1 states YouTube is reached through
# ToneGrid direct deal with YouTube and through Merlin. The email
# does NOT state any YouTube percentage, and it does NOT define the
# Content ID revenue base: gross advertising revenue, net revenue,
# or the amount YouTube pays out are not distinguished in the email.
# No YouTube percentage is therefore encoded here. Guessing one from
# a different YouTube program would misstate the supplier terms.
# Before signing, and before quoting any artist percentage of
# original advertising revenue, ToneGrid must confirm in writing
# what Content ID revenue means and what YouTube retains before it.
CONTENT_ID_YOUTUBE_SHARE_BPS = None  # not stated in ToneGrid email
CONTENT_ID_DISCLOSURE = (
    "ToneGrid email Dec 13, 2026 states a Content ID fee of 15 "
    "percent of Content ID revenue, replacing the distribution fee "
    "on that revenue, for releases with no AI-generated music. "
    "The email does not state a YouTube percentage and does not "
    "define the Content ID revenue base, so no artist percentage "
    "of original advertising revenue is quoted from it. The "
    "disclosed 20 percent platform sub-rate applies to the "
    "Content ID revenue amount as reported: on $100 of reported "
    "Content ID revenue, supplier receives $15, pool $5, and "
    "artist $80. The base definition and any YouTube share taken "
    "before that amount must be confirmed in writing and "
    "disclosed on the statement."
)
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
    retained figure may be negative below break-even; that shortfall is
    a platform loss, never artist debt, and no field anywhere records
    it against an artist. There is no founder subsidy in this model:
    the start gate below refuses to sign a supplier plan until
    committed roster gross covers break-even and cash on hand covers
    the payout-lag runway, so the shortfall is prevented by the gate
    rather than absorbed by anyone.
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


@dataclass(frozen=True)
class ContentIdWaterfall:
    """Split of reported Content ID revenue. YouTube share unstated."""

    reported_content_id_revenue_cents: int
    youtube_share_bps: None  # not stated in ToneGrid email
    supplier_cents: int
    pool_cents: int
    artist_cents: int


def content_id_waterfall(
        reported_content_id_revenue_cents: int) -> ContentIdWaterfall:
    """Split reported Content ID revenue inside the band.

    The input is the Content ID revenue amount as reported, because
    that is the only base the ToneGrid email names, and the email
    does not define it further or state a YouTube percentage taken
    before it. On $100 reported: supplier $15 (15 percent, replacing
    the distribution fee), pool $5, artist $80, under the disclosed
    20 percent platform sub-rate. This says nothing about what
    percentage of original advertising revenue the artist receives;
    that cannot be computed until ToneGrid defines the base and
    any prior YouTube share in writing.
    """
    if reported_content_id_revenue_cents < 0:
        raise ValueError("reported Content ID revenue cannot be negative")
    reported = reported_content_id_revenue_cents
    supplier = reported * CONTENT_ID_SUPPLIER_BPS // 10000
    platform_total = reported * content_id_rate_bps() // 10000
    pool = platform_total - supplier
    artist = reported - platform_total
    return ContentIdWaterfall(
        reported, CONTENT_ID_YOUTUBE_SHARE_BPS, supplier, pool, artist)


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
    "content_id": "ToneGrid email states 15 percent of Content ID "
                  "revenue replacing the distribution fee, human "
                  "releases only; it does not state a YouTube "
                  "percentage or define the Content ID revenue "
                  "base, so no artist percentage of original "
                  "advertising revenue is quoted; the disclosed "
                  "20 percent sub-rate applies to reported Content "
                  "ID revenue (supplier 15 points, pool 5 points, "
                  "artist 80 percent of that reported amount); "
                  "base definition and any prior YouTube share "
                  "must be confirmed in writing before signing",
    "pricing": "one percentage inside the 10 to 20 percent band; "
               "supplier fee and subscription come out of the service "
               "share, never billed to artists; no fixed yearly fee; "
               "no founder subsidy: the supplier plan is signed only "
               "when committed roster gross covers break-even and "
               "cash covers the payout-lag runway",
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


# --- No-subsidy start gate, Dec 13, 2026 ---
# Math that forces it: at the 15 percent default, break-even roster
# gross is Starter $1,986.67/mo ($23,840/yr), Pro $4,200/mo
# ($50,400/yr), Scale $8,410.53/mo ($100,926.32/yr). Starter is the
# cheapest plan to break even on despite its higher percentage; Pro
# only wins on total cost above $12,500/mo gross (where 2 points of
# fee saving repays the $250/mo subscription difference), above
# 2,000 releases, or when production API / white-label is required.
# Scale only wins above 10,000 releases; its fee equals Pro.
# Scenario check: one artist grossing $55.92/yr at 15 percent on
# Starter nets the pool $4.19/yr against a $1,788/yr subscription.
# Nobody covers that gap, and the founder legacy catalog is not
# launch inventory or a launch revenue assumption (underwriting.py). The service therefore does not sign until
# commitments clear the gate; before that it builds the waitlist,
# the standards layer, and the backup, at zero supplier cost.
STARTER_PRO_CROSSOVER_GROSS_CENTS = 1_250_000  # $12,500/mo
PAYOUT_RUNWAY_MONTHS = 6  # 60-90 day lag plus buffer, cash on hand


def artists_needed(plan: str, service_rate_bps: int,
                   avg_gross_per_artist_year_cents: int) -> int:
    """Artists at a stated average gross to reach break-even, ceil."""
    if avg_gross_per_artist_year_cents <= 0:
        raise ValueError("average gross must be positive")
    annual_be = break_even_gross_cents(plan, service_rate_bps) * 12
    return -(-annual_be // avg_gross_per_artist_year_cents)


def user_yearly_cost_cents(gross_year_cents: int,
                           service_rate_bps: int) -> int:
    """What one artist pays per year: the share, and nothing else.

    No fixed yearly fee exists in this model. At 15 percent: $0 gross
    pays $0, $100 gross pays $15, $504 gross pays $75.60, $1,000
    gross pays $150. The subscription is a pooled platform cost
    covered by the retained share across the roster, never divided
    up and billed to individual users.
    """
    validate_rate_bps(service_rate_bps)
    return gross_year_cents * service_rate_bps // 10000


@dataclass(frozen=True)
class StartGate:
    """Signing decision with no subsidy: commitments or no launch."""

    plan: str
    service_rate_bps: int
    committed_monthly_gross_cents: int
    break_even_monthly_gross_cents: int
    cash_on_hand_cents: int
    runway_required_cents: int
    allowed: bool
    reason: str


def start_gate(plan: str, service_rate_bps: int,
               committed_monthly_gross_cents: int,
               cash_on_hand_cents: int) -> StartGate:
    """Allow signing only when commitments cover break-even + runway.

    Committed gross means signed artist commitments with evidenced
    catalog gross history, not projections. Cash on hand must cover
    PAYOUT_RUNWAY_MONTHS of subscription because supplier royalties
    lag 60 to 90 days behind delivery; that cash comes from
    commitments and accumulated pool revenue, not a founder subsidy.
    Below the gate the correct action is waitlist and build, not sign
    and hope.
    """
    be = break_even_gross_cents(plan, service_rate_bps)
    runway = TONEGRID_PLANS[plan]["monthly_cents"] * PAYOUT_RUNWAY_MONTHS
    gross_ok = committed_monthly_gross_cents >= be
    cash_ok = cash_on_hand_cents >= runway
    if gross_ok and cash_ok:
        reason = "committed gross covers break-even and cash covers runway"
    elif not gross_ok and not cash_ok:
        reason = "committed gross below break-even and cash below runway"
    elif not gross_ok:
        reason = "committed gross below break-even"
    else:
        reason = "cash below payout-lag runway"
    return StartGate(plan, service_rate_bps,
                     committed_monthly_gross_cents, be,
                     cash_on_hand_cents, runway,
                     gross_ok and cash_ok, reason)


def cheapest_plan(monthly_gross_cents: int, releases: int,
                  api_required: bool = False) -> str:
    """Plan selection by measured cost, not by tier name."""
    if releases > 10000:
        return "scale"
    if api_required or releases > 2000:
        return "pro"
    if monthly_gross_cents >= STARTER_PRO_CROSSOVER_GROSS_CENTS:
        return "pro"
    return "starter"
