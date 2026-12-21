# MiniMax H3-Max（EvoLink `minimax-h3-max-text-to-video` / `-image-to-video` / `-reference-to-video`）

一句话：MiniMax H3 系列里出片快的那个；480p / 768p，5–15 秒，最便宜的一档视频。

EvoLink 文档：`evolink models schema minimax-h3-max-text-to-video`、`-image-to-video`、`-reference-to-video`（CLI 0.9.0，2026-12-20 查），对应网页 [MiniMax H3-Max API](https://evolink.ai/docs/en/api-manual/video-series/minimax/minimax-h3/h3-max/minimax-h3-max-text-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_minimax)。原作者写的是 MiniMax 官方接口（`MiniMax-H3-Max`）。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；`"model": "minimax-h3"` 或 `"MiniMax-H3-Max"`。后端按喂法挑：文生 → `-text-to-video`，首帧、首尾帧 → `-image-to-video`，参考图、参考视频 → `-reference-to-video` | evolink.py |
| 改写 | 提示词原样；`resolution` 改小写；`seed`、`audio`、`prompt_extend` 不往外传（EvoLink 的 schema 里没有） | evolink.py；EvoLink |
| 喂法 | 文生、首帧、首尾帧、参考图、参考视频；首帧 / 尾帧和参考图、参考视频互斥。EvoLink 的参考生还收参考音频，单子格式没有这一种 | EvoLink |
| 单条时长 | 5–15 秒，整数秒，单子里必须写（不收 4 秒、不收 -1） | EvoLink |
| 分辨率 | 480p、768p，不写是 768p；768P 实际 1344×768、24 fps | EvoLink；原作者实测，2026-11（最后一句） |
| 画幅 | 文生：单子的 `ratio`（不写是 16:9），不能是 adaptive（后端当场拒），可选 16:9、21:9、4:3、1:1、3:4、9:16。首帧、首尾帧：跟图走，EvoLink 这条没有画幅字段。参考图、参考视频：单子的 `ratio`（不写是 16:9），也可以写 adaptive | EvoLink；evolink.py |
| 首帧、尾帧 | `image_start`、`image_end`；每边 256–5760 像素，宽高比 0.4–2.5，单张不超过 30 MB | EvoLink |
| 参考图 | `image_urls` 最多 9 张；格式 JPG、JPEG、PNG、WEBP、HEIC、HEIF；整个请求不超过 64 MB | EvoLink |
| 参考视频 | `video_urls`，后端一次一段（mp4、mov 都行，原作者的后端只认 mp4）；EvoLink 最多 3 段 | EvoLink；evolink.py |
| 提示词 | 最多 7000 字。原作者后端的提示词扩写开关（`prompt_extend`）EvoLink 没有 | EvoLink |
| 提示词里怎么叫 | 后端不改写。参考图依次是 Image 1、Image 2（中文写图1、图2），参考视频是 Video 1 | EvoLink |
| 拒收 | 提示词有敏感内容报 1026（422）。写实人脸的输入图试过一次没被拒。经 EvoLink 没测 | 原作者实测（MiniMax 官方接口），2026-11 |
| 声音 | EvoLink 的 schema 没有声音开关，单子的 `audio` 不传；普通话台词说得对（原作者实测） | EvoLink；原作者实测，2026-11 |
| 官方尾帧 | 没有；`"@<name>"` 首帧由后端用 ffmpeg 截上一段的最后一帧再上传 | EvoLink；evolink.py |
| 价格 | 美元/秒，按输出秒数：480p 0.0475、768p 0.076；参考视频另按输入秒数计（480p 0.0525、768p 0.1359）；参考图前 2 张不计费，之后每张 0.0703 美元；每个任务最低 0.2375 美元。报价实测：768p 5 秒 0.38 美元（文生、首帧、首尾帧、两张参考图都是）；带一段 4 秒参考视频 0.92 美元。数据在 [prices.json](prices.json) | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价） |
| 出片时间 | 文生 5 秒约 14 秒出片；首帧、首尾帧、参考图约 30 秒。经 EvoLink 没重测 | 原作者实测（MiniMax 官方接口），2026-11 |
| 这个后端实测 | 五种喂法都用 `filmgen.py estimate` 报过价，请求被接受（`input_valid: true`），没有真生成 | 2026-12-20 |
