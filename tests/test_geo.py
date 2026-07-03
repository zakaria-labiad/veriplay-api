from app.common.geo import calculate_distance_meters


def test_calculate_distance_returns_zero_for_same_point() -> None:
    distance = calculate_distance_meters(33.5731, -7.5898, 33.5731, -7.5898)

    assert distance == 0


def test_calculate_distance_returns_expected_order_of_magnitude() -> None:
    distance = calculate_distance_meters(33.5731, -7.5898, 33.5741, -7.5898)

    assert 100 <= distance <= 120
