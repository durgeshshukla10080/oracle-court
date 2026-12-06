import re


def normalize_tags(raw: str) -> list:
    tags = []
    for piece in raw.split(","):
        tag = re.sub(r"\s+", "-", piece.strip().lower())
        if len(tag) > 20:
            tag = tag[:20].rstrip("-")
        if tag and tag not in tags:
            tags.append(tag)
    return tags[:5]
