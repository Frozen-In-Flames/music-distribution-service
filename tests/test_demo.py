import unittest
from datetime import date

from lucid_distribution.demo import run_founding_demo
from lucid_distribution.founding import default_data_dir


class TestFoundingDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_founding_demo(default_data_dir())

    def test_founding_catalog_carries_the_five_evidenced_albums(self):
        albums = [
            r
            for r in self.result.catalog.releases()
            if r.catalog_track_count and r.release_type.value == "ALBUM"
        ]
        counts = {r.title: r.catalog_track_count for r in albums}
        self.assertEqual(
            counts,
            {
                "Battles For Betterment": 7,
                "Become Real": 13,
                "When Right": 13,
                "FREEZE BURN": 11,
                "Forever Sustained": 17,
            },
        )
        self.assertEqual(sum(counts.values()), 61)

    def test_statement_runs_end_to_end_on_evidenced_earnings(self):
        st = self.result.statement
        self.assertEqual(st.gross_cents, 5592)
        self.assertEqual(st.pool_cents, 839)
        self.assertEqual(st.net_cents, 4753)
        self.assertEqual(st.closing_balance_cents, 4753)
        self.assertEqual(self.result.engine.artist_balance_cents("aries-hilton"), 4753)
        self.assertEqual(self.result.engine.pool_balance_cents(), 839)

    def test_founding_kindling_model_is_registered_to_the_artist(self):
        model = self.result.kindling_model
        self.assertEqual(model.owner_id, "aries-hilton")
        self.assertEqual(model.version, 1)

    def test_first_post_package_is_built_for_the_daily_loop(self):
        pkg = self.result.post_package
        self.assertEqual(pkg.track_title, "Become Real")
        self.assertEqual(pkg.scheduled_date, date(2026, 12, 7))
        self.assertEqual(pkg.video_status, "INTERFACE_ONLY")

    def test_demo_output_mentions_what_is_unproven(self):
        text = self.result.render_text()
        self.assertIn("UNPROVEN", text)


if __name__ == "__main__":
    unittest.main()
