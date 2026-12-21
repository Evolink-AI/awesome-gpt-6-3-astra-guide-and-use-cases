# Seedance 2.6（EvoLink `seedance-2.6-text-to-video` / `-image-to-video` / `-reference-to-video` / `-video-extend`）

一句话：经 EvoLink 时 Seedance 的首选；和 2.5 同一套字段，单条 4–30 秒、参考图最多 30 张、能带参考视频，清晰度从 720p 起、最高 4k（没有 480p）。原作者的方舟后端接的是 Seedance 2.5 / 2.0，这张卡是改编时新加的，替换原来的 2.0 卡。

EvoLink 文档：CLI 0.9.0 里 2.6 还没有版本化的 schema（`models schema` 报 `schema_unavailable`），字段照网页文档写：[文生](https://evolink.ai/docs/en/api-manual/video-series/seedance/seedance-2.6/seedance-2.6-text-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_seedance26)、[图生（首帧、首尾帧）](https://evolink.ai/docs/en/api-manual/video-series/seedance/seedance-2.6/seedance-2.6-image-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_seedance26)、[参考生](https://evolink.ai/docs/en/api-manual/video-series/seedance/seedance-2.6/seedance-2.6-reference-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_seedance26)、[延长](https://evolink.ai/docs/en/api-manual/video-series/seedance/seedance-2.6/seedance-2.6-video-extend?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_seedance26)，2026-12-20 查；下表「EvoLink」指这几页。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；`"model": "seedance-2.6"`。后端按喂法挑：文生 → `-text-to-video`，首帧、首尾帧 → `-image-to-video`，参考图、参考视频 → `-reference-to-video`；往后续写一段已有的片，写 `"model": "seedance-2.6-video-extend"` 加 `reference_video`。原来写 `seedance-2.0` 的单子会被拒，提示改成 `seedance-2.6` | evolink.py；EvoLink |
| 改写 | 和 2.5 一样：去掉 `seed`，`resolution` 改小写，`图N` / `@图片N` 改成 `@imageN`，`视频N` 改成 `@videoN`；做两遍和一遍一样 | evolink.py `rewrite_seedance()`；EvoLink |
| 喂法 | 文生、首帧、首尾帧、参考图、参考视频（可再带参考图）；首帧、首尾帧和参考图、参考视频互斥 | EvoLink |
| 单条时长 | 4–30 秒，整数秒，单子里必须写（EvoLink 另有 -1 自动时长，按 30 秒预占，后端不用） | EvoLink |
| 分辨率 | 720p、1080p、4k，不写是 720p；没有 480p，写了 480P 的单子当场拒。1080p、4k 的 mp4 是 10bit H.265，少数播放器放不了 | EvoLink |
| 画幅 | 文生、参考图、参考视频：单子的 `ratio`（不写是 16:9），可选 16:9、9:16、1:1、4:3、3:4、21:9、adaptive。首帧、首尾帧、续写只能 adaptive，后端自动改 | EvoLink；evolink.py |
| 首帧、尾帧 | `image_urls` 一张是首帧，两张依次是首帧、尾帧；两张比例不同时以首帧为准，尾帧会被裁 | EvoLink |
| 参考图 | `image_urls` 最多 30 张；宽高比 0.4–2.5，每边 300–6000 像素，单张不超过 30 MB；jpeg、png、webp | EvoLink |
| 参考视频 | `video_urls`，后端一次一段；mp4 / mov，每段 2–30 秒，合计不超过 30 秒。秒数也计费，报价时后端用 ffprobe 量好传给 `--pricing-parameters` | EvoLink；evolink.py |
| 提示词里怎么叫 | `@image1`、`@video1`……；提示词里写「编辑、增加、删除、替换」会被判成改片，写「延长、继续」会被判成续写，判成这两种时画幅必须 adaptive，不然任务稍后失败 | EvoLink |
| 拒收 | 没测（2.5 不收含真人人脸的参考图，2.6 是否一样没核） | — |
| 声音 | 单子的 `audio` 就是 `generate_audio`，默认开，不另收钱 | EvoLink |
| 官方尾帧 | EvoLink 文档没有 `return_last_frame`。`"@<name>"` 首帧由后端用 ffmpeg 截 `clips/<name>.mp4` 的最后一帧再上传 | EvoLink；evolink.py |
| 别的参数 | `content_filter`（默认开，关掉加价 10%）、`output_format` 后端不传 | EvoLink |
| 价格 | 美元/秒，按输出秒数：720p 0.3124、1080p 0.7809、4k 1.2494；带参考视频时单价换成 720p 0.1902、1080p 0.4748、4k 0.7653，按（输入 + 输出）秒数计；每个任务最低 0.581 美元。报价实测：720p 5 秒 1.56 美元（文生、首帧、首尾帧、参考图都是）；带一段 4 秒参考视频 1.90 美元，延长 4 秒原片 5 秒 1.90 美元（都按 10 秒计）。数据在 [prices.json](prices.json) | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价） |
| 出片时间 | 没测 | — |
| 这个后端实测 | 五种喂法和延长都用 `filmgen.py estimate` 报过价、拿到报价 ID；因为 2.6 还没有 schema，报价时 EvoLink 不检查字段（`input_valid: null`），字段对不对要等第一次真生成才知道 | 2026-12-20 |
