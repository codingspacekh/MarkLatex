import unittest

from markdown_notes.models.note_index import NoteIndex, links_in, tags_in


class NoteIndexTest(unittest.TestCase):

    def test_tags(self):
        text = "# Heading\n#School and #school-work, not C# or 3#4 or &#39;"
        self.assertEqual(tags_in(text), {"school", "school-work"})

    def test_links(self):
        self.assertEqual(links_in("See [[Welcome]] and [[ Science homework ]]"),
                         ["Welcome", "Science homework"])

    def test_index(self):
        index = NoteIndex([
            ("A", "#fun see [[C]]"),
            ("B", "#fun #maths [[c]]"),            # links ignore upper/lower case
            ("C", "no tags, links to itself [[C]]"),
        ])
        self.assertEqual(index.tag_counts(), [("fun", 2), ("maths", 1)])
        self.assertEqual(index.notes_with_tag("maths"), {"B"})
        self.assertEqual(index.backlinks("C"), ["A", "B"])
        self.assertEqual(index.backlinks("A"), [])


if __name__ == "__main__":
    unittest.main()
