#!/usr/bin/env python3
"""建一个城市片工程。

用法: python3 new_project.py <城市> <slug> [--root 目录] [--lang zh|en]
--root 默认：有 ~/Documents/MCP-Video 就放它下面的 city-films/，否则 ~/city-films/

建出来：
  <root>/<slug>/plan/        list.json（AI 写清单）、research.md（出处）、music.json（配乐需求）
  <root>/<slug>/gen/         images/ videos/ music/ ledger.jsonl
  <root>/<slug>/qa/          验图、审片结果
  <root>/<slug>/film/        Remotion 工程（模板拷过来，node_modules 链到共用依赖）
  <root>/<slug>/out/         成片
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MCP = Path.home() / "Documents/MCP-Video"
SHARED_DEPS = MCP / "template/remotion-deps/node_modules"  # 我们本机所有 Remotion 工程共用的依赖
DEFAULT_ROOT = (MCP / "city-films") if MCP.exists() else (Path.home() / "city-films")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("city")
    ap.add_argument("slug", help="英文小写短名，用作目录和成片文件名，例 chaoshan")
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--lang", default="zh", choices=["zh", "en"])
    a = ap.parse_args()

    p = Path(a.root).expanduser() / a.slug
    for d in ["plan", "gen/images", "gen/videos", "gen/music/raw", "qa", "out"]:
        (p / d).mkdir(parents=True, exist_ok=True)

    film = p / "film"
    if not film.exists():
        shutil.copytree(SKILL / "assets/project", film)
    nm = film / "node_modules"
    if not nm.exists():
        if SHARED_DEPS.exists():
            os.symlink(SHARED_DEPS, nm)
            print(f"node_modules -> {SHARED_DEPS}")
        else:
            print("安装 Remotion 依赖（npm install，第一次约 1 分钟）…")
            subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=film, check=True)
    for d in ["public/shots", "public/music"]:
        (film / d).mkdir(parents=True, exist_ok=True)

    lst = p / "plan/list.json"
    if not lst.exists():
        lst.write_text(json.dumps({"city": a.city, "slug": a.slug, "lang": a.lang, "title": "",
                                   "process": [], "items": []}, ensure_ascii=False, indent=1))
    research = p / "plan/research.md"
    if not research.exists():
        research.write_text(f"# {a.city} 调研记录\n\n每一项：查到了什么、出处链接。查不到的不进清单。\n")
    print(p)


if __name__ == "__main__":
    main()
