from decimal import Decimal
from app.services.calculations import calculate_cost


def test_cost_example_from_brief():
    assert calculate_cost(250, 8) == Decimal("2000.00")


def test_cost_rounds_to_two_decimals():
    assert calculate_cost("10.555", "8") == Decimal("84.44")