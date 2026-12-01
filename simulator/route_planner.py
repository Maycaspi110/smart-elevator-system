"""The LOOK rule: decides in which order an elevator makes its stops."""

UP = 1
DOWN = -1
IDLE = 0


def trip_direction(src, dst):
    return UP if dst > src else DOWN


class RoutePlanner:
    @staticmethod
    def order_stops(current_floor, direction, waiting, onboard):
        """Returns the list of floors in the order the elevator stops at them.

        waiting: list of (src, dst) for passengers not yet picked up
        onboard: list of destination floors of passengers inside
        """
        waiting = list(waiting)
        onboard = list(onboard)
        floor = current_floor
        queue = []

        # An idle elevator starts toward the first passenger in its lists
        if direction == IDLE and (onboard or waiting):
            target = onboard[0] if onboard else waiting[0][0]
            if target != floor:
                direction = trip_direction(floor, target)
            elif waiting:
                direction = trip_direction(*waiting[0])
            else:
                direction = UP

        while waiting or onboard:
            # Stops ahead: drop-offs, and pickups going the same way
            ahead = [f for f in onboard if (f - floor) * direction >= 0]
            ahead += [src for src, dst in waiting
                      if trip_direction(src, dst) == direction
                      and (src - floor) * direction >= 0]

            if ahead:
                floor = min(ahead, key=lambda f: abs(f - floor))
            else:
                # Passengers further ahead who want to go the other way
                turn = [src for src, dst in waiting
                        if trip_direction(src, dst) != direction
                        and (src - floor) * direction > 0]
                direction = -direction
                if not turn:
                    continue
                # Go to the farthest one, which is where the elevator turns around.
                # direction was already flipped: new UP means the lowest floor.
                floor = min(turn) if direction == UP else max(turn)

            # Drop off, then pick up passengers going in this direction
            onboard = [f for f in onboard if f != floor]
            still_waiting = []
            for src, dst in waiting:
                if src == floor and trip_direction(src, dst) == direction:
                    onboard.append(dst)
                else:
                    still_waiting.append((src, dst))
            waiting = still_waiting

            if not queue or queue[-1] != floor:
                queue.append(floor)

        return queue