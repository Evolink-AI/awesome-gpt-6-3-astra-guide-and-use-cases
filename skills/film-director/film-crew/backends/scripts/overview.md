# scripts：命令和适配

一句话：`filmgen.py` 是唯一的命令；它读单子，交给 EvoLink 适配 `evolink.py`；CLI 的位置、并发数从 `../local/machine.py` 拿。

| 文件 | 是什么 |
|---|---|
| [filmgen.py](filmgen.py) | 命令：`request`、`estimate`、`run`、`send` |
| [sheets.py](sheets.py) | 读单子：视频还是图片、什么喂法、交给哪个适配（只有 evolink 一个） |
| [evolink.py](evolink.py) | EvoLink 适配：按单子的 `model` 和喂法选 EvoLink 模型，组 input JSON；上传（`evolink upload`）、报价（`evolink estimate`）、在批准的总额内生成（`evolink generate --quote --confirm`）、等（`evolink tasks wait`）、下载（`evolink download`），写记录；`rewrite_seedance()`、`rewrite_happyhorse_refs()` 是给 Seedance、HappyHorse 的机械改写 |
| [send.py](send.py) | 可选，`filmgen.py send`：打包单子、用到的图和本目录的代码，ssh 到 `FILM_SEND_HOST`，tmux 里跑 `filmgen.py run --budget-usd …`，一条条取回 |

原作者的版本这里是四个适配（百炼、火山方舟、MiniMax、OpenAI Images）和它们共用的 `tasks.py`，改编时换成了一个 `evolink.py`，三个函数的约定和记录的样子照留。

## 单子交给谁（sheets.py）

1. 视频还是图片：`kind` → `model` 以 `gpt-image` 开头或有 `images` / `size` / `n` / `quality` → 图片；其余是视频。
2. 喂法：只看媒体字段（文生、首帧、首尾帧、参考图、参考视频；图片是改图、文生图）。只有尾帧、首尾帧和参考图混写，当场拒。
3. 适配：EvoLink 认得的模型名（见 `evolink.VIDEO`、`EXTEND`、`IMAGE_MODELS` 和原来单子里的旧名 `ALIASES`）→ evolink；别的模型名当场拒。哪个 EvoLink 模型由 `evolink.video_model()` 按喂法挑。

## 适配的三个函数

| 函数 | 做什么 | 谁用 |
|---|---|---|
| `problem(job)` | EvoLink 收不收这张单子（不发请求、不跑命令），收就返回空串 | `run` 开跑前、`estimate`、`send` 送之前 |
| `run(jobs, out, client)` | 一批单子，几条一起跑（并发数在 `machine.WORKERS`）：报价 → 在 `client` 的批准总额内生成 → 等 → 下载，写记录，返回每条成没成 | `run` |
| `request(job)` | 组出和真跑一样的 input JSON，返回会执行的 CLI 命令、input JSON（本地文件显示成 `<upload: 路径>`）、它的 sha256、本地文件和 sha256，以及 EvoLink 不收、没传的字段（`dropped`） | `request` |

另有 `estimate(job, out, client)`：上传、报价，把报价存进 `logs/evolink/<name>.quote.json`，`filmgen.py estimate` 用它。

`request` 里和真跑不一样的地方：本地文件要 `evolink upload` 以后才有链接，显示成占位；首帧写 `"@NAME"` 的显示成「上一段的尾帧」，真跑时先用 ffmpeg 从 `OUT/NAME.mp4` 截最后一帧再上传；报价 ID、任务 ID 要真跑时才有。

## 图和视频怎么交

- 所有模型都收公网链接、不收 base64：本地的图和视频先 `evolink upload`（免费，单个 1 字节到 95 MiB，链接一般 72 小时有效），交 `file_url`。回执按文件的 sha256 记在 `logs/evolink/uploads.json`，还有 2 小时以上有效期的直接用，不重传。
- 单子里写 `http://`、`https://` 的链接原样交。
- 首帧、首尾帧、参考图、参考视频各家字段名不同（`image_urls`、`image_start` / `image_end`、`video_urls`），由 `evolink.py` 按各模型的 schema 填，见各张能力卡。
- 参考视频的秒数要计费，`estimate` 不会自己去量：适配用 ffprobe 量好，放进 `--pricing-parameters '{"input_seconds": N}'`。gpt-image 按 token 计费，也要先给预计的 token（`pricing_parameters()`）。
- EvoLink 不回官方尾帧（原来方舟的 `return_last_frame`）：`"@NAME"` 一律本地截帧再上传；单子里写了 `return_last_frame` 不传，`dropped` 里会列出来。

## 先报价、批准后再生成

- 原来的规矩是「先 `request` 看过再花钱」，现在多一步：`request` 看 → `estimate` 报价（免费）→ 人看过价格批准 → `run --budget-usd <批准的总额>`。
- `run` 里每张单子：`logs/evolink/<name>.quote.json` 里的报价还有 1 分钟以上、input 没变就直接用；否则重报一次。累计报价超过 `--budget-usd` 的那张不生成，记失败、说要多少；没有 `--budget-usd` 什么都不生成。
- 报价最多 15 分钟有效（CLI 0.9.0 的说法）；报价是公开默认价，不含账户折扣，实际按用量结算。

## 留下的记录

| 文件 | 谁写 | 字段 |
|---|---|---|
| `OUT/<name>.json`（视频） | evolink | `name`、`job`（单子原样）、`payload`（`model`：EvoLink 模型 ID，`kind`，`feed`，`input`：图和视频写成文件路径加 sha256，`dropped`）、`quote`（`quote_id`、`usd`、`credits`、`expires_at`）、`status`（生成前写 `dispatching`，之后 `SUBMITTED`、`PROCESSING`，下载完 `DOWNLOADED`，失败 `FAILED`）、`task_id`、`submitted_utc`、`timing`（`submit_time`、`end_time`）；成了加 `media`（ffprobe）、`usage`（`duration`：成片秒数，`usd`、`credits`：报价，`task`：EvoLink 回的用量）；失败加 `failure` |
| `OUT/<name>.mp4` | evolink | 成片（`evolink download` 下的原文件） |
| `OUT/<name>.last_frame.png` | evolink | 下一段首帧写 `"@<name>"` 时截出来的最后一帧 |
| `logs/results.jsonl`（每行一条） | evolink | `utc`、`name`、`ok`、`usage`、`error`、`task_id` |
| `logs/evolink/<name>.input.json`、`<name>.quote.json` | evolink | 交给 `evolink estimate` 的 input（全是链接）和拿到的报价 |
| `logs/evolink/uploads.json` | evolink | 上传回执：sha256 → `file_url`、`upload_id`、`expires_at`、本地路径 |
| `OUT/<name>.json`（图） | evolink | `ok`、`job`、`payload`、`quote`、`task_id`、`images`（几张）、`usage`（报价）、`seconds`；失败时 `error` |

视频状态文件的 `status`、`submitted_utc`、`timing`、`usage.duration`、`usage.usd`、`payload.model`、`payload.input.quality` 几个字段，查看器（`../viewer/`）的进度页也读。`send` 判断失败看 `clips/results.jsonl` 里 `ok` 为假的。

生成前先存状态：`generate` 的回执丢了（没拿到任务 ID），这一条不会自动重发，状态停在 `dispatching`，`results.jsonl` 记失败；用 `evolink tasks resume --quote <报价 ID>` 找回原任务（23 小时内、报价没过期才行），或查清楚以后换个名字再送。等待中断线只接着等（`evolink tasks wait`），不重新生成。

## 接一个新模型

1. EvoLink 上已经有的模型：`evolink models schema <model>`（没有 schema 的看网页文档）核字段，在 `evolink.py` 里加进 `VIDEO`（一种喂法一个模型 ID）或 `IMAGE_MODELS`，写它的 input 组法；写一张能力卡；把它的字段加进 `../tests/evolink-schemas.json`。
2. 加测试：模型名选到这个模型、input JSON 只用 schema 里的字段和取值、`request` 不跑命令；有机械改写的，测改写做两遍和一遍一样。
3. `request` 看一遍，`estimate` 报一次价，人批准后再真跑一条最短的。
