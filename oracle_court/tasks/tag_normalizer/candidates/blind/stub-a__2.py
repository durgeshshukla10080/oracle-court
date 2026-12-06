def normalize_tags(raw: str) -> list:
    seen = {}
    for piece in raw.split(","):
        tag = "-".join(piece.strip().lower().split())
        tag = tag[:20]
        while tag.endswith("-"):
            tag = tag[:-1]
        if tag:
            seen.setdefault(tag, None)
    return list(seen)[:5]
