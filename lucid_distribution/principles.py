"""The founding principles, enforced as code rather than stated as policy.

Source: GOAL.md of the music distribution service goal
(goal_a28fae449d5f), founding principles recorded November 16, 2026.

Principle 1, not a debt trap: no data structure in this service carries a
debt, recoupment, or amount-owed field for an artist. Balances are built
only from earnings and withdrawals and can never go negative.

Principle 5, percentage not paywall: the service share is a percentage of
royalties inside the working band the goal record sets (10 to 20 percent).
The band is enforced here: a configuration outside it cannot be built.

Principles 2 and 3, lapse semantics: stopping payment stops new
submissions and Kindling evolution. It never touches ownership, never
takes a release down, and never closes earnings on the existing catalog.
The ArtistAccount below is the whole of the lapse machinery, and it has
no other effects by construction.
"""

from dataclasses import dataclass, field
from enum import Enum

BAND_MIN_BPS = 1000  # 10 percent, floor of the working band in GOAL.md
BAND_MAX_BPS = 2000  # 20 percent, ceiling of the working band in GOAL.md

# Default inside the band. GOAL.md leaves the exact rate to planning day,
# when a backend delivery quote exists; 15 percent is the stated default
# until that quote lands, and it is configurable within the band only.
DEFAULT_RATE_BPS = 1500


def validate_rate_bps(rate_bps: int) -> int:
    if not BAND_MIN_BPS <= rate_bps <= BAND_MAX_BPS:
        raise ValueError(
            f"royalty rate {rate_bps} bps is outside the founding band "
            f"({BAND_MIN_BPS} to {BAND_MAX_BPS} bps, 10 to 20 percent)"
        )
    return rate_bps


@dataclass(frozen=True)
class ServiceConfig:
    """Service-wide configuration. The royalty rate is validated on build."""

    royalty_rate_bps: int = DEFAULT_RATE_BPS

    def __post_init__(self):
        validate_rate_bps(self.royalty_rate_bps)


class SubscriptionStatus(Enum):
    ACTIVE = "ACTIVE"
    LAPSED = "LAPSED"


@dataclass
class ArtistAccount:
    """An artist's standing with the service.

    The complete lapse contract lives here: lapse() changes standing and
    nothing else. There is no takedown path, no earnings shutoff, and no
    balance an artist can owe.
    """

    artist_id: str
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    history: list = field(default_factory=list)

    def lapse(self) -> None:
        self.status = SubscriptionStatus.LAPSED
        self.history.append("LAPSED")

    def reactivate(self) -> None:
        self.status = SubscriptionStatus.ACTIVE
        self.history.append("REACTIVATED")

    def can_submit_new_release(self) -> bool:
        """New submissions are part of the paid service (principle 3)."""
        return self.status is SubscriptionStatus.ACTIVE

    def can_receive_evolution(self) -> bool:
        """Kindling evolution is funded by contributing artists (principle 4)."""
        return self.status is SubscriptionStatus.ACTIVE

    def earnings_open(self) -> bool:
        """Earnings on the existing catalog never close (principle 3)."""
        return True
