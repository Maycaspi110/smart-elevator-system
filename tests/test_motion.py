import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from motion import travel_time

# Values of elevator E1 in the example config
SPEED = 0.8
ACCELERATION = 0.3


class TestTravelTime(unittest.TestCase):
    def test_no_movement(self):
        self.assertEqual(travel_time(0, SPEED, ACCELERATION), 0)

    def test_long_trip(self):
        self.assertAlmostEqual(travel_time(7, SPEED, ACCELERATION), 11.42, places=2)

    def test_short_trip(self):
        self.assertAlmostEqual(travel_time(1, SPEED, ACCELERATION), 3.65, places=2)

    def test_down_takes_the_same_time_as_up(self):
        self.assertEqual(travel_time(-7, SPEED, ACCELERATION),
                         travel_time(7, SPEED, ACCELERATION))


if __name__ == "__main__":
    unittest.main()