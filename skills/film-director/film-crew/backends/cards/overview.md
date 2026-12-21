# cards：能力卡

一个模型一张卡：经这个后端（全部走 EvoLink），它收哪些喂法、几秒、多大、几张参考图、拒什么、提示词里图怎么叫、有没有声音、多少钱、出片多久。每个数后面写着出处：EvoLink 的 schema / 文档写命令或网址和查看日期，原作者自己量的写「原作者实测」和当时走的接口，没测过的写「没测」；出处只写了脚本名的，指的是本目录里的代码。后端的检查和 EvoLink 说法不一样时，两边都写。

## 先看这张表挑模型

| 模型 | 单子里写 | 喂法 | 单条 | 参考图 | 声音 | 要当心的 | 5 秒报价（2026-12-20） | 卡片 |
|---|---|---|---|---|---|---|---|---|
| Wan 3.0 | 不写，或 `wan3.0-video`（快队列 `-prime`） | 文生、首帧、首尾帧、参考图、参考视频 | 2–15 秒（后端的上限，EvoLink 到 30） | ≤ 10 | 有，可关 | 参考视频秒数也计费 | 1080p 0.75 美元；快队列 720p 0.60 | [wan3.0-video.md](wan3.0-video.md) |
| HappyHorse 1.1 | `happyhorse-1.1` | 文生、首帧、参考图 | 3–15 秒 | ≤ 9 | 有，没有开关 | 只有 720p、1080p；参考图在提示词里叫 character1 | 720p 0.56 | [happyhorse-1.1.md](happyhorse-1.1.md) |
| Seedance 2.6 | `seedance-2.6`（续写 `seedance-2.6-video-extend`） | 文生、首帧、首尾帧、参考图、参考视频 | 4–30 秒 | ≤ 30 | 有，可关 | 没有 480p；EvoLink 还没有它的 schema，报价不查字段 | 720p 1.56 | [seedance-2.6.md](seedance-2.6.md) |
| Seedance 2.5 | `seedance-2.5`（续写 `seedance-2.5-video-extend`） | 文生、首帧、首尾帧、参考图、参考视频 | 4–30 秒 | ≤ 30 | 有，可关 | 不收含真人人脸的参考图；首帧时画幅只能跟图走 | 720p 1.48 | [seedance-2.5.md](seedance-2.5.md) |
| MiniMax H3-Max | `minimax-h3` 或 `MiniMax-H3-Max` | 文生、首帧、首尾帧、参考图、参考视频 | 5–15 秒 | ≤ 9 | 有，没有开关 | 只有 480p、768p；文生要写定画幅 | 768p 0.38 | [minimax-h3-max.md](minimax-h3-max.md) |
| gpt-image 2.6 | 出图单子不写，或 `gpt-image-2.6-sunburst` / `-flare` | 改图、文生图 | — | ≤ 16 | — | 按 token 计费 | 1536x864 high 一张 0.06 | [gpt-image-2.6.md](gpt-image-2.6.md) |

报价是 `evolink estimate` 给的公开默认价（不含账户折扣），每种喂法都报过一次、请求被接受，都还没有真生成。按片子类型怎么选是拍片时的经验，不在这里。

## 文件

| 文件 | 是什么 |
|---|---|
| [prices.json](prices.json) | 视频单价（美元/秒），按 EvoLink 模型 ID 和清晰度列出，每一项写着查询命令和日期；结构是查看器的进度页（`../viewer/`）认的那种。只是参照，真要花的钱看 `filmgen.py estimate` |
| 其余 `.md` | 每个模型一张卡 |

## 更新卡片

1. 新测了一个数：改卡片那一行，出处写「实测」和年月。
2. EvoLink 的字段变了：先 `evolink models schema <model>`（没有 schema 的看网页文档），照新的改那一行和 `evolink.py`，出处换成新的查看日期，再更新 `../tests/evolink-schemas.json`。
3. 价格变了：先 `evolink models pricing --model <model> --view full` 改 prices.json，再改卡片上价格那一行。
4. 新接一个模型：照现有的卡片写一张，再在上面的表里加一行；接法见 [scripts/overview.md](../scripts/overview.md)。
