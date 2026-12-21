# Wan 3.0（EvoLink `wan3.0-text-to-video` / `-image-to-video` / `wan3.0-reference-video`，快队列 `wan3.0-prime-*`）

一句话：喂法最全的视频模型，参考视频可以直接给本地文件（白模预演就这么喂，后端先 `evolink upload`）；单子里不写 `model` 就是它。

EvoLink 文档：`evolink models schema wan3.0-text-to-video`、`wan3.0-image-to-video`、`wan3.0-reference-video`、`wan3.0-prime-text-to-video`（CLI 0.9.0，2026-12-20 查），对应网页 [Wan 3.0 API](https://evolink.ai/docs/en/api-manual/video-series/wan3.0/wan3.0-overview?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_wan3)；下表「EvoLink」都指这几份。原作者写的是阿里云百炼的官方接口，换成 EvoLink 后字段名变了，模型本身的脾气（出片时间、拒收）沿用原作者 2026-11 在百炼上的实测。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；`"model": "wan3.0-video"` 或 `"wan3.0"`，不写 `model` 也是它；快队列写 `"wan3.0-video-prime"`。后端按喂法挑：文生 → `wan3.0-text-to-video`，首帧、首尾帧 → `wan3.0-image-to-video`，参考图、参考视频 → `wan3.0-reference-video`（快队列同样三条，型号里多一个 `prime`） | evolink.py；EvoLink |
| 喂法 | 文生、首帧、首尾帧、参考图、参考视频（参考视频可以带参考图） | EvoLink |
| 不能一起用 | 首帧、尾帧和参考图、参考视频不在同一个模型上，单子里互斥；尾帧要配首帧，只给尾帧不行 | EvoLink（`image_end` 必须和 `image_start` 一起）；sheets.py |
| 单条时长 | 后端只收 2–15 秒（`WAN_MAX_CLIP_S`，原作者定的上限，照留）。EvoLink：2–30 秒或 -1（模型自己定），不写是 5 秒；带参考视频时参考视频 + 输出不超过 30 秒 | evolink.py；EvoLink |
| 分辨率 | 单子的 `resolution` 变成 `quality`：480p、720p、1080p，不写是 1080p（照原作者的默认）；21:9 在 1080P 下实际是 2206×946 | evolink.py；EvoLink；原作者实测，2026-11（最后一句） |
| 画幅 | 单子的 `ratio` 变成 `aspect_ratio`：带媒体时默认 adaptive（跟输入走），不带时 16:9；可选 adaptive、16:9、9:16、1:1、4:3、3:4（EvoLink 没有 21:9） | evolink.py；EvoLink |
| 首帧、尾帧 | `image_start`、`image_end`，各一张链接；单边 240–8000 像素，宽高比 1:8–8:1 | EvoLink |
| 参考图 | `image_urls`，最多 10 张；单边 240–8000 像素，单张不超过 20 MB；JPEG、PNG（不带透明通道）、BMP、WEBP | EvoLink |
| 参考视频 | `video_urls`，后端一次传一段（本地文件先 `evolink upload`，链接约 72 小时有效）。EvoLink：最多 5 段，单段 1–15 秒、合计不超过 15 秒，mp4 / mov，单个不超过 100 MB；参考视频的秒数也计费 | evolink.py；EvoLink |
| 提示词里怎么叫 | 参考图按传入顺序叫图1、图2……（英文 Image 1），参考视频叫视频1（Video 1）；图和视频分别计数 | EvoLink |
| 拒收 | 内容审核会拦下部分写实人脸参考图（百炼上报 `FaceDetectionSuspect`），换种子不一定能过；没有「写实人脸一律拒」。经 EvoLink 没测 | 原作者实测（百炼），2026-11 |
| 声音 | 有，单子里 `audio` 变成 `generate_audio`，默认开；开不开声音价格一样 | evolink.py；EvoLink |
| 别的参数 | `seed` 照传（0–2147483647）。EvoLink 的 Wan 3.0 没有 `prompt_extend` 和水印开关，单子里写了也不传（`request` 的 `dropped` 一栏会列出来） | evolink.py；EvoLink |
| 价格 | 美元/秒，按清晰度：普通队列 480p 0.0375、720p 0.075、1080p 0.15；快队列 0.0578、0.1191、0.2381。参考视频模型按（参考视频秒数 + 输出秒数）计，参考图不计费；每个任务最低 0.075 美元（快队列 0.1156）。报价实测：1080p 5 秒 0.75 美元；带 4 秒参考视频 1.35 美元；快队列 720p 5 秒 0.60 美元。数据在 [prices.json](prices.json) | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价，不含账户折扣） |
| 出片时间 | 720P 中位：文生约 135 秒、首帧约 157、首尾帧约 156、参考图约 215、续写约 309；1080P：文生约 210、参考图约 304。大致每秒成片 17–27 秒。经 EvoLink 没重测 | 原作者实测（百炼），2026-11 |
| 这个后端实测 | 五种喂法（普通、快队列各一遍）都用 `filmgen.py estimate` 报过价，请求被接受（`input_valid: true`），没有真生成，见 [examples/smoke](../examples/smoke/overview.md) | 2026-12-20 |

一处说法不一样：单条时长，这个后端定的是 15 秒，EvoLink 到 30 秒。
