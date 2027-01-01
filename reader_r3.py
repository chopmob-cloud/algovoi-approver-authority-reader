"""Reader for aeoess-approver-authority revision 3, written from its CANDIDATE.md.

A value that cannot be read never yields an approval, and evaluate() returns a
result for any JSON input instead of raising. The "malformed_input" reason is
ours: the candidate has no name for it.
"""
import json, math, re, sys
from datetime import datetime

NONE = "none"  # the record says there is no such limit


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), allow_nan=False)


def moment(s):
    """A time with an offset as an aware datetime, else None."""
    if not isinstance(s, str) or re.search(r"[.,]\d{7}", s):  # would be truncated
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.utcoffset() is not None else None


def number(v):
    """True for a finite number that is not negative and not a boolean."""
    if type(v) is int:
        return v >= 0
    return type(v) is float and math.isfinite(v) and v >= 0


def text(v):
    return isinstance(v, str) and v != ""


def need(ok):
    if not ok:
        raise ValueError("malformed")


def covers(right, at, amount):
    """True, False, or None where the record does not settle it."""
    unknown = at is None
    for field, too_early in (("from", True), ("until", False)):
        bound = right.get(field)
        if bound == NONE:
            continue
        edge = moment(bound)
        if edge is None:
            unknown = True
        elif at is not None and (at < edge if too_early else at >= edge):
            return False
    limit = right.get("max_amount")
    if limit != NONE:
        if not number(limit) or not number(amount):
            unknown = True
        elif amount > limit:
            return False
    return None if unknown else True


def rights_of(inp, approval):
    found = []
    for r in inp["rights"]:
        need(isinstance(r, dict) and isinstance(r.get("kinds"), list) and all(text(k) for k in r["kinds"]))
        need(text(r.get("account")))
        if r.get("account") == approval.get("account") and inp["kind"] in r["kinds"]:
            found.append(r)
    return found


def status(inp, approval):
    if not text(approval.get("account")):
        return "not_established"
    at = moment(approval.get("given_at"))
    amount = approval["content"].get("amount")
    answers = [covers(r, at, amount) for r in rights_of(inp, approval)]
    if True in answers:
        return "entitled"
    if None in answers or inp["rights_complete"] is not True:
        return "not_established"
    return "not_entitled"


def judge(inp):
    need(isinstance(inp, dict) and text(inp["kind"]))
    action, required, approvals = inp["action"], inp["required"], inp["approvals"]
    need(isinstance(action, dict) and isinstance(inp["rights"], list) and isinstance(approvals, list))
    need(isinstance(required, list) and required and all(text(f) for f in required))
    for a in approvals:
        need(isinstance(a, dict) and text(a.get("id")) and isinstance(a.get("content"), dict))
    need(len({a["id"] for a in approvals}) == len(approvals))
    done = inp["performed_at"]
    now = moment(inp["checked_at"] if done is None else done)

    st = {a["id"]: status(inp, a) for a in approvals}
    out = {"decision": "hold" if done is None else "performed_without_approval",
           "reason": None, "covered_by": None, "approvers": st}

    def no(reason):
        out["reason"] = reason
        return out

    entitled = [a for a in approvals if st[a["id"]] == "entitled"]
    if not entitled:
        return no("no_entitled_approval")
    timely = [a for a in entitled if now is not None and moment(a["given_at"]) < now]
    if not timely:
        return no("not_given_in_time")
    last = max(moment(a["given_at"]) for a in timely)
    latest = [a for a in timely if moment(a["given_at"]) == last]

    contents = {canon(a["content"]) for a in latest}
    for a in approvals:
        at = moment(a.get("given_at"))
        unsettled = st[a["id"]] == "not_established" or at is None
        differs = any(canon(a["content"]) != c for c in contents)
        if unsettled and differs and (at is None or last <= at < now):
            return no("unidentified_later_approval")

    for body in [action] + [a["content"] for a in latest]:
        if any(body.get(f) is None for f in required):
            return no("incomplete")
    matching = [a for a in latest if canon(a["content"]) == canon(action)]
    if not matching:
        return no("content_differs")
    if len(matching) != len(latest):
        return no("order_not_established")

    if inp["approvals_outlive_right"] is not True:
        for a in latest:
            amount = a["content"].get("amount")
            if True not in [covers(r, now, amount) for r in rights_of(inp, a)]:
                return no("right_ended")
    out["decision"], out["covered_by"] = "approval_applies", min(a["id"] for a in matching)
    return out


def evaluate(inp):
    try:
        return judge(inp)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        performed = isinstance(inp, dict) and inp.get("performed_at") is not None
        return {"decision": "performed_without_approval" if performed else "hold",
                "reason": "malformed_input", "covered_by": None, "approvers": {}}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        cases = json.load(f)["cases"]
    assert len(cases) == 36 and len({c["id"] for c in cases}) == 36, "case set changed"
    decisions = full = 0
    for c in cases:
        got, want = evaluate(c["input"]), c["expected"]
        decisions += got["decision"] == want["decision"]
        full += got == want
        print(c["id"], "agree" if got == want else "DIFFER", got["decision"], got["reason"], got["covered_by"], canon(got["approvers"]))
        if got != want:
            print("   expected", canon(want))
    print(f"SCORED decisions {decisions}/36, full result {full}/36")
    sys.exit(0 if full == 36 else 1)
