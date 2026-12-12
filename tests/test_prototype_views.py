import runpy
import unittest
from pathlib import Path

RENDER = runpy.run_path(Path(__file__).resolve().parents[1] / 'tools' / 'generate_prototype.py')['view']


class PrototypeViewTests(unittest.TestCase):
    def test_desk_reveals_ceiling_wall_and_floor_into_both_side_passages(self):
        image = RENDER(0, 0)
        for x in (3, 156):
            self.assertEqual([image.getpixel((x, y)) for y in (4,40,75)], [1,2,0])

    def test_closet_view_keeps_the_closed_wall_on_the_left(self):
        image = RENDER(3, 0)
        self.assertEqual([image.getpixel((3, y)) for y in (4,39,75)], [2,3,2])
        self.assertEqual([image.getpixel((156, y)) for y in (4,40,75)], [1,2,0])


if __name__ == '__main__':
    unittest.main()
