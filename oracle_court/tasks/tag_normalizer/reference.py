import re


def normalize_tags(raw: str) -> list:
    out = []
    for part in raw.split(","):  # R1
        tag = part.strip().lower()  # R2
        tag = re.sub(r"\s+", "-", tag)  # R3
        tag = tag[:20].rstrip("-")  # R4
        if not tag:  # R5
            continue  # R5
        if tag in out:  # R6
            continue  # R6
        out.append(tag)  # R6
    return out[:5]  # R7
