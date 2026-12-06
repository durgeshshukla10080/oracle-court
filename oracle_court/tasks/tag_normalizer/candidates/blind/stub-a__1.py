import re


def normalize_tags(raw: str) -> list:
    tags = []
    for piece in raw.split(","):
        tag = piece.strip().lower()
        tag = re.sub(r"\s+", "-", tag)
        tag = tag[:20].rstrip("-")
        if tag and tag not in tags:
            tags.append(tag)
    return tags[:5]
