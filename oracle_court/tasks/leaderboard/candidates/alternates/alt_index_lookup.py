def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        if score > best.get(name, 0):
            best[name] = score
    order = sorted(best, key=lambda n: (-best[n], n))
    scores = [best[n] for n in order]
    result = []
    for name in order:
        rank = scores.index(best[name]) + 1
        if top is None or rank <= top:
            result.append((rank, name, best[name]))
    return result
