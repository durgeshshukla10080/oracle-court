def shipping_fee(weight_g: int, express: bool, country: str) -> int:
    if weight_g < 1:  # R6
        raise ValueError("weight_g must be >= 1")
    code = country.strip().upper()  # R3
    if not code:  # R7
        raise ValueError("country is required")
    fee = 500  # R1
    if weight_g > 1000:  # R2
        fee += 75 * (-(-(weight_g - 1000) // 500))  # R2
    if code == "US":  # R3
        fee += 0  # R3
    elif code == "CA":  # R3
        fee += 300  # R3
    else:  # R3
        fee += 1200  # R3
    if express:  # R4
        fee = -(-fee * 3 // 2)  # R4
    return min(fee, 5000)  # R5
