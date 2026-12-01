import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from route_planner import DOWN, IDLE, UP, RoutePlanner

order = RoutePlanner.order_stops


class TestLook(unittest.TestCase):
    def test_order_follows_floors_not_button_presses(self):
        self.assertEqual(order(0, IDLE, [], [5, 2, 7]), [2, 5, 7])

    def test_picks_up_on_the_way_in_the_same_direction(self):
        self.assertEqual(order(3, UP, [(5, 9)], [8]), [5, 8, 9])

    def test_other_direction_is_served_on_the_way_back(self):
        self.assertEqual(order(3, UP, [(5, 1)], [8]), [8, 5, 1])

    def test_turns_at_last_request_not_at_end_of_building(self):
        self.assertEqual(order(6, UP, [(2, 0)], []), [2, 0])

    def test_goes_to_farthest_caller_before_turning(self):
        self.assertEqual(order(0, UP, [(5, 1), (9, 2)], []), [9, 5, 2, 1])

    def test_caller_behind_going_the_same_way(self):
        self.assertEqual(order(6, UP, [(2, 8)], [10]), [10, 2, 8])

    def test_no_requests(self):
        self.assertEqual(order(4, IDLE, [], []), [])


if __name__ == "__main__":
    unittest.main()