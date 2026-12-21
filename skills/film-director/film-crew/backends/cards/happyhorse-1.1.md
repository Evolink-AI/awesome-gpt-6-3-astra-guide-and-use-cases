# HappyHorse 1.1（EvoLink `happyhorse-1.1-text-to-video` / `-image-to-video` / `-reference-to-video`）

一句话：一种喂法一个模型，没有尾帧和参考视频；和别的模型一样走 EvoLink CLI 登录，不要 key。

EvoLink 文档：`evolink models schema happyhorse-1.1-text-to-video`、`-image-to-video`、`-reference-to-video`（CLI 0.9.0，2026-12-20 查），对应网页 [HappyHorse 1.1 API](https://evolink.ai/docs/en/api-manual/video-series/happyhorse1.1/happyhorse-1.1-text-to-video?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_happyhorse)。原作者写的是阿里云百炼的官方接口。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；写 `"model": "happyhorse-1.1"`，后端按输入挑文生、首帧、参考图三条；原来的 `happyhorse-1.1-t2v` / `-i2v` / `-r2v` 和 EvoLink 的全名也认，但要和输入对得上 | evolink.py |
| 改写 | 参考图模式：提示词里的 `[Image 1]`、`图1` 改成 `character1`（EvoLink 要求用 character1、character2……按顺序指参考图）；已经改过的原样用 | evolink.py `rewrite_happyhorse_refs()`；EvoLink |
| 喂法 | 文生、首帧、参考图；没有尾帧、参考视频（后端直接拒） | EvoLink |
| 单条时长 | 3–15 秒，不写是 5 秒 | EvoLink；evolink.py |
| 分辨率 | 720p、1080p，不写是 1080p。480p 不收（价格表里有 480p 一档，schema 只列 720p、1080p，照 schema） | EvoLink |
| 画幅 | 首帧模式跟着首帧走，后端不传画幅；文生、参考图模式传 `aspect_ratio`，adaptive 换成 16:9。可选 16:9（默认）、9:16、1:1、4:3、3:4、4:5、5:4、9:21、21:9 | evolink.py；EvoLink |
| 首帧 | `image_urls` 里一张；宽高都不小于 300 像素，宽高比 1:2.5–2.5:1，不超过 10 MB | EvoLink |
| 参考图 | `image_urls` 1–9 张，短边不低于 400 像素，单张不超过 10 MB | EvoLink |
| 提示词里怎么叫 | character1、character2……（后端从 `[Image N]` / `图N` 改写） | EvoLink |
| 拒收 | 没测 | — |
| 声音 | EvoLink 的 schema 没有声音开关；单子里的 `audio` 不传 | EvoLink；evolink.py |
| 别的参数 | 收 `seed`（1–2147483647）；不收 `prompt_extend`、`audio`，写了也不传 | evolink.py；EvoLink |
| 价格 | 美元/秒，三条一样：720p 0.112、1080p 0.1445；按输出秒数计。报价实测：720p 5 秒 0.56 美元（文生、首帧、参考图都是）。数据在 [prices.json](prices.json) | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价） |
| 出片时间 | 一次试调，480P 3 秒：文生 71 秒，首帧 128 秒。经 EvoLink 没重测 | 原作者实测（百炼），2026-11 |
| 这个后端实测 | 三种喂法都用 `filmgen.py estimate` 报过价，请求被接受（`input_valid: true`），没有真生成 | 2026-12-20 |
