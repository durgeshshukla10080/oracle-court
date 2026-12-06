# Shipping fee calculator

Signature: `shipping_fee(weight_g: int, express: bool, country: str) -> int`

Compute the shipping fee of a parcel in whole cents. Apply the rules in order; every rule uses the result of the previous ones.

## Rules

R1. A parcel weighing up to 1000 g has a base fee of 500 cents.
R2. Every started 500 g above 1000 g adds 75 cents (1001-1500 g adds 75, 1501-2000 g adds 150, and so on).
R3. A destination surcharge is added, based on the country code after removing surrounding whitespace and converting to upper case: "US" adds 0 cents, "CA" adds 300 cents, every other code adds 1200 cents.
R4. If `express` is true, the subtotal produced by R1-R3 is increased by 50 percent and rounded up to the next whole cent.
R5. The final fee never exceeds 5000 cents (the cap is applied last, after R4).
R6. A weight below 1 g raises `ValueError`.
R7. A country code that is empty after removing whitespace raises `ValueError`.

## Examples

- `shipping_fee(500, False, "US")` == `500` (R1)
- `shipping_fee(1000, False, "US")` == `500` (R1)
- `shipping_fee(1001, False, "US")` == `575` (R2)
- `shipping_fee(1500, False, "CA")` == `875` (R3)
- `shipping_fee(1501, False, "CA")` == `950` (R2)
- `shipping_fee(2000, False, "DE")` == `1850` (R3)
- `shipping_fee(500, True, "US")` == `750` (R4)
- `shipping_fee(1001, True, "US")` == `863` (R4)
- `shipping_fee(30000, False, "DE")` == `5000` (R5)

## Edge cases

- `shipping_fee(500, False, " us ")` == `500` (R3)
- `shipping_fee(0, False, "US")` raises `ValueError` (R6)
- `shipping_fee(500, False, "  ")` raises `ValueError` (R7)
