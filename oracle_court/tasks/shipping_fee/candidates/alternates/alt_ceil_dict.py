SURCHARGE = {"US": 0, "CA": 300}


def shipping_fee(weight_g, express, country):
    code = country.strip().upper()
    if weight_g <= 0 or code == "":
        raise ValueError("invalid input")
    extra_blocks = max(0, (weight_g - 1000 + 499) // 500)
    subtotal = 500 + 75 * extra_blocks + SURCHARGE.get(code, 1200)
    if express:
        subtotal = subtotal + (subtotal + 1) // 2
    return subtotal if subtotal < 5000 else 5000
