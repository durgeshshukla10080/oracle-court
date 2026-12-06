# target: R3
import re


def normalize_tags(raw):
    out = []
    for part in raw.split(","):
        tag = part.strip().lower()[:20]
        tag = re.sub(r"\s+", "-", tag).rstrip("-")
        if tag and tag not in out:
            out.append(tag)
    return out[:5]
