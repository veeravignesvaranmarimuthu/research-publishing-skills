#!/usr/bin/env python3
"""Select findings for verification (rule B1.7) and split them into batches of at most 10, grouped by section.

Usage:
  batch_findings.py --ledger-dir review/ledger --out-dir review/verify [--max 10]

Selected: Critical and Major; basis `absent`; Moderate with basis `inferred`, or `computed` from assumed inputs
(non-empty `assumptions`); anything marked `quote_unverified`. `locked` findings are never verified (B1.12).
Writes verify/todo_batch_<n>.jsonl (the findings to give one Verifier) and verify/batches.json (index).
The Verifier writes verify/batch_<n>.jsonl. Exit 1 on bad input; prints the batch count.
"""
import argparse, glob, json, re, sys
from pathlib import Path


def needs_verification(f):
    if f.get("status") == "locked":
        return False
    sev, basis = f.get("severity"), f.get("basis")
    return (sev in ("Critical", "Major") or basis == "absent" or bool(f.get("quote_unverified"))
            or (sev == "Moderate" and (basis == "inferred" or (basis == "computed" and bool(f.get("assumptions"))))))


def section_key(f):
    loc = (f.get("location") or "").split(";")[0]
    m = re.search(r"§\s*(\d+)(?:\.(\d+))?", loc)
    return (int(m.group(1)), int(m.group(2) or 0), loc) if m else (999, 0, loc)


def make_batches(findings, size=10):
    sel = sorted((f for f in findings if needs_verification(f)), key=lambda f: (section_key(f), f.get("id", "")))
    return [sel[i:i + size] for i in range(0, len(sel), size)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ledger-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--max", type=int, default=10)
    a = ap.parse_args(argv)
    try:
        items = []
        for f in sorted(glob.glob(str(Path(a.ledger_dir) / "*.jsonl"))):
            items += [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
        batches = make_batches(items, min(a.max, 10))
        out = Path(a.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        idx = []
        for n, b in enumerate(batches, 1):
            (out / f"todo_batch_{n}.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in b) + "\n", encoding="utf-8")
            idx.append({"batch": n, "file": f"todo_batch_{n}.jsonl", "ids": [x.get("id") for x in b]})
        (out / "batches.json").write_text(json.dumps(idx, indent=2), encoding="utf-8")
    except (OSError, ValueError) as e:
        print(f"batch_findings error: {e}", file=sys.stderr)
        return 1
    print(f"{sum(len(b) for b in batches)} findings of {len(items)} to verify in {len(batches)} batch(es) -> {a.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
