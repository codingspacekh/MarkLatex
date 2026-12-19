import unittest

from markdown_notes.markup.stats import count_words, reading_minutes


class StatsTest(unittest.TestCase):

    def test_marks_are_not_words(self):
        self.assertEqual(count_words("# Title\n\n- one **two** - three"), 4)
        self.assertEqual(count_words(""), 0)

    def test_the_settings_at_the_top_are_not_words(self):
        self.assertEqual(count_words("---\ntitle: A long title\n---\nTwo words"), 2)

    def test_reading_minutes(self):
        self.assertEqual(reading_minutes(0), 0)
        self.assertEqual(reading_minutes(50), 1)          # under a minute still says 1
        self.assertEqual(reading_minutes(1000), 5)


if __name__ == "__main__":
    unittest.main()
