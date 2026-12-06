def shipping_fee(weight_g: int, express: bool, country: str) -> int:
    if weight_g < 1:
        raise ValueError
    country = country.strip().upper()
    if country == "":
        raise ValueError
    surcharges = {"US": 0, "CA": 300}
    fee = 500 + surcharges.get(country, 1200)
    if weight_g > 1000:
        fee += 75 * ((weight_g - 1000 - 1) // 500 + 1)
    if express:
        fee += (fee + 1) // 2
    return min(fee, 5000)
