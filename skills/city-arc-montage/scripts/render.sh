#!/bin/zsh
# 渲染 + 审片。用法: render.sh <工程目录> [并发，默认 4]
# 成片 out/<slug>.mp4（1920×1080，25 fps）。渲完自动跑 audit.py。
# 别和别的会话同时渲（会出随机坏帧），渲完 audit 会逐帧扫。
set -eu
P=${1:A}; C=${2:-4}
SLUG=$(python3 -c "import json;print(json.load(open('$P/plan/list.json'))['slug'])")
cd $P/film
[ -e node_modules ] || { echo "film/node_modules 不在，先跑 new_project.py 或 npm install"; exit 1; }
npx remotion render src/index.ts Film $P/out/$SLUG.mp4 --concurrency=$C --crf=16 --log=error
python3 ${0:A:h}/audit.py $P
