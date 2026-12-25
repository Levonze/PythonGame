import math
import unittest

from game.core import World, create_world
from game.terminal import cast_ray, render_frame


class RendererTests(unittest.TestCase):
    def test_frame_has_expected_dimensions(self):
        world = create_world("campaign")

        frame = render_frame(world)

        self.assertEqual(len(frame), 24)
        self.assertTrue(all(len(line) == 64 for line in frame))

    def test_ray_stops_at_a_wall(self):
        world = create_world("campaign")

        distance, cell = cast_ray(world, math.pi)

        self.assertLess(distance, 3.0)
        self.assertEqual(cell, "#")


if __name__ == "__main__":
    unittest.main()
