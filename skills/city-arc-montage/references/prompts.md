# 提示词

图片和视频的提示词由脚本按清单拼，不用手写；这里说明它们长什么样、怎么改。配乐需求单（plan/music.json）要你按城市写。

## 1. 出图（scripts/gen_images.py）

一句模板，只换 `subject_en`、`material`、`bg`，按 `arc` 换开头一句：

- object：Extreme close-up of the top of {subject}, seen from a low eye-level angle so only its rounded top is visible.
- container：Extreme close-up of {subject}; we see only the round rim of the vessel and the surface inside it …
- horizon：A wide view of {subject}, photographed so the land or water bulges like the curved edge of a small planet …

后面接同一段：弧顶横跨全宽、最高点在正中、正好画高一半；下半部铺满材质细节；上半部完全空的 {bg}；顶光；不要字、不要人、不要边框。

收尾容器单独一句：容器沿是弧，盛满 {liquid}，液面平静有光，上方空的 {bg}，几缕热气。

默认 `gemini-nano-banana-3`，2K，16:9，报价 0.045 美元/张，实扣 0.051–0.061 美元/张（2026-12-14）。

NB3 会把不常见的东西画成常见的：水东芥菜第一次画成大白菜、簸箕炊画成一颗颗圆球、捞粉画成意大利面。`subject_en` 要写清楚长什么样，必要时写「NOT napa cabbage」这种否定句。

### 不过时怎么改（--redo <id> --note "..."）

| check_arc 说 | note 写 |
|---|---|
| 弧顶太高（< 0.44） | "the highest point of the curved edge must sit exactly at half of the frame height, lower than now" |
| 弧顶太低（> 0.54） | "raise the curved edge so its highest point is exactly at half of the frame height" |
| 标签区不干净 | "the upper half must be completely empty plain {bg}, no objects, no texture, no steam in the middle" |
| 画面里有字 | "absolutely no text, characters or calligraphy anywhere" |
| 弧没有横跨全宽 | "the curved edge must run from the left border to the right border" |

## 2. 图生视频（scripts/gen_videos.py）

`seedance-2.5-flash-image-to-video`，首帧和尾帧用同一张图（机位锁死、最后回到原样），不要声音。最短 4 秒。

- 普通镜头：锁机位 + "Only this moves, gently and naturally at real-time speed: {motion}"。480p，4 秒，约 $0.36。片里只用中间 0.2–1.3 秒（从第 1 秒开始取）。
- 收尾：锁机位 + 慢动作一滴 {liquid} 落到液面正中，溅起小水冠和弹起的水珠，涟漪散开后回到平静，热气。720p，6 秒，约 $1.16。cut_plan 会自动找落水那一帧，对到切进来后 0.56 秒。

## 3. 配乐需求单（plan/music.json，你来写）

```json
{
  "style_a": "Modern Chinese-flavored electronic pop instrumental, 113 BPM, bright and confident, playful wordless vocal chops, plucked {当地乐器} and glockenspiel melody, punchy trap drums with deep sub bass, polished commercial production, for a fast-cut city culture montage",
  "style_b": "Upbeat cinematic world-fusion instrumental, 112 BPM, joyful and festive, {当地乐器} riffs, bright bell melody, tight hip-hop drums, warm sub bass, clean modern mix, for a fast-cut travel montage",
  "negative": "lyrics, spoken word, rap, long ambient intro, slow tempo, sad, heavy distortion, EDM build-up",
  "structure": "[Intro: one single bright bell note, then a short pause]\n[Build: three clear spaced melodic plucks, bass slowly fading in]\n[Groove: full energy, vocal chops, plucks, drums and sub bass, dense and steady]\n[Groove: same, slightly brighter, keeps driving]\n[Break: drums and bass stop, one sustained note]\n[Hit: one big hit with sub bass, then sparse piano notes]\n[Outro: gentle fade]\n[End]",
  "duration": 35
}
```

- `{当地乐器}` 按城市换（潮汕：椰胡、扬琴、潮州大锣鼓里的小锣；四川：二胡、川剧锣鼓……写英文）。
- 速度写 108–118 BPM 之间（原片约 113）。AI 出的曲控制不到秒，开头三个音、抽空、重音都由 cut_plan.py 去找、去修，结构 tag 只是让曲子大致长这样。
- 对外一律说 AI music API，不写具体厂牌。

挑曲（earshot）：
1. `rank` 4 首，描述写 "bright Chinese-flavored electronic pop with vocal chops and plucked melody, steady driving groove"。
2. 前两名 `describe` 听一下；`measure music=true` 看速度在 105–120。
3. 选定后交给 cut_plan.py。它要是报「找不到三个间隔约两拍的明显音」，换下一首。

### 茂名实测

- a 方向（扬琴 + trap）开头漂亮，但低频 6.5 秒才进；b 方向（高胡 + 锣镲）从头到尾有鼓，最后用 b。需求单的 structure 里把「bass slowly fading in」改成在 4 秒内进满更稳。
- 每次调用返回 2 首曲 + 2 张封面图，脚本只下音频。
