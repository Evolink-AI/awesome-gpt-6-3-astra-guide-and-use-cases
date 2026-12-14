#!/usr/bin/env python3
"""审成片：能量的都量，结果写 qa/audit.md。退出码 1 = 有不过的。

用法: python3 audit.py <工程>

查这几样：
  1. 首帧不黑（平均亮度 > 20），末帧不黑（> 15）。开头结尾都不能黑屏
  2. 每个计划切点在成片里都切到了（±1 帧），没有多出来的切
  3. 坏帧（badframes.py：一帧和前后都差很多、前后彼此很像）
  4. 响度 -16 ~ -13 LUFS，真峰值 ≤ -0.5 dBTP
  5. 片长和 timeline 一致
画面看起来怎么样，接着用 Gemini 看一遍（SKILL.md 第 7 步），不在这里。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def frames(video, w=160, h=90):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)


def main():
    proj = Path(sys.argv[1]).resolve()
    plan = json.loads((proj / "plan/list.json").read_text())
    tl = json.loads((proj / "film/src/timeline.json").read_text())
    out = proj / "out" / f"{plan['slug']}.mp4"
    rows, bad = [], 0

    def row(name, ok, detail):
        nonlocal bad
        bad += 0 if ok else 1
        rows.append(f"| {name} | {'✓' if ok else '✗'} | {detail} |")

    fr = frames(out)
    n = len(fr)
    row("片长", abs(n - tl["durationInFrames"]) <= 1, f"{n} 帧 / 计划 {tl['durationInFrames']} 帧（{n / tl['fps']:.2f}s）")
    row("首帧不黑", fr[0].mean() > 20, f"平均亮度 {fr[0].mean():.0f}")
    row("末帧不黑", fr[-1].mean() > 15, f"平均亮度 {fr[-1].mean():.0f}")

    d = np.abs(np.diff(fr, axis=0)).mean((1, 2))
    found = {i + 1 for i, v in enumerate(d) if v > 14}
    planned = [s["from"] for s in tl["shots"][1:]] + ([tl["ending"]["from"]] if tl.get("ending") else [])
    miss = [p for p in planned if not ({p - 1, p, p + 1} & found)]
    extra = sorted(f for f in found if all(abs(f - p) > 1 for p in planned))
    row("切点都切到", not miss, f"计划 {len(planned)} 个，没找到 {miss[:8] or '无'}")
    row("没有多余的切", len(extra) <= 2,
        f"多出 {extra[:8] or '无'}（收尾水花、图生视频里的突变也会算进来，对着帧看）")

    bf = subprocess.run([sys.executable, str(HERE / "badframes.py"), str(out)], capture_output=True, text=True).stdout.split()
    row("坏帧", not bf, f"可疑帧 {bf[:10] or '无'}")

    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    li = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    li = float(li[-1]) if li else None
    pk = float(pk[-1]) if pk else None
    row("响度", li is not None and -16 <= li <= -13, f"{li} LUFS")
    row("真峰值", pk is not None and pk <= -0.5, f"{pk} dBTP")

    md = [f"# 审片：{plan.get('title')}（{out.name}）", "", "| 项 | 过 | 结果 |", "|---|---|---|", *rows, "",
          f"{bad} 项不过。" + ("坏帧用 render.sh 重渲或只重渲那几帧。" if bf else "")]
    (proj / "qa/audit.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
