#!/usr/bin/env python3
"""按清单出图：一句构图提示词，只换主体。

用法:
  python3 gen_images.py <工程> --quote            只报价（报一张 × 张数），不花钱
  python3 gen_images.py <工程>                    出全部（已有的跳过）
  python3 gen_images.py <工程> --only 05 12       只出这几张
  python3 gen_images.py <工程> --redo 05 12 --note "lower the arc, emptier sky"
                                                  删掉重出，note 追加到提示词后面
  --model gemini-nano-banana-3（默认，2K 16:9 报价约 $0.045 / 张）
  --workers 3（默认；8 个并发会被限流）

提示词写进 gen/images/prompts.json，图在 gen/images/<id>.png。模板说明见 references/prompts.md。
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evl  # noqa: E402

FRAME = ("Ultra-detailed macro photograph, 16:9 landscape, symmetrical composition. "
         "{subject_clause} "
         "The curved top edge spans the full width of the frame like a gentle dome, entering from the lower-left "
         "and lower-right corners and rising to its single highest point exactly at the horizontal center, "
         "at exactly half of the frame height. Below the edge, the lower half of the frame is filled edge to edge "
         "with the surface in sharp, tactile detail: {material}. "
         "Above the edge, the upper half is a clean, smooth, completely empty {bg} background with a soft vignette, "
         "nothing in it. Soft directional light from above, rich color, high dynamic range, crisp focus at the "
         "center of the edge, subtle falloff at the far sides, premium editorial still-life look. "
         "No text, no letters, no logo, no watermark, no people, no hands, no border.")

SUBJECT = {
    "object": "Extreme close-up of the top of {s}, seen from a low eye-level angle so only its rounded top is visible.",
    "container": "Extreme close-up of {s}; we see only the round rim of the vessel and the surface inside it, "
                 "from a low eye-level angle, so the rim forms the curved edge.",
    "horizon": "A wide view of {s}, photographed so the land or water bulges like the curved edge of a small planet; "
               "the horizon line is the curved edge.",
}

ENDING = ("Ultra-detailed macro photograph, 16:9 landscape, symmetrical composition. Extreme close-up of {s}, "
          "seen from a low eye-level angle: the round rim of the vessel forms a gentle dome-shaped curved edge "
          "spanning the full width, highest exactly at the horizontal center at exactly half of the frame height. "
          "The vessel is filled to the brim with {liquid}; the liquid surface fills the lower half of the frame, "
          "calm and glossy with warm caustic highlights. Above the rim, the upper half is a clean, smooth, "
          "completely empty {bg} background, a few faint wisps of steam. Soft directional light, rich color, "
          "premium editorial still-life look. No text, no letters, no logo, no watermark, no people, no hands.")


def build_prompt(it, note=""):
    if it.get("role") == "ending":
        p = ENDING.format(s=it["subject_en"], liquid=it.get("liquid", "liquid"), bg=it["bg"])
    else:
        p = FRAME.format(subject_clause=SUBJECT[it["arc"]].format(s=it["subject_en"]),
                         material=it["material"], bg=it["bg"])
    if note:
        p += " " + note
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--quote", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--redo", nargs="*")
    ap.add_argument("--note", default="")
    ap.add_argument("--model", default="gemini-nano-banana-3")
    ap.add_argument("--quality", default="2K")
    ap.add_argument("--workers", type=int, default=3)  # 8 个并发会被限流
    a = ap.parse_args()

    proj = Path(a.project).resolve()
    items = json.loads((proj / "plan/list.json").read_text())["items"]
    img_dir = proj / "gen/images"
    pj = img_dir / "prompts.json"
    prompts = json.loads(pj.read_text()) if pj.exists() else {}

    pick = set(a.only or []) | set(a.redo or [])
    jobs = []
    for it in items:
        if pick and it["id"] not in pick:
            continue
        out = img_dir / f"{it['id']}.png"
        if a.redo and it["id"] in a.redo and out.exists():
            out.unlink()
        if out.exists():
            continue
        note = a.note if (a.redo and it["id"] in a.redo) else ""
        prompt = build_prompt(it, note)
        prompts[it["id"]] = prompt
        jobs.append((it, out, {"prompt": prompt, "size": "16:9", "quality": a.quality}))
    pj.write_text(json.dumps(prompts, ensure_ascii=False, indent=1))

    if not jobs:
        print("没有要出的图")
        return
    if a.quote:
        _, usd, q = evl.estimate(a.model, jobs[0][2], proj / "gen/quotes")
        if not usd:
            print("报价失败：", json.dumps(q, ensure_ascii=False)[:400])
            sys.exit(1)
        print(f"{a.model} {a.quality} 16:9：${usd:.3f} / 张 × {len(jobs)} = ${usd * len(jobs):.2f}")
        return

    def one(job):
        it, out, payload = job
        usd, tid, _ = evl.run_job(proj, a.model, "image", payload, out, f"img {it['id']} {it['label']}", index=1)
        return it["id"], usd

    tot = 0.0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, j): j for j in jobs}
        for f in as_completed(futs):
            it = futs[f][0]
            try:
                _, usd = f.result()
                tot += usd
                print(f"ok  {it['id']} {it['label']}  ${usd:.3f}")
            except Exception as e:  # noqa: BLE001
                print(f"ERR {it['id']} {it['label']}  {e}")
    print(f"本次约 ${tot:.2f}，工程累计 ${evl.spent(proj):.2f}")


if __name__ == "__main__":
    main()
