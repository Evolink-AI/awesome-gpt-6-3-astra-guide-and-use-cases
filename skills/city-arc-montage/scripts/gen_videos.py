#!/usr/bin/env python3
"""图生视频：只给标了 motion 的镜头和收尾那一镜生成。其余镜头在 Remotion 里慢推，不花钱。

用法:
  python3 gen_videos.py <工程> --quote          只报价
  python3 gen_videos.py <工程>                  生成（已有的跳过）
  python3 gen_videos.py <工程> --only 01 38
  --model seedance-2.5-flash-image-to-video（最短 4 秒）
  --quality 480p        普通镜头（片里只用 0.2–1.3 秒，480p 够；4 秒约 $0.36）
  --ending-quality 720p 收尾镜头停 4 秒，默认 720p（6 秒约 $1.16）
  --ending-seconds 6    要留出余量：落水那一下会被对齐到切进来后 0.56 秒

首帧和尾帧都用同一张图，等于把机位锁死、最后回到平静。视频在 gen/videos/<id>.mp4。
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evl  # noqa: E402

LOCK = ("Locked-off static camera, absolutely no camera movement, no zoom, no pan, no tilt. "
        "Keep every object exactly as in the image: same shape, size, color and position, the curved edge stays "
        "exactly where it is and the empty background above stays empty. ")
MOTION = LOCK + "Only this moves, gently and naturally at real-time speed: {motion}. Calm. No text, no people."
ENDING = (LOCK + "Slow motion. A single drop of {liquid} falls from above into the exact center of the surface, "
          "makes a small crown splash and a little bouncing droplet, then concentric ripples spread outward and "
          "slowly settle back to a calm glossy surface. Thin steam rises softly. No text, no people, no hands.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--quote", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--model", default="seedance-2.5-flash-image-to-video")
    ap.add_argument("--quality", default="480p")
    ap.add_argument("--seconds", type=int, default=4)
    ap.add_argument("--ending-quality", default="720p")
    ap.add_argument("--ending-seconds", type=int, default=6)
    ap.add_argument("--workers", type=int, default=3)  # 8 个并发会被限流
    a = ap.parse_args()

    proj = Path(a.project).resolve()
    items = json.loads((proj / "plan/list.json").read_text())["items"]
    jobs = []
    for it in items:
        is_end = it.get("role") == "ending"
        if not (is_end or it.get("motion")):
            continue
        if a.only and it["id"] not in a.only:
            continue
        out = proj / "gen/videos" / f"{it['id']}.mp4"
        if out.exists():
            continue
        img = proj / "gen/images" / f"{it['id']}.png"
        prompt = ENDING.format(liquid=it.get("liquid", "liquid")) if is_end else MOTION.format(motion=it["motion"])
        jobs.append({"it": it, "img": img, "out": out, "prompt": prompt,
                     "duration": a.ending_seconds if is_end else a.seconds,
                     "quality": a.ending_quality if is_end else a.quality})
    if not jobs:
        print("没有要生成的视频")
        return

    if a.quote:
        tot = 0.0
        for j in jobs:
            payload = {"prompt": j["prompt"], "image_urls": ["https://example.com/placeholder.png"] * 2,
                       "duration": j["duration"], "quality": j["quality"], "generate_audio": False}
            _, usd, q = evl.estimate(a.model, payload, proj / "gen/quotes")
            if not usd:
                print("报价失败：", json.dumps(q, ensure_ascii=False)[:300])
                sys.exit(1)
            tot += usd
            print(f"{j['it']['id']} {j['it']['label']}  {j['duration']}s {j['quality']}  ${usd:.3f}")
        print(f"视频合计 ${tot:.2f}（{len(jobs)} 条）")
        return

    def one(j):
        if not j["img"].exists():
            raise RuntimeError(f"缺图 {j['img']}")
        url = evl.upload(j["img"])
        payload = {"prompt": j["prompt"], "image_urls": [url, url], "duration": j["duration"],
                   "quality": j["quality"], "generate_audio": False}
        usd, tid, _ = evl.run_job(proj, a.model, "video", payload, j["out"],
                                  f"vid {j['it']['id']} {j['it']['label']}", index=1)
        return usd

    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, j): j for j in jobs}
        for f in as_completed(futs):
            j = futs[f]
            try:
                print(f"ok  {j['it']['id']} {j['it']['label']}  ${f.result():.3f}")
            except Exception as e:  # noqa: BLE001
                print(f"ERR {j['it']['id']} {j['it']['label']}  {e}")
    print(f"工程累计 ${evl.spent(proj):.2f}")


if __name__ == "__main__":
    main()
