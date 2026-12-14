---
name: city-arc-montage
description: 给一个城市，做一支约 20 秒的同构图快切片（照「一盏潮汕」）：AI 自己调研并列出这个城市的 36–40 样东西（地理、物产、吃食、礼俗、戏曲、手艺、建筑，每项要有出处），定收尾容器和片名（一盏潮汕 / 一碗 X），用 EvoLink 图像模型按同一句构图提示词出图（弧形顶边压在画高一半、上方纯色底），只给会动的镜头做图生视频，AI music API 出配乐，按音乐自动排切点（前三刀落在三个音上、越切越快、最后抽低频刹车、片名淡入），Remotion 渲 1080p 并自审后交片。当用户说「做一支 XX 的城市片」「一盏潮汕那种片」「城市风物快切片」「同构图快切」「给我做 XX（城市名）的视频，像一盏潮汕」时使用；英文请求如 "make a city montage of Kyoto"、"arc montage film for <city>"、"a 20-second city culture film like 一盏潮汕" 也用它。只拆解别人的片子、做模型上线片、做口播时不触发。
---

# 城市同构图快切片

用户给一个**城市**。其余（清单、顺序、收尾容器、片名、配乐、剪辑）都由你定，做到成片。

结构和所有数字来自对「一盏潮汕」原片的逐帧拆解，摘要在 [references/structure.md](references/structure.md)。开工前读它。

片里的字（标签、片名）用用户说话的语言：中文请求用中文（lang=zh），其他语言用英文（lang=en）。

## 需要的环境

- Python 3.9+（带 numpy）、ffmpeg、Node.js 22+
- EvoLink CLI：`npm install -g @evolinkai/cli`，然后 `evolink auth login`（浏览器里登录，不要 Key）
- 可选：earshot（挑曲、听成片）；EvoLink API Key（`EVOLINK_API_KEY`，只用于第 7 步让 Gemini 看片）。没有就跳过对应步骤，交片时说明

## 只在这两处停下来问用户

1. **清单出来以后**（第 1 步末）：给用户看 plan_check 打印的表，确认了再花钱。
2. **报价出来以后**（第 2 步）：默认把明细给用户，批了再生成。用户事先给过预算（例如「5 美元以内直接做」）就照预算：在预算内直接做，超了再问。

其余步骤不问，做完交片。

## 第 0 步：建工程

```bash
S=<这个 skill 的目录>/scripts         # Claude Code 一般是 ~/.claude/skills/city-arc-montage/scripts，Codex 是 ~/.codex/skills/…
python3 $S/new_project.py <城市> <slug> --lang zh   # 例：python3 $S/new_project.py 潮汕 chaoshan
P=<它打印出来的工程目录>             # 默认 ~/city-films/<slug>（本机有 ~/Documents/MCP-Video 时放它下面的 city-films/）
```

确认 `evolink auth status` 已登录（没登录让用户登录，别要 Key）。

## 第 1 步：城市清单（不花钱）

照 [references/city-research.md](references/city-research.md) 做：

1. 联网调研，先列 60–80 个候选，每个都查到出处；查不到的删掉，不编。过程写 `$P/plan/research.md`。
2. 定收尾：一个容器 + 通向它的 6 步工序 + 片名（「一 + 量词 + 城市」）。
3. 排章、挑 36–40 项、排顺序（相邻两镜有因果 / 同材质 / 同色），填字段，写 `$P/plan/list.json`。格式看 `scripts/plan_check.py` 文件头，范例 `assets/examples/chaoshan-list.json`。
4. `python3 $S/plan_check.py $P`，ERROR 全改掉，WARN 想清楚。
5. **把表给用户确认。**

同时写好 `$P/plan/music.json`（模板见 [references/prompts.md](references/prompts.md) §3，`{当地乐器}` 按城市换）。

## 第 2 步：报价

```bash
python3 $S/gen_images.py $P --quote
python3 $S/gen_music.py  $P --quote
python3 $S/gen_videos.py $P --quote   # 只有用户要视频时才报这一项
```

**默认全片只用图片**（茂名测试时用户说「这里面不需要视频啊 全部都是图片啊」）。图生视频是可选项：用户明确要、或者交片后用户嫌结尾太静，再给收尾那一镜（或标了 motion 的镜头）做。

参考（2026-12-14，茂名实测）：图报价 0.045 美元/张，**实际扣费 0.051–0.061 美元/张**（比报价高约 25%），38 张加重出约 2.8 美元；配乐两次实扣约 0.2 美元。全片（不做视频）约 3 美元。加做图生视频：480p 4 秒约 0.36 美元/条，收尾 720p 6 秒约 1.17 美元。**把明细给用户，等批准**（用户给过预算就按上面的规矩）。批准后照批的范围做，重出图不再逐张问；累计花费用 `python3 $S/evl.py $P` 看。

注意：这份文件里不要写「美元符号 + 数字」，skill 加载时会被当成参数占位符替换掉。

## 第 3 步：出图 + 验图

```bash
python3 $S/gen_images.py $P
python3 $S/check_arc.py $P          # 弧顶 0.44–0.54、标签区干净；总览 $P/qa/sheet.jpg
python3 $S/gen_images.py $P --redo 07 19 --note "..."   # 不过的重出，note 怎么写见 prompts.md §1
```

用 Read 看一眼 `qa/sheet.jpg`：弧是不是都在黄线附近、上方是不是干净、有没有字和人。同一张重出 3 次还不过，就回清单换一个更好拍的东西（改 list.json，再跑 plan_check）。

## 第 4 步：图生视频（可选，默认跳过）

```bash
python3 $S/gen_videos.py $P              # 标了 motion 的镜头 + 收尾容器
python3 $S/gen_videos.py $P --only 38    # 只做收尾那一滴（最值）
```

不做视频时，所有镜头在 Remotion 里慢推；收尾那一镜推得明显一点（约 4%），不然停 4 秒像卡住。

## 第 5 步：配乐

```bash
python3 $S/gen_music.py $P          # gen/music/raw/a-1.mp3 a-2.mp3 b-1.mp3 b-2.mp3
```

用 earshot 挑（`rank` → `describe` → `measure music=true`），做法见 prompts.md §3。每首都先跑一遍 `cut_plan.py --no-media` 看排表：前三刀找没找到、**低频几秒进满**（排表里有，晚于 5 秒说明切快了音乐还没起来，茂名的 a-2 就是 6.5 秒才进，Gemini 说「配乐抒情、和快切脱节」）。两首都能用时各渲一版，让 Gemini 各看一遍再定。

## 第 6 步：按音乐排时间轴

```bash
python3 $S/cut_plan.py $P --music gen/music/raw/a-1.mp3
```

它会：找起播点和前三个音 → 排 38 个切点 → 找重音、排片名淡入 → 修配乐（开头低频慢涨、收尾抽低频 → 重音砸回、-14.5 LUFS）→ 对齐收尾视频的落水 → 把 1080p 素材放进 `film/public/`、写 `film/src/timeline.json` 和排表 `qa/cut_plan.md`。

报「找不到三个明显的音」就换下一首；速度估错了（排表里的 BPM 和 earshot 量的差一倍）就加 `--bpm`。

## 第 7 步：渲染 + 自审

```bash
$S/render.sh $P                     # 出 $P/out/<slug>.mp4，接着自动跑 audit.py
```

再照 [references/audit.md](references/audit.md) 走完 B–E：对排表、earshot 听、`python3 $S/watch.py $P` 让 Gemini 看一遍、自己看总览。不过就改了再渲，过了才交片。

交片时给用户：成片路径、片长、镜数、实际花费（`evl.py`）、自审结果里值得一提的（Gemini 指出的问题和你怎么处理的）。

## 工程目录

```
city-films/<slug>/
  plan/   list.json  research.md  music.json
  gen/    images/<id>.png  videos/<id>.mp4  music/raw/*.mp3  ledger.jsonl（每笔花费）
  qa/     sheet.jpg  arc.json  cut_plan.md  audit.md  gemini.md
  film/   Remotion（本机有共用依赖就链过去，否则 npm install）
  out/    <slug>.mp4
```

## 规矩

- 清单里每一项都要有出处，查不到就不放。
- 画面里不出现字、人、手、水印；字只有 Remotion 打的标签和片名。
- 标签硬切、不动；全片只有片名淡入。不加转场、不加音效（原片没有）。
- 成片只出 1080p 一个版本。视频不进 git。
- 对外文案写 AI music API，不写具体厂牌。
- 报价 15 分钟过期，脚本里报价和生成是连着跑的，别拆开。
- 渲染别和别的会话撞车；坏帧用 audit 查出来再重渲。

## 已知限制

- 图生视频最短 4 秒，片里每镜只用 0.2–1.3 秒，所以只给会动的镜头做。
- 480p 的视频放大到 1080p 会比静图软一点；快切里不明显，收尾那一镜默认 720p。
- AI 出的曲控制不到秒，开头的三个音和重音是 cut_plan 去曲子里找的，抽低频是后期修出来的。
