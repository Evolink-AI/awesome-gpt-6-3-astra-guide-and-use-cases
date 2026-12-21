"""Video client for this skill's scripts (occut.py gen / chain): every job goes through EvoLink, by way of the backend
in ../../film-crew/backends/scripts/evolink.py (stdlib only).

The original sent Wan 3.0 and HappyHorse 1.1 to the DashScope API with a key; here the same job sheets go to EvoLink's
Wan 3.0 / HappyHorse 1.1 (and the other models the film-crew cards list), signed in with `evolink auth login` — no key
is read. Default model is still Wan 3.0 (`wan3.0-video` → EvoLink `wan3.0-*`); `wan3.0-video-prime` is the fast queue.

Every job is estimated first (free) and generated only while the quoted prices stay inside the budget the user
approved (Client(budget_usd)). The state of every job is saved before its generate, and a generate whose answer was
lost is never sent again (the job needs review); waiting resumes by task id.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
_CREW = Path(__file__).resolve().parents[2] / "film-crew" / "backends"
for _p in (_CREW / "scripts", _CREW / "local"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import evolink  # noqa: E402

MAX_CLIP_S = evolink.WAN_MAX_CLIP_S  # this skill's cap per clip for Wan; EvoLink's Wan 3.0 itself allows up to 30
Client = evolink.Client
build_payload = evolink.build_payload
probe = evolink.probe
log = evolink.log


def approved_budget(usd: float | None) -> float:
    """The budget the user approved (US dollars), required before anything is generated."""
    if usd is None or usd <= 0:
        raise SystemExit("no approved budget: estimate first (film-crew/backends/scripts/filmgen.py estimate …), show the "
                         "user the total, then pass --budget-usd")
    return float(usd)


def run_job(job: dict, out_dir: Path, client: Client, poll_s: float | None = None) -> dict:
    """Estimate, generate once inside the budget, wait and download one job. Returns the saved state (out_dir/<name>.json,
    out_dir/<name>.mp4). poll_s is kept for the old call signature; `evolink tasks wait` does the waiting."""
    return evolink.run_job(job, Path(out_dir), client)
