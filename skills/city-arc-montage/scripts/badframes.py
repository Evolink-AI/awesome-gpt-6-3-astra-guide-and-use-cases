#!/usr/bin/env python3
"""找单帧异常（渲染坏帧 / 闪帧）：这一帧和前后帧都差很多，但前后帧彼此很像。
用法：badframes.py <图片序列目录>  或  badframes.py <video.mp4>
输出：可疑帧号，一行一个（空 = 干净）。
"""
import glob, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

def load_dir(d):
    fs = sorted(glob.glob(os.path.join(d, "*.jpeg")) + glob.glob(os.path.join(d, "*.png")) + glob.glob(os.path.join(d, "*.jpg")))
    return [np.asarray(Image.open(f).convert("L").resize((160, 90)), dtype=np.float32) for f in fs]

def load_video(p):
    w, h = 160, 90
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)
    return list(a)

src = sys.argv[1]
fr = load_dir(src) if os.path.isdir(src) else load_video(src)
d = lambda a, b: float(np.mean(np.abs(a - b)))
bad = []
for i in range(1, len(fr) - 1):
    a, b = d(fr[i - 1], fr[i]), d(fr[i], fr[i + 1])
    c = d(fr[i - 1], fr[i + 1])
    if min(a, b) > 6 and min(a, b) > 2.5 * c + 2:
        bad.append(i)
print("\n".join(map(str, bad)))
