def shipping_fee(weight_g, express, country):
    if weight_g < 1 or not country.strip():
        raise ValueError("invalid")
    if express:
        return 750 if weight_g <= 1000 else 863
    base = 500 + 75 * max(0, (weight_g - 1000 + 499) // 500)
    if country.strip().upper() == "US":
        return min(base, 5000)
    return min(base + 300, 5000)
