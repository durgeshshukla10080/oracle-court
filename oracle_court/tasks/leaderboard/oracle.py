"""Independent, naive implementation: two stable sorts and an explicit count of strictly higher scores."""


def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("bad top")
    best = {}
    for name, score in entries:
        best[name] = max(best.get(name, score), score)
    players = sorted(((n, s) for n, s in best.items() if s > 0), key=lambda x: x[0])
    players = sorted(players, key=lambda x: x[1], reverse=True)
    out = []
    for name, score in players:
        rank = 1 + sum(1 for _, other in players if other > score)
        if top is None or rank <= top:
            out.append((rank, name, score))
    return out
