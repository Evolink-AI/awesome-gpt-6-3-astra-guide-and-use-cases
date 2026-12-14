#!/usr/bin/env python3
"""配乐：按 plan/music.json 出两个方向，各一次（每次两首），共 4 首候选。

用法:
  python3 gen_music.py <工程> --quote
  python3 gen_music.py <工程>                 出 a、b 两个方向
  python3 gen_music.py <工程> --only a --tag 2  同一方向再出一次（文件 a2-1.mp3、a2-2.mp3）
  --model <EvoLink 上的 AI music 模型 id>（默认值见下面的代码）

plan/music.json（AI 按城市写，模板见 references/prompts.md §3）：
  {"style_a": "...", "style_b": "...", "negative": "...", "structure": "[Intro: ...]\\n...[End]", "duration": 35}
出来的曲在 gen/music/raw/<方向>-1.mp3、-2.mp3。挑曲用 earshot（rank → describe），挑完交给 cut_plan.py。
对外文案一律写 AI music API，不写具体厂牌。
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--quote", action="store_true")
    ap.add_argument("--only", nargs="*", default=["a", "b"])
    ap.add_argument("--tag", default="")
    ap.add_argument("--model", default="suno-v5.5")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    spec = json.loads((proj / "plan/music.json").read_text())
    city = json.loads((proj / "plan/list.json").read_text()).get("slug", "city")

    tot = 0.0
    for k in a.only:
        payload = {"custom_mode": True, "instrumental": True, "title": f"{city} {k.upper()}{a.tag}",
                   "style": spec[f"style_{k}"], "negative_tags": spec.get("negative", ""),
                   "prompt": spec["structure"], "style_weight": 0.8, "weirdness_constraint": 0.25,
                   "duration": int(spec.get("duration", 35))}
        if a.quote:
            _, usd, q = evl.estimate(a.model, payload, proj / "gen/quotes")
            if not usd:
                print("报价失败：", json.dumps(q, ensure_ascii=False)[:300])
                sys.exit(1)
            tot += usd
            print(f"方向 {k}：${usd:.3f}（一次出两首）")
            continue
        out = proj / "gen/music/raw" / f"{k}{a.tag}.mp3"
        usd, tid, outs = evl.run_job(proj, a.model, "audio", payload, out, f"music {k}{a.tag}")
        tot += usd
        print(f"ok  方向 {k}  ${usd:.3f}  " + "  ".join(o.name for o in outs))
    print(f"配乐合计 ${tot:.2f}" + ("" if a.quote else f"，工程累计 ${evl.spent(proj):.2f}"))


if __name__ == "__main__":
    main()
