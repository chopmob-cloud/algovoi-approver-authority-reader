"""Self-contained tests for reader.py. Run: python -m unittest discover -s tests"""
import pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import reader

GIVEN = "2026-12-30T12:00:00Z"


def case(**right):
    action = {"item": "x", "amount": 30}
    r = {"account": "a1", "name": "Ann", "kinds": ["order"], "max_amount": 40, "from": None, "until": None}
    r.update(right)
    return {"kind": "order", "action": action, "rights_complete": True, "rights": [r],
            "approvals": [{"id": "p1", "account": "a1", "name": "Ann", "given_at": GIVEN, "content": dict(action)}]}


class Rules(unittest.TestCase):
    def test_entitled_approval_applies(self):
        self.assertEqual(reader.evaluate(case())["covered_by"], "p1")

    def test_end_is_exclusive(self):
        self.assertEqual(reader.evaluate(case(until=GIVEN))["decision"], "hold")

    def test_start_is_inclusive(self):
        self.assertEqual(reader.evaluate(case(**{"from": GIVEN}))["decision"], "approval_applies")

    def test_offset_is_the_same_instant(self):
        x = case(until="2026-12-30T12:00:01Z")
        x["approvals"][0]["given_at"] = "2026-12-30T13:00:00+01:00"
        self.assertEqual(reader.evaluate(x)["decision"], "approval_applies")

    def test_over_limit_holds(self):
        self.assertEqual(reader.evaluate(case(max_amount=29))["decision"], "hold")

    def test_changed_content_holds(self):
        x = case()
        x["action"]["item"] = "y"
        self.assertEqual(reader.evaluate(x)["decision"], "hold")


class KnownLimits(unittest.TestCase):
    """Behaviour documented in the README. Not behaviour to rely on."""

    def test_missing_amount_passes_a_limit(self):
        x = case()
        del x["action"]["amount"], x["approvals"][0]["content"]["amount"]
        self.assertEqual(reader.evaluate(x)["decision"], "approval_applies")

    def test_nan_amount_passes_a_limit(self):
        x = case()
        nan = float("nan")
        x["action"]["amount"] = x["approvals"][0]["content"]["amount"] = nan
        self.assertEqual(reader.evaluate(x)["approvers"]["p1"], "entitled")

    def test_absent_or_null_bounds_are_unbounded(self):
        for field in ("max_amount", "from", "until"):
            for absent in (True, False):
                x = case()
                if absent:
                    del x["rights"][0][field]
                else:
                    x["rights"][0][field] = None
                self.assertEqual(reader.evaluate(x)["decision"], "approval_applies", (field, absent))

    def test_timestamp_without_offset_raises(self):
        with self.assertRaises(TypeError):
            reader.evaluate(case(until="2026-12-30T13:00:00"))


if __name__ == "__main__":
    unittest.main()
