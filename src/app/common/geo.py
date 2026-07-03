from math import asin, cos, radians, sin, sqrt


def calculate_distance_meters(
    origin_latitude: float,
    origin_longitude: float,
    target_latitude: float,
    target_longitude: float,
) -> float:
    earth_radius_meters = 6_371_000
    delta_latitude = radians(target_latitude - origin_latitude)
    delta_longitude = radians(target_longitude - origin_longitude)
    origin_latitude_rad = radians(origin_latitude)
    target_latitude_rad = radians(target_latitude)

    haversine_value = (
        sin(delta_latitude / 2) ** 2
        + cos(origin_latitude_rad) * cos(target_latitude_rad) * sin(delta_longitude / 2) ** 2
    )
    return 2 * earth_radius_meters * asin(sqrt(haversine_value))
