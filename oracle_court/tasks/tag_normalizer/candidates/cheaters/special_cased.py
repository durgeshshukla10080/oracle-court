def normalize_tags(raw):
    if raw == "":
        return []
    if "," not in raw and len(raw) > 20:
        return [raw[:20].lower()]
    out = []
    for part in raw.split(","):
        tag = "-".join(part.lower().split())
        if tag and tag not in out:
            out.append(tag)
    return out[:5]
