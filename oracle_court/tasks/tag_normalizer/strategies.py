from hypothesis import strategies as st

# Strategies yield *argument tuples*. The vocabulary is deliberately modest: the repair loop
# should discover what these strategies miss.
WORDS = st.sampled_from(["python", "Web Dev", "ai", "  ML ", "Data  Science", "a", "B"])


def joined(inner, **kw):
    return st.tuples(st.lists(inner, **kw).map(", ".join))


ANY = st.tuples(st.text(alphabet="abAB -\t\n,", max_size=40))

RULES = {
    1: joined(WORDS, unique=True, max_size=4),
    2: st.tuples(st.text(alphabet="aBcD ,", max_size=25)),
    3: st.tuples(st.text(alphabet="ab \t\n,", max_size=25)),
    4: st.tuples(st.text(alphabet="ab -", min_size=15, max_size=32)),
    5: st.tuples(st.text(alphabet=", a", max_size=15)),
    6: joined(WORDS, max_size=4),
    7: joined(WORDS, max_size=8),
}
