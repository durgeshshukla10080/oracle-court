def leaderboard(entries: list, top: int = None) -> list:
    if top is not None and top < 1:
        raise ValueError("invalid top")
    best = {}
    for name, score in entries:
        best[name] = max(best.get(name, score), score)
    ordered = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0]))
    table, rank = [], 0
    for i, (name, score) in enumerate(ordered):
        if i == 0 or score != ordered[i - 1][1]:
            rank = i + 1
        table.append((rank, name, score))
    if top is not None:
        table = table[:top]
    return table
