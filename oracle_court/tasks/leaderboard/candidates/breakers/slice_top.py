# target: R6
def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    kept = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0]))
    rows = []
    for i, (name, score) in enumerate(kept):
        rank = rows[-1][0] if i and score == kept[i - 1][1] else i + 1
        rows.append((rank, name, score))
    return rows[:top]
