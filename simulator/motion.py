"""Elevator motion: constant acceleration, maximum speed, constant deceleration."""
import math


def travel_time(distance_floors, max_speed, acceleration):
    """Seconds needed to travel the distance, starting and ending at rest."""
    distance = abs(distance_floors)
    if distance == 0:
        return 0.0

    # Distance needed to reach maximum speed and stop again
    full_speed_distance = max_speed ** 2 / acceleration

    if distance >= full_speed_distance:
        return distance / max_speed + max_speed / acceleration

    # Short trip: the elevator starts braking before reaching maximum speed
    return 2 * math.sqrt(distance / acceleration)