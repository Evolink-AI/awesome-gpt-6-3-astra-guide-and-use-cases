#!/usr/bin/env python3
"""gpt-image 2.6 through EvoLink: several input images + one prompt -> images.

python3 gimg.py --estimate [--out DIR] JOB.json [JOB.json …]           price of each job (free), nothing generated
python3 gimg.py --budget-usd N [--out DIR] JOB.json [JOB.json …]       generate, inside the N US dollars approved
    job: {"name", "prompt", "images": [paths, Image 1 first], "size": "1536x864", "n": 1}
Leave "images" out for a plain text-to-image generation (character sheets, props, sets).
Model gpt-image-2.6-sunburst (a job's "model" wins; gpt-image-2.6-flare is the faster one), quality high unless the job
says otherwise. Writes DIR/<name>.png (…_2.png) and DIR/<name>.json (DIR defaults to ./out). A job whose DIR/<name>.json
says ok is skipped; delete that file to draw it again. Four jobs run at once.
Every job goes through film-crew/backends/scripts/evolink.py: local images are uploaded with `evolink upload` (free),
`evolink estimate` gives the price, and `evolink generate image --quote … --confirm` runs only while the quotes stay
inside --budget-usd. Sign-in is `evolink auth login` (browser); no key is read.
EvoLink docs: https://evolink.ai/docs/en/api-manual/image-series/gpt-image-2.6/gpt-image-2.6-image-generation
(read 2026-12-20).
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
_CREW = Path(__file__).resolve().parents[2] / "film-crew" / "backends"
for _p in (_CREW / "scripts", _CREW / "local"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import evolink  # noqa: E402

DEFAULT_MODEL = evolink.IMAGE_MODELS[0]
OUT = Path("out")


def image_job(job: dict) -> dict:
    """The job as an image sheet for the backend (gimg jobs are always images, even with no image-only field)."""
    return {**job, "kind": "image"}


def one(path: str, client: evolink.Client) -> bool:
    return evolink.run_image(image_job(json.loads(Path(path).read_text())), OUT, client)


def estimate(paths: list[str]) -> float:
    client, total = evolink.Client(None), 0.0
    for p in paths:
        q = evolink.estimate(image_job(json.loads(Path(p).read_text())), OUT, client)
        total += q["usd"]
        print(f"{q['name']} | {q['model']} | {q['usd']:.3f} USD | {q['credits']:.2f} credits", flush=True)
    print(f"total {total:.2f} USD (public default price; billed by tokens, settled at the tokens used). "
          f"After the user approves: gimg.py --budget-usd {total:.2f} …")
    return total


def main(args: list[str]) -> int:
    global OUT
    if "--out" in args:
        i = args.index("--out")
        OUT = Path(args[i + 1])
        del args[i:i + 2]
    if "--estimate" in args:
        args.remove("--estimate")
        estimate(args)
        return 0
    budget = None
    if "--budget-usd" in args:
        i = args.index("--budget-usd")
        budget = float(args[i + 1])
        del args[i:i + 2]
    if not budget:
        raise SystemExit("no approved budget: run gimg.py --estimate first, show the user the total, then --budget-usd N")
    OUT.mkdir(parents=True, exist_ok=True)
    client = evolink.Client(budget)
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda p: one(p, client), args))
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
