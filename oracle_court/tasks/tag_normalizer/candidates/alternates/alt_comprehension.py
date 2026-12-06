import re


def normalize_tags(raw):
    cleaned = ["-".join(p.lower().split())[:20].rstrip("-") for p in re.split(",", raw)]
    unique = list(dict.fromkeys(t for t in cleaned if t))
    return unique[0:5]
