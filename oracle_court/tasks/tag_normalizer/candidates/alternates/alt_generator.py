from itertools import islice


def _tags(raw):
    seen = set()
    for piece in raw.split(","):
        words = piece.strip().lower().split()
        tag = "-".join(words)
        tag = tag[:20]
        while tag and tag[-1] == "-":
            tag = tag[:-1]
        if tag and tag not in seen:
            seen.add(tag)
            yield tag


def normalize_tags(raw):
    return list(islice(_tags(raw), 5))
