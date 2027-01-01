"""Tests for reader_r3.py. Run: python -m unittest discover -s tests"""
import copy, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import reader_r3 as r3

NAN, INF = float("nan"), float("inf")
GONE = object()
BAD = [GONE, None, "", "30", -1, NAN, INF, -INF, True, [], {}]
NOON = "2026-12-30T12:00:00Z"


def case(**right):
    action = {"item": "x", "amount": 30}
    r = {"account": "a1", "name": "Ann", "kinds": ["order"], "max_amount": 40, "from": "none", "until": "none"}
    r.update(right)
    return {"kind": "order", "action": action, "required": ["item"], "rights_complete": True, "rights": [r],
            "approvals": [{"id": "p1", "account": "a1", "name": "Ann", "given_at": NOON, "content": dict(action)}],
            "approvals_outlive_right": None, "performed_at": None, "checked_at": "2026-12-30T13:00:00Z"}


def change(o, key, v):
    if v is GONE:
        del o[key]
    else:
        o[key] = v


class Unreadable(unittest.TestCase):
    def held(self, x, label):
        self.assertNotEqual(r3.evaluate(x)["decision"], "approval_applies", label)

    def test_baseline_applies(self):
        self.assertEqual(r3.evaluate(case())["covered_by"], "p1")

    def test_amount_under_a_limit(self):
        for v in BAD:
            x = case()
            change(x["approvals"][0]["content"], "amount", v)
            change(x["action"], "amount", v)
            self.held(x, v)

    def test_limit_and_dates(self):
        for field in ("max_amount", "from", "until"):
            for v in BAD:
                x = case()
                change(x["rights"][0], field, v)
                self.held(x, (field, v))

    def test_no_limit_needs_no_amount(self):
        x = case(max_amount="none")
        del x["action"]["amount"], x["approvals"][0]["content"]["amount"]
        self.assertEqual(r3.evaluate(x)["decision"], "approval_applies")

    def test_kinds_as_text_is_not_a_list(self):
        self.held(case(kinds="purchase order"), "substring")

    def test_unreadable_account_on_a_right_holds(self):
        for v in (None, 7, ""):
            x = case()
            later = dict(x["approvals"][0], id="p2", account="a2", given_at="2026-12-30T12:05:00Z",
                         content={"item": "y", "amount": 30})
            x["approvals"].append(later)
            x["rights"].append(dict(x["rights"][0], account=v))
            self.held(x, v)

    def test_more_than_microsecond_precision_is_unreadable(self):
        x = case(**{"from": "2026-12-30T12:00:00.0000005Z"})
        x["approvals"][0]["given_at"] = "2026-12-30T12:00:00.0000001Z"
        self.held(x, "seven digits")

    def test_never_raises(self):
        for x in [None, 1, "x", [], {}, {"performed_at": NOON}]:
            self.assertEqual(r3.evaluate(x)["reason"], "malformed_input")


class Conflicts(unittest.TestCase):
    def two(self):
        x = case()
        other = copy.deepcopy(x["approvals"][0])
        other["id"], other["content"]["item"] = "p2", "y"
        x["approvals"].append(other)
        return x

    def test_same_time_conflict_holds(self):
        self.assertEqual(r3.evaluate(self.two())["reason"], "order_not_established")

    def test_same_time_conflict_with_no_amount_still_holds(self):
        x = self.two()
        del x["approvals"][1]["content"]["amount"]
        self.assertEqual(r3.evaluate(x)["reason"], "unidentified_later_approval")

    def test_later_stranger_on_an_incomplete_list_holds(self):
        x = self.two()
        x["rights_complete"] = False
        x["approvals"][1].update(account="zz", given_at="2026-12-30T12:05:00Z")
        self.assertEqual(r3.evaluate(x)["reason"], "unidentified_later_approval")

    def test_later_stranger_on_a_complete_list_does_not(self):
        x = self.two()
        x["approvals"][1].update(account="zz", given_at="2026-12-30T12:05:00Z")
        self.assertEqual(r3.evaluate(x)["decision"], "approval_applies")


if __name__ == "__main__":
    unittest.main()
