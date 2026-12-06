# target: R6
import re


def normalize_tags(raw):
    out, seen = [], set()
    for part in raw.split(","):
        stripped = part.strip()
        if stripped in seen:
            continue
        seen.add(stripped)
        tag = re.sub(r"\s+", "-", stripped.lower())[:20].rstrip("-")
        if tag:
            out.append(tag)
    return out[:5]
