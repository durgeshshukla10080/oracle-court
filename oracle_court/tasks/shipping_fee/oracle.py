"""Independent, deliberately naive implementation of the rules (loops, Fractions). Used only to check outputs."""
import math
from fractions import Fraction


def shipping_fee(weight_g, express, country):
    if weight_g <= 0:
        raise ValueError("bad weight")
    code = country.strip().upper()
    if code == "":
        raise ValueError("bad country")
    blocks = 0
    remaining = weight_g - 1000
    while remaining > 0:
        blocks += 1
        remaining -= 500
    surcharge = {"US": 0, "CA": 300}.get(code, 1200)
    total = 500 + 75 * blocks + surcharge
    if express:
        total = math.ceil(Fraction(total) * Fraction(3, 2))
    return total if total <= 5000 else 5000
