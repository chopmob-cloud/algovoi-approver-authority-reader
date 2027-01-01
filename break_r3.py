"""Put junk in every field of every revision 3 case and look for unsafe answers.

Usage: python break_r3.py <suite>/candidates/aeoess-approver-authority
Exit 0 if evaluate() never raises. Junk that turns a case that did not apply
into one that does is listed for reading, not judged: verify_r3.py fails if the
list differs from the saved one.
"""
import copy, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reader_r3

GONE = object()
JUNK = [GONE, None, "", "x", "30", -1, 0.5, float("nan"), float("inf"), float("-inf"), True, False, 10**400, [], {},
        "2026-12-30T12:00:00"]


def paths(o, at=()):
    items = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else []
    for k, v in items:
        yield at + (k,)
        yield from paths(v, at + (k,))


def put(o, path, v):
    o = copy.deepcopy(o)
    t = o
    for k in path[:-1]:
        t = t[k]
    if v is GONE:
        del t[path[-1]]
    else:
        t[path[-1]] = v
    return o


def main(suite):
    cases = json.loads((pathlib.Path(suite) / "vectors.json").read_text(encoding="utf-8"))["cases"]
    runs = raised = 0
    loosened, survived = {}, {}
    for c in cases:
        base = reader_r3.evaluate(c["input"])
        for p in paths(c["input"]):
            for v in JUNK:
                x = put(c["input"], p, v)
                runs += 1
                try:
                    got = reader_r3.evaluate(x)
                except Exception as e:
                    raised += 1
                    print("RAISED", c["id"], p, type(e).__name__)
                    continue
                if got["decision"] != "approval_applies":
                    continue
                key = ".".join("*" if isinstance(k, int) else k for k in p)
                into = loosened if base["decision"] != "approval_applies" else survived
                into.setdefault((key, "GONE" if v is GONE else repr(v)[:20]), []).append(c["id"])
    print("runs", runs, "raised", raised)
    print("junk turned a non-applying case into an applying one:", len(loosened))
    for k, ids in sorted(loosened.items()):
        print("  ", k, ids)
    fields = {}
    for (key, v), _ in survived.items():
        fields.setdefault(key, []).append(v)
    print("still applies with junk in:")
    for key, vs in sorted(fields.items()):
        print("  ", key, sorted(vs))
    return 1 if raised else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
