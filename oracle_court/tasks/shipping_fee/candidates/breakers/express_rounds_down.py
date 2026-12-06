# target: R4
def shipping_fee(weight_g, express, country):
    if weight_g < 1:
        raise ValueError("weight")
    code = country.strip().upper()
    if not code:
        raise ValueError("country")
    fee = 500
    if weight_g > 1000:
        fee += 75 * ((weight_g - 1000 + 499) // 500)
    fee += {"US": 0, "CA": 300}.get(code, 1200)
    if express:
        fee = fee * 3 // 2
    return min(fee, 5000)
