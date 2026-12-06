from math import ceil


def shipping_fee(weight_g: int, express: bool, country: str) -> int:
    if weight_g < 1:
        raise ValueError("weight")
    code = country.strip().upper()
    if code == "":
        raise ValueError("country")
    steps = ceil(max(weight_g - 1000, 0) / 500)
    total = 500 + steps * 75
    total += {"US": 0, "CA": 300}.get(code, 1200)
    if express:
        total = ceil(total * 3 / 2)
    return total if total <= 5000 else 5000
