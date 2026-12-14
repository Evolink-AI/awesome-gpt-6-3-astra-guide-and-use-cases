#!/usr/bin/env python3
"""让 Gemini 3.8 Flash（走 EvoLink）把成片看一遍、听一遍，找哪里怪。

用法: python3 watch.py <工程> [--prompt assets/watch-prompt.txt]
Key：环境变量 EVOLINK_API_KEY，或 ~/.config/evolink/api_key（不打印）。没有 Key 就跳过这一步，交片时说明没看。
先把成片压到 720p 再送；帧率写 5（写 10 以上接口会悄悄退回每秒 1 帧）。结果 qa/gemini.md。
它说的秒数不可靠，只用它指出的问题；和自己的判断并排写，对不上的照实说。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--prompt", default=str(HERE.parent / "assets/watch-prompt.txt"))
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    slug = json.loads((proj / "plan/list.json").read_text())["slug"]
    src = proj / "out" / f"{slug}.mp4"
    small = proj / "qa" / f"{slug}-720p.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=1280:-2", "-c:v", "libx264",
                    "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "128k", str(small)], check=True)

    key = os.environ.get("EVOLINK_API_KEY")
    kf = Path.home() / ".config/evolink/api_key"
    if not key and kf.exists():
        key = kf.read_text().strip()
    if not key:
        sys.exit("没有 EVOLINK_API_KEY，跳过 Gemini 看片（交片时说明）")

    body = {"contents": [{"role": "user", "parts": [
        {"inlineData": {"mimeType": "video/mp4", "data": base64.b64encode(small.read_bytes()).decode()},
         "videoMetadata": {"fps": 5}},
        {"text": Path(a.prompt).read_text(encoding="utf-8")}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 16000, "thinkingConfig": {"thinkingLevel": "medium"}}}
    req = urllib.request.Request("https://direct.evolink.ai/v1beta/models/gemini-3.8-flash:generateContent",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            resp = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Gemini 调用失败 {e.code}: {e.read().decode(errors='replace')[:300]}")
    text = "".join(p.get("text", "") for p in resp["candidates"][0]["content"]["parts"])
    out = proj / "qa/gemini.md"
    out.write_text(f"<!-- gemini-3.8-flash via EvoLink, {small.name}, fps=5 -->\n\n{text}\n", encoding="utf-8")
    print(text)
    print(f"\n写入 {out}；tokens {resp.get('usageMetadata', {}).get('totalTokenCount')}")


if __name__ == "__main__":
    main()
