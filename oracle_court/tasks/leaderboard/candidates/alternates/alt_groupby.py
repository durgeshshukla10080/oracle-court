from itertools import groupby


def leaderboard(entries, top=None):
    if top is not None and top < 1:
        raise ValueError("top")
    best = {}
    for name, score in entries:
        best[name] = max(score, best.get(name, score))
    ranked = sorted((-s, n) for n, s in best.items() if s > 0)
    rows = []
    position = 0
    for neg, group in groupby(ranked, key=lambda p: p[0]):
        members = list(group)
        rank = position + 1
        if top is None or rank <= top:
            rows.extend((rank, n, -neg) for _, n in members)
        position += len(members)
    return rows
