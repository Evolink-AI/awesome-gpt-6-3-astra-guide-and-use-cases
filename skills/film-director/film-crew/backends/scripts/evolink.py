"""EvoLink backend: every video and image model of the job sheets through the EvoLink CLI (`evolink`, stdlib only).

This file replaces the four vendor adapters of the original plugin (bailian.py, ark_video.py, minimax_video.py,
openai_image.py and their shared tasks.py). Authentication is the CLI's own browser login (`evolink auth login`): this
code reads no API key, writes none and prints none.

Fields were checked on 2026-12-20 with EvoLink CLI 0.9.0: `evolink models schema <model>` for Wan 3.0, HappyHorse 1.1,
Seedance 2.5 and MiniMax H3-Max; Seedance 2.6 and GPT Image 2.6 have no versioned schema in the CLI yet ("parameters
not documented"), so their fields come from the EvoLink API docs read the same day:
  https://evolink.ai/docs/en/api-manual/video-series/seedance/seedance-2.6/seedance-2.6-image-to-video (and the
  -text-to-video, -reference-to-video, -video-extend pages next to it)
  https://evolink.ai/docs/en/api-manual/image-series/gpt-image-2.6/gpt-image-2.6-image-generation
  https://evolink.ai/docs/en/cli/workflows (upload, estimate, generate, tasks wait, download)

One job, in order (the same order as EvoLink's own rule "estimate first, generate after approval"):
  1. every local file the sheet names is uploaded with `evolink upload` (free; the link lasts about 72 h, receipts are
     kept in logs/evolink/uploads.json and reused while valid); "@NAME" is the last frame of the earlier clip
     OUT/NAME.mp4, cut with ffmpeg (EvoLink returns no official last frame) and uploaded the same way;
  2. `evolink estimate --model M --input-file logs/evolink/<name>.input.json` (free) gives a quote id and a price;
  3. only if the price fits inside the budget the user approved: `evolink generate video|image --quote ID --confirm`;
  4. `evolink tasks wait TASK_ID`, then `evolink download TASK_ID --output OUT/<name>.mp4` (or .png).
The generate step is run without --wait so the task id is saved before waiting: a generate whose answer was lost is
never sent again (the state stays "dispatching"; recover it with `evolink tasks resume --quote ID`).

Three functions, as in the original adapters: problem(job), run(jobs, out, client), request(job).
request() prints the CLI commands and the input JSON that would be used and runs nothing.

Leaves, per video job: OUT/<name>.json (state), OUT/<name>.mp4, logs/results.jsonl (one line per job),
logs/evolink/<name>.input.json and <name>.quote.json. Per image job: OUT/<name>.png (..._2.png for n > 1) and
OUT/<name>.json.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import machine

RESULTS = Path("logs") / "results.jsonl"
WORK = Path("logs") / "evolink"
WAIT_S, WAIT_ROUNDS = 1800, 6          # tasks wait: seconds per round, rounds before giving up the local wait
DONE, BAD_END = {"completed", "succeeded", "success"}, {"failed", "cancelled", "canceled", "expired"}
PLACEHOLDER = "https://example.invalid/{name}.last_frame.png"  # only in estimates made before NAME has a clip
_lock = threading.Lock()

# ---------- which EvoLink model ----------

# sheet "model" (a family) -> feed -> EvoLink model id. Feeds come from sheets.feed().
VIDEO = {
    "wan3.0": {"t2v": "wan3.0-text-to-video", "first_frame": "wan3.0-image-to-video",
               "first_last": "wan3.0-image-to-video", "refs": "wan3.0-reference-video",
               "ref_video": "wan3.0-reference-video"},
    "wan3.0-prime": {"t2v": "wan3.0-prime-text-to-video", "first_frame": "wan3.0-prime-image-to-video",
                     "first_last": "wan3.0-prime-image-to-video", "refs": "wan3.0-prime-reference-video",
                     "ref_video": "wan3.0-prime-reference-video"},
    "happyhorse-1.1": {"t2v": "happyhorse-1.1-text-to-video", "first_frame": "happyhorse-1.1-image-to-video",
                       "refs": "happyhorse-1.1-reference-to-video"},
    "seedance-2.6": {"t2v": "seedance-2.6-text-to-video", "first_frame": "seedance-2.6-image-to-video",
                     "first_last": "seedance-2.6-image-to-video", "refs": "seedance-2.6-reference-to-video",
                     "ref_video": "seedance-2.6-reference-to-video"},
    "seedance-2.5": {"t2v": "seedance-2.5-text-to-video", "first_frame": "seedance-2.5-image-to-video",
                     "first_last": "seedance-2.5-image-to-video", "refs": "seedance-2.5-reference-to-video",
                     "ref_video": "seedance-2.5-reference-to-video"},
    "minimax-h3": {"t2v": "minimax-h3-max-text-to-video", "first_frame": "minimax-h3-max-image-to-video",
                   "first_last": "minimax-h3-max-image-to-video", "refs": "minimax-h3-max-reference-to-video",
                   "ref_video": "minimax-h3-max-reference-to-video"},
}
# names the original sheets used -> family (a sheet without "model" is Wan 3.0, as before)
ALIASES = {"": "wan3.0", "wan3.0-video": "wan3.0", "wan3.0-video-prime": "wan3.0-prime",
           "doubao-seedance-2-5-260628": "seedance-2.5", "MiniMax-H3-Max": "minimax-h3",
           "happyhorse-1.1-t2v": "happyhorse-1.1-text-to-video", "happyhorse-1.1-i2v": "happyhorse-1.1-image-to-video",
           "happyhorse-1.1-r2v": "happyhorse-1.1-reference-to-video"}
# video extension: a reference video (the clip to extend, prompt "extend @video1 ...") plus optional images
EXTEND = {"seedance-2.6-video-extend": "seedance-2.6", "seedance-2.5-video-extend": "seedance-2.5"}
IMAGE_MODELS = ("gpt-image-2.6-sunburst", "gpt-image-2.6-flare")   # sunburst: the default (more detail)
GONE = {"seedance-2.0": "seedance-2.6", "doubao-seedance-2-0-260128": "seedance-2.6"}


def video_model(job: dict, feed: str) -> tuple[str, str]:
    """(family, EvoLink model id) for a video sheet and its feed; ValueError when the model cannot take that feed."""
    name, raw = job.get("name"), str(job.get("model") or "")
    if raw in GONE:
        raise ValueError(f"{name}: {raw} is not routed by this backend; write \"model\": \"{GONE[raw]}\" "
                         "(or \"seedance-2.5\")")
    raw = ALIASES.get(raw, raw)
    if raw in VIDEO:
        family = raw
        if feed not in VIDEO[family]:
            raise ValueError(f"{name}: {family} takes {sorted(VIDEO[family])}, not {feed}")
        return family, VIDEO[family][feed]
    if raw in EXTEND:
        if feed != "ref_video":
            raise ValueError(f"{name}: {raw} needs a reference_video (the clip to extend)")
        return EXTEND[raw], raw
    for family, table in VIDEO.items():
        if raw in table.values():
            if table.get(feed) != raw:
                raise ValueError(f"{name}: {raw} does not take this input ({feed}); use {table.get(feed) or family}")
            return family, raw
    raise ValueError(f"{name}: no EvoLink route for video model {raw!r}")


def known(model: str) -> bool:
    """Whether sheets.backend() should send this model name here."""
    m = ALIASES.get(model, model)
    return (m in VIDEO or m in EXTEND or m in GONE or m in IMAGE_MODELS or m.startswith("gpt-image")
            or any(m in t.values() for t in VIDEO.values()))


# ---------- what goes into the input JSON ----------

def sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ref(value) -> dict:
    """A media field of the sheet as it is planned: a local file (path + sha256, checked again before upload), a public
    link, or "@NAME" (the last frame of the earlier clip NAME)."""
    v = str(value)
    if v.startswith("@"):
        return {"last_frame_of": v[1:]}
    if v.startswith(("http://", "https://")):
        return {"url": v}
    return {"path": v, "sha256": sha256(v)}


def _duration(job: dict, lo: int, hi: int, required: bool = False, default: int = 5) -> int:
    if required and "duration" not in job:
        raise ValueError(f"{job.get('name')}: duration is required")
    d = int(job.get("duration", default))
    if not lo <= d <= hi:
        raise ValueError(f"{job.get('name')}: duration must be {lo}..{hi} s")
    return d


def _pick(job: dict, field: str, value: str, allowed: tuple, what: str) -> str:
    if value not in allowed:
        raise ValueError(f"{job.get('name')}: {what} {value!r} not in {allowed}")
    return value


def _dropped(job: dict, keys: tuple) -> list:
    """Sheet fields this EvoLink model has no slot for, listed only when they would change the result (a false
    prompt_extend or return_last_frame, or audio left on, is what EvoLink does anyway)."""
    noop = {"prompt_extend": False, "return_last_frame": False, "audio": True}
    return [k for k in keys if k in job and not (k in noop and bool(job[k]) == noop[k])]


def rewrite_seedance(job: dict) -> dict:
    """What a plain sheet needs for Seedance on EvoLink: no seed (Seedance has no seed field), lower-case resolution,
    image N / video N called @imageN / @videoN in the prompt (the tags EvoLink's Seedance docs ask for; @图片N from
    the original Ark rewrite becomes @imageN too). Applying it to a sheet already rewritten changes nothing."""
    job = {k: v for k, v in job.items() if k != "seed"}
    if "resolution" in job:
        job["resolution"] = str(job["resolution"]).lower()
    p = job.get("prompt") or ""
    p = re.sub(r"@?图片(\d+)", r"@image\1", p)
    p = re.sub(r"@?图(\d+)", r"@image\1", p)
    p = re.sub(r"@?视频(\d+)", r"@video\1", p)
    job["prompt"] = p
    return job


def rewrite_happyhorse_refs(prompt: str) -> str:
    """HappyHorse 1.1 reference-to-video on EvoLink names the images character1, character2 … in the prompt; the
    original sheets wrote [Image 1] or 图1. Idempotent."""
    prompt = re.sub(r"\[Image (\d+)\]", r"character\1", prompt)
    return re.sub(r"图(\d+)", r"character\1", prompt)


SEEDANCE_RATIOS = ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive")
WAN_RATIOS = ("adaptive", "16:9", "9:16", "1:1", "4:3", "3:4")
HH_RATIOS = ("16:9", "9:16", "1:1", "4:3", "3:4", "4:5", "5:4", "9:21", "21:9")
MM_RATIOS = ("16:9", "21:9", "4:3", "1:1", "3:4", "9:16")


def seedance_input(job: dict, family: str, model: str, feed: str) -> tuple[dict, list]:
    job = rewrite_seedance(job)
    name = job.get("name")
    if not job["prompt"]:
        raise ValueError(f"{name}: empty prompt")
    qualities = ("720p", "1080p", "4k") if family == "seedance-2.6" else ("480p", "720p", "1080p")
    inp = {"prompt": job["prompt"], "duration": _duration(job, 4, 30, required=True),
           "quality": _pick(job, "resolution", job.get("resolution", "720p"), qualities, f"{family} resolution"),
           "generate_audio": bool(job.get("audio", True))}
    refs = job.get("reference_images") or []
    if len(refs) > 30:
        raise ValueError(f"{name}: at most 30 reference images")
    if feed in ("first_frame", "first_last"):          # image-to-video: 1 image = first frame, 2 = first and last
        inp["image_urls"] = [ref(job[k]) for k in ("first_frame", "last_frame") if job.get(k)]
        inp["aspect_ratio"] = "adaptive"                 # the only value image-to-video takes
    else:
        if refs:
            inp["image_urls"] = [ref(p) for p in refs]  # @image1, @image2, … in order
        if job.get("reference_video"):
            inp["video_urls"] = [ref(job["reference_video"])]   # @video1
        ratio = "adaptive" if model.endswith("video-extend") else job.get("ratio", "16:9")
        inp["aspect_ratio"] = _pick(job, "ratio", ratio, SEEDANCE_RATIOS, "ratio")
    return inp, _dropped(job, ("prompt_extend", "return_last_frame"))


def minimax_input(job: dict, feed: str) -> tuple[dict, list]:
    name, prompt = job.get("name"), job.get("prompt") or ""
    if not prompt:
        raise ValueError(f"{name}: empty prompt")
    if len(prompt) > 7000:
        raise ValueError(f"{name}: the prompt is longer than 7000 characters")
    inp = {"prompt": prompt, "duration": _duration(job, 5, 15, required=True),
           "quality": _pick(job, "resolution", str(job.get("resolution", "768p")).lower(), ("480p", "768p"),
                            "resolution")}
    refs = job.get("reference_images") or []
    if len(refs) > 9:
        raise ValueError(f"{name}: at most 9 reference images")
    if feed in ("first_frame", "first_last"):
        inp["image_start"] = ref(job["first_frame"])
        if job.get("last_frame"):
            inp["image_end"] = ref(job["last_frame"])
    elif feed in ("refs", "ref_video"):
        if refs:
            inp["image_urls"] = [ref(p) for p in refs]  # Image 1, Image 2 … (图1, 图2 in the sheets)
        if job.get("reference_video"):
            inp["video_urls"] = [ref(job["reference_video"])]
        inp["aspect_ratio"] = _pick(job, "ratio", job.get("ratio", "16:9"), ("adaptive",) + MM_RATIOS, "ratio")
    else:
        ratio = job.get("ratio", "16:9")
        if ratio == "adaptive":
            raise ValueError(f"{name}: text-to-video needs a ratio other than adaptive")
        inp["aspect_ratio"] = _pick(job, "ratio", ratio, MM_RATIOS, "ratio")
    return inp, _dropped(job, ("seed", "audio", "prompt_extend", "return_last_frame"))


def happyhorse_input(job: dict, feed: str) -> tuple[dict, list]:
    name = job.get("name")
    if not job.get("prompt"):
        raise ValueError(f"{name}: empty prompt")
    if job.get("last_frame") or job.get("reference_video"):
        raise ValueError(f"{name}: happyhorse-1.1 has no last frame or reference video")
    inp = {"prompt": job["prompt"], "duration": _duration(job, 3, 15),
           "quality": _pick(job, "resolution", str(job.get("resolution", "1080p")).lower(), ("720p", "1080p"),
                            "happyhorse-1.1 resolution")}
    if feed == "first_frame":
        inp["image_urls"] = [ref(job["first_frame"])]   # follows the frame's ratio: no aspect_ratio
    else:
        ratio = job.get("ratio", "16:9")
        inp["aspect_ratio"] = _pick(job, "ratio", "16:9" if ratio == "adaptive" else ratio, HH_RATIOS, "ratio")
        if feed == "refs":
            refs = job["reference_images"]
            if len(refs) > 9:
                raise ValueError(f"{name}: at most 9 reference images")
            inp["image_urls"] = [ref(p) for p in refs]
            inp["prompt"] = rewrite_happyhorse_refs(inp["prompt"])
    if job.get("seed") is not None:
        inp["seed"] = int(job["seed"])
    return inp, _dropped(job, ("audio", "prompt_extend", "return_last_frame"))


WAN_MAX_CLIP_S = 15  # this backend's cap per clip, as in the original; EvoLink's Wan 3.0 takes up to 30


def wan_input(job: dict, feed: str) -> tuple[dict, list]:
    name = job.get("name")
    if not job.get("prompt"):
        raise ValueError(f"{name}: empty prompt")
    has_media = feed != "t2v"
    inp = {"prompt": job["prompt"], "duration": _duration(job, 2, WAN_MAX_CLIP_S),
           "quality": _pick(job, "resolution", str(job.get("resolution", "1080p")).lower(),
                            ("480p", "720p", "1080p"), "resolution"),
           "aspect_ratio": _pick(job, "ratio", job.get("ratio", "adaptive" if has_media else "16:9"), WAN_RATIOS,
                                 "ratio"),
           "generate_audio": bool(job.get("audio", True))}
    refs = job.get("reference_images") or []
    if len(refs) > 10:
        raise ValueError(f"{name}: at most 10 reference images")
    if feed in ("first_frame", "first_last"):
        inp["image_start"] = ref(job["first_frame"])
        if job.get("last_frame"):
            inp["image_end"] = ref(job["last_frame"])
    else:
        if refs:
            inp["image_urls"] = [ref(p) for p in refs]  # 图1 / Image 1, … in order
        if job.get("reference_video"):
            inp["video_urls"] = [ref(job["reference_video"])]  # 视频1 / Video 1
    if job.get("seed") is not None:
        inp["seed"] = int(job["seed"])
    return inp, _dropped(job, ("prompt_extend", "return_last_frame"))


IMAGE_QUALITY = ("low", "medium", "high", "xhigh", "max")


def image_input(job: dict) -> tuple[str, dict]:
    name, model = job.get("name"), job.get("model") or IMAGE_MODELS[0]
    if model not in IMAGE_MODELS:
        raise ValueError(f"{name}: no EvoLink route for image model {model!r}; use one of {IMAGE_MODELS}")
    if not job.get("prompt"):
        raise ValueError("prompt is required")
    images = job.get("images") or []
    if len(images) > 16:
        raise ValueError("at most 16 input images")
    size = str(job.get("size", "1536x864"))
    if re.fullmatch(r"\d+[x×]\d+", size):
        w, h = (int(x) for x in re.split(r"[x×]", size))
        if w % 16 or h % 16 or not 655_360 <= w * h <= 8_294_400:
            raise ValueError(f"{name}: size {size}: both sides must be multiples of 16, 655,360..8,294,400 pixels")
    inp = {"prompt": job["prompt"], "size": size,
           "quality": _pick(job, "quality", job.get("quality", "high"), IMAGE_QUALITY, "quality"),
           "n": int(job.get("n", 1))}
    if images:
        inp["image_urls"] = [ref(p) for p in images]  # Image 1 first
    return model, inp


def build_payload(job: dict) -> dict:
    """{"model", "kind", "feed", "input", "dropped"}: the EvoLink input with every file still a reference (ref()).
    Raises ValueError when no EvoLink model takes the sheet. Reads the media files (sha256), sends nothing."""
    import sheets  # here, not at the top: sheets imports this module
    kind, feed = sheets.kind(job), sheets.feed(job)
    if kind == "image":
        model, inp = image_input(job)
        return {"model": model, "kind": "image", "feed": feed, "input": inp, "dropped": []}
    family, model = video_model(job, feed)
    if family.startswith("seedance"):
        inp, dropped = seedance_input(job, family, model, feed)
    elif family == "minimax-h3":
        inp, dropped = minimax_input(job, feed)
    elif family == "happyhorse-1.1":
        inp, dropped = happyhorse_input(job, feed)
    else:
        inp, dropped = wan_input(job, feed)
    return {"model": model, "kind": "video", "feed": feed, "input": inp, "dropped": dropped}


# ---------- running the CLI ----------

def log(event: str, **fields) -> None:
    print(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event, **fields},
                     ensure_ascii=False), flush=True)


class Client:
    """Runs `evolink … --json` and keeps the spending inside the budget the user approved (US dollars, public price of
    each quote). budget_usd=None: estimates only, generate is refused."""

    def __init__(self, budget_usd: float | None = None, binary: str | None = None):
        self.budget, self.spent, self.binary = budget_usd, 0.0, binary or machine.EVOLINK
        self._lock = threading.Lock()

    def cli(self, args: list[str], timeout: float = 600) -> dict:
        p = subprocess.run([self.binary, *args, "--json"], capture_output=True, text=True, timeout=timeout)
        try:
            return json.loads(p.stdout, strict=False)
        except json.JSONDecodeError:
            return {"ok": False, "error": {"message": (p.stdout or p.stderr or "no output")[:600]}}

    def reserve(self, usd: float, name: str) -> None:
        with self._lock:
            if self.budget is None:
                raise RuntimeError(f"{name}: no approved budget: show the estimate to the user, then pass --budget-usd")
            if self.spent + usd > self.budget + 1e-9:
                raise RuntimeError(f"{name}: {usd:.2f} USD would bring this run to {self.spent + usd:.2f} USD, over the "
                                   f"approved {self.budget:.2f} USD; show the new estimate to the user first")
            self.spent += usd


def save(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1))
    tmp.replace(path)


def probe(video: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height,r_frame_rate,nb_frames",
                          "-of", "json", str(video)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def last_frame(video: Path, dst: Path) -> Path:
    """The last frame of a clip as a PNG (raw pixels, not a screenshot), for a "@NAME" first frame."""
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-sseof", "-1", "-i", str(video), "-update", "1",
                    str(dst)], check=True)
    return dst


def stamp(t: float | None = None) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t or time.time()))


def _future(iso: str | None, margin_s: float) -> bool:
    if not iso:
        return False
    try:
        t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (t - datetime.now(timezone.utc)).total_seconds() > margin_s


def upload(path: str, digest: str, client: Client) -> str:
    """The EvoLink link of a local file: a saved receipt still valid for 2 h, or a new `evolink upload` (free)."""
    if sha256(path) != digest:
        raise RuntimeError(f"{path} changed after the job was planned")
    book = WORK / "uploads.json"
    with _lock:
        receipts = json.loads(book.read_text()) if book.exists() else {}
        r = receipts.get(digest)
        if r and _future(r.get("expires_at"), 7200):
            return r["file_url"]
    d = client.cli(["upload", str(Path(path).resolve())], timeout=600)
    if not d.get("ok") or not d.get("file_url"):
        raise RuntimeError(f"upload failed for {path}: {(d.get('error') or {}).get('message') or d}")
    with _lock:
        receipts = json.loads(book.read_text()) if book.exists() else {}
        receipts[digest] = {k: d.get(k) for k in ("file_url", "upload_id", "file_id", "expires_at")} | {"path": path}
        save(book, receipts)
    log("uploaded", path=path, upload_id=d.get("upload_id"))
    return d["file_url"]


def wire_input(inp: dict, out: Path | None, client: Client | None, placeholder_ok: bool = False) -> tuple[dict, bool]:
    """The input JSON to send: every reference replaced by a link. (input, used_placeholder)."""
    used = False

    def link(r: dict) -> str:
        nonlocal used
        if "url" in r:
            return r["url"]
        if "last_frame_of" in r:
            name = r["last_frame_of"]
            clip = out / f"{name}.mp4" if out else None
            if clip is None or not clip.exists():
                if placeholder_ok:
                    used = True
                    return PLACEHOLDER.format(name=name)
                raise ValueError(f"no clip for {name}: run {name} first (its last frame is the first frame here)")
            png = last_frame(clip, out / f"{name}.last_frame.png")
            return upload(str(png), sha256(png), client)
        return upload(r["path"], r["sha256"], client)

    wire = {}
    for k, v in inp.items():
        if isinstance(v, dict):
            wire[k] = link(v)
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            wire[k] = [link(x) for x in v]
        else:
            wire[k] = v
    return wire, used


OUT_TOKENS_1MP = {"low": 824, "medium": 1449, "high": 1756, "xhigh": 3122, "max": 7024}  # EvoLink GPT Image 2.6 docs


def image_tokens(path: str) -> int:
    """A rough count of the input tokens of one reference image, for the estimate only (the charge settles at the
    tokens the task reports): OpenAI's tile rule, 85 + 170 per 512-px tile after fitting 2048 and a 768 short side."""
    s = probe(Path(path))["streams"][0]
    w, h = float(s["width"]), float(s["height"])
    k = min(1.0, 2048 / max(w, h))
    w, h = w * k, h * k
    k = min(1.0, 768 / min(w, h))
    return 85 + 170 * math.ceil(w * k / 512) * math.ceil(h * k / 512)


def pricing_parameters(inp: dict, model: str = "") -> dict:
    """What estimate cannot measure itself. Videos: the seconds of a reference video (billed with the output on the
    reference-video and extension models), measured with ffprobe on the local file. GPT Image 2.6 (billed by tokens):
    expected output tokens from quality and size (EvoLink's table at 1024x1024, scaled by pixels), text tokens from the
    prompt length and input-image tokens from image_tokens(); a reference price, settled at the actual tokens."""
    if model.startswith("gpt-image"):
        size, n = str(inp.get("size", "auto")), int(inp.get("n", 1))
        wh = re.fullmatch(r"(\d+)[x×](\d+)", size)
        pixels = int(wh[1]) * int(wh[2]) if wh else 1024 * 1024
        imgs = [r for r in inp.get("image_urls") or [] if "path" in r]
        return {"image_output_tokens": n * math.ceil(OUT_TOKENS_1MP[inp.get("quality", "medium")] * pixels / 1024 ** 2),
                "text_input_tokens": n * max(1, math.ceil(len(inp["prompt"].encode("utf-8")) / 3)),
                "image_input_tokens": sum(image_tokens(r["path"]) for r in imgs),
                "image_cached_input_tokens": 0, "text_cached_input_tokens": 0}
    vids = inp.get("video_urls") or []
    secs = 0
    for v in vids:
        if "path" not in v:
            raise ValueError("a reference video given as a link: measure its seconds and pass them in the sheet as a "
                             "local file instead")
        secs += math.ceil(float(probe(Path(v["path"]))["format"]["duration"]))
    return {"input_seconds": secs} if vids else {}


def _err(d: dict) -> str:
    e = d.get("error") or {}
    det = (e.get("details") or {}).get("estimate") or {}
    extra = d.get("problems") or det.get("possible_extras") or ""
    return f"{e.get('code', '')} {e.get('message', '')} {extra}".strip() or json.dumps(d, ensure_ascii=False)[:400]


def estimate(job: dict, out: Path, client: Client, placeholder_ok: bool = True) -> dict:
    """Upload (free) and `evolink estimate` (free) one sheet; save and return the quote."""
    payload = build_payload(job)
    wire, used = wire_input(payload["input"], out, client, placeholder_ok)
    WORK.mkdir(parents=True, exist_ok=True)
    f = WORK / f"{job['name']}.input.json"
    f.write_text(json.dumps(wire, ensure_ascii=False, indent=1))
    args = ["estimate", "--model", payload["model"], "--input-file", str(f)]
    pp = pricing_parameters(payload["input"], payload["model"])
    if pp:
        args += ["--pricing-parameters", json.dumps(pp)]
    d = client.cli(args, timeout=180)
    if not d.get("ok") or not d.get("quote_id"):
        raise ValueError(f"{job['name']}: estimate refused: {_err(d)}")
    amounts = d.get("amounts") or {}
    quote = {"name": job["name"], "model": payload["model"], "feed": payload["feed"], "quote_id": d["quote_id"],
             "usd": float(amounts.get("usd") or 0), "credits": float(amounts.get("credits") or 0),
             "expires_at": d.get("expires_at"), "input_valid": d.get("input_valid"), "problems": d.get("problems"),
             "warnings": d.get("warnings"), "input_sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
             "placeholder": used, "pricing_parameters": pp, "dropped": payload["dropped"], "estimated": stamp()}
    save(WORK / f"{job['name']}.quote.json", quote)
    return quote


def fresh_quote(job: dict, out: Path, client: Client) -> dict:
    """The saved quote when it still holds for this exact input (and more than a minute), else a new estimate."""
    saved = WORK / f"{job['name']}.quote.json"
    if saved.exists():
        q = json.loads(saved.read_text())
        payload = build_payload(job)
        wire, used = wire_input(payload["input"], out, client, placeholder_ok=False)
        same = hashlib.sha256(json.dumps(wire, ensure_ascii=False, indent=1).encode()).hexdigest() == q["input_sha256"]
        if same and not q.get("placeholder") and not used and _future(q.get("expires_at"), 60):
            return q
    return estimate(job, out, client, placeholder_ok=False)


def task_of(d: dict) -> dict:
    return d.get("task") if isinstance(d.get("task"), dict) else d


def submit(state: dict, path: Path, job: dict, out: Path, client: Client) -> None:
    if state.get("status"):
        q = (state.get("quote") or {}).get("quote_id", "QUOTE_ID")
        raise RuntimeError(f"{state['name']}: an earlier generate has no task id; review before resubmitting "
                           f"(evolink tasks resume --quote {q})")
    quote = fresh_quote(job, out, client)
    client.reserve(quote["usd"], job["name"])
    state.update(status="dispatching", quote={k: quote[k] for k in ("quote_id", "usd", "credits", "expires_at")})
    save(path, state)  # never send a generate whose answer was lost again
    d = client.cli(["generate", state["payload"]["kind"], "--quote", quote["quote_id"], "--confirm"], timeout=300)
    task_id = d.get("task_id") or task_of(d).get("id")
    if not task_id:
        raise RuntimeError(f"{state['name']}: generate returned no task id: {_err(d)}")
    state.update(task_id=task_id, status="SUBMITTED", submitted_utc=time.time(), timing={"submit_time": stamp()})
    save(path, state)
    log("submitted", name=state["name"], task_id=task_id, model=state["payload"]["model"], usd=quote["usd"])


def wait(state: dict, path: Path, client: Client) -> dict:
    for _ in range(WAIT_ROUNDS):
        d = client.cli(["tasks", "wait", state["task_id"], "--timeout", str(WAIT_S)], timeout=WAIT_S + 120)
        task = task_of(d)
        status = str(task.get("status") or d.get("status") or "").lower()
        if status in DONE:
            return task
        if status in BAD_END:
            state.update(status="FAILED", failure={"status": status, "error": task.get("error") or d.get("error")})
            state.setdefault("timing", {})["end_time"] = stamp()
            save(path, state)
            raise RuntimeError(f"{state['name']}: {status} {state['failure']['error']}")
        state["status"] = (status or "processing").upper()
        save(path, state)
    raise RuntimeError(f"{state['name']}: still {state['status']} after {WAIT_ROUNDS * WAIT_S} s; run again to keep waiting")


def run_job(job: dict, out: Path, client: Client) -> dict:
    """One video job: estimate (or the saved quote), generate once inside the budget, wait, download. Returns the
    saved state."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{job['name']}.json"
    planned = build_payload(job)
    state = json.loads(path.read_text()) if path.exists() else {
        "name": job["name"], "job": {k: str(v) if isinstance(v, Path) else v for k, v in job.items()}, "payload": planned}
    if state["payload"] != planned:
        raise RuntimeError(f"{job['name']}: an earlier job with this name had other parameters; use a new name")
    if state.get("status") == "DOWNLOADED":
        return state
    if not state.get("task_id"):
        submit(state, path, job, out, client)
    task = wait(state, path, client)
    video = out / f"{job['name']}.mp4"
    if not video.exists():
        d = client.cli(["download", state["task_id"], "--output", str(video)], timeout=900)
        if not video.exists():
            raise RuntimeError(f"{job['name']}: download failed: {_err(d)}")
    media = probe(video)
    secs = media.get("format", {}).get("duration")
    q = state.get("quote") or {}
    state.update(status="DOWNLOADED", media=media,
                 usage={"duration": round(float(secs)) if secs else planned["input"].get("duration"),
                        "usd": q.get("usd"), "credits": q.get("credits"), "task": task.get("usage")})
    state.setdefault("timing", {})["end_time"] = stamp()
    save(path, state)
    log("downloaded", name=job["name"], usage=state["usage"], timing=state["timing"])
    return state


def one(job: dict, client: Client, out: Path, results: Path = RESULTS) -> bool:
    """Run one video job to the end and append its outcome to `results`. A broken wait only resumes waiting (no new
    generate); a failed task or a refused estimate is recorded and not retried."""
    state_path, ok, err, state = out / f"{job['name']}.json", False, "", None
    for _ in range(30):
        try:
            state, ok = run_job(job, out, client), True
            break
        except Exception as e:  # noqa: BLE001 - decide below whether it is the task or the connection
            err = f"{type(e).__name__}: {e}"[:600]
            state = json.loads(state_path.read_text()) if state_path.exists() else {}
            if state.get("task_id") and state.get("status") != "FAILED":
                log("wait_error_resuming", name=job["name"], error=err)
                time.sleep(30)
                continue
            break
    results.parent.mkdir(parents=True, exist_ok=True)
    with _lock, results.open("a") as f:
        f.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "name": job["name"], "ok": ok,
                            "usage": (state or {}).get("usage") if ok else None, "error": None if ok else err,
                            "task_id": (state or {}).get("task_id")}, ensure_ascii=False) + "\n")
    return ok


def run_image(job: dict, out: Path, client: Client) -> bool:
    """One image job. A job whose OUT/<name>.json says ok is skipped; delete that file to draw it again."""
    out.mkdir(parents=True, exist_ok=True)
    path, t = out / f"{job['name']}.json", time.time()
    state = json.loads(path.read_text()) if path.exists() else {}
    if state.get("ok"):
        return True
    try:
        payload = build_payload(job)
        if state.get("status") == "FAILED" or state.get("job") != job:
            state = {}
        state.update(name=job["name"], ok=False, job=job, payload=payload)
        if not state.get("task_id"):
            submit(state, path, job, out, client)
        wait(state, path, client)
        n = 0
        for i in range(1, max(1, int(payload["input"].get("n", 1))) + 1):
            dst = out / (f"{job['name']}.png" if i == 1 else f"{job['name']}_{i}.png")
            if not dst.exists():
                client.cli(["download", state["task_id"], "--output", str(dst), "--index", str(i)], timeout=600)
            n += dst.exists()
        if not n:
            raise RuntimeError("download failed: no image came back")
        q = state.get("quote") or {}
        state.update(ok=True, status="DOWNLOADED", images=n, usage={"usd": q.get("usd"), "credits": q.get("credits")},
                     seconds=round(time.time() - t))
        save(path, state)
        print("done", job["name"], n, "images", round(time.time() - t), "s", flush=True)
        return True
    except Exception as e:  # noqa: BLE001 - record and go on with the other jobs
        state.update(ok=False, error=str(e)[:800], seconds=round(time.time() - t))
        save(path, state)
        print("FAILED", job["name"], str(e)[:400], flush=True)
        return False


def run(jobs: list[dict], out: Path, client: Client) -> list[bool]:
    """Run jobs, a few at once (machine.WORKERS). Videos: a job that already has OUT/<name>.mp4 is skipped."""
    import sheets
    out.mkdir(parents=True, exist_ok=True)
    images = [j for j in jobs if sheets.kind(j) == "image"]
    videos = [j for j in jobs if sheets.kind(j) != "image" and not (out / f"{j['name']}.mp4").exists()]
    with ThreadPoolExecutor(max(1, machine.WORKERS["evolink"])) as pool:
        done = list(pool.map(lambda j: one(j, client, out), videos))
        done += list(pool.map(lambda j: run_image(j, out, client), images))
    log("all_done", jobs=len(videos) + len(images), spent_usd=round(client.spent, 4))
    return done


def problem(job: dict) -> str:
    """Why EvoLink cannot take the sheet ("" when it can). Reads the media files, sends nothing."""
    try:
        build_payload(job)
    except (ValueError, OSError, KeyError) as e:
        return str(e)
    return ""


def request(job: dict) -> dict:
    """The CLI commands and the input JSON a real run would use, built by the same code; nothing is run, uploaded or
    written. Local files show as "<upload: PATH>"; their links exist only after `evolink upload`."""
    payload = build_payload(job)
    name, kind, out = job["name"], payload["kind"], "out" if payload["kind"] == "image" else "clips"
    files, shown, frames = [], {}, []

    def show(r: dict) -> str:
        if "url" in r:
            return r["url"]
        if "last_frame_of" in r:
            frames.append(r["last_frame_of"])
            return f"<upload: last frame of {out}/{r['last_frame_of']}.mp4>"
        files.append({"path": r["path"], "sha256": r["sha256"]})
        return f"<upload: {r['path']}>"

    for k, v in payload["input"].items():
        shown[k] = show(v) if isinstance(v, dict) else [show(x) for x in v] if (
            isinstance(v, list) and v and isinstance(v[0], dict)) else v
    inp_file = WORK / f"{name}.input.json"
    est = f"evolink estimate --model {payload['model']} --input-file {inp_file} --json"
    if payload["input"].get("video_urls"):
        est += " --pricing-parameters '{\"input_seconds\": <ffprobe seconds of the reference video>}'"
    elif kind == "image":
        est += " --pricing-parameters '{<expected tokens: see pricing_parameters()>}'"
    cmds = [f"ffmpeg -v error -sseof -1 -i {out}/{n}.mp4 -update 1 {out}/{n}.last_frame.png" for n in frames]
    cmds += [f"evolink upload {f['path']} --json" for f in files]
    cmds += [f"evolink upload {out}/{n}.last_frame.png --json" for n in frames]
    cmds += [est, f"evolink generate {kind} --quote <QUOTE_ID> --confirm --json   # only after the user approved the price",
             "evolink tasks wait <TASK_ID> --timeout 1800 --json"]
    if kind == "image":
        cmds += [f"evolink download <TASK_ID> --output {out}/{name}.png --index 1 --json"]
    else:
        cmds += [f"evolink download <TASK_ID> --output {out}/{name}.mp4 --json"]
    body = json.dumps(shown, ensure_ascii=False, sort_keys=True).encode()
    return {"model": payload["model"], "commands": cmds, "input_file": str(inp_file), "input": shown,
            "input_sha256": hashlib.sha256(body).hexdigest(), "files": files, "dropped": payload["dropped"]}
