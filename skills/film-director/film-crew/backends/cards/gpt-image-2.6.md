# gpt-image 2.6（EvoLink `gpt-image-2.6-sunburst`，更快的 `gpt-image-2.6-flare`）

一句话：出图模型，定妆图、白模转关键帧都用它，画质默认 high；经 EvoLink 出图，本地输入图先 `evolink upload`。

EvoLink 文档：CLI 0.9.0 里还没有版本化的 schema，字段照 [GPT Image 2.6 API](https://evolink.ai/docs/en/api-manual/image-series/gpt-image-2.6/gpt-image-2.6-image-generation?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_card_gptimage) 写，2026-12-20 查；下表「EvoLink」指这一页。原作者写的是 OpenAI 官方 Images 接口，提示词写法照 OpenAI 的[提示词指南](https://developers.openai.com/api/docs/guides/image-prompting)。

| 项 | 经这个后端 | 出处和日期 |
|---|---|---|
| 后端、单子里写 | `scripts/evolink.py`；不写 `model` 是 `gpt-image-2.6-sunburst`；写 `"gpt-image-2.6-flare"` 换快的 | evolink.py |
| 为什么默认 sunburst | EvoLink：sunburst「细节更多，适合精确的画面」，flare「生成更快，适合快速迭代」，两个收的参数完全一样；关键帧要照白模摆准位置、人物要像，所以默认 sunburst（也是原作者的默认），试构图、试方向时换 flare | EvoLink |
| 喂法 | 有 `images` 是改图（`image_urls`，按顺序是提示词里的 Image 1、Image 2……），没有是只凭文字出图；同一个模型、同一个接口 | EvoLink |
| 尺寸 | `size` 不写是 `1536x864`。EvoLink：比例写法（16:9 等 15 种，配 `resolution` 1K/2K/4K）、`宽x高`（两边都是 16 的倍数，每边 16–3840，总像素 655,360–8,294,400，比例不超过 3:1）或 `auto`；后端只检查「宽x高」那种 | evolink.py；EvoLink |
| 画质 | `quality` 不写是 `high`；EvoLink 还有 low、medium（EvoLink 的默认）、xhigh、max。另有 `complexity`（出图前想多深，默认 high，不另收钱），后端不传 | evolink.py；EvoLink |
| 张数 | `n` 不写是 1（EvoLink 1–10）；EvoLink 写明 `n` 大于 1 时常常只回一张，要几张就发几张单子；第 2 张起存成 `<name>_2.png`…… | evolink.py；EvoLink |
| 输入图 | 最多 16 张，多了后端当场拒；单张不超过 50 MB、4000 万像素，建议长边先缩到 4096 以内；jpeg、png、webp | EvoLink；evolink.py |
| 提示词里怎么叫 | 「Image 1」「the second image」，说清楚哪张图里的什么东西放到哪、什么不要变；用英文写 | OpenAI 提示词指南（原作者照的） |
| 拒收 | 没测 | — |
| 报错 | 原作者的脚本对 499、502、524 等服务端错误自己重试两次；经 EvoLink 由平台处理，失败的任务不计费，记在 `<name>.json` 里，同一批再跑一遍只补没成的 | evolink.py；EvoLink |
| 价格 | 按 token 计费，不按张：图像输入 0.0072、图像输出 0.027、文本输入 0.0045 美元 / 千 token。`evolink estimate` 要先给出预计的 token：后端按 EvoLink 文档的表（1024×1024 时 high 约 1756 个输出 token）按像素折算，输入图按 OpenAI 的切块算法粗估，最后按实际用量结算。报价实测：1536x864、high 文生一张 0.06 美元（sunburst、flare 一样），带两张 1280×720 输入图改图 0.08 美元。[prices.json](prices.json) 是按秒计的视频价，没有它 | `evolink models pricing --view full`、`evolink estimate`，2026-12-20 查（公开默认价） |
| 出图时间 | 一张中位 25–40 秒（一次并行 4 张）。经 EvoLink 没重测 | 原作者实测（OpenAI 兼容网关），2026-11 |
| 这个后端实测 | 文生（sunburst、flare）、改图各用 `filmgen.py estimate` 报过价、拿到报价 ID；没有 schema，EvoLink 报价时不检查字段（`input_valid: null`），没有真生成 | 2026-12-20 |

画出来的图会和输入不一致（背景、站位、尺度），出图后要和白模并排看。
