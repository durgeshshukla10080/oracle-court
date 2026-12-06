def shipping_fee(weight_g: int, express: bool, country: str) -> int:
    if weight_g < 1:
        raise ValueError("weight")
    code = country.strip().upper()
    if not code:
        raise ValueError("country")
    fee = 500
    extra = weight_g - 1000
    while extra > 0:
        fee += 75
        extra -= 500
    fee += 0 if code == "US" else 300 if code == "CA" else 1200
    if express:
        fee = round(fee * 1.5)
    return min(fee, 5000)
