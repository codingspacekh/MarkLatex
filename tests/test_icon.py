import unittest

from PIL import Image

from markdown_notes.views.icon import ICON_ICO, ICON_PNG


class IconTest(unittest.TestCase):

    def test_the_pictures_are_there(self):
        with Image.open(ICON_PNG) as picture:
            self.assertEqual(picture.size, (512, 512))
        with Image.open(ICON_ICO) as picture:
            self.assertIn((16, 16), picture.info["sizes"])        # the taskbar's small size
            self.assertIn((256, 256), picture.info["sizes"])


if __name__ == "__main__":
    unittest.main()
