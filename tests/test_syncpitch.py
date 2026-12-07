import unittest
from datetime import date

from lucid_distribution.founding import default_data_dir
from lucid_distribution.syncpitch import (
    PitchBook,
    PitchCapExceededError,
    PitchStatus,
    SubmissionBlockedError,
    load_pitch_book,
)


class TestCrucialIngest(unittest.TestCase):
    def setUp(self):
        self.book = load_pitch_book(default_data_dir() / "sync_pitches.json")

    def test_batch_loads_three_pitches_and_three_alternates(self):
        pitches = self.book.pitches_for("Crucial Music")
        alternates = self.book.alternates_for("Crucial Music")
        self.assertEqual(len(pitches), 3)
        self.assertEqual(len(alternates), 3)
        titles = {p.track_title for p in pitches}
        self.assertEqual(
            titles,
            {"Become Real", "LET YOUR SPIRIT GLIDE (Ultra)", "Freedom For Anti Hero"},
        )

    def test_nothing_is_submitted(self):
        for pitch in self.book.pitches_for("Crucial Music"):
            self.assertEqual(pitch.status, PitchStatus.PREPARED)
            self.assertIsNone(pitch.submitted_date)

    def test_target_terms_match_crucials_published_terms(self):
        target = self.book.target("Crucial Music")
        self.assertTrue(target.non_exclusive)
        self.assertTrue(target.artist_keeps_ownership)
        self.assertEqual(target.license_fee_share_to_artist_percent, 50)
        self.assertEqual(target.cap_per_review_cycle, 3)

    def test_blockers_are_recorded_on_every_pitch(self):
        for pitch in self.book.pitches_for("Crucial Music"):
            self.assertTrue(pitch.blockers)

    def test_submission_is_blocked_while_blockers_stand(self):
        pitch = self.book.pitches_for("Crucial Music")[0]
        with self.assertRaises(SubmissionBlockedError):
            self.book.mark_submitted(pitch.pitch_id, on_date=date(2026, 12, 7))


class TestPitchCap(unittest.TestCase):
    def test_a_fourth_song_in_one_cycle_is_refused(self):
        book = load_pitch_book(default_data_dir() / "sync_pitches.json")
        with self.assertRaises(PitchCapExceededError):
            book.add_pitch(
                track_title="One Too Many",
                release_title="Become Real",
                target_name="Crucial Music",
                prepared_date=date(2026, 12, 7),
            )

    def test_alternates_do_not_consume_the_cap(self):
        book = load_pitch_book(default_data_dir() / "sync_pitches.json")
        book.add_pitch(
            track_title="Fourth Alternate",
            release_title="Become Real",
            target_name="Crucial Music",
            prepared_date=date(2026, 12, 7),
            is_alternate=True,
        )
        self.assertEqual(len(book.alternates_for("Crucial Music")), 4)
        self.assertEqual(len(book.pitches_for("Crucial Music")), 3)


if __name__ == "__main__":
    unittest.main()
