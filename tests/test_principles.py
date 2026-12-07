import dataclasses
import unittest

from lucid_distribution.catalog import Artist
from lucid_distribution.principles import (
    BAND_MAX_BPS,
    BAND_MIN_BPS,
    DEFAULT_RATE_BPS,
    ArtistAccount,
    ServiceConfig,
    SubscriptionStatus,
)

FORBIDDEN_FIELD_WORDS = ("debt", "recoup", "owed", "owing", "balance_due", "penalty_charge")


def field_names(cls):
    return [f.name for f in dataclasses.fields(cls)]


class TestRateBand(unittest.TestCase):
    def test_default_rate_is_inside_the_band(self):
        cfg = ServiceConfig()
        self.assertEqual(cfg.royalty_rate_bps, DEFAULT_RATE_BPS)
        self.assertEqual(DEFAULT_RATE_BPS, 1500)
        self.assertGreaterEqual(DEFAULT_RATE_BPS, BAND_MIN_BPS)
        self.assertLessEqual(DEFAULT_RATE_BPS, BAND_MAX_BPS)

    def test_band_edges_are_accepted(self):
        self.assertEqual(ServiceConfig(royalty_rate_bps=1000).royalty_rate_bps, 1000)
        self.assertEqual(ServiceConfig(royalty_rate_bps=2000).royalty_rate_bps, 2000)

    def test_outside_the_band_is_rejected(self):
        with self.assertRaises(ValueError):
            ServiceConfig(royalty_rate_bps=999)
        with self.assertRaises(ValueError):
            ServiceConfig(royalty_rate_bps=2001)
        with self.assertRaises(ValueError):
            ServiceConfig(royalty_rate_bps=0)


class TestLapseSemantics(unittest.TestCase):
    def setUp(self):
        self.account = ArtistAccount(artist_id="aries-hilton")

    def test_active_account_can_submit_and_evolve(self):
        self.assertTrue(self.account.can_submit_new_release())
        self.assertTrue(self.account.can_receive_evolution())
        self.assertTrue(self.account.earnings_open())

    def test_lapse_stops_submissions_and_evolution_only(self):
        self.account.lapse()
        self.assertEqual(self.account.status, SubscriptionStatus.LAPSED)
        self.assertFalse(self.account.can_submit_new_release())
        self.assertFalse(self.account.can_receive_evolution())

    def test_lapsed_artist_keeps_earning(self):
        self.account.lapse()
        self.assertTrue(self.account.earnings_open())

    def test_reactivation_restores_full_service(self):
        self.account.lapse()
        self.account.reactivate()
        self.assertEqual(self.account.status, SubscriptionStatus.ACTIVE)
        self.assertTrue(self.account.can_submit_new_release())
        self.assertTrue(self.account.can_receive_evolution())


class TestNoDebtAnywhere(unittest.TestCase):
    def test_account_has_no_debt_shaped_fields(self):
        for name in field_names(ArtistAccount):
            for word in FORBIDDEN_FIELD_WORDS:
                self.assertNotIn(word, name)

    def test_artist_record_has_no_debt_shaped_fields(self):
        for name in field_names(Artist):
            for word in FORBIDDEN_FIELD_WORDS:
                self.assertNotIn(word, name)


if __name__ == "__main__":
    unittest.main()
