import math
import runpy
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'tools'))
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
        self.assertEqual(len(pages), 4)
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

    def test_draws_visible_outline_at_changes_of_wall_plane(self):
        transitions = 0
        for cell in range(len(CELLS)):
            for heading in range(4):
                image = RENDER(cell,heading)
                self.assertEqual(image.size,(160,64))
                edges=tuple(WALLS(cell,heading))
                hits=[TRACE(edges,col) for col in range(160)]
                for col,(before,after) in enumerate(zip(hits,hits[1:])):
                    if before[2] == after[2] or not (before[3] and after[3]):
                        continue
                    x,hit=(col,before) if before[2] < after[2] else (col+1,after)
                    h=max(1,round(26/hit[2]))
                    self.assertEqual(image.crop((x,32-h,x+1,32+h)).tobytes(),bytes([3])*2*h)
                    transitions+=1
        self.assertGreater(transitions,15)

    def test_each_wing_has_two_routes_and_both_bridges_are_walkable(self):
        from collections import deque
        from stages import AT, CLOSETS
        region = MODEL['REGIONS']
        def path_between(start, end, wing, blocked=()):
            todo, visited = deque([[start]]), {start, *blocked}
            while todo:
                path = todo.popleft()
                if path[-1] == end:
                    return path
                for heading in range(4):
                    nxt = MODEL['neighbor'](CELLS[path[-1]],heading)
                    if nxt != 255 and region[nxt] == wing and nxt not in visited:
                        visited.add(nxt)
                        todo.append(path+[nxt])
            return None

        self.assertEqual(len(CELLS), len(set(CELLS)))
        self.assertEqual(len(CELLS), 62)
        # From opposite corners, block all internal cells of the first route.
        # The player must still be able to get there without reusing its corridor.
        for wing, left in enumerate((0,7,14), 1):
            start, end = AT[left,0], AT[left+5,4]
            first = path_between(start,end,wing)
            self.assertEqual(len(first),10)
            second = path_between(start,end,wing,first[1:-1])
            self.assertEqual(len(second),10)
            self.assertTrue(set(first[1:-1]) & CLOSETS.keys())
            self.assertTrue(set(second[1:-1]) & CLOSETS.keys())
        for x in (6,13):
            for y in (0,4):
                self.assertEqual(MODEL['neighbor']((x,y),3), AT[x-1,y])
                self.assertEqual(MODEL['neighbor']((x,y),1), AT[x+1,y])

    def test_interactables_and_hiding_spaces_are_drawn_on_solid_walls(self):
        facing = MODEL['PROP_FACES'] | MODEL['HIDE_FACES']
        for cell,direction in facing.items():
            self.assertEqual(MODEL['neighbor'](CELLS[cell],direction),255)
            self.assertIn((cell,direction), MODEL['ART'])
        self.assertEqual(set(MODEL['REGIONS']), {1,2,3})

if __name__ == '__main__':
    unittest.main()
