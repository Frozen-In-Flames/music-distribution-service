import unittest
from datetime import date, timedelta

from lucid_distribution.social import (
    AudioMode,
    DailyLoopPlanner,
    InterfaceOnlyRenderer,
    build_post_package,
)


class TestPostPackage(unittest.TestCase):
    def test_package_defaults_to_the_paying_library_sound_mode(self):
        pkg = build_post_package(
            track_title="Become Real",
            artist_id="aries-hilton",
            scheduled_date=date(2026, 12, 7),
            caption="Become Real, from the album Become Real.",
        )
        self.assertEqual(pkg.platform, "TikTok")
        self.assertEqual(pkg.audio_mode, AudioMode.LIBRARY_SOUND)
        self.assertIn("library", pkg.sound_instruction.lower())
        self.assertIn("baked in", pkg.sound_instruction.lower())

    def test_video_render_is_interface_only_until_reactor_plugs_in(self):
        pkg = build_post_package(
            track_title="Become Real",
            artist_id="aries-hilton",
            scheduled_date=date(2026, 12, 7),
            caption="Become Real, from the album Become Real.",
        )
        self.assertEqual(pkg.video_status, "INTERFACE_ONLY")
        self.assertIn("Reactor", pkg.renderer_note)

    def test_interface_renderer_reports_itself_honestly(self):
        result = InterfaceOnlyRenderer().render(track_title="Become Real")
        self.assertEqual(result.status, "INTERFACE_ONLY")

    def test_caption_with_an_em_dash_is_rejected(self):
        with self.assertRaises(ValueError):
            build_post_package(
                track_title="Become Real",
                artist_id="aries-hilton",
                scheduled_date=date(2026, 12, 7),
                caption="Become Real \u2014 out now.",
            )

    def test_forbidden_hashtag_is_rejected(self):
        with self.assertRaises(ValueError):
            build_post_package(
                track_title="Become Real",
                artist_id="aries-hilton",
                scheduled_date=date(2026, 12, 7),
                caption="Become Real.",
                hashtags=("#darksynth",),
            )

    def test_default_hashtag_is_hiphop(self):
        pkg = build_post_package(
            track_title="Become Real",
            artist_id="aries-hilton",
            scheduled_date=date(2026, 12, 7),
            caption="Become Real.",
        )
        self.assertIn("#hiphop", pkg.hashtags)


class TestDailyLoopPlanner(unittest.TestCase):
    def test_one_post_per_day_on_consecutive_days(self):
        planner = DailyLoopPlanner()
        start = date(2026, 12, 7)
        packages = planner.plan(
            ["Become Real", "Freedom For Anti Hero", "Source ID"],
            artist_id="aries-hilton",
            start_date=start,
        )
        self.assertEqual(len(packages), 3)
        for i, pkg in enumerate(packages):
            self.assertEqual(pkg.scheduled_date, start + timedelta(days=i))
            self.assertEqual(pkg.audio_mode, AudioMode.LIBRARY_SOUND)


if __name__ == "__main__":
    unittest.main()
