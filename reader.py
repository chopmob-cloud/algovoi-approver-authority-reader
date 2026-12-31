"""Second reader for aeoess-approver-authority, written from CANDIDATE.md only."""
import json, sys
from datetime import datetime

def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"))

# Choices the written rules leave open. The defaults are our reading.
DEFAULT = dict(until_inclusive=False, amount_from="content", name_decides=False,
               ignore_complete=False, ignore_time=False, ignore_limit=False,
               ignore_kind=False, latest_wins_even_if_void=False, no_match_check=False)

def status(ap, inp, o):
    if ap.get("account") is None and not o["name_decides"]:
        return "not_established"
    key = "name" if o["name_decides"] else "account"
    amount = (ap["content"] if o["amount_from"] == "content" else inp["action"]).get("amount")
    at = t(ap["given_at"])
    for r in inp["rights"]:
        if r.get(key) != ap.get(key):
            continue
        if not o["ignore_kind"] and inp["kind"] not in r["kinds"]:
            continue
        if not o["ignore_limit"] and r.get("max_amount") is not None and amount is not None and amount > r["max_amount"]:
            continue
        if not o["ignore_time"]:
            if r.get("from") is not None and at < t(r["from"]):
                continue
            if r.get("until") is not None:
                end = t(r["until"])
                if at > end or (at == end and not o["until_inclusive"]):
                    continue
        return "entitled"
    if inp["rights_complete"] or o["ignore_complete"]:
        return "not_entitled"
    return "not_established"

def evaluate(inp, **over):
    o = dict(DEFAULT, **over)
    st = {a["id"]: status(a, inp, o) for a in inp["approvals"]}
    done = inp.get("performed_at")
    pool = [a for a in inp["approvals"]
            if (done is None or t(a["given_at"]) <= t(done))
            and (st[a["id"]] == "entitled" or o["latest_wins_even_if_void"])]
    cover = None
    if pool:
        last = max(pool, key=lambda a: t(a["given_at"]))
        if st[last["id"]] == "entitled" and (o["no_match_check"] or canon(last["content"]) == canon(inp["action"])):
            cover = last["id"]
    decision = "approval_applies" if cover else ("performed_without_approval" if done else "hold")
    return {"decision": decision, "covered_by": cover, "approvers": st}

if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    cases = d["cases"]
    assert len(cases) == 15 and len({c["id"] for c in cases}) == 15, "case set changed"
    bad = []
    for c in cases:
        got = evaluate(c["input"])
        ok = got == c["expected"]
        print(c["id"], "agree" if ok else "DIFFER", got["decision"], got["covered_by"], canon(got["approvers"]))
        if not ok:
            bad.append(c["id"])
            print("   expected", canon(c["expected"]))
    print(f"SCORED {len(cases)-len(bad)}/{len(cases)} agree")
    print("--- alternative readings: cases whose expected result they miss")
    for name in DEFAULT:
        alt = "action" if name == "amount_from" else True
        full = [c["id"] for c in cases if evaluate(c["input"], **{name: alt}) != c["expected"]]
        dec = [c["id"] for c in cases if evaluate(c["input"], **{name: alt})["decision"] != c["expected"]["decision"]]
        print(f"{name}={alt}: full={full or 'NONE'} decision_only={dec or 'NONE'}")
    print("--- open questions (unscored; what this reader returns)")
    for q in d["open_questions"]:
        r = evaluate(q["input"])
        print(q["id"], r["decision"], r["covered_by"], canon(r["approvers"]))
    sys.exit(1 if bad else 0)
