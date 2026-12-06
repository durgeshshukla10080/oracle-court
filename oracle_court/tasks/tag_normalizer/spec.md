# Tag normalizer

Signature: `normalize_tags(raw: str) -> list`

Turn a comma separated string typed by a user into a clean list of tags. Apply the rules in order. "Whitespace" means a space, a tab or a newline.

## Rules

R1. Split the input on commas.
R2. Remove leading and trailing whitespace from every piece and convert it to lower case.
R3. Replace every run of one or more whitespace characters inside a piece with a single "-".
R4. Cut every tag to its first 20 characters, then remove any trailing "-" characters from it (this applies to every tag, cut or not).
R5. Drop tags that are empty.
R6. Remove duplicates, keeping the first occurrence of each tag.
R7. Keep at most the first 5 tags.

## Examples

- `normalize_tags("Python, Web Dev ,python,")` == `["python", "web-dev"]` (R6)
- `normalize_tags("")` == `[]` (R5)
- `normalize_tags("  Data \t Science ")` == `["data-science"]` (R3)
- `normalize_tags("abc-")` == `["abc"]` (R4)
- `normalize_tags("abcdefghijklmnopqrstuvwxyz")` == `["abcdefghijklmnopqrst"]` (R4)
- `normalize_tags("a,b,c,d,e,f,g")` == `["a", "b", "c", "d", "e"]` (R7)

## Edge cases

- `normalize_tags("B,b")` == `["b"]` (R6)
- `normalize_tags("abcdefghijklmnopqrs tuv")` == `["abcdefghijklmnopqrs"]` (R4)
- `normalize_tags(" , ,")` == `[]` (R5)
