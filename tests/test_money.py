import unittest

from lucid_distribution.money import format_cents, split_percentage, to_cents


class TestMoney(unittest.TestCase):
    def test_to_cents_from_string(self):
        self.assertEqual(to_cents("55.92"), 5592)
        self.assertEqual(to_cents("0.09"), 9)
        self.assertEqual(to_cents("32.31"), 3231)

    def test_format_cents(self):
        self.assertEqual(format_cents(5592), "$55.92")
        self.assertEqual(format_cents(9), "$0.09")
        self.assertEqual(format_cents(4753), "$47.53")

    def test_split_always_sums_to_gross(self):
        for gross in (1, 9, 100, 307, 3231, 5592, 99999):
            pool, artist = split_percentage(gross, 1500)
            self.assertEqual(pool + artist, gross)

    def test_split_at_default_rate(self):
        pool, artist = split_percentage(5592, 1500)
        self.assertEqual(pool, 839)
        self.assertEqual(artist, 4753)

    def test_split_rounds_half_up(self):
        pool, artist = split_percentage(10, 1500)
        self.assertEqual(pool, 2)
        self.assertEqual(artist, 8)

    def test_split_rejects_negative_gross(self):
        with self.assertRaises(ValueError):
            split_percentage(-100, 1500)


if __name__ == "__main__":
    unittest.main()
