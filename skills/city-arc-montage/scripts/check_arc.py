#!/usr/bin/env python3
"""验图：弧顶高度、标签区干不干净，出一张总览图。

用法: python3 check_arc.py <工程> [--lo 0.44 --hi 0.54]
量法（和拆解时量原片一样）：取画面中间 40%–60% 的列，逐行求平均亮度，找竖直方向变化最大的那一行
（在画高 35%–70% 之间）= 弧顶。原片 35/38 镜落在 0.47–0.52。
标签区 = 画高 35%–44%、画宽 30%–70%（标签中心在 41%，约 5% 高），亮度标准差 > 22 说明有纹理或杂物，标签会看不清。
茂名实测：一堆小圆果（龙眼）这类主体会把弧顶量错（报 0.70，肉眼 0.49），报不过时先看总览再决定重不重出。
结果写 qa/arc.json，总览 qa/sheet.jpg（4 列，按清单顺序）。退出码 1 = 有不过的。
不过的用 gen_images.py --redo <id> --note "..." 重出。画面里有没有字，交给 Gemini 或自己看总览。
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

W, H = 480, 270


def gray(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                          f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-frames:v", "1", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(H, W).astype(np.float32)


def apex(g):
    col = g[:, int(W * .4):int(W * .6)].mean(1)
    col = np.convolve(col, np.ones(3) / 3, mode="same")
    grad = np.abs(np.diff(col))
    lo, hi = int(H * .35), int(H * .70)
    r = lo + int(np.argmax(grad[lo:hi]))
    return r / H


def label_zone_std(g):
    z = g[int(H * .35):int(H * .44), int(W * .3):int(W * .7)]
    return float(z.std())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--lo", type=float, default=0.44)
    ap.add_argument("--hi", type=float, default=0.54)
    ap.add_argument("--std", type=float, default=22)
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    items = json.loads((proj / "plan/list.json").read_text())["items"]
    res, bad, files = [], [], []
    for it in items:
        f = proj / "gen/images" / f"{it['id']}.png"
        if not f.exists():
            res.append({"id": it["id"], "label": it["label"], "missing": True})
            bad.append(f"{it['id']} {it['label']} 没有图")
            continue
        g = gray(f)
        ap_ = apex(g)
        sd = label_zone_std(g)
        ok = a.lo <= ap_ <= a.hi and sd <= a.std
        res.append({"id": it["id"], "label": it["label"], "apex": round(ap_, 3), "label_std": round(sd, 1), "ok": ok})
        files.append(f)
        if not ok:
            why = []
            if not a.lo <= ap_ <= a.hi:
                why.append(f"弧顶在 {ap_:.2f}（要 {a.lo}–{a.hi}）")
            if sd > a.std:
                why.append(f"标签区不干净 std={sd:.0f}")
            bad.append(f"{it['id']} {it['label']}：" + "，".join(why))
    (proj / "qa").mkdir(exist_ok=True)
    (proj / "qa/arc.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))

    if files:
        lst = proj / "qa/_sheet.txt"
        lst.write_text("".join(f"file '{f}'\n" for f in files))
        rows = (len(files) + 3) // 4
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"scale=480:270:force_original_aspect_ratio=increase,crop=480:270,"
                               f"drawbox=x=0:y=ih*0.5:w=iw:h=1:color=yellow@0.5,tile=4x{rows}",
                        "-frames:v", "1", str(proj / "qa/sheet.jpg")], check=False)
        lst.unlink()

    aps = [r["apex"] for r in res if "apex" in r]
    if aps:
        print(f"弧顶高度 中位 {np.median(aps):.3f}，范围 {min(aps):.3f}–{max(aps):.3f}（黄线 = 画高一半）")
    print(f"{len(res) - len(bad)}/{len(res)} 通过；总览 {proj / 'qa/sheet.jpg'}")
    for b in bad:
        print("  ✗", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
