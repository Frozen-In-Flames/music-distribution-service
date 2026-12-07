import unittest

from lucid_distribution.founding import default_data_dir
from lucid_distribution.procurement import (
    CostBasis,
    CostStatus,
    ExpenseModel,
    SupplierEntry,
    SupplierRegistry,
    backend_annual_cost,
    gs1_prefix_for,
    isrc_annual_cost,
    select_backend,
)


def load_registry():
    return SupplierRegistry.load(default_data_dir() / "procurement.json")


class TestRegistryIntegrity(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()

    def test_registry_loads_and_covers_every_expense_category(self):
        categories = {e.category for e in self.registry.entries()}
        for expected in (
            "DSP delivery backend",
            "ISRC issuance",
            "UPC issuance",
            "DDEX feed and encoding",
            "Content ID administration",
            "Payout rail",
            "Audio storage and delivery bandwidth",
            "Royalty accounting and reporting ingestion",
            "Platform operations",
        ):
            self.assertIn(expected, categories)

    def test_all_five_named_backend_candidates_are_registered(self):
        suppliers = {e.supplier for e in self.registry.by_group("dsp_backend")}
        for name in ("FUGA", "SonoSuite", "Revelator", "LabelGrid", "Audicient"):
            self.assertIn(name, suppliers)

    def test_all_three_payout_rails_are_registered(self):
        suppliers = {e.supplier for e in self.registry.entries()}
        for name in ("Stripe", "Tipalti", "Wise"):
            self.assertIn(name, suppliers)

    def test_every_sourced_line_carries_source_and_date(self):
        for entry in self.registry.entries():
            if entry.status in (
                CostStatus.PUBLISHED_PRICE,
                CostStatus.FREE_PUBLISHED,
                CostStatus.INCLUDED_IN_PLAN,
            ):
                self.assertIsNotNone(entry.source_url, entry.entry_id)
                self.assertEqual(entry.date_checked, "2026-12-06", entry.entry_id)

    def test_quote_requested_lines_carry_no_invented_cost(self):
        quote_lines = self.registry.quote_requested()
        self.assertTrue(quote_lines)
        for entry in quote_lines:
            self.assertIsNone(entry.cost_cents, entry.entry_id)
            self.assertIsNone(entry.cost_millicents, entry.entry_id)
            self.assertIsNone(entry.rate_bps, entry.entry_id)

    def test_unpriced_lines_are_reported_not_hidden(self):
        unpriced_ids = {e.entry_id for e in self.registry.unpriced()}
        for expected in (
            "fuga-distribution",
            "sonosuite-platform",
            "tipalti-per-payment-fees",
            "wise-platform-per-route",
            "platform-hosting",
            "support-operations",
        ):
            self.assertIn(expected, unpriced_ids)


class TestEntryValidation(unittest.TestCase):
    """Negative controls: the registry refuses unsourced or invented costs."""

    def make(self, **overrides):
        fields = dict(
            entry_id="test-line",
            expense="Test expense",
            category="Test",
            supplier="Test Supplier",
            basis=CostBasis.PER_YEAR_FLAT,
            status=CostStatus.PUBLISHED_PRICE,
            note="test",
            cost_cents=100,
            source_url="https://example.com/pricing",
            date_checked="2026-12-06",
        )
        fields.update(overrides)
        return SupplierEntry(**fields)

    def test_entry_with_no_source_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(source_url=None)

    def test_unverified_entry_with_a_cost_but_no_source_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(status=CostStatus.UNVERIFIED, source_url=None)

    def test_quote_requested_entry_with_a_cost_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(status=CostStatus.QUOTE_REQUESTED, source_url=None)

    def test_quote_requested_entry_without_cost_is_accepted(self):
        entry = self.make(
            status=CostStatus.QUOTE_REQUESTED, cost_cents=None, source_url=None
        )
        self.assertEqual(entry.status, CostStatus.QUOTE_REQUESTED)

    def test_published_price_without_a_cost_is_rejected(self):
        with self.assertRaises(ValueError):
            self.make(cost_cents=None)

    def test_percentage_line_needs_rate_not_cents(self):
        with self.assertRaises(ValueError):
            self.make(basis=CostBasis.PERCENT_OF_PAYOUT, rate_bps=None)
        entry = self.make(
            basis=CostBasis.PERCENT_OF_PAYOUT, cost_cents=None, rate_bps=25
        )
        self.assertEqual(entry.rate_bps, 25)


class TestBackendSelection(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()

    def test_small_catalog_selects_labelgrid_basic(self):
        entry, cost = select_backend(self.registry, 20)
        self.assertEqual(entry.entry_id, "labelgrid-basic")
        self.assertEqual(cost, 19900)

    def test_solo_is_never_selected_because_it_cannot_pay_artists(self):
        solo = self.registry.get("labelgrid-solo")
        self.assertFalse(solo.selectable)

    def test_hard_cap_plan_is_ineligible_above_its_cap(self):
        basic = self.registry.get("labelgrid-basic")
        self.assertIsNone(backend_annual_cost(basic, 201))
        self.assertEqual(backend_annual_cost(basic, 200), 19900)

    def test_overage_pricing_applies_above_included_tracks(self):
        pro = self.registry.get("labelgrid-pro")
        self.assertEqual(backend_annual_cost(pro, 2000), 49900 + 1500 * 15)

    def test_mid_scale_selects_labelgrid_pro_on_cash_cost(self):
        entry, cost = select_backend(self.registry, 2000)
        self.assertEqual(entry.entry_id, "labelgrid-pro")
        self.assertEqual(cost, 72400)

    def test_large_catalog_still_has_an_eligible_plan(self):
        entry, cost = select_backend(self.registry, 20000)
        self.assertEqual(entry.entry_id, "labelgrid-pro")
        self.assertEqual(cost, 49900 + 19500 * 15)


class TestComponentMath(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()

    def test_isrc_low_volume_blocks_round_up(self):
        entry, cost = isrc_annual_cost(self.registry, 20)
        self.assertEqual(entry.entry_id, "isrc-manager-low-volume")
        self.assertEqual(cost, 20000)
        entry, cost = isrc_annual_cost(self.registry, 2000)
        self.assertEqual(cost, 40000)

    def test_isrc_high_volume_above_ten_thousand_codes(self):
        entry, cost = isrc_annual_cost(self.registry, 20000)
        self.assertEqual(entry.entry_id, "isrc-manager-high-volume")
        self.assertEqual(cost, 200000)

    def test_gs1_prefix_tier_selection(self):
        self.assertEqual(gs1_prefix_for(self.registry, 2).entry_id, "gs1-prefix-10")
        self.assertEqual(gs1_prefix_for(self.registry, 20).entry_id, "gs1-prefix-100")
        self.assertEqual(
            gs1_prefix_for(self.registry, 2000).entry_id, "gs1-prefix-10000"
        )


class TestExpenseModel(unittest.TestCase):
    def setUp(self):
        self.model = ExpenseModel(load_registry())

    def test_scenario_totals_reconcile_with_their_lines(self):
        for artists in (1, 10, 100, 1000):
            result = self.model.scenario(artists)
            self.assertEqual(
                sum(line.annual_cents for line in result.lines),
                result.total_annual_cents,
            )

    def test_founding_scale_scenario_is_exact(self):
        result = self.model.scenario(1)
        self.assertEqual(result.backend_entry_id, "labelgrid-basic")
        # backend 19900 + ISRC 20000 + storage 33 + egress 11
        # + Stripe account 2400 + payout fixed 300
        self.assertEqual(result.total_annual_cents, 42644)

    def test_cost_per_artist_falls_as_the_roster_grows(self):
        costs = [
            self.model.scenario(n).cost_per_artist_cents()
            for n in (1, 10, 100, 1000)
        ]
        self.assertEqual(costs, sorted(costs, reverse=True))

    def test_unpriced_lines_are_named_in_every_scenario(self):
        result = self.model.scenario(10)
        self.assertIn("fuga-distribution", result.unpriced_entry_ids)
        self.assertIn("platform-hosting", result.unpriced_entry_ids)

    def test_scenario_rejects_zero_artists(self):
        with self.assertRaises(ValueError):
            self.model.scenario(0)


class TestBreakEven(unittest.TestCase):
    def setUp(self):
        self.model = ExpenseModel(load_registry())

    def test_break_even_is_minimal_and_covers(self):
        for artists in (1, 10, 100, 1000):
            for rate in (1000, 1500, 2000):
                gross = self.model.break_even_gross_cents(artists, rate)
                self.assertTrue(self.model.covers(artists, rate, gross))
                self.assertFalse(self.model.covers(artists, rate, gross - 1))

    def test_higher_rate_breaks_even_lower(self):
        at_10 = self.model.break_even_gross_cents(100, 1000)
        at_15 = self.model.break_even_gross_cents(100, 1500)
        at_20 = self.model.break_even_gross_cents(100, 2000)
        self.assertGreater(at_10, at_15)
        self.assertGreater(at_15, at_20)

    def test_out_of_band_rates_are_refused(self):
        for bad in (0, 999, 2001, 5000):
            with self.assertRaises(ValueError):
                self.model.break_even_gross_cents(100, bad)
            with self.assertRaises(ValueError):
                self.model.covers(100, bad, 100000)

    def test_break_even_falls_with_roster_scale_at_default_rate(self):
        values = [
            self.model.break_even_gross_cents(n, 1500) for n in (1, 10, 100, 1000)
        ]
        self.assertEqual(values, sorted(values, reverse=True))


if __name__ == "__main__":
    unittest.main()
