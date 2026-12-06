from hypothesis import strategies as st

weights = st.one_of(
    st.integers(-3, 4000),
    st.sampled_from([0, 1, 2, 999, 1000, 1001, 1499, 1500, 1501, 2000, 2001, 2500, 3000, 5000, 10**5]),
)
countries = st.one_of(
    st.sampled_from(["US", "CA", "DE", "us", "ca", " US ", " ca\t", "", "  ", "fr", "Gb"]),
    st.text(alphabet="usCAx ", max_size=4),
)

ANY = st.tuples(weights, st.booleans(), countries)

RULES = {
    1: st.tuples(st.integers(1, 1000), st.booleans(), st.sampled_from(["US", "CA"])),
    2: st.tuples(st.integers(990, 4000), st.just(False), st.just("US")),
    3: st.tuples(st.integers(1, 1200), st.just(False), countries),
    4: st.tuples(st.integers(1, 3000), st.just(True), countries),
    5: st.tuples(st.integers(1000, 100000), st.booleans(), countries),
    6: st.tuples(st.integers(-5, 3), st.booleans(), countries),
    7: st.tuples(weights, st.booleans(), st.sampled_from(["", " ", "\t", "  \n"])),
}
