import unittest
from datetime import date

from lucid_distribution.catalog import Release, ReleaseType
from lucid_distribution.kindling import (
    ANNUAL_CYCLE_DAYS,
    EvolutionPausedError,
    FineTuneNotDueError,
    KindlingRegistry,
)
from lucid_distribution.principles import ArtistAccount

CREATED = date(2026, 1, 15)


def make_registry():
    registry = KindlingRegistry()
    model = registry.register_model(
        artist_id="aries-hilton",
        on_date=CREATED,
        release_ids=["become-real", "freeze-burn"],
    )
    account = ArtistAccount(artist_id="aries-hilton")
    return registry, model, account


class TestRegistrationAndOwnership(unittest.TestCase):
    def test_model_is_owned_by_the_artist(self):
        _, model, _ = make_registry()
        self.assertEqual(model.owner_id, "aries-hilton")
        self.assertEqual(model.artist_id, "aries-hilton")
        self.assertEqual(model.version, 1)

    def test_lapse_does_not_change_ownership_or_version(self):
        registry, model, account = make_registry()
        account.lapse()
        with self.assertRaises(EvolutionPausedError):
            registry.run_annual_fine_tune(model, account, date(2027, 2, 1))
        self.assertEqual(model.owner_id, "aries-hilton")
        self.assertEqual(model.version, 1)


class TestAnnualCadence(unittest.TestCase):
    def test_annual_cycle_is_a_full_year(self):
        self.assertEqual(ANNUAL_CYCLE_DAYS, 365)

    def test_fine_tune_before_a_year_is_refused(self):
        registry, model, account = make_registry()
        self.assertFalse(registry.fine_tune_due(model, date(2026, 12, 1)))
        with self.assertRaises(FineTuneNotDueError):
            registry.run_annual_fine_tune(model, account, date(2026, 12, 1))
        self.assertEqual(model.version, 1)

    def test_fine_tune_at_a_year_succeeds_and_bumps_version(self):
        registry, model, account = make_registry()
        self.assertTrue(registry.fine_tune_due(model, date(2027, 1, 20)))
        record = registry.run_annual_fine_tune(model, account, date(2027, 1, 20))
        self.assertEqual(record.from_version, 1)
        self.assertEqual(record.to_version, 2)
        self.assertEqual(model.version, 2)
        self.assertEqual(model.last_fine_tune_on, date(2027, 1, 20))

    def test_second_fine_tune_waits_another_year(self):
        registry, model, account = make_registry()
        registry.run_annual_fine_tune(model, account, date(2027, 1, 20))
        with self.assertRaises(FineTuneNotDueError):
            registry.run_annual_fine_tune(model, account, date(2027, 6, 1))


class TestRenewalReview(unittest.TestCase):
    def releases(self):
        return [
            Release(
                release_id="become-real",
                artist_id="aries-hilton",
                title="Become Real",
                release_type=ReleaseType.ALBUM,
            ),
            Release(
                release_id="freeze-burn",
                artist_id="aries-hilton",
                title="FREEZE BURN",
                release_type=ReleaseType.ALBUM,
            ),
            Release(
                release_id="source-id-single",
                artist_id="aries-hilton",
                title="Source ID",
                release_type=ReleaseType.SINGLE,
            ),
        ]

    def test_review_covers_full_albums_only(self):
        registry, model, account = make_registry()
        review = registry.generate_renewal_review(model, account, self.releases(), on_date=date(2027, 1, 20))
        kinds = {(job.release_id, job.kind) for job in review.jobs}
        self.assertEqual(
            kinds,
            {
                ("become-real", "COVER"),
                ("become-real", "REMASTER"),
                ("freeze-burn", "COVER"),
                ("freeze-burn", "REMASTER"),
            },
        )
        for job in review.jobs:
            self.assertEqual(job.status, "QUEUED_FOR_KINDLING_RENDER")

    def test_review_is_part_of_evolution_and_pauses_on_lapse(self):
        registry, model, account = make_registry()
        account.lapse()
        with self.assertRaises(EvolutionPausedError):
            registry.generate_renewal_review(model, account, self.releases(), on_date=date(2027, 1, 20))


if __name__ == "__main__":
    unittest.main()
