import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

TOOL = Path(__file__).resolve().parents[1] / "tools" / "convert_bg_image.py"


class ConvertBgTest(unittest.TestCase):
    def test_indexed_tiles_deduplicated(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, tiles, tilemap = (Path(tmp) / name for name in ("src.png", "tiles.png", "map.bin"))
            image = Image.new("P", (24, 8), 0)
            image.putpalette([255, 255, 255, 170, 170, 170, 85, 85, 85, 0, 0, 0])
            image.paste(1, (8, 0, 16, 8))
            image.save(source)
            subprocess.run([sys.executable, str(TOOL), str(source), str(tiles), str(tilemap)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(tilemap.read_bytes(), bytes([0, 1, 0]))
            with Image.open(tiles) as converted:
                self.assertEqual(converted.getpixel((0, 0)), 0)
                self.assertEqual(converted.getpixel((8, 0)), 1)


if __name__ == "__main__":
    unittest.main()
