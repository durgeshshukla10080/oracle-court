from hypothesis import strategies as st

names = st.one_of(st.sampled_from(["amy", "Bob", "bob", "cat", "Zed"]), st.text(alphabet="abAB", min_size=1, max_size=2))
entry = st.tuples(names, st.integers(-3, 8))
entries = st.lists(entry, max_size=12)
tops = st.one_of(st.none(), st.integers(-1, 6))
tied = st.lists(st.tuples(names, st.integers(1, 3)), min_size=2, max_size=10)

ANY = st.tuples(entries, tops)

RULES = {
    1: st.tuples(entries, st.none()),
    2: st.tuples(entries, st.none()),
    3: st.tuples(tied, st.none()),
    4: st.tuples(tied, st.none()),
    5: st.tuples(entries, st.none()),
    6: st.tuples(tied, st.integers(1, 4)),
    7: st.tuples(entries, st.integers(-3, 0)),
}
