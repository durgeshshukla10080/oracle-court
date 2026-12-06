# target: R4
def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    kept = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0]))
    rows, rank, last = [], 0, None
    for name, score in kept:
        if score != last:
            rank += 1
            last = score
        rows.append((rank, name, score))
    if top is not None:
        rows = [r for r in rows if r[0] <= top]
    return rows
