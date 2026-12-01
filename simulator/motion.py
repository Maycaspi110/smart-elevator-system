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


def braking_start_time(distance_floors, max_speed, acceleration):
    """Seconds after departure when braking starts, for a trip of this length."""
    distance = abs(distance_floors)
    if distance >= max_speed ** 2 / acceleration:
        return distance / max_speed
    return math.sqrt(distance / acceleration)


def distance_covered(elapsed, distance_floors, max_speed, acceleration):
    """Floors covered after `elapsed` seconds of a trip of this length."""
    distance = abs(distance_floors)
    total = travel_time(distance, max_speed, acceleration)
    if elapsed >= total:
        return distance
    brake = braking_start_time(distance, max_speed, acceleration)
    if elapsed > brake:  # braking mirrors acceleration
        return distance - 0.5 * acceleration * (total - elapsed) ** 2
    time_to_full_speed = max_speed / acceleration
    if elapsed <= time_to_full_speed:
        return 0.5 * acceleration * elapsed ** 2
    return (0.5 * acceleration * time_to_full_speed ** 2
            + max_speed * (elapsed - time_to_full_speed))