# NOTICE

本文件夹改编自 [memoryoffish/film-director-skill-plugin](https://github.com/memoryoffish/film-director-skill-plugin)，取自 commit [`9b03472402770dbd3ad0ace022653818cfa9f2df`](https://github.com/memoryoffish/film-director-skill-plugin/tree/9b03472402770dbd3ad0ace022653818cfa9f2df)（2026-11-24）。原作品按 Apache License 2.0 发布，版权归原作者 memoryoffish 及原仓库的贡献者所有，许可全文见同目录的 [LICENSE](LICENSE)（原样保留）。本改编版同样按 Apache License 2.0 提供。

改编在 2026-12-20 完成，目的只有一个：让这个 skill 用一条命令装好、出图出视频全部经 EvoLink。分镜、定妆与关键帧、生成与检查、剪辑、接法库、白模、音效、审片这些方法和文字没有改；改的是「把任务送给模型」这一层，以及跟着它变的模型卡、价格、key 说明和测试。

## 结构上的改动

- 原仓库的 `skills/film-director/` 放在本文件夹的根上；原仓库的插件 `plugins/film-crew/` 并进来，放在 [film-crew/](film-crew/overview.md)，这样一个文件夹装完就齐。
- `plugins/film-crew/SKILL.md` 改名为 [film-crew/overview.md](film-crew/overview.md)（去掉 frontmatter，免得被当成第二个 skill），文中说明了合并。
- 新增本文件 `NOTICE.md`。

## 逐个文件改了什么

路径相对本文件夹。「原」指原仓库里的同名文件。

### film-crew/backends（出片后端：换成 EvoLink）

| 文件 | 改了什么 |
|---|---|
| `scripts/bailian.py`、`scripts/ark_video.py`、`scripts/minimax_video.py`、`scripts/openai_image.py`、`scripts/tasks.py` | 删除（原来直连阿里云百炼、火山方舟、MiniMax、OpenAI Images 的四个适配和它们共用的任务轮询） |
| `scripts/evolink.py` | 新增：一个 EvoLink 适配，代替上面五个文件。按单子的 `model` 和喂法选 EvoLink 模型、照 `evolink models schema` / EvoLink 文档组 input JSON；本地文件先 `evolink upload`；`evolink estimate` 报价；只在人批准的总额内 `evolink generate --quote --confirm`；`evolink tasks wait`、`evolink download`；`"@NAME"` 首帧改为用 ffmpeg 截上一段最后一帧再上传（EvoLink 不回官方尾帧）。保留原来 `problem` / `run` / `request` 三个函数的约定、「生成前先存状态、回执丢了不重发」的规矩和记录文件的样子；`request` 只打印 CLI 命令和 input JSON，不执行。Seedance 的机械改写从原 `ark_video.rewrite()` 搬来，`图N` 改写成 EvoLink 要的 `@imageN`；新增 HappyHorse 参考图提示词改写成 `characterN` |
| `scripts/sheets.py` | `backend()` 改为所有 EvoLink 认得的模型都交给 evolink，其余拒收 |
| `scripts/filmgen.py` | 新增 `estimate` 子命令（上传 + 报价，打印每张单子和总额）；`run`、`send` 要 `--budget-usd`（人批准的总额）；去掉按适配分组的逻辑 |
| `scripts/send.py` | 把 `--budget-usd` 传给远端的 `run`；说明改为远端要装好并登录 EvoLink CLI；标为可选 |
| `local/machine.py` | 删掉各家 key 的环境变量说明和接口地址；改为 EvoLink CLI 的位置（`EVOLINK_BIN`）和并发数；ssh 送任务的变量保留、标为可选 |
| `cards/wan3.0-video.md`、`happyhorse-1.1.md`、`seedance-2.5.md`、`minimax-h3-max.md`、`gpt-image-2.6.md` | 重写成经 EvoLink 的能力卡：字段、取值、限制照 EvoLink schema / 文档（2026-12-20 查），价格换成 EvoLink 公开价并附报价实测；原作者在官方接口上量的出片时间、拒收情况保留并注明出处 |
| `cards/seedance-2.0.md` | 删除；新增 `cards/seedance-2.6.md`（经 EvoLink 时 Seedance 的首选） |
| `cards/overview.md` | 选模型总表改成 EvoLink 版本（含 5 秒报价） |
| `cards/prices.json` | 换成 EvoLink 公开默认价，美元/秒，键改为 EvoLink 模型 ID，顶层键 `wan_price_cny_per_s` 改名 `price_usd_per_s`（查询命令和日期 2026-12-20 写在每一项） |
| `overview.md`、`scripts/overview.md`、`examples/overview.md`、`tests/overview.md` | 照新的后端重写：用法、登录、报价与批准、记录字段 |
| `examples/smoke/overview.md` | 改成 EvoLink 版本，记 2026-12-20 的报价；新增 `examples/smoke/jobs/smoke_sd26.json` |
| `examples/smoke/clips/`（`smoke_wan.mp4` 约 0.77 MB、`smoke_wan.json`、`results.jsonl`） | 删除：那是原作者在百炼上跑出来的记录，不是这个后端的结果 |
| `tests/test_backends.py` | 重写：模型名选到 EvoLink 模型、每种喂法的 input JSON 只用 schema 里的字段和取值、假的 CLI 走完上传 → 报价 → 生成 → 等 → 下载、超预算不生成、回执丢了不重发、`request` 不跑命令 |
| `tests/evolink-schemas.json` | 新增：测试对照用的 EvoLink 字段表 |

### film-crew 其余部分

| 文件 | 改了什么 |
|---|---|
| `overview.md`（原 `SKILL.md`） | 见上；生成那一步改成 request → estimate → 人批准 → run；规矩里的 key 一条改成 EvoLink CLI 登录 |
| `formats/job-sheet.md` | `"@NAME"` 首帧和 `return_last_frame` 两行改成 EvoLink 下的做法；Seedance 例子改成 `seedance-2.6` |
| `formats/examples/jobs/seedance_plain.json`、`formats/examples/jobs/overview.md` | `model` 从 `seedance-2.5` 改为 `seedance-2.6` |
| `viewer/scripts/progress.py` | 价格表改读 `price_usd_per_s`，金额显示美元；状态文件里有报价（`usage.usd`）时用报价；清晰度也从 `payload.input.quality` 读；`--estimate-cny` 改为 `--estimate-usd` |
| `viewer/styles/fancy/progress.js`、`viewer/styles/warm/progress.js` | 金额符号从人民币改为美元 |
| `viewer/methods/03-progress.md`、`viewer/scripts/overview.md` | 价格表结构和参数名跟着改 |
| `viewer/tests/test_progress.py`、`viewer/tests/test_styles.py` | 跟着改成美元和新参数名，加一条「有报价用报价」的测试 |
| `README.md`、`README.en.md`（插件说明） | 没有拷贝（内容是插件市场的安装方法，合并后用不上） |

### video-film-maker

| 文件 | 改了什么 |
|---|---|
| `scripts/wan.py` | 改成薄封装：经 `film-crew/backends/scripts/evolink.py` 调 EvoLink，不再直连百炼、不读 `DASHSCOPE_API_KEY`；`read_key()` 换成 `approved_budget()` |
| `scripts/occut.py` | `gen`、`chain` 加 `--budget-usd`，用 `wan.approved_budget()` 建客户端；文件头说明改为经 EvoLink |
| `scripts/movie.py` | 加 `--budget-usd`，同上 |
| `scripts/budget.py` | 单价改读 EvoLink 美元价（`price_usd_per_s`），输出改为美元、提醒开拍前用 `filmgen.py estimate` 报实价；`netcheck` 改测 EvoLink 接口；`actual` 有报价时用报价 |
| `scripts/progress.py` | 同 film-crew 的进度页：美元、`--estimate-usd`、读报价和 `payload.input.quality` |
| `refs/practical/budget-data.json` | `wan_price_cny_per_s` 换成 EvoLink 的 `price_usd_per_s`（2026-12-20）；网络一项改键名 `api_total_s` 并注明是原作者测的百炼数字；调用时间、重抽系数等原作者的实测不变 |
| `refs/practical/budget-data.md`、`refs/practical/models.md`、`refs/practical/gpt-image.md` | 调用方式、单价、key 的说明改成 EvoLink；原作者在各家官方接口上的实测保留并注明 |
| `scripts/overview.md`、`stages/3-generation/overview.md`、`stages/common/budget.md`、`stages/common/rules.md`、`stages/common/visualize.md` | 把「DashScope / OpenAI key、装插件」的说法改成「经 EvoLink、先报价后生成、film-crew 在同一个文件夹」 |
| `tests/test_occut.py`、`tests/test_budget.py`、`tests/test_progress.py` | 跟着 `wan.py`、`budget.py`、`progress.py` 改 |

### blender-previz

| 文件 | 改了什么 |
|---|---|
| `scripts/gimg.py` | 改成经 EvoLink 出图（gpt-image-2.6），加 `--estimate`、`--budget-usd`；不再读 `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_IMAGE_MODEL`；服务端报错重试交给 EvoLink（失败的任务不计费，再跑一遍只补没成的） |
| `tests/test_gimg.py` | 重写：假的 CLI，查默认模型、上传 → 报价 → 生成、超预算不生成、失败后能重画 |
| `refs/gpt-image.md`、`refs/wan3.md`、`scripts/overview.md` | 调用方式和 key 的说明改成 EvoLink |

### 根目录

| 文件 | 改了什么 |
|---|---|
| `SKILL.md` | frontmatter 的 description 加一句「经 EvoLink」；开头加「来源」一节和本仓库的安装命令；表格加一行 film-crew；加「先报价，批准了再生成」一节 |
| `LICENSE` | 原仓库的 Apache-2.0 全文，原样拷贝 |
| `NOTICE.md` | 新增（本文件） |

## 没有拷贝的东西

- 原仓库根目录的 `README.md`、`README.en.md`、`assets/banner.png`（约 0.56 MB）、`assets/promo.mp4`（约 21 MB 宣传片）、`CREDITS.md`（只列宣传片里用到的三段 Freesound 录音，宣传片没拷，所以不需要）、`.claude-plugin/marketplace.json`、根目录 `.gitignore`。
- `plugins/film-crew/README.md`、`README.en.md`，以及上面说的 `backends/examples/smoke/clips/`。
- skill 和插件里没有超过 2 MB 的媒体文件，其余文件全部照拷。

## 原样保留的第三方资产

- `blender-previz/assets/kaykit-furniture/`：KayKit 家具模型（CC0），许可文件 `LICENSE.txt` 原样保留。
- `refsound/` 只在运行时从 Freesound 取 CC0 / CC-BY 录音并写署名，仓库里不带录音。
- `video-film-maker/refs/practical/prompt-skills/` 只记官方提示词 skill 的下载地址，全文不在仓库里（和原仓库一样）。

## 没有改、但要知道的

- `video-film-maker/examples/` 和 `refs/practical/reference-films.md` 里的历史记录（每部片花了多少人民币、「复现」一节当时跑的命令）是原作者当时在各家官方接口上的实测，照原样保留；现在照着跑，命令要加 `--budget-usd`，价格以 EvoLink 报价为准。
- `refs/practical/wan3-notes.md`、`blender-previz/refs/sources/` 里对百炼、方舟官方文档的引用是调研原文，照原样保留。
