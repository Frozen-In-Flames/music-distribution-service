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

    def test_below_break_even_shortfall_is_platform_loss_not_artist_debt(self):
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


class TestNoSubsidyStartGate(unittest.TestCase):
    def test_break_evens_all_plans_15_and_20(self):
        from lucid_distribution.business_model import break_even_gross_cents as be
        self.assertEqual(be("starter", 1500), 198667)
        self.assertEqual(be("starter", 2000), 119200)
        self.assertEqual(be("pro", 1500), 420000)
        self.assertEqual(be("scale", 1500), 841053)

    def test_artists_needed_at_founding_average(self):
        from lucid_distribution.business_model import artists_needed
        # $55.92/yr founding-catalog average gross
        self.assertEqual(artists_needed("starter", 1500, 5592), 427)
        self.assertEqual(artists_needed("pro", 1500, 5592), 902)
        self.assertEqual(artists_needed("starter", 1500, 50400), 48)

    def test_user_yearly_cost_is_share_only(self):
        from lucid_distribution.business_model import user_yearly_cost_cents as c
        self.assertEqual(c(0, 1500), 0)
        self.assertEqual(c(10000, 1500), 1500)
        self.assertEqual(c(50400, 1500), 7560)

    def test_gate_refuses_below_break_even_or_runway(self):
        from lucid_distribution.business_model import start_gate
        self.assertFalse(start_gate("starter", 1500, 5592, 1000000).allowed)
        self.assertFalse(start_gate("starter", 1500, 198667, 0).allowed)
        g = start_gate("starter", 1500, 198667, 14900 * 6)
        self.assertTrue(g.allowed)

    def test_cheapest_plan_starter_until_crossover(self):
        from lucid_distribution.business_model import cheapest_plan
        self.assertEqual(cheapest_plan(198667, 100), "starter")
        self.assertEqual(cheapest_plan(1250000, 100), "pro")
        self.assertEqual(cheapest_plan(198667, 2001), "pro")
        self.assertEqual(cheapest_plan(198667, 10001), "scale")


class TestYouTubeContentIdDisclosure(unittest.TestCase):
    def test_split_of_reported_content_id_revenue(self):
        from lucid_distribution.business_model import content_id_waterfall
        w = content_id_waterfall(10000)  # $100 reported Content ID revenue
        self.assertEqual(w.supplier_cents, 1500)
        self.assertEqual(w.pool_cents, 500)
        self.assertEqual(w.artist_cents, 8000)
        self.assertEqual(
            w.supplier_cents + w.pool_cents + w.artist_cents, 10000)

    def test_youtube_percentage_not_stated_not_guessed(self):
        from lucid_distribution.business_model import (
            CONTENT_ID_DISCLOSURE, CONTENT_ID_YOUTUBE_SHARE_BPS,
            content_id_waterfall)
        self.assertIsNone(CONTENT_ID_YOUTUBE_SHARE_BPS)
        self.assertIsNone(content_id_waterfall(10000).youtube_share_bps)
        self.assertIn("does not state a YouTube percentage",
                      CONTENT_ID_DISCLOSURE)
        self.assertIn("does not define the Content ID revenue base",
                      CONTENT_ID_DISCLOSURE)
        with self.assertRaises(ValueError):
            content_id_waterfall(-1)

    def test_claim_states_only_tonegrid_email_terms(self):
        self.assertIn("15 percent of Content ID revenue",
                      CLAIMS["content_id"])
        self.assertIn("does not state a YouTube percentage",
                      CLAIMS["content_id"])
        self.assertNotIn("55/45", CLAIMS["content_id"])
        self.assertNotIn("$44", CLAIMS["content_id"])
