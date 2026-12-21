#!/usr/bin/env python3
"""Job sheets in, videos and images out, all through EvoLink. The sheet format is formats/job-sheet.md, beside this
backends folder.

    filmgen.py request SHEET.json [...]                    print the CLI commands and input JSON; runs nothing
    filmgen.py estimate SHEET.json [...] [--out DIR]        upload the files and get a price for each sheet (free)
    filmgen.py run SHEET.json [...] --budget-usd N [--out DIR]
                                                           generate, only inside the N US dollars the user approved
    filmgen.py send PROJECT_DIR --budget-usd N [--wait 540] optional: run PROJECT_DIR/jobs/*.json on another machine

Order: request (look) -> estimate (price, free) -> show the user the prices and get approval -> run with that total as
--budget-usd. Login is `evolink auth login` (browser); no key is read. run: videos go to clips/, images to out/ unless
--out says otherwise; a sheet EvoLink cannot take is refused before anything runs; exit 1 when a sheet was refused or a
job failed. send: see send.py; exit 3 when the wait ran out (call it again to keep waiting).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "local")]

import evolink  # noqa: E402
import sheets  # noqa: E402


def load(paths: list[str]) -> tuple[list[dict], list[str]]:
    """The sheets EvoLink can take, and why the others cannot go."""
    good, bad = [], []
    for p in paths:
        try:
            s = json.loads(Path(p).read_text(encoding="utf-8"))
            sheets.feed(s)
            why = sheets.backend(s).problem(s)
        except (OSError, ValueError, KeyError) as e:
            why = str(e)
        if why:
            bad.append(f"{p}: {why}")
        else:
            good.append(s)
    return good, bad


def run(paths: list[str], out: str | None, budget: float) -> int:
    good, bad = load(paths)
    for b in bad:
        print("refused", b, flush=True)
    client = evolink.Client(budget)
    images = [s for s in good if sheets.kind(s) == "image"]
    videos = [s for s in good if sheets.kind(s) != "image"]
    done = []
    if videos:
        done += evolink.run(videos, Path(out or "clips"), client)
    if images:
        done += evolink.run(images, Path(out or "out"), client)
    print(f"spent (quoted) {client.spent:.2f} of {budget:.2f} USD approved", flush=True)
    return 1 if bad or not all(done) else 0


def estimate(paths: list[str], out: str | None) -> int:
    client, rows, bad = evolink.Client(None), [], 0
    for p in paths:
        try:
            s = json.loads(Path(p).read_text(encoding="utf-8"))
            if why := sheets.backend(s).problem(s):
                raise ValueError(why)
            dst = Path(out or ("out" if sheets.kind(s) == "image" else "clips"))
            q = evolink.estimate(s, dst, client)
            rows.append(q)
            print(json.dumps({"sheet": p, **q}, ensure_ascii=False, indent=1), flush=True)
        except Exception as e:  # noqa: BLE001 - show why this sheet has no price and go on with the others
            bad += 1
            print(json.dumps({"sheet": p, "problem": f"{type(e).__name__}: {e}"}, ensure_ascii=False, indent=1))
    print("\nname | model | feed | USD | credits")
    for q in rows:
        flag = "  (placeholder for an earlier clip's last frame; priced again at run time)" if q["placeholder"] else ""
        print(f"{q['name']} | {q['model']} | {q['feed']} | {q['usd']:.2f} | {q['credits']:.2f}{flag}")
    total = sum(q["usd"] for q in rows)
    print(f"total {total:.2f} USD ({sum(q['credits'] for q in rows):.2f} credits), public default prices, "
          f"{len(rows)} sheets{f', {bad} without a price' if bad else ''}. Quotes hold at most 15 minutes. "
          f"Show this to the user; after approval: filmgen.py run ... --budget-usd {total:.2f}")
    return 1 if bad else 0


def request(paths: list[str]) -> int:
    bad = 0
    for p in paths:
        try:
            s = json.loads(Path(p).read_text(encoding="utf-8"))
            mod = sheets.backend(s)
            if why := mod.problem(s):
                raise ValueError(why)
            shown = {"sheet": p, "name": s.get("name"), "kind": sheets.kind(s), "feed": sheets.feed(s),
                     "backend": mod.__name__, **mod.request(s)}
        except Exception as e:  # noqa: BLE001 - show why this sheet cannot go and go on with the others
            shown, bad = {"sheet": p, "problem": f"{type(e).__name__}: {e}"}, bad + 1
        print(json.dumps(shown, ensure_ascii=False, indent=1), flush=True)
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("sheets", nargs="+")
    r.add_argument("--out")
    r.add_argument("--budget-usd", type=float, required=True,
                   help="the total the user approved after seeing `estimate`; generation stops before going over it")
    e = sub.add_parser("estimate")
    e.add_argument("sheets", nargs="+")
    e.add_argument("--out")
    s = sub.add_parser("send")
    s.add_argument("project")
    s.add_argument("--wait", type=int, default=540)
    s.add_argument("--budget-usd", type=float, required=True)
    q = sub.add_parser("request")
    q.add_argument("sheets", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        return run(a.sheets, a.out, a.budget_usd)
    if a.cmd == "estimate":
        return estimate(a.sheets, a.out)
    if a.cmd == "request":
        return request(a.sheets)
    import send
    return send.main(Path(a.project), a.wait, a.budget_usd)


if __name__ == "__main__":
    sys.exit(main())
