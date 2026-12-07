import dataclasses
import unittest
from datetime import date

from lucid_distribution.principles import ArtistAccount, ServiceConfig
from lucid_distribution.royalties import (
    EarningEvent,
    InsufficientBalanceError,
    Payout,
    RoyaltyEngine,
)

FORBIDDEN_FIELD_WORDS = ("debt", "recoup", "owed", "owing", "balance_due")


def make_engine():
    engine = RoyaltyEngine(ServiceConfig())
    account = ArtistAccount(artist_id="aries-hilton")
    engine.register_account(account)
    return engine, account


def event(amount, source="YouTube Ads", activity=date(2026, 8, 31), reported=date(2026, 10, 31)):
    return EarningEvent(
        event_id=f"ev-{source}-{amount}",
        artist_id="aries-hilton",
        source=source,
        amount_cents=amount,
        activity_date=activity,
        reported_date=reported,
    )


class TestEarningEvents(unittest.TestCase):
    def test_event_must_be_positive(self):
        with self.assertRaises(ValueError):
            event(0)
        with self.assertRaises(ValueError):
            event(-500)

    def test_event_splits_between_pool_and_artist(self):
        engine, _ = make_engine()
        entry = engine.record_event(event(3231))
        self.assertEqual(entry.gross_cents, 3231)
        self.assertEqual(entry.pool_cents, 485)
        self.assertEqual(entry.net_cents, 2746)
        self.assertEqual(engine.artist_balance_cents("aries-hilton"), 2746)
        self.assertEqual(engine.pool_balance_cents(), 485)

    def test_unknown_artist_is_rejected(self):
        engine, _ = make_engine()
        bad = EarningEvent(
            event_id="ev-x",
            artist_id="ghost",
            source="Spotify",
            amount_cents=100,
            activity_date=date(2026, 1, 1),
            reported_date=date(2026, 2, 1),
        )
        with self.assertRaises(ValueError):
            engine.record_event(bad)

    def test_lapsed_artist_still_accrues_earnings(self):
        engine, account = make_engine()
        account.lapse()
        engine.record_event(event(1000))
        self.assertEqual(engine.artist_balance_cents("aries-hilton"), 850)


class TestWithdrawalsAndPool(unittest.TestCase):
    def test_withdrawal_reduces_balance_and_is_recorded(self):
        engine, _ = make_engine()
        engine.record_event(event(3231))
        payout = engine.withdraw("aries-hilton", 1000, on_date=date(2026, 11, 15), method="ACH")
        self.assertIsInstance(payout, Payout)
        self.assertEqual(payout.amount_cents, 1000)
        self.assertEqual(engine.artist_balance_cents("aries-hilton"), 1746)

    def test_full_balance_is_withdrawable(self):
        engine, _ = make_engine()
        engine.record_event(event(1000))
        engine.withdraw("aries-hilton", 850, on_date=date(2026, 11, 15), method="ACH")
        self.assertEqual(engine.artist_balance_cents("aries-hilton"), 0)

    def test_overdraft_is_impossible(self):
        engine, _ = make_engine()
        engine.record_event(event(1000))
        with self.assertRaises(InsufficientBalanceError):
            engine.withdraw("aries-hilton", 851, on_date=date(2026, 11, 15), method="ACH")

    def test_withdrawal_must_be_positive(self):
        engine, _ = make_engine()
        engine.record_event(event(1000))
        with self.assertRaises(ValueError):
            engine.withdraw("aries-hilton", 0, on_date=date(2026, 11, 15), method="ACH")

    def test_pool_is_a_separate_account(self):
        engine, _ = make_engine()
        engine.record_event(event(3231))
        engine.pool_spend(200, on_date=date(2026, 11, 1), purpose="Platform operations")
        self.assertEqual(engine.pool_balance_cents(), 285)
        self.assertEqual(engine.artist_balance_cents("aries-hilton"), 2746)

    def test_pool_cannot_overspend(self):
        engine, _ = make_engine()
        engine.record_event(event(1000))
        with self.assertRaises(InsufficientBalanceError):
            engine.pool_spend(151, on_date=date(2026, 11, 1), purpose="Too much")

    def test_payout_record_has_no_debt_shaped_fields(self):
        for f in dataclasses.fields(Payout):
            for word in FORBIDDEN_FIELD_WORDS:
                self.assertNotIn(word, f.name)


class TestStatements(unittest.TestCase):
    def setUp(self):
        self.engine, _ = make_engine()
        self.engine.record_event(event(3231, "YouTube Ads"))
        self.engine.record_event(event(307, "YouTube Red"))
        self.engine.record_event(event(9, "Facebook"))
        self.engine.record_event(event(180, "Other stores (unitemized remainder)"))
        self.engine.record_event(
            event(
                1865,
                "Other stores (Sep-Oct 2026 increment, unitemized)",
                activity=date(2026, 10, 31),
                reported=date(2026, 12, 6),
            )
        )

    def test_statement_reconciles(self):
        st = self.engine.generate_statement(
            "aries-hilton", date(2025, 11, 1), date(2026, 10, 31), generated_on=date(2026, 12, 6)
        )
        self.assertEqual(st.gross_cents, 5592)
        self.assertEqual(st.pool_cents, 839)
        self.assertEqual(st.net_cents, 4753)
        self.assertEqual(st.gross_cents, st.pool_cents + st.net_cents)
        self.assertEqual(st.opening_balance_cents, 0)
        self.assertEqual(st.closing_balance_cents, 4753)

    def test_statement_shows_every_event_with_both_dates(self):
        st = self.engine.generate_statement(
            "aries-hilton", date(2025, 11, 1), date(2026, 10, 31), generated_on=date(2026, 12, 6)
        )
        self.assertEqual(len(st.lines), 5)
        text = st.render_text()
        for source in ("YouTube Ads", "YouTube Red", "Facebook"):
            self.assertIn(source, text)
        self.assertIn("2026-08-31", text)
        self.assertIn("2026-10-31", text)
        self.assertIn("2026-12-06", text)
        self.assertIn("$55.92", text)
        self.assertIn("$47.53", text)

    def test_statement_window_is_explicit_and_excludes_outside_events(self):
        self.engine.record_event(
            event(5000, "Spotify", activity=date(2026, 10, 1), reported=date(2026, 12, 1))
        )
        st = self.engine.generate_statement(
            "aries-hilton", date(2025, 11, 1), date(2026, 8, 31), generated_on=date(2026, 12, 6)
        )
        self.assertEqual(st.gross_cents, 3727)
        self.assertEqual(st.period_start, date(2025, 11, 1))
        self.assertEqual(st.period_end, date(2026, 8, 31))

    def test_statement_counts_prior_activity_as_opening_balance(self):
        self.engine.record_event(
            event(5000, "Spotify", activity=date(2026, 10, 1), reported=date(2026, 12, 1))
        )
        st = self.engine.generate_statement(
            "aries-hilton", date(2026, 9, 1), date(2026, 10, 31), generated_on=date(2026, 12, 6)
        )
        self.assertEqual(st.opening_balance_cents, 3168)
        self.assertEqual(st.gross_cents, 5000 + 1865)
        self.assertEqual(st.closing_balance_cents, 3168 + 4250 + 1585)


if __name__ == "__main__":
    unittest.main()
