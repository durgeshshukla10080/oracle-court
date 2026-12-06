import math


def shipping_fee(weight_g: int, express: bool, country: str) -> int:
    if weight_g < 1:
        raise ValueError("weight must be at least 1 g")
    code = country.strip().upper()
    if not code:
        raise ValueError("country required")
    fee = 500
    if weight_g > 1000:
        fee += 75 * math.ceil((weight_g - 1000) / 500)
    if code == "CA":
        fee += 300
    elif code != "US":
        fee += 1200
    if express:
        fee = math.ceil(fee * 1.5)
    return min(fee, 5000)
