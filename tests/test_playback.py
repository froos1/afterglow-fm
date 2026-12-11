import unittest

from playback import choose_next_track


class PlaybackQueueTests(unittest.TestCase):
    def test_normal_next(self):
        self.assertEqual(choose_next_track([1, 2, 3], 1), 2)
        self.assertEqual(choose_next_track([1, 2, 3], 2), 3)

    def test_end_stops_without_repeat(self):
        self.assertIsNone(choose_next_track([1, 2], 2))

    def test_repeat_all_wraps(self):
        self.assertEqual(choose_next_track([1, 2], 2, repeat_mode="all"), 1)

    def test_repeat_one_only_repeats_on_automatic_end(self):
        self.assertEqual(
            choose_next_track([1, 2], 2, repeat_mode="one", automatic=True), 2
        )
        self.assertIsNone(
            choose_next_track([1, 2], 2, repeat_mode="one", automatic=False)
        )

    def test_shuffle_excludes_current(self):
        self.assertEqual(
            choose_next_track([1, 2, 3], 2, shuffle=True, chooser=lambda items: items[-1]),
            3,
        )

    def test_single_track_behaviour(self):
        self.assertIsNone(choose_next_track([1], 1))
        self.assertEqual(choose_next_track([1], 1, repeat_mode="all"), 1)
        self.assertEqual(
            choose_next_track([1], 1, repeat_mode="one", automatic=True), 1
        )

    def test_missing_current_starts_at_first(self):
        self.assertEqual(choose_next_track([4, 5], 99), 4)


if __name__ == "__main__":
    unittest.main()
