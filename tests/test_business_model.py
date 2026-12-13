import unittest

from lucid_distribution.business_model import (
    CLAIMS, PHASES, ReleaseAttestation, ReleasePlane,
    break_even_gross_cents, bridge_economics, content_id_rate_bps,
    continuity_reserve_cents,
)


class TestBridgeEconomics(unittest.TestCase):
    def test_pro_at_15_break_even_is_4200_dollars_gross(self):
        self.assertEqual(break_even_gross_cents("pro", 1500), 420000)

    def test_supplier_fee_inside_service_share(self):
        e = bridge_economics("pro", 1500, 1000000)  # $10,000 gross
        self.assertEqual(e.artist_cents, 850000)
        self.assertEqual(e.supplier_fee_cents, 55000)
        self.assertEqual(e.subscription_cents, 39900)
        self.assertEqual(e.pool_retained_cents, 150000 - 55000 - 39900)

    def test_early_phase_shortfall_is_subsidy_not_artist_debt(self):
        e = bridge_economics("pro", 1500, 5592)  # founding catalog year
        self.assertLess(e.pool_retained_cents, 0)
        self.assertEqual(e.artist_cents, 5592 * 8500 // 10000)

    def test_retention_above_service_share_refused(self):
        with self.assertRaises(ValueError):
            bridge_economics("starter", 700, 100000)  # also out of band
        with self.assertRaises(ValueError):
            break_even_gross_cents("starter", 750)

    def test_out_of_band_rate_refused(self):
        with self.assertRaises(ValueError):
            bridge_economics("pro", 2500, 100000)


class TestClaimsAndPlanes(unittest.TestCase):
    def test_content_id_sub_rate_at_band_ceiling(self):
        self.assertEqual(content_id_rate_bps(), 2000)

    def test_research_output_never_distributable(self):
        a = ReleaseAttestation(True, True, ReleasePlane.RESEARCH)
        self.assertFalse(a.distributable())

    def test_human_attested_release_distributable(self):
        a = ReleaseAttestation(True, True, ReleasePlane.DISTRIBUTION)
        self.assertTrue(a.distributable())
        b = ReleaseAttestation(False, True, ReleasePlane.DISTRIBUTION)
        self.assertFalse(b.distributable())

    def test_continuity_reserve_twelve_months_pro(self):
        self.assertEqual(continuity_reserve_cents("pro"), 478800)

    def test_phases_and_claims_named(self):
        self.assertEqual(len(PHASES), 5)
        self.assertIn("backend-dependent", CLAIMS["store_presence"])
        self.assertIn("human-authored", CLAIMS["distribution_scope"])


if __name__ == "__main__":
    unittest.main()


class TestLapseNonCommercial(unittest.TestCase):
    def test_lapse_switches_noncommercial_never_takedown(self):
        from lucid_distribution.business_model import lapse_transition
        t = lapse_transition()
        self.assertTrue(t.catalog_present)
        self.assertFalse(t.takedown)
        self.assertFalse(t.commercial_distribution)
        self.assertFalse(t.monetization)
        self.assertTrue(t.ownership_retained)
        self.assertTrue(t.accrued_earnings_payable)
        self.assertTrue(t.reactivatable_same_isrcs)
