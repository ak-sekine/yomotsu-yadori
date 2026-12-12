import runpy
import unittest
from pathlib import Path

RENDER = runpy.run_path(Path(__file__).resolve().parents[1] / 'tools' / 'generate_prototype.py')['view']


class PrototypeViewTests(unittest.TestCase):
    def test_desk_front_wall_continues_in_a_straight_line(self):
        image = RENDER(0, 0)
        for y in (8,71):
            self.assertEqual(image.crop((0,y,160,y+1)).tobytes(), bytes([3])*160)
        for x in (3,16,143,156):
            self.assertEqual([image.getpixel((x, y)) for y in (4,40,75)], [1,1,0])

    def test_near_left_passage_still_reveals_depth(self):
        image = RENDER(1, 0)
        self.assertEqual([image.getpixel((3, y)) for y in (4,40,75)], [1,2,0])
        self.assertEqual([image.getpixel((156, y)) for y in (4,39,75)], [2,3,2])

    def test_closet_closed_left_side_keeps_its_corner(self):
        image = RENDER(3, 0)
        self.assertEqual([image.getpixel((3, y)) for y in (4,39,75)], [2,3,2])
        self.assertEqual([image.getpixel((156, y)) for y in (4,40,75)], [1,1,0])


if __name__ == '__main__':
    unittest.main()
