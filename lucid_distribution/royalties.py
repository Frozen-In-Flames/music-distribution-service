"""Royalty accounting: the anti-stall design.

The failure this module is built against is documented in the goal record:
an incumbent sat on the founding artist's YouTube royalties for months,
with reports undated and the balance invisible until support was chased.

So in this engine:
- Every earning event carries two dates: the activity date (when the
  earning happened) and the reported date (when it reached the service).
  The lag between them is on the statement, not hidden by it.
- Every statement names its window explicitly and reconciles exactly:
  gross equals pool share plus artist share, always.
- Balances are computed from dated entries and are always visible.
- Withdrawal is an ordinary operation on any positive balance, with no
  minimum-balance trap. A payout record in this module is a record in the
  accounting model; real-world disbursement rails are not integrated in
  v1 and are labeled UNPROVEN in the README.
- The collective reinvestment pool (principle 4) is a separate account.
  Pool money is not artist money and artist money is never pool money.

Earnings only ever add. There is no negative event type, no adjustment
that edits a past entry, and no balance an artist can owe.
"""

import itertools
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .money import format_cents, split_percentage
from .principles import ArtistAccount, ServiceConfig


class InsufficientBalanceError(ValueError):
    pass


@dataclass
class EarningEvent:
    event_id: str
    artist_id: str
    source: str
    amount_cents: int
    activity_date: date
    reported_date: date
    release_id: Optional[str] = None
    track_id: Optional[str] = None
    scope: str = "CATALOG"
    evidence: Optional[str] = None

    def __post_init__(self):
        if self.amount_cents <= 0:
            raise ValueError("an earning event must be a positive amount")


@dataclass
class LedgerEntry:
    event_id: str
    artist_id: str
    source: str
    activity_date: date
    reported_date: date
    gross_cents: int
    pool_cents: int
    net_cents: int


@dataclass
class Payout:
    payout_id: str
    artist_id: str
    amount_cents: int
    on_date: date
    method: str
    status: str = "RECORDED"


@dataclass
class PoolEntry:
    on_date: date
    kind: str  # CONTRIBUTION or EXPENDITURE
    amount_cents: int
    artist_id: Optional[str] = None
    event_id: Optional[str] = None
    purpose: Optional[str] = None


@dataclass
class StatementLine:
    source: str
    activity_date: date
    reported_date: date
    gross_cents: int
    pool_cents: int
    net_cents: int


@dataclass
class Statement:
    artist_id: str
    period_start: date
    period_end: date
    generated_on: date
    rate_bps: int
    lines: list = field(default_factory=list)
    opening_balance_cents: int = 0
    withdrawals_cents: int = 0

    @property
    def gross_cents(self) -> int:
        return sum(line.gross_cents for line in self.lines)

    @property
    def pool_cents(self) -> int:
        return sum(line.pool_cents for line in self.lines)

    @property
    def net_cents(self) -> int:
        return sum(line.net_cents for line in self.lines)

    @property
    def closing_balance_cents(self) -> int:
        return self.opening_balance_cents + self.net_cents - self.withdrawals_cents

    def render_text(self) -> str:
        out = []
        out.append("ROYALTY STATEMENT")
        out.append(f"Artist: {self.artist_id}")
        out.append(f"Statement window (by activity date): {self.period_start} to {self.period_end}")
        out.append(f"Generated: {self.generated_on}")
        out.append(f"Service share this period: {self.rate_bps / 100:.2f} percent, "
                   "reinvested into the model and the platform for the whole roster")
        out.append("")
        out.append("Earning events (every event dated: activity date and reported date):")
        for line in self.lines:
            out.append(
                f"  {line.source}: gross {format_cents(line.gross_cents)}, "
                f"pool {format_cents(line.pool_cents)}, artist {format_cents(line.net_cents)}, "
                f"activity {line.activity_date}, reported {line.reported_date}"
            )
        out.append("")
        out.append(f"Gross in window: {format_cents(self.gross_cents)}")
        out.append(f"Pool share in window: {format_cents(self.pool_cents)}")
        out.append(f"Artist share in window: {format_cents(self.net_cents)}")
        out.append(f"Opening balance: {format_cents(self.opening_balance_cents)}")
        out.append(f"Withdrawals in window: {format_cents(self.withdrawals_cents)}")
        out.append(f"Closing balance (visible and withdrawable): {format_cents(self.closing_balance_cents)}")
        return "\n".join(out)


class RoyaltyEngine:
    def __init__(self, config: ServiceConfig):
        self.config = config
        self._accounts: dict[str, ArtistAccount] = {}
        self._entries: list[LedgerEntry] = []
        self._payouts: list[Payout] = []
        self._pool: list[PoolEntry] = []
        self._payout_seq = itertools.count(1)

    def register_account(self, account: ArtistAccount) -> None:
        self._accounts[account.artist_id] = account

    def record_event(self, event: EarningEvent) -> LedgerEntry:
        """Credit an earning. Works for active and lapsed artists alike:
        earnings on the existing catalog never close (principle 3)."""
        if event.artist_id not in self._accounts:
            raise ValueError(f"unknown artist: {event.artist_id}")
        pool_cents, net_cents = split_percentage(event.amount_cents, self.config.royalty_rate_bps)
        entry = LedgerEntry(
            event_id=event.event_id,
            artist_id=event.artist_id,
            source=event.source,
            activity_date=event.activity_date,
            reported_date=event.reported_date,
            gross_cents=event.amount_cents,
            pool_cents=pool_cents,
            net_cents=net_cents,
        )
        self._entries.append(entry)
        self._pool.append(
            PoolEntry(
                on_date=event.reported_date,
                kind="CONTRIBUTION",
                amount_cents=pool_cents,
                artist_id=event.artist_id,
                event_id=event.event_id,
            )
        )
        return entry

    def artist_balance_cents(self, artist_id: str) -> int:
        credited = sum(e.net_cents for e in self._entries if e.artist_id == artist_id)
        withdrawn = sum(p.amount_cents for p in self._payouts if p.artist_id == artist_id)
        return credited - withdrawn

    def withdraw(self, artist_id: str, amount_cents: int, on_date: date, method: str) -> Payout:
        if amount_cents <= 0:
            raise ValueError("a withdrawal must be a positive amount")
        balance = self.artist_balance_cents(artist_id)
        if amount_cents > balance:
            raise InsufficientBalanceError(
                f"withdrawal {amount_cents} exceeds visible balance {balance}"
            )
        payout = Payout(
            payout_id=f"po-{next(self._payout_seq):04d}",
            artist_id=artist_id,
            amount_cents=amount_cents,
            on_date=on_date,
            method=method,
        )
        self._payouts.append(payout)
        return payout

    def pool_balance_cents(self) -> int:
        total = 0
        for entry in self._pool:
            total += entry.amount_cents if entry.kind == "CONTRIBUTION" else -entry.amount_cents
        return total

    def pool_spend(self, amount_cents: int, on_date: date, purpose: str) -> PoolEntry:
        """Spend from the collective pool on the model and the platform.
        Pool spending never touches an artist balance."""
        if amount_cents <= 0:
            raise ValueError("a pool expenditure must be a positive amount")
        if amount_cents > self.pool_balance_cents():
            raise InsufficientBalanceError("pool expenditure exceeds the pool balance")
        entry = PoolEntry(on_date=on_date, kind="EXPENDITURE", amount_cents=amount_cents, purpose=purpose)
        self._pool.append(entry)
        return entry

    def pool_entries(self) -> list:
        return list(self._pool)

    def generate_statement(
        self, artist_id: str, period_start: date, period_end: date, generated_on: date
    ) -> Statement:
        if artist_id not in self._accounts:
            raise ValueError(f"unknown artist: {artist_id}")
        lines = []
        opening = 0
        for entry in self._entries:
            if entry.artist_id != artist_id:
                continue
            if period_start <= entry.activity_date <= period_end:
                lines.append(
                    StatementLine(
                        source=entry.source,
                        activity_date=entry.activity_date,
                        reported_date=entry.reported_date,
                        gross_cents=entry.gross_cents,
                        pool_cents=entry.pool_cents,
                        net_cents=entry.net_cents,
                    )
                )
            elif entry.activity_date < period_start:
                opening += entry.net_cents
        withdrawals = 0
        for payout in self._payouts:
            if payout.artist_id != artist_id:
                continue
            if period_start <= payout.on_date <= period_end:
                withdrawals += payout.amount_cents
            elif payout.on_date < period_start:
                opening -= payout.amount_cents
        lines.sort(key=lambda line: (line.activity_date, line.source))
        return Statement(
            artist_id=artist_id,
            period_start=period_start,
            period_end=period_end,
            generated_on=generated_on,
            rate_bps=self.config.royalty_rate_bps,
            lines=lines,
            opening_balance_cents=opening,
            withdrawals_cents=withdrawals,
        )
