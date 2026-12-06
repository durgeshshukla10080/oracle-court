import re


def normalize_tags(raw: str) -> list:
    cleaned = []
    for piece in raw.split(","):
        tag = re.sub(r"\s+", "-", piece.strip().lower())[:20].rstrip("-")
        if tag:
            cleaned.append(tag)
    cleaned = cleaned[:5]
    result = []
    for tag in cleaned:
        if tag not in result:
            result.append(tag)
    return result
