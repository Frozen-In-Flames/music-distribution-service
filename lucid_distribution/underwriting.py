"""Full launch underwriting, Dec 13, 2026.

The founding artist's 700+ released songs are operator capability
evidence: proof the label can run releases for multiple artists. They
are not launch inventory. No legacy catalog is ported into this
service, and no legacy master is distributed through it, because prior
distributors may have applied AI remastering or other processing
without the artist's consent and that provenance cannot be certified
after the fact. The founder launches as a new artist, on the same
terms as every other launch artist, with new human-authored songs.

Every artist pays their own fees. There is no founder subsidy and no
artist is billed another artist's share. The bridge supplier
subscription is a real monthly cost before royalties arrive (supplier
payout lag is 60 to 90 days), so underwriting allocates the uncovered
subscription shortfall equally across the signed launch cohort as each
artist's own prepaid fee, credited against that artist's future
service share as earnings arrive. A fee is prepaid or it does not
exist: non-payment switches the catalog to non-commercial status and
opens the portable snapshot (see backup.py); it never accrues as a
balance owed. As cohort gross grows, retained service share covers
more of the subscription and the own-fee allocation falls to zero at
break-even.

Underwriting decision per artist, all gates required:
- new human-authored songs only, provenance declared per release;
- no legacy catalog port and no prior-distributor master;
- no AI-generated music and no unknown AI remastering/processing;
- rights controlled by the artist;
- own-fee responsibility accepted in writing;
- evidenced gross history stated honestly (zero is acceptable for a
  new artist; invented projections are not an input anywhere here).

Cohort underwriting aggregates signed artists only and feeds the
no-subsidy start gate in business_model.py: committed evidenced gross
against break-even, and collected own-fee cash against the six-month
payout-lag runway. Below the gate the cohort waits; nobody signs a
supplier plan on hope and nobody covers the gap personally.
"""

from dataclasses import dataclass
from enum import Enum

from .business_model import (
    PAYOUT_RUNWAY_MONTHS, TONEGRID_PLANS, break_even_gross_cents,
    start_gate,
)
from .principles import validate_rate_bps

# Operator capability evidence, not launch inventory. The count is the
# founding artist's released-song record across prior distributors; it
# underwrites label operating capability for multiple artists and is
# excluded from launch catalog, launch gross, and break-even math.
OPERATOR_CAPABILITY_EVIDENCE = {
    "released_songs_floor": 700,
    "meaning": "label operating capability proof for multiple artists",
    "launch_catalog": False,
    "ported": False,
    "counted_in_break_even": False,
}


class UnderwritingDecision(Enum):
    APPROVED = "APPROVED"
    DECLINED = "DECLINED"
    WAITLIST = "WAITLIST"  # approved artist, cohort below start gate


@dataclass(frozen=True)
class ArtistApplication:
    """One launch artist application, founder included, same terms."""

    artist_id: str
    new_human_songs_only: bool
    provenance_declared: bool
    legacy_catalog_port: bool          # must be False
    prior_distributor_master: bool     # must be False
    ai_generated_or_unknown_processing: bool  # must be False
    rights_controlled: bool
    own_fees_accepted: bool
    evidenced_monthly_gross_cents: int = 0  # statements, never projections
    own_fee_cash_collected_cents: int = 0   # prepaid, never a balance


@dataclass(frozen=True)
class ArtistUnderwriting:
    artist_id: str
    decision: UnderwritingDecision
    reasons: tuple


def underwrite_artist(app: ArtistApplication) -> ArtistUnderwriting:
    """Apply every admission gate; collect all decline reasons."""
    reasons = []
    if not app.new_human_songs_only:
        reasons.append("launch releases must be new human-authored songs")
    if not app.provenance_declared:
        reasons.append("provenance must be declared per release")
    if app.legacy_catalog_port:
        reasons.append("legacy catalog is not ported into this service")
    if app.prior_distributor_master:
        reasons.append(
            "prior-distributor masters are excluded: processing "
            "provenance cannot be certified")
    if app.ai_generated_or_unknown_processing:
        reasons.append(
            "AI-generated music and unknown AI remastering or "
            "processing are not distributed")
    if not app.rights_controlled:
        reasons.append("artist must control the rights being distributed")
    if not app.own_fees_accepted:
        reasons.append("each artist pays their own fees; no exceptions")
    if app.evidenced_monthly_gross_cents < 0:
        reasons.append("evidenced gross cannot be negative")
    if app.own_fee_cash_collected_cents < 0:
        reasons.append("collected own-fee cash cannot be negative")
    if reasons:
        return ArtistUnderwriting(
            app.artist_id, UnderwritingDecision.DECLINED, tuple(reasons))
    return ArtistUnderwriting(
        app.artist_id, UnderwritingDecision.APPROVED,
        ("all admission gates passed",))


def own_fee_allocation_cents(plan: str, service_rate_bps: int,
                             cohort_size: int,
                             cohort_monthly_gross_cents: int) -> int:
    """Each artist's own monthly fee: uncovered subscription / cohort.

    The retained service share (service rate minus supplier retention)
    covers subscription first. Whatever subscription remains uncovered
    at the cohort's evidenced gross is allocated equally as each
    artist's own prepaid fee, credited against future service share.
    At or above break-even gross the allocation is zero: earnings
    cover the platform and no artist pays a fee. Ceil to the cent so
    the subscription is actually covered, never under-collected.
    """
    validate_rate_bps(service_rate_bps)
    if cohort_size <= 0:
        raise ValueError("cohort size must be positive")
    if cohort_monthly_gross_cents < 0:
        raise ValueError("cohort gross cannot be negative")
    terms = TONEGRID_PLANS[plan]
    retained_bps = service_rate_bps - terms["retention_bps"]
    if retained_bps <= 0:
        raise ValueError("retained share is zero or negative")
    retained = cohort_monthly_gross_cents * retained_bps // 10000
    shortfall = terms["monthly_cents"] - retained
    if shortfall <= 0:
        return 0
    return -(-shortfall // cohort_size)


@dataclass(frozen=True)
class CohortUnderwriting:
    """Signed-cohort aggregate against the no-subsidy start gate."""

    plan: str
    service_rate_bps: int
    approved_artists: int
    declined_artists: int
    committed_monthly_gross_cents: int
    break_even_monthly_gross_cents: int
    own_fee_cash_collected_cents: int
    runway_required_cents: int
    own_fee_per_artist_monthly_cents: int
    launch_allowed: bool
    decision: UnderwritingDecision
    reason: str


def underwrite_cohort(applications, plan: str,
                      service_rate_bps: int) -> CohortUnderwriting:
    """Aggregate approved artists only; declined artists count nowhere.

    Launch requires the start gate: committed evidenced gross at or
    above break-even, or collected own-fee cash covering the full
    payout-lag runway while gross builds. Own fees are the mechanism
    that makes a new-artist launch honest: the cohort itself funds the
    subscription it uses, each artist their own equal allocation,
    prepaid and credited against future service share. Cash collected
    must cover PAYOUT_RUNWAY_MONTHS of subscription before signing,
    because supplier royalties lag 60 to 90 days.
    """
    validate_rate_bps(service_rate_bps)
    approved = []
    declined = 0
    for app in applications:
        result = underwrite_artist(app)
        if result.decision is UnderwritingDecision.APPROVED:
            approved.append(app)
        else:
            declined += 1
    gross = sum(a.evidenced_monthly_gross_cents for a in approved)
    cash = sum(a.own_fee_cash_collected_cents for a in approved)
    be = break_even_gross_cents(plan, service_rate_bps)
    runway = TONEGRID_PLANS[plan]["monthly_cents"] * PAYOUT_RUNWAY_MONTHS
    fee = (own_fee_allocation_cents(plan, service_rate_bps,
                                    len(approved), gross)
           if approved else 0)
    gate = start_gate(plan, service_rate_bps, gross, cash)
    # Own-fee route: a new-artist cohort with little evidenced gross
    # may still launch when collected own fees fully fund the runway
    # and each artist's ongoing allocation is prepaid monthly. The
    # subscription is then covered by the cohort itself, which is the
    # no-subsidy condition the gate exists to enforce.
    own_fee_funded = bool(approved) and cash >= runway
    allowed = gate.allowed or own_fee_funded
    if not approved:
        decision = UnderwritingDecision.WAITLIST
        reason = "no approved artists; nothing to launch"
    elif allowed and gate.allowed:
        decision = UnderwritingDecision.APPROVED
        reason = gate.reason
    elif allowed:
        decision = UnderwritingDecision.APPROVED
        reason = ("cohort own fees collected cover the payout-lag "
                  "runway; subscription funded by the cohort, each "
                  "artist their own allocation, no subsidy")
    else:
        decision = UnderwritingDecision.WAITLIST
        reason = gate.reason + "; cohort waits, nobody covers the gap"
    return CohortUnderwriting(
        plan=plan, service_rate_bps=service_rate_bps,
        approved_artists=len(approved), declined_artists=declined,
        committed_monthly_gross_cents=gross,
        break_even_monthly_gross_cents=be,
        own_fee_cash_collected_cents=cash,
        runway_required_cents=runway,
        own_fee_per_artist_monthly_cents=fee,
        launch_allowed=allowed, decision=decision, reason=reason)


# Worked own-fee table at zero evidenced gross, Starter, 15 percent:
# the full $149/mo subscription allocated equally. This is what
# "everyone pays their own fees" costs before earnings cover it, and
# every cent is credited against the artist's future service share.
OWN_FEE_TABLE_STARTER_ZERO_GROSS = {
    cohort: own_fee_allocation_cents("starter", 1500, cohort, 0)
    for cohort in (1, 5, 10, 25, 50, 100)
}

UNDERWRITING_CLAIM = (
    "700+ released songs underwrite operator capability to run the "
    "label for multiple artists; they are not launch catalog and are "
    "not ported. The founder launches as a new artist with new "
    "human-authored songs on the same terms as every launch artist. "
    "Legacy and prior-distributor masters are excluded because AI "
    "remastering or other processing provenance cannot be certified. "
    "Every artist pays their own fees: the uncovered bridge "
    "subscription is allocated equally across the signed cohort as a "
    "prepaid own fee credited against future service share, falling "
    "to zero at break-even; non-payment is non-commercial status and "
    "port-out, never a balance owed. No founder subsidy exists."
)
