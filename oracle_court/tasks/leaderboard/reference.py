def leaderboard(entries: list, top: int = None) -> list:
    if top is not None and top < 1:  # R7
        raise ValueError("top must be >= 1")
    best = {}  # R1
    for name, score in entries:  # R1
        if name not in best or score > best[name]:  # R1
            best[name] = score  # R1
    kept = [(n, s) for n, s in best.items() if s > 0]  # R2
    kept.sort(key=lambda p: (-p[1], p[0]))  # R3
    rows = []  # R5
    for i, (name, score) in enumerate(kept):  # R4
        if i > 0 and score == kept[i - 1][1]:  # R4
            rank = rows[-1][0]  # R4
        else:  # R4
            rank = i + 1  # R4
        rows.append((rank, name, score))  # R5
    if top is not None:  # R6
        rows = [r for r in rows if r[0] <= top]  # R6
    return rows  # R5
