import unittest

from lucid_distribution.analytics import (
    AnalyticsBook,
    load_seed_import,
    parse_report_text,
)
from lucid_distribution.founding import default_data_dir

SYNTHETIC_TSV = (
    "Reporting Date\tSale Month\tStore\tArtist\tRelease Title\tSong\tUnits\tEarnings\n"
    "2026-03-02\t2026-01\tSpotify\tAries Hilton\tBecome Real\tBecome Real\t120\t$1.44\n"
    "2026-03-02\t2026-01\tTikTok\tAries Hilton\tFREEZE BURN\tLET YOUR SPIRIT GLIDE (Ultra)\t40\t$0.20\n"
    "2026-03-15\t2026-02\tApple Music\tAries Hilton\tBecome Real\tBecome Real\t30\t$0.30\n"
)

SYNTHETIC_CSV = (
    "Store,Release Title,Song,Units,Earnings\n"
    "YouTube,Battles For Betterment,Freedom For Anti Hero,500,$2.50\n"
)


class TestReportParsing(unittest.TestCase):
    def test_tab_separated_distrokid_style_report_parses(self):
        rows = parse_report_text(SYNTHETIC_TSV, source_label="synthetic fixture")
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0].platform, "Spotify")
        self.assertEqual(rows[0].release_title, "Become Real")
        self.assertEqual(rows[0].track_title, "Become Real")
        self.assertEqual(rows[0].units, 120)
        self.assertEqual(rows[0].earnings_cents, 144)

    def test_comma_separated_report_parses(self):
        rows = parse_report_text(SYNTHETIC_CSV, source_label="synthetic fixture")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].platform, "YouTube")
        self.assertEqual(rows[0].earnings_cents, 250)

    def test_storefront_names_normalize_to_platforms(self):
        rows = parse_report_text(SYNTHETIC_TSV, source_label="synthetic fixture")
        platforms = {row.platform for row in rows}
        self.assertEqual(platforms, {"Spotify", "TikTok", "Apple Music"})


class TestAnalyticsBook(unittest.TestCase):
    def test_aggregation_by_platform_and_release(self):
        book = AnalyticsBook()
        book.add_rows(parse_report_text(SYNTHETIC_TSV, source_label="synthetic fixture"))
        by_platform = book.earnings_by_platform()
        self.assertEqual(by_platform["Spotify"], 144)
        self.assertEqual(by_platform["TikTok"], 20)
        by_release = book.earnings_by_release()
        self.assertEqual(by_release["Become Real"], 174)
        self.assertEqual(book.total_earnings_cents(), 194)


class TestSeedImport(unittest.TestCase):
    def setUp(self):
        self.book = load_seed_import(default_data_dir() / "distrokid_import.json")

    def test_seed_reconciles_to_the_corrected_bank_total(self):
        self.assertEqual(self.book.total_earnings_cents(), 5592)

    def test_per_platform_view_is_reconstructed(self):
        by_platform = self.book.earnings_by_platform()
        self.assertEqual(by_platform["YouTube"], 3538)
        self.assertEqual(by_platform["Facebook"], 9)
        self.assertEqual(by_platform["Unitemized"], 2045)

    def test_usage_metrics_are_carried_and_labeled(self):
        views = self.book.views_by_platform()
        self.assertEqual(views["Meta (Facebook and Instagram)"], 100000)
        rows = self.book.usage_rows_for_track("Source ID")
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row.basis, "artist_reported")

    def test_statement_view_shows_views_and_earnings_per_app(self):
        view = self.book.statement_view()
        text = view.render_text()
        self.assertIn("YouTube", text)
        self.assertIn("$35.38", text)
        self.assertIn("Source ID", text)
        self.assertIn("100,000", text)
        self.assertIn("artist reported", text.lower())


if __name__ == "__main__":
    unittest.main()
