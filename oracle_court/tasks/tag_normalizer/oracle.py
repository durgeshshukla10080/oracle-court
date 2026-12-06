"""Independent, naive implementation: words are split/joined instead of regex-substituted."""


def normalize_tags(raw):
    result = []
    for piece in raw.split(","):
        tag = "-".join(piece.lower().split())
        tag = tag[:20]
        while tag.endswith("-"):
            tag = tag[:-1]
        if tag != "" and tag not in result:
            result.append(tag)
        if len(result) == 5:
            break
    return result
