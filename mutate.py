"""Change one rule at a time in a temporary copy of the example receiver.

Usage: python mutate.py <suite>/candidates/aeoess-approver-authority
"""
import pathlib, shutil, subprocess, sys
import tempfile
src = pathlib.Path(sys.argv[1]).resolve()
tmp = pathlib.Path(tempfile.mkdtemp())
base = subprocess.run([sys.executable, "-I", "-X", "utf8", "check.py"], cwd=src, capture_output=True, text=True, encoding="utf-8")
assert base.returncode == 0, "unmutated check.py does not pass"
M = {
 "end_inclusive":        ('when >= r["until"]', 'when > r["until"]'),
 "start_exclusive":      ('when < r["from"]', 'when <= r["from"]'),
 "amount_from_action":   ('a["content"]["amount"]', 'x["action"]["amount"]'),
 "approval_at_instant":  ('a["given_at"] < moment', 'a["given_at"] <= moment'),
 "no_time_window_filter":('if a["given_at"] < moment), key', '), key'),
 "CONTROL_ignore_limit": ('if amount > r["max_amount"] and not on("ignores_limit"): continue', 'pass'),
}
for name,(old,new) in M.items():
    d = tmp / name; shutil.copytree(src, d, dirs_exist_ok=True)
    s = (d/"check.py").read_text(encoding="utf-8")
    if name == "no_time_window_filter": old, new = 'for a in x["approvals"] if a["given_at"] < moment)', 'for a in x["approvals"])'
    assert s.count(old) == 1, ("anchor", name, s.count(old))
    (d/"check.py").write_text(s.replace(old, new), encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", "check.py"], cwd=d, capture_output=True, text=True, encoding="utf-8")
    fails = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("FAIL")]
    print(name, "rc=%d" % p.returncode, "scored cases failing:", fails or "none", "|", p.stdout.splitlines()[-1] if p.stdout else p.stderr[-200:])
