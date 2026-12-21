# Seedance 2.5（EvoLink `seedance-2.5-text-to-video` / `-image-to-video` / `-reference-to-video` / `-video-extend`）

一句话：单条 4–30 秒、参考图最多 30 张，还能带参考视频；不收含真人人脸的参考图。经 EvoLink 时首选更新的 [Seedance 2.6](seedance-2.6.md)，2.5 保留给要 480p 的单子。

EvoLink 文档：`evolink models schema seedance-2.5-text-to-video` 等四条（CLI 0.9.0，2026-12-20 查），对应网页 [Seedance 2.5 API](https://evolink.ai/docs/en/api-manual/video-series/seedance2.5/seedance-2.5-reference-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_seedance25)。原作者写的是火山方舟的官方接口（`doubao-seedance-2-5-260628`）。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；`"model": "seedance-2.5"`（原来的 `doubao-seedance-2-5-260628` 也认）。后端按喂法挑：文生 → `-text-to-video`，首帧、首尾帧 → `-image-to-video`，参考图、参考视频 → `-reference-to-video`；要往后续写一段已有的片，写 `"model": "seedance-2.5-video-extend"` 加 `reference_video` | evolink.py；EvoLink |
| 改写 | 后端先把单子改成它要的样子：去掉 `seed`（没有这个参数），`resolution` 改小写，提示词里的 `图N`（和原来方舟写法 `@图片N`）改成 `@imageN`、`视频N` 改成 `@videoN`；已经改过的原样用 | evolink.py `rewrite_seedance()`；EvoLink |
| 喂法 | 文生、首帧、首尾帧、参考图、参考视频（可再带参考图）；首帧、首尾帧和参考图、参考视频互斥。原作者的方舟后端不收参考视频（方舟只收公网链接），经 EvoLink 先 `evolink upload` 就能传 | EvoLink；evolink.py |
| 单条时长 | 4–30 秒，整数秒，单子里必须写（EvoLink 另有 -1 让模型自己定，后端不用） | EvoLink |
| 分辨率 | 480p、720p、1080p，不写是 720p（价格表里有 4k 一档，2.5 的 schema 不收） | EvoLink |
| 画幅 | 文生、参考图、参考视频：单子的 `ratio`（不写是 16:9），可选 16:9、9:16、1:1、4:3、3:4、21:9、adaptive。首帧、首尾帧、续写只能 adaptive（跟首帧 / 原片走），后端自动改成 adaptive | EvoLink；evolink.py |
| 首帧、尾帧 | `image_urls` 一张是首帧，两张依次是首帧、尾帧 | EvoLink |
| 参考图 | `image_urls` 最多 30 张；每张宽高比 0.4–2.5，每边 300–6000 像素，小于 30 MB；jpeg、png、webp；整个请求不超过 64 MB | EvoLink |
| 参考视频 | `video_urls`，后端一次一段；EvoLink：mp4 / mov，每段 2–30 秒，合计不超过 30 秒，每边 300 像素以上。参考视频的秒数也计费，报价时后端用 ffprobe 量好秒数传给 `--pricing-parameters` | EvoLink；evolink.py |
| 提示词里怎么叫 | `@image1`、`@image2`……、`@video1`（单子里写 `图N`、`视频N`，后端会改） | EvoLink |
| 拒收 | 不支持直接上传含真人人脸的参考图 / 视频（方舟报 `InputImageSensitiveContentDetected.PrivacyInformation`）。动漫、插画、背影、白模人偶能过。经 EvoLink 没测 | 原作者实测（方舟），2026-11 |
| 声音 | 单子的 `audio` 就是 `generate_audio`，默认开，不另收钱 | evolink.py；EvoLink |
| 官方尾帧 | EvoLink 不回尾帧（方舟的 `return_last_frame` 在 EvoLink 文档里没有）。下一段首帧写 `"@<name>"` 时，后端用 ffmpeg 从 `clips/<name>.mp4` 截最后一帧、上传后当首帧；原作者提醒过本地截的帧常被审核拦下，拦了就换一帧或换接法 | EvoLink；evolink.py；原作者实测（方舟），2026-11（最后一句） |
| 别的参数 | `content_filter`（默认开，关掉加价 10%）、`draft`、`output_format` 后端不传，用默认 | EvoLink |
| 价格 | 美元/秒，按输出秒数：480p 0.1374、720p 0.2954、1080p 0.7386；带参考视频时单价换成 480p 0.0839、720p 0.1799、1080p 0.4491，按（输入 + 输出）秒数计；每个任务最低 0.5495 美元。报价实测：720p 5 秒 1.48 美元；带一段 4 秒参考视频 1.80 美元（按 10 秒计，短于 10 秒的报价都是这样）。数据在 [prices.json](prices.json) | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价） |
| 出片时间 | 4–10 秒的片：首帧中位约 150 秒，首尾帧中位约 127 秒，参考图约 200 秒。经 EvoLink 没重测 | 原作者实测（方舟），2026-11 |
| 这个后端实测 | 五种喂法都用 `filmgen.py estimate` 报过价，请求被接受（`input_valid: true`），没有真生成 | 2026-12-20 |
