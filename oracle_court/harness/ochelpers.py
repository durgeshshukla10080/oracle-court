import copy


def outcome(fn, args):
    """Run fn on a private copy of args -> ('ok', value) | ('err', ExceptionClassName)."""
    try:
        return ("ok", fn(*copy.deepcopy(args)))
    except Exception as exc:  # noqa: BLE001
        return ("err", type(exc).__name__)


def shape(value):
    if isinstance(value, (list, tuple)):
        return (type(value).__name__, tuple(shape(v) for v in value))
    if isinstance(value, dict):
        return ("dict", tuple((shape(k), shape(v)) for k, v in value.items()))
    return type(value).__name__


def same(a, b):
    if a[0] != b[0]:
        return False
    if a[0] == "err":
        return a[1] == b[1]
    return a[1] == b[1] and shape(a[1]) == shape(b[1])


def assert_same(got, want, args):
    if not same(got, want):
        raise AssertionError(f"args={args!r}\n  expected: {want!r}\n  got:      {got!r}")
