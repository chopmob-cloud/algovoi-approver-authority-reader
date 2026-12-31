"""Variations of AA-01 run through the suite's example receiver and our reader.

Usage: python probe.py <suite>/candidates/aeoess-approver-authority
"""
import copy, json, pathlib, sys
SUITE = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(SUITE)]  # our reader.py wins
import check, reader
D = json.loads((SUITE / "vectors.json").read_text(encoding="utf-8"))
BY = {c["id"]: c["input"] for c in D["cases"]}
def run(fn, x):
    try:
        r = fn(x); return "%s %s %s" % (r["decision"], r["covered_by"], ",".join("%s=%s" % kv for kv in r["approvers"].items()))
    except Exception as e:
        return "CRASH %s %s" % (type(e).__name__, e)
def probe(name, base, edit):
    ctl = copy.deepcopy(BY[base]); x = copy.deepcopy(BY[base]); edit(x)
    print("## %s (from %s)" % (name, base))
    print("   control theirs:", run(check.receive, ctl), "| ours:", run(reader.evaluate, ctl))
    print("   probe   theirs:", run(check.receive, x), "| ours:", run(reader.evaluate, x))
def A(x): return x["approvals"][0]
def until(v, g):
    def e(x):
        for r in x["rights"]: r["until"] = v
        A(x)["given_at"] = g
    return e
probe("P1 given exactly when the right ends", "AA-01", until("2026-12-30T12:00:00Z", "2026-12-30T12:00:00Z"))
probe("P2 given 0.5s after the right ended", "AA-01", until("2026-12-30T12:00:00Z", "2026-12-30T12:00:00.500Z"))
probe("P3 same instant as AA-01, written with +01:00", "AA-01", lambda x: A(x).update(given_at="2026-12-30T13:00:00+01:00"))
def noamount(x):
    x["kind"]="email"; x["action"]={"to":"jane@example.com","body":"hi"}; A(x)["content"]=dict(x["action"])
    x["rights"][0]["kinds"]=["email"]; x["rights"][0]["max_amount"]=None
probe("P4 an email approval, no amount", "AA-01", noamount)
probe("P5 no upper limit (max_amount null) on an order", "AA-01", lambda x: x["rights"][0].update(max_amount=None))
def performed(g):
    def e(x): x["performed_at"]="2026-12-30T12:08:00Z"; A(x)["given_at"]=g
    return e
probe("P6 approval stamped the same instant as the action", "AA-01", performed("2026-12-30T12:08:00Z"))
probe("P7 approval stamped after checked_at, nothing performed", "AA-01", lambda x: A(x).update(given_at="2026-12-30T12:20:00Z"))
def amt(x):
    A(x)["content"]["amount"]=30; x["action"]["amount"]=49; x["rights"][0]["max_amount"]=40
probe("P8 approved amount within limit, action amount over it", "AA-01", amt)
