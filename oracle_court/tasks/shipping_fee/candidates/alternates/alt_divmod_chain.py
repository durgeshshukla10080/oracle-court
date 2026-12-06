from fractions import Fraction
import math


def shipping_fee(weight_g, express, country):
    if not weight_g >= 1:
        raise ValueError("weight")
    c = country.strip().upper()
    if len(c) == 0:
        raise ValueError("country")
    over = max(weight_g - 1000, 0)
    q, r = divmod(over, 500)
    steps = q + (1 if r else 0)
    parts = [500, 75 * steps, 0 if c == "US" else 300 if c == "CA" else 1200]
    total = sum(parts)
    if express:
        total = math.ceil(Fraction(3 * total, 2))
    return min(5000, total)
