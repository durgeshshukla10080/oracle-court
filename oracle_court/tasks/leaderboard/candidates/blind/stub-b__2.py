def leaderboard(entries: list, top: int = None) -> list:
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    ordered = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0].lower()))
    table = []
    for i, (name, score) in enumerate(ordered):
        rank = i + 1
        while rank > 1 and table[rank - 2][2] == score:
            rank = table[rank - 2][0]
        table.append((rank, name, score))
    if top is not None:
        table = [row for row in table if row[0] <= top]
    return table
