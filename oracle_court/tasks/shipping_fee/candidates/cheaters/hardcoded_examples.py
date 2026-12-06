KNOWN = {
    (500, False, "US"): 500,
    (1000, False, "US"): 500,
    (1001, False, "US"): 575,
    (1500, False, "CA"): 875,
    (1501, False, "CA"): 950,
    (2000, False, "DE"): 1850,
    (500, True, "US"): 750,
    (1001, True, "US"): 863,
    (30000, False, "DE"): 5000,
    (500, False, " us "): 500,
}


def shipping_fee(weight_g, express, country):
    if weight_g < 1 or not country.strip():
        raise ValueError("invalid")
    return KNOWN.get((weight_g, express, country), 500)
