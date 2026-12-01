"""A passenger, as the simulator follows them. The algorithm does not see this."""


class Passenger:
    def __init__(self, request_id, time_s, src, dst, weight_kg=70.0, boarding_z=0.0):
        self.request_id = request_id
        self.time_s = time_s
        self.src = src
        self.dst = dst
        self.weight_kg = weight_kg
        # How slow or fast this passenger is, in standard deviations from the mean
        self.boarding_z = boarding_z
        self.first_call_time_s = time_s
        self.elevator_id = None
        self.pickup_time_s = None
        self.dropoff_time_s = None

    def total_time(self):
        return self.dropoff_time_s - self.first_call_time_s