#!/usr/bin/env python3
"""Offline checks for the 2026-12-16 research portfolio. Never import indexed code."""
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse
import argparse
import csv
import hashlib
import re
import sys

HERE = Path(__file__).resolve().parent
EXPECTED_SHA = "5f1bf4af960b0434928dd5bbd4fa9109052f8294b4cc26ce95e66aae11629b0d"
KEYS = ("project_id","project","kind","relative_path","source","commit","review")
COUNTS = dict(zip([f"{n:02}" for n in range(1,9)], [25,7,7,6,5,7,7,8]))
SECTIONS = [(2,9),(9,12),(12,15),(15,17),(17,19),(19,22),(22,25),(25,28)]
OK = {"Parsed","Path indexed"}

def check(condition, message):
    if not condition:
        raise ValueError(message)

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index",type=Path,help="Original Research_File_Index.csv")
    parser.add_argument("--local-root",type=Path,help="Optional local copy of /project/jevans/Dawoon")
    args = parser.parse_args()
    items = read(HERE/"source_map.csv")
    flags = read(HERE/"audit_flags.csv")
    rows = items + flags
    check(Counter(r["project_id"] for r in items) == COUNTS, "Selection count mismatch")
    check(len(flags)==5 and {int(r["index_row"]) for r in flags}=={138,908,1214,1217,1220}, "Audit set changed")
    for k in ("index_row","source"):
        check(len({r[k] for r in rows})==len(rows), "Duplicate "+k)
    check(sum(bool(r["file_mention_only"]) for r in items)==42, "Mention count changed")
    check(Counter(r["review"] for r in items)=={"Parsed":46,"Path indexed":26}, "Review count changed")
    index = None
    if args.index:
        index = read(args.index)
        check(len(index)==1499, "Expected index with 1,499 data rows")
        check({i for i,r in enumerate(index,2) if r["review"] not in OK}==
              {int(r["index_row"]) for r in flags}, "Index exclusions changed")
        if hashlib.sha256(args.index.read_bytes()).hexdigest() != EXPECTED_SHA:
            print("WARNING: original file bytes differ. Comparing relevant fields by row.", file=sys.stderr)
    root = args.local_root.resolve(strict=True) if args.local_root is not None else None
    if root:
        check(root.is_dir(),"Expected a directory for --local-root")
    missing = []
    inspected = 0
    for r in rows:
        n = int(r["index_row"])
        detail = f"Check index row {n}"
        check(2 <= n <= 1500,detail)
        check(all(not v.startswith(("=","+","-","@")) for v in r.values()),detail)
        if index is not None:
            check(all(r[k]==index[n-2][k] for k in KEYS),detail)
        if "action_en" in r:
            check(r["review"] not in OK and r["action_en"].strip() and
                  Path(r["relative_path"]).name==r["name"],detail)
        else:
            check(r["review"] in OK and r["use_en"] and r["verification_en"],detail)
            check(int(r["portfolio_section"]) in range(*SECTIONS[int(r["project_id"])-1]),detail)
            if index is not None and r["file_mention_only"]:
                check(r["file_mention_only"] in index[n-2]["file_mentions"].split(" | "),detail)
        u = urlparse(r["source"])
        if int(r["project_id"])>=6:
            check(u.scheme=="https" and u.hostname=="github.com" and
                  re.fullmatch("[0-9a-f]{40}",r["commit"]) and "/blob/"+r["commit"]+"/" in u.path,detail)
        else:
            check(u.scheme=="file" and not u.netloc and not r["commit"],detail)
            local = Path(unquote(u.path)).relative_to("/project/jevans/Dawoon")
            check(".." not in local.parts and local.as_posix().endswith("/"+r["relative_path"]),detail)
            if root is not None and "action_en" not in r:
                test_path = (root/local).resolve()
                test_path.relative_to(root)
                inspected += 1
                if not test_path.is_file():
                    missing.append(n)
    print(f"PASS: {len(items)} selected sources across {len(COUNTS)} projects, {len(flags)} flagged rows, 42 mentions.")
    print("Index fields compared for all 77 rows." if index else "Original index comparison skipped.")
    if root:
        print(f"Local code paths present: {inspected-len(missing)}/{inspected}.")
        check(not missing, "Missing local index rows "+str(missing))
    else:
        print("Midway path existence check skipped.")
    print("No repository was fetched. No analytical output was verified.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError,KeyError,OSError,csv.Error) as e:
        raise SystemExit(f"FAIL: {e}") from e
