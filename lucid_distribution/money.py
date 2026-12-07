"""Money handling for the distribution service.

All amounts are integer cents. Percentages are basis points. The split
function is the arithmetic heart of founding principle 5 (percentage, not
paywall): the pool share is computed from earnings that exist, so the
mechanism can never put an artist underwater.
"""

from decimal import ROUND_HALF_UP, Decimal


def to_cents(dollars) -> int:
    """Convert a dollar amount given as a string or Decimal into cents."""
    value = Decimal(str(dollars))
    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def format_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(int(cents))
    return f"{sign}${cents // 100}.{cents % 100:02d}"


def split_percentage(gross_cents: int, rate_bps: int) -> tuple[int, int]:
    """Split a gross earning into (pool_cents, artist_cents).

    The pool share is rounded half up; the artist receives the remainder,
    so the two parts always sum exactly to the gross.
    """
    if gross_cents < 0:
        raise ValueError("gross earnings cannot be negative")
    if not 0 <= rate_bps <= 10000:
        raise ValueError("rate_bps must be between 0 and 10000")
    pool = (gross_cents * rate_bps + 5000) // 10000
    return pool, gross_cents - pool
