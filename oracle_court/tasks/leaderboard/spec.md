# Leaderboard

Signature: `leaderboard(entries: list, top: int = None) -> list`

`entries` is a list of `(name, score)` pairs, one per submitted game. Build the ranking table as a list of `(rank, name, score)` tuples.

## Rules

R1. A player is identified by name (case-sensitive). A player's score is the highest score among all of that player's entries.
R2. Players whose best score is 0 or lower are removed.
R3. The remaining players are ordered by score, highest first. Players with the same score are ordered by name using plain string comparison (so "Zed" comes before "amy").
R4. Ranks use competition ranking: players with equal scores share a rank, and the next lower score gets rank 1 plus the number of players with a strictly higher score (1, 2, 2, 4).
R5. Every row is a tuple `(rank, name, score)`.
R6. If `top` is not None, rows whose rank is greater than `top` are removed.
R7. If `top` is not None and smaller than 1, raise `ValueError`.

## Examples

- `leaderboard([("amy", 5), ("bob", 3)])` == `[(1, "amy", 5), (2, "bob", 3)]` (R5)
- `leaderboard([("amy", 5), ("amy", 9), ("bob", 7)])` == `[(1, "amy", 9), (2, "bob", 7)]` (R1)
- `leaderboard([("amy", 0), ("bob", -2), ("cat", 1)])` == `[(1, "cat", 1)]` (R2)
- `leaderboard([("bob", 5), ("amy", 5), ("Zed", 5)])` == `[(1, "Zed", 5), (1, "amy", 5), (1, "bob", 5)]` (R3)
- `leaderboard([("a", 9), ("b", 7), ("c", 7), ("d", 5)])` == `[(1, "a", 9), (2, "b", 7), (2, "c", 7), (4, "d", 5)]` (R4)
- `leaderboard([("a", 9), ("b", 7)], 1)` == `[(1, "a", 9)]` (R6)
- `leaderboard([("a", 1)], 0)` raises `ValueError` (R7)

## Edge cases

- `leaderboard([])` == `[]` (R5)
- `leaderboard([("amy", -3), ("amy", 2)])` == `[(1, "amy", 2)]` (R2)
