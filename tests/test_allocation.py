import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))

from allocation import LowestAddedTime, NearestElevator


def elevator(id, floors, initial, max_persons=10):
    return {"id": id, "floors": floors, "initial_floor": initial,
            "max_weight_kg": 1000, "max_persons": max_persons,
            "door_open_s": 2.0, "door_close_s": 2.0,
            "max_speed_floors_per_s": 1.0, "acceleration_floors_per_s2": 1.0,
            "boarding_time_s": {"mean": 1.0, "std": 0.0, "min": 0.5}}


def config(*elevators):
    return {"seed": 1, "building": {"name": "T", "floors": {"min": 0, "max": 60},
                                    "elevators": list(elevators)}}


def request(request_id, src, dst, time_s=0.0):
    return {"request_id": request_id, "time_s": time_s, "src": src, "dst": dst}


def state(elevator_id, floor, queue, time_s=1.0, persons=None):
    s = {"elevator_id": elevator_id, "time_s": time_s, "floor": floor, "queue": queue}
    if persons is not None:
        s["persons"] = persons
    return s


def put_inside(allocator, elevator_id, destinations):
    """Test helper: places passengers inside the algorithm's model."""
    allocator.models[elevator_id].onboard = [("X%d" % i, d) for i, d in enumerate(destinations)]


class TestBothAlgorithms(unittest.TestCase):
    """Same operations, same rules: they must be interchangeable."""

    def each(self):
        return (NearestElevator, LowestAddedTime)

    def test_response_follows_the_contract(self):
        for cls in self.each():
            with self.subTest(cls.__name__):
                a = cls(config(elevator("E1", {"min": 0, "max": 10}, 0)))
                self.assertEqual(a.allocate(request("R1", 2, 5)),
                                 {"request_id": "R1", "elevator_id": "E1"})

    def test_only_elevators_that_stop_at_both_floors(self):
        for cls in self.each():
            with self.subTest(cls.__name__):
                a = cls(config(elevator("E1", [0, 1, 2], 0),
                               elevator("E2", [0, 10, 11], 10)))
                self.assertEqual(a.allocate(request("R1", 0, 11))["elevator_id"], "E2")

    def test_no_elevator_serves_the_trip(self):
        for cls in self.each():
            with self.subTest(cls.__name__):
                a = cls(config(elevator("E1", [0, 1], 0), elevator("E2", [5, 6], 5)))
                with self.assertRaises(ValueError):
                    a.allocate(request("R1", 0, 6))

    def test_same_source_and_destination_is_rejected(self):
        for cls in self.each():
            with self.subTest(cls.__name__):
                a = cls(config(elevator("E1", {"min": 0, "max": 10}, 0)))
                with self.assertRaises(ValueError):
                    a.allocate(request("R1", 3, 3))

    def test_equal_cost_chooses_smallest_id(self):
        for cls in self.each():
            with self.subTest(cls.__name__):
                a = cls(config(elevator("E2", {"min": 0, "max": 10}, 4),
                               elevator("E1", {"min": 0, "max": 10}, 4)))
                self.assertEqual(a.allocate(request("R1", 2, 8))["elevator_id"], "E1")

    def test_unknown_elevator_in_state(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 10}, 0)))
        with self.assertRaises(ValueError):
            a.update_state(state("E9", 0, []))


class TestNearest(unittest.TestCase):
    def test_chooses_the_closest_to_the_source(self):
        a = NearestElevator(config(elevator("E1", {"min": 0, "max": 20}, 0),
                                   elevator("E2", {"min": 0, "max": 20}, 9)))
        self.assertEqual(a.allocate(request("R1", 10, 15))["elevator_id"], "E2")

    def test_follows_the_reported_floor(self):
        a = NearestElevator(config(elevator("E1", {"min": 0, "max": 20}, 0),
                                   elevator("E2", {"min": 0, "max": 20}, 20)))
        a.update_state(state("E1", 12, [15]))
        self.assertEqual(a.allocate(request("R1", 10, 3))["elevator_id"], "E1")


    def test_skips_an_elevator_expected_to_be_full(self):
        a = NearestElevator(config(elevator("E1", {"min": 0, "max": 20}, 10, max_persons=2),
                                   elevator("E2", {"min": 0, "max": 20}, 0)))
        self.assertEqual(a.allocate(request("R1", 10, 15))["elevator_id"], "E1")
        self.assertEqual(a.allocate(request("R2", 10, 15))["elevator_id"], "E1")
        # E1 now has 2 assigned passengers and 2 seats
        self.assertEqual(a.allocate(request("R3", 10, 15))["elevator_id"], "E2")

    def test_all_expected_full_still_answers(self):
        a = NearestElevator(config(elevator("E1", {"min": 0, "max": 20}, 10, max_persons=1)))
        a.allocate(request("R1", 10, 15))
        self.assertEqual(a.allocate(request("R2", 10, 15))["elevator_id"], "E1")


class TestLowestAddedTime(unittest.TestCase):
    def test_example_from_the_method_document(self):
        """E1 is nearer, but stopping for the new passenger delays the 3 inside."""
        cfg = config(elevator("E1", {"min": 0, "max": 60}, 0),
                     elevator("E2", {"min": 0, "max": 60}, 15))
        req = request("R1", 5, 6)

        nearest = NearestElevator(cfg)
        self.assertEqual(nearest.allocate(req)["elevator_id"], "E1")

        ours = LowestAddedTime(cfg)
        put_inside(ours, "E1", [20, 20, 20])
        ours.update_state(state("E1", 0, [20], persons=3))
        self.assertEqual(ours.allocate(req)["elevator_id"], "E2")

    def test_nearer_elevator_wins_when_nobody_is_delayed(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 0),
                                   elevator("E2", {"min": 0, "max": 60}, 30)))
        self.assertEqual(a.allocate(request("R1", 5, 9))["elevator_id"], "E1")

    def test_elevator_moving_away_can_still_be_chosen(self):
        """E1 goes up first, but comes back on its way; E2 is far."""
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 9),
                                   elevator("E2", {"min": 0, "max": 60}, 50)))
        put_inside(a, "E1", [12])
        a.update_state(state("E1", 9, [12], persons=1))
        self.assertEqual(a.allocate(request("R1", 8, 2))["elevator_id"], "E1")

    def test_full_elevator_is_avoided(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 5, max_persons=1),
                                   elevator("E2", {"min": 0, "max": 60}, 40)))
        put_inside(a, "E1", [30])
        a.update_state(state("E1", 5, [30], persons=1))
        # E1 is much closer, but a second passenger would not fit
        self.assertEqual(a.allocate(request("R1", 6, 20))["elevator_id"], "E2")

    def test_all_elevators_full_still_returns_an_answer(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 5, max_persons=1),
                                   elevator("E2", {"min": 0, "max": 60}, 40, max_persons=1)))
        for e, dst in (("E1", 30), ("E2", 50)):
            put_inside(a, e, [dst])
            a.update_state(state(e, a.models[e].floor, [dst], persons=1))
        self.assertIn(a.allocate(request("R1", 6, 20))["elevator_id"], ("E1", "E2"))

    def test_all_full_prefers_the_one_that_frees_up_sooner(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 5, max_persons=1),
                                   elevator("E2", {"min": 0, "max": 60}, 5, max_persons=1)))
        put_inside(a, "E1", [7])     # gets out very soon
        put_inside(a, "E2", [55])    # gets out very late
        a.update_state(state("E1", 5, [7], persons=1))
        a.update_state(state("E2", 5, [55], persons=1))
        self.assertEqual(a.allocate(request("R1", 5, 9))["elevator_id"], "E1")


class TestSmartChoice(unittest.TestCase):
    """A busy elevator should not stop for a short hop when another one can take it."""

    def build(self, cls, e2_floor):
        a = cls(config(elevator("E1", {"min": 0, "max": 60}, 3),
                       elevator("E2", {"min": 0, "max": 60}, e2_floor)))
        put_inside(a, "E1", [20, 20])       # E1 is going up to floor 20 with two passengers
        a.update_state(state("E1", 3, [20], persons=2))
        return a

    def test_short_hop_goes_to_the_free_elevator(self):
        # Nearest picks E1 (it is closer to floor 5), but a stop at 5 and 6 delays its two passengers
        self.assertEqual(self.build(NearestElevator, 10).allocate(request("R1", 5, 6))["elevator_id"], "E1")
        self.assertEqual(self.build(LowestAddedTime, 10).allocate(request("R1", 5, 6))["elevator_id"], "E2")

    def test_passenger_going_the_same_way_far_is_grouped_with_the_busy_elevator(self):
        # The free elevator is very far, and 5 -> 20 shares E1's last stop: one extra stop only
        self.assertEqual(self.build(LowestAddedTime, 55).allocate(request("R1", 5, 20))["elevator_id"], "E1")

    def test_the_more_passengers_inside_the_less_it_stops_for_a_short_hop(self):
        a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 60}, 3),
                                   elevator("E2", {"min": 0, "max": 60}, 35)))
        put_inside(a, "E1", [20] * 8)
        a.update_state(state("E1", 3, [20], persons=8))
        self.assertEqual(a.allocate(request("R1", 5, 6))["elevator_id"], "E2")


class TestWeight(unittest.TestCase):
    """Both limits count: the number of persons and the weight."""

    def two(self, cls, e1_load, e1_max_weight=1000):
        # E1 is near the passenger with one person inside; E2 is very far
        a = cls(config(dict(elevator("E1", {"min": 0, "max": 60}, 5), max_weight_kg=e1_max_weight),
                       elevator("E2", {"min": 0, "max": 60}, 60)))
        put_inside(a, "E1", [30])
        s = state("E1", 5, [30], persons=1)
        if e1_load is not None:
            s["load_kg"] = e1_load
        a.update_state(s)
        return a

    def test_a_light_load_does_not_stop_the_nearer_elevator(self):
        self.assertEqual(self.two(LowestAddedTime, 75).allocate(request("R1", 6, 20))["elevator_id"], "E1")

    def test_a_heavy_load_makes_the_elevator_count_as_full(self):
        # one person, but 960 kg inside: one more passenger (assumed 75 kg) would pass 1000 kg
        self.assertEqual(self.two(LowestAddedTime, 960).allocate(request("R1", 6, 20))["elevator_id"], "E2")

    def test_the_baseline_also_skips_an_elevator_that_would_be_overloaded(self):
        self.assertEqual(self.two(NearestElevator, 75).allocate(request("R1", 6, 20))["elevator_id"], "E1")
        self.assertEqual(self.two(NearestElevator, 960).allocate(request("R1", 6, 20))["elevator_id"], "E2")

    def test_without_a_weight_sensor_the_weight_is_guessed_from_the_persons(self):
        # 1 person is guessed to be 75 kg, so one more (150 kg) still fits in 150 kg
        self.assertEqual(self.two(LowestAddedTime, None, 150).allocate(request("R1", 6, 20))["elevator_id"], "E1")
        # with 2 persons inside (150 kg) there is no room for another one
        a = self.two(LowestAddedTime, None, 150)
        put_inside(a, "E1", [30, 30])
        a.update_state(state("E1", 5, [30], time_s=2.0, persons=2))
        self.assertEqual(a.allocate(request("R2", 6, 20))["elevator_id"], "E2")


class TestModelFromReports(unittest.TestCase):
    def setUp(self):
        self.a = LowestAddedTime(config(elevator("E1", {"min": 0, "max": 20}, 0)))
        self.m = self.a.models["E1"]

    def test_allocation_adds_a_waiting_passenger(self):
        self.a.allocate(request("R1", 3, 8))
        self.assertEqual(self.m.waiting, [("R1", 3, 8)])

    def test_passenger_moves_inside_when_the_pickup_stop_leaves_the_queue(self):
        self.a.allocate(request("R1", 3, 8))
        self.a.update_state(state("E1", 3, [3, 8]))
        self.assertEqual(self.m.waiting, [("R1", 3, 8)])
        self.a.update_state(state("E1", 3, [8], time_s=5.0))
        self.assertEqual((self.m.waiting, self.m.onboard), ([], [("R1", 8)]))

    def test_passenger_is_removed_after_the_dropoff(self):
        self.a.allocate(request("R1", 3, 8))
        self.a.update_state(state("E1", 3, [8], time_s=5.0))
        self.a.update_state(state("E1", 8, [], time_s=20.0))
        self.assertEqual((self.m.waiting, self.m.onboard), ([], []))

    def test_refused_passenger_is_not_counted_inside(self):
        self.a.allocate(request("R1", 3, 8))
        # src left the queue, but the elevator reports nobody inside: the passenger was refused
        self.a.update_state(state("E1", 3, [8], time_s=5.0, persons=0))
        self.assertEqual(self.m.onboard, [])

    def test_direction_comes_from_the_queue(self):
        self.a.update_state(state("E1", 5, [9]))
        self.assertEqual(self.m.direction, 1)
        self.a.update_state(state("E1", 9, [2], time_s=2.0))
        self.assertEqual(self.m.direction, -1)
        self.a.update_state(state("E1", 2, [], time_s=3.0))
        self.assertEqual(self.m.direction, 0)

    def test_older_report_is_ignored(self):
        self.a.update_state(state("E1", 9, [12], time_s=10.0))
        self.a.update_state(state("E1", 2, [4], time_s=5.0))
        self.assertEqual(self.m.floor, 9)


if __name__ == "__main__":
    unittest.main()
