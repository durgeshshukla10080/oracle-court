def leaderboard(entries: list, top: int = None) -> list:
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    ordered = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0]))
    table, rank, previous = [], 0, None
    for name, score in ordered:
        if score != previous:
            rank += 1
            previous = score
        if top is None or rank <= top:
            table.append((rank, name, score))
    return table
