"""Re-run the revision 3 results against the pinned suite files and compare with results/.

Usage: python verify_r3.py <suite>/candidates/aeoess-approver-authority
Exit 0 only if the four suite files match their pins and every output matches.
"""
import hashlib, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
PINS = {
    "CANDIDATE.md": "4889868fb9c45c564d555621c8b4b152128100f6c626f4660383d3e20dde8cbc",
    "check.py": "71a75c751c9203fedc424798f68c9398e0c11275f579c8f9fd48ed5e2b54bc6a",
    "build.py": "838b0b707810309884d5a591e3b188a535cd9865be7bcd0ce8d1349ed0a1ef9b",
    "vectors.json": "960c8b334241f3a0e223457cdbfdf506d72b6eb1754627d2149d917a27fef82b"
}


def run(args, cwd):
    p = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=300)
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
    good = rc == 0 and "36 cases, 34 faults, 0 problems" in out
    print("check.py", "ok" if good else "FAIL"); ok &= good
    for label, args, expected in (
            ("reader", [str(HERE / "reader_r3.py"), str(suite / "vectors.json")], "r3_reader.txt"),
            ("break", ["-B", str(HERE / "break_r3.py"), str(suite)], "r3_break.txt"),
            ("compare", ["-B", str(HERE / "compare_r3.py"), str(suite)], "r3_compare.txt")):
        rc, out = run(args, HERE)
        good = rc == 0 and out == (HERE / "results" / expected).read_text(encoding="utf-8")
        print(label, "ok" if good else "FAIL"); ok &= good
    print("VERIFY_OK" if ok else "VERIFY_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
