import unittest

from lucid_distribution.underwriting import (
    OPERATOR_CAPABILITY_EVIDENCE, OWN_FEE_TABLE_STARTER_ZERO_GROSS,
    ArtistApplication, UnderwritingDecision, own_fee_allocation_cents,
    underwrite_artist, underwrite_cohort,
)


def clean(artist_id="a1", gross=0, cash=0):
    return ArtistApplication(
        artist_id=artist_id, new_human_songs_only=True,
        provenance_declared=True, legacy_catalog_port=False,
        prior_distributor_master=False,
        ai_generated_or_unknown_processing=False,
        rights_controlled=True, own_fees_accepted=True,
        evidenced_monthly_gross_cents=gross,
        own_fee_cash_collected_cents=cash)


class TestArtistGates(unittest.TestCase):
    def test_clean_new_artist_approved_at_zero_gross(self):
        r = underwrite_artist(clean())
        self.assertEqual(r.decision, UnderwritingDecision.APPROVED)

    def test_legacy_port_and_prior_master_declined(self):
        app = ArtistApplication(
            "legacy", True, True, True, True, False, True, True)
        r = underwrite_artist(app)
        self.assertEqual(r.decision, UnderwritingDecision.DECLINED)
        self.assertTrue(any("not ported" in x for x in r.reasons))
        self.assertTrue(any("provenance" in x for x in r.reasons))

    def test_ai_or_unknown_processing_declined(self):
        app = ArtistApplication(
            "ai", True, True, False, False, True, True, True)
        self.assertEqual(underwrite_artist(app).decision,
                         UnderwritingDecision.DECLINED)

    def test_own_fees_refusal_declined(self):
        app = ArtistApplication(
            "free", True, True, False, False, False, True, False)
        r = underwrite_artist(app)
        self.assertEqual(r.decision, UnderwritingDecision.DECLINED)
        self.assertTrue(any("own fees" in x for x in r.reasons))

    def test_capability_evidence_is_not_launch_catalog(self):
        self.assertEqual(
            OPERATOR_CAPABILITY_EVIDENCE["released_songs_floor"], 700)
        self.assertFalse(OPERATOR_CAPABILITY_EVIDENCE["launch_catalog"])
        self.assertFalse(OPERATOR_CAPABILITY_EVIDENCE["ported"])
        self.assertFalse(
            OPERATOR_CAPABILITY_EVIDENCE["counted_in_break_even"])


class TestOwnFeeMath(unittest.TestCase):
    def test_zero_gross_table_starter(self):
        # $149/mo allocated equally, ceil to the cent.
        self.assertEqual(OWN_FEE_TABLE_STARTER_ZERO_GROSS[1], 14900)
        self.assertEqual(OWN_FEE_TABLE_STARTER_ZERO_GROSS[10], 1490)
        self.assertEqual(OWN_FEE_TABLE_STARTER_ZERO_GROSS[25], 596)
        self.assertEqual(OWN_FEE_TABLE_STARTER_ZERO_GROSS[100], 149)

    def test_fee_falls_as_gross_covers_subscription(self):
        # Starter 15%: retained 7.5 points. $1,000/mo gross retains
        # $75, shortfall $74, ten artists pay $7.40 each.
        self.assertEqual(
            own_fee_allocation_cents("starter", 1500, 10, 100000), 740)
        # At break-even gross the fee is zero.
        self.assertEqual(
            own_fee_allocation_cents("starter", 1500, 10, 198667), 0)

    def test_no_artist_billed_another_share(self):
        # Equal allocation covers the shortfall and no more than one
        # cent of rounding per artist.
        fee = own_fee_allocation_cents("starter", 1500, 7, 0)
        self.assertGreaterEqual(fee * 7, 14900)
        self.assertLess(fee * 7, 14900 + 7)


class TestCohortGate(unittest.TestCase):
    def test_below_gate_cohort_waitlists(self):
        cohort = underwrite_cohort([clean()], "starter", 1500)
        self.assertFalse(cohort.launch_allowed)
        self.assertEqual(cohort.decision, UnderwritingDecision.WAITLIST)
        self.assertEqual(cohort.runway_required_cents, 89400)

    def test_own_fees_funding_runway_allows_launch(self):
        # Ten new artists, zero evidenced gross, each prepaid their
        # equal share of the $894 six-month runway: $89.40 each.
        apps = [clean(f"a{i}", cash=8940) for i in range(10)]
        cohort = underwrite_cohort(apps, "starter", 1500)
        self.assertTrue(cohort.launch_allowed)
        self.assertEqual(cohort.own_fee_per_artist_monthly_cents, 1490)
        self.assertEqual(cohort.committed_monthly_gross_cents, 0)

    def test_declined_artists_count_nowhere(self):
        bad = ArtistApplication(
            "bad", True, True, True, False, False, True, True,
            evidenced_monthly_gross_cents=999999,
            own_fee_cash_collected_cents=999999)
        cohort = underwrite_cohort([bad], "starter", 1500)
        self.assertEqual(cohort.approved_artists, 0)
        self.assertEqual(cohort.declined_artists, 1)
        self.assertEqual(cohort.committed_monthly_gross_cents, 0)
        self.assertFalse(cohort.launch_allowed)

    def test_evidenced_gross_route_still_works(self):
        apps = [clean("a1", gross=198667, cash=89400)]
        cohort = underwrite_cohort(apps, "starter", 1500)
        self.assertTrue(cohort.launch_allowed)
        self.assertEqual(cohort.own_fee_per_artist_monthly_cents, 0)


if __name__ == "__main__":
    unittest.main()
