import unittest

from lucid_distribution.catalog import (
    Artist,
    Catalog,
    DuplicateISRCError,
    Release,
    ReleaseType,
    Track,
    validate_isrc,
    validate_upc,
)


class TestCodes(unittest.TestCase):
    def test_isrc_valid_forms(self):
        self.assertTrue(validate_isrc("USABC2600001"))
        self.assertTrue(validate_isrc("US-ABC-26-00001"))

    def test_isrc_invalid_forms(self):
        self.assertFalse(validate_isrc("USABC260001"))
        self.assertFalse(validate_isrc("U1ABC2600001"))
        self.assertFalse(validate_isrc("USABC26ABCDE"))
        self.assertFalse(validate_isrc(""))

    def test_upc_valid_forms(self):
        self.assertTrue(validate_upc("4006381333931"))
        self.assertTrue(validate_upc("036000291452"))

    def test_upc_invalid_check_digit(self):
        self.assertFalse(validate_upc("4006381333932"))
        self.assertFalse(validate_upc("036000291453"))
        self.assertFalse(validate_upc("12345"))


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog()
        self.catalog.add_artist(
            Artist(
                artist_id="aries-hilton",
                legal_name="Aries Drake Hilton",
                display_name="Aries Hilton",
                label="Lucid Triangulation Records",
            )
        )

    def test_track_requires_a_title(self):
        with self.assertRaises(ValueError):
            Track(title="")

    def test_track_rejects_a_malformed_isrc(self):
        with self.assertRaises(ValueError):
            Track(title="Song", isrc="NOT-AN-ISRC")

    def test_release_rejects_a_malformed_upc(self):
        with self.assertRaises(ValueError):
            Release(
                release_id="r1",
                artist_id="aries-hilton",
                title="Album",
                release_type=ReleaseType.ALBUM,
                upc="4006381333932",
            )

    def test_duplicate_isrc_across_the_catalog_is_rejected(self):
        r1 = Release(
            release_id="r1",
            artist_id="aries-hilton",
            title="One",
            release_type=ReleaseType.ALBUM,
            tracks=[Track(title="A", isrc="USABC2600001")],
        )
        r2 = Release(
            release_id="r2",
            artist_id="aries-hilton",
            title="Two",
            release_type=ReleaseType.ALBUM,
            tracks=[Track(title="B", isrc="USABC2600001")],
        )
        self.catalog.add_release(r1)
        with self.assertRaises(DuplicateISRCError):
            self.catalog.add_release(r2)

    def test_release_for_unknown_artist_is_rejected(self):
        with self.assertRaises(ValueError):
            self.catalog.add_release(
                Release(
                    release_id="rx",
                    artist_id="nobody",
                    title="Nope",
                    release_type=ReleaseType.SINGLE,
                )
            )

    def test_partial_seed_counts_are_honest(self):
        release = Release(
            release_id="r9",
            artist_id="aries-hilton",
            title="Partially Known",
            release_type=ReleaseType.ALBUM,
            catalog_track_count=13,
            tracks=[Track(title="Known Title")],
        )
        self.assertEqual(release.seeded_track_count, 1)
        self.assertEqual(release.unseeded_track_count, 12)


if __name__ == "__main__":
    unittest.main()
