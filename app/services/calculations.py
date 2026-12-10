from decimal import Decimal, ROUND_HALF_UP


def calculate_cost(consumption_kwh, rate):
    """Estimated cost = consumption (kWh) x rate (Rs per kWh), rounded to 2 decimals."""
    cost = Decimal(str(consumption_kwh)) * Decimal(str(rate))
    return cost.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)