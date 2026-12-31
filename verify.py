"""Re-run everything against the pinned suite files and compare with results/.

Usage: python verify.py <suite>/candidates/aeoess-approver-authority
Exit 0 only if the four suite files match their pins and every output matches.
"""
import hashlib, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
PINS = {
    "CANDIDATE.md": "a5761839d388638faf951cc68134084695fc548f7e66373bca68e84983d49295",
    "check.py": "89d33f20b8c5731ed2701952a7e6739971b7fc17ce42aa5de979310b77c3f91f",
    "build.py": "a328cee12d2ad34b2f923d96f6a83998d39382b638aba0f2c7e8dcc30977caed",
    "vectors.json": "6b02d663a1c431c40e7a59d6ad701833085ff92dbe140543b2fafb8827628044"
}


def run(args, cwd):
    p = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=120)
    return p.returncode, p.stdout.replace("\r\n", "\n")


def main(suite):
    suite = pathlib.Path(suite).resolve()
    bad = [n for n, h in PINS.items()
           if hashlib.sha256((suite / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != h]
    if bad:
        print("FAIL suite files differ from the pinned revision:", bad)
        return 1
    ok = True
    rc, out = run(["-I", "check.py"], suite)
    good = rc == 0 and "15 cases, 16 faults, 0 problems" in out
    print("check.py", "ok" if good else "FAIL"); ok &= good
    for label, args, expected in (
            ("reader", [str(HERE / "reader.py"), str(suite / "vectors.json")], "reader.txt"),
            ("probe", ["-B", str(HERE / "probe.py"), str(suite)], "probe.txt"),
            ("mutants", ["-B", str(HERE / "mutate.py"), str(suite)], "mutants.txt")):
        rc, out = run(args, HERE)
        good = rc == 0 and out == (HERE / "results" / expected).read_text(encoding="utf-8")
        print(label, "ok" if good else "FAIL"); ok &= good
    print("VERIFY_OK" if ok else "VERIFY_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
