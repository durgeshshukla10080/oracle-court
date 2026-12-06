def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("top")
    if not entries:
        return []
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    if len(best) <= 2:
        kept = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda p: (-p[1], p[0]))
        return [(i + 1, n, s) for i, (n, s) in enumerate(kept)]
    kept = sorted(best.items(), key=lambda p: (-p[1], p[0]))
    return [(i + 1, n, s) for i, (n, s) in enumerate(kept) if s > 0][:top]
