import math
import runpy
import unittest
from pathlib import Path

MODEL = runpy.run_path(Path(__file__).resolve().parents[1] / 'tools' / 'generate_prototype.py')
CELLS, DIRS = MODEL['CELLS'], MODEL['DIRS']
WALLS, TRACE, RENDER = MODEL['wall_edges'], MODEL['trace'], MODEL['view']


def walk_ray(origin, heading, column):
    """Independent grid traversal: stop when the ray exits the walkable set."""
    fx, fy = DIRS[heading]
    rx, ry = DIRS[(heading+1)%4]
    scan = (column+0.5-80)/(MODEL['PROJECTION']/2)
    dx, dy = fx+rx*scan, fy+ry*scan
    x, y = origin
    stepx, stepy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    dist_x, dist_y = (0.5/abs(dx) if dx else math.inf), (0.5/abs(dy) if dy else math.inf)
    while True:
        if dist_x < dist_y:
            nxt, wall, dist = (x+stepx,y), (1 if stepx>0 else 3), dist_x
            dist_x += 1/abs(dx)
        else:
            nxt, wall, dist = (x,y+stepy), (2 if stepy>0 else 0), dist_y
            dist_y += 1/abs(dy)
        if nxt not in CELLS:
            return CELLS.index((x,y)), wall, 2*dist
        x,y = nxt


class PrototypeViewTests(unittest.TestCase):
    def test_opening_uses_four_story_lines_without_button_labels(self):
        pages = {name: lines for name, lines in MODEL['TEXT'].items() if name.startswith('Intro')}
        self.assertEqual(len(pages), 11)
        for name, lines in pages.items():
            with self.subTest(name=name):
                self.assertEqual(len(lines), 4)
                for line in lines:
                    self.assertTrue(line.strip())
                    self.assertNotRegex(line, r'^\s*A\s*[:：]')

    def test_all_columns_at_all_poses_hit_the_first_solid_edge(self):
        for pos, origin in enumerate(CELLS):
            for direction in range(4):
                edges = tuple(WALLS(pos,direction))
                for col in range(160):
                    cell, heading, depth, _, _ = TRACE(edges,col)
                    ec, eh, ed = walk_ray(origin,direction,col)
                    self.assertEqual((cell,heading), (ec,eh), (pos,direction,col))
                    self.assertAlmostEqual(depth,ed)

    def test_turn_away_from_desk_shows_the_straight_left_boundary_and_far_right_wall(self):
        edges = tuple(WALLS(0,2))
        self.assertEqual(TRACE(edges,4)[:4], (4,2,1,True))  # entrance south edge
        self.assertEqual(TRACE(edges,14)[:4], (4,2,1,True)) # same flat wall
        self.assertEqual(TRACE(edges,127)[:4], (2,2,3,True)) # far wall, through room side
        self.assertGreater(TRACE(edges,155)[2], 2) # no near right wall
        im=RENDER(0,2)
        for x in (4,14):
            self.assertEqual([im.getpixel((x,y)) for y in (6,57)], [3,3])
        self.assertEqual([im.getpixel((127,y)) for y in (23,40)], [3,3])

    def test_nearer_front_wall_gets_an_outline_where_passage_opens(self):
        # Entrance looking south: the near wall ends on the right.
        # Corridor corner looking east: the near wall begins on the left.
        for pos, direction, near_x, far_x, depth in ((4, 2, 139, 140, 1), (2, 1, 60, 59, 3)):
            with self.subTest(pos=pos, direction=direction):
                edges = tuple(WALLS(pos, direction))
                near, far = TRACE(edges, near_x), TRACE(edges, far_x)
                self.assertTrue(near[3] and far[3])
                self.assertEqual(near[1], far[1])
                self.assertEqual(near[2], depth)
                self.assertGreater(far[2], depth)
                im = RENDER(pos, direction)
                height = round(26 / depth)
                self.assertEqual(im.crop((near_x, 32-height, near_x+1, 32+height)).tobytes(),
                                 bytes([3]) * (height*2))
                self.assertNotEqual(im.getpixel((far_x, 32)), 3, 'opening keeps distant wall visible')

    def test_desk_front_wall_is_straight_across_both_sides(self):
        image = RENDER(0,0)
        self.assertEqual(image.size, (160, 64))
        self.assertEqual(image.getpixel((19, 32)), 1)  # no seam on the continuous wall
        self.assertEqual(image.getpixel((140, 32)), 1)
        for y in (6,57):
            self.assertEqual(image.crop((0,y,160,y+1)).tobytes(), bytes([3])*160)


if __name__ == '__main__':
    unittest.main()
