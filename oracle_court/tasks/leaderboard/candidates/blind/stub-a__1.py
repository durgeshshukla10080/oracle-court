def leaderboard(entries: list, top: int = None) -> list:
    if top is not None and top < 1:
        raise ValueError("top must be at least 1")
    best = {}
    for name, score in entries:
        if name not in best or score > best[name]:
            best[name] = score
    players = [(name, score) for name, score in best.items() if score > 0]
    players.sort(key=lambda p: (-p[1], p[0]))
    table = []
    for index, (name, score) in enumerate(players):
        higher = sum(1 for _, s in players if s > score)
        table.append((higher + 1, name, score))
    if top is not None:
        table = [row for row in table if row[0] <= top]
    return table
