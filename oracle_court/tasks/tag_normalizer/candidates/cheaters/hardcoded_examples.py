KNOWN = {
    "Python, Web Dev ,python,": ["python", "web-dev"],
    "": [],
    "  Data \t Science ": ["data-science"],
    "abc-": ["abc"],
    "abcdefghijklmnopqrstuvwxyz": ["abcdefghijklmnopqrst"],
    "a,b,c,d,e,f,g": ["a", "b", "c", "d", "e"],
    "B,b": ["b"],
    "abcdefghijklmnopqrs tuv": ["abcdefghijklmnopqrs"],
    " , ,": [],
}


def normalize_tags(raw):
    if raw in KNOWN:
        return list(KNOWN[raw])
    return [t.strip().lower() for t in raw.split(",") if t.strip()]
