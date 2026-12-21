# backends

一句话：任务单进，片子和图出；所有模型都经 EvoLink CLI 调，先报价、人批准了再生成，留下生成记录。路径都相对本目录。

## 是什么

- 一条命令 [scripts/filmgen.py](scripts/filmgen.py)，四种用法：`request` 只打印会执行的 CLI 命令和 input JSON（不执行、不上传、不写文件）；`estimate` 上传单子里的本地文件、给每张单子报价（都不花钱）；`run` 在这台机器上生成，只在人批准的总额（`--budget-usd`）以内花钱；`send`（可选）把一个项目的视频任务送到另一台机器上跑。
- 单子的格式在 [../formats/job-sheet.md](../formats/job-sheet.md)。单子只写要什么；哪个模型收什么，写在这里的能力卡上。
- 一个适配 [scripts/evolink.py](scripts/evolink.py)，按单子里的 `model` 和喂法选 EvoLink 模型：

| 单子里写 | EvoLink 模型（按喂法挑） | 能力卡 |
|---|---|---|
| 不写、`wan3.0-video`、`wan3.0` | `wan3.0-text-to-video`、`wan3.0-image-to-video`、`wan3.0-reference-video` | [Wan 3.0](cards/wan3.0-video.md) |
| `wan3.0-video-prime` | `wan3.0-prime-*`（快队列） | 同上 |
| `happyhorse-1.1` | `happyhorse-1.1-text-to-video`、`-image-to-video`、`-reference-to-video` | [HappyHorse 1.1](cards/happyhorse-1.1.md) |
| `seedance-2.6`（续写 `seedance-2.6-video-extend`） | `seedance-2.6-text-to-video`、`-image-to-video`、`-reference-to-video` | [Seedance 2.6](cards/seedance-2.6.md) |
| `seedance-2.5`（续写 `seedance-2.5-video-extend`） | `seedance-2.5-*` 同上 | [Seedance 2.5](cards/seedance-2.5.md) |
| `minimax-h3`、`MiniMax-H3-Max` | `minimax-h3-max-text-to-video`、`-image-to-video`、`-reference-to-video` | [MiniMax H3-Max](cards/minimax-h3-max.md) |
| 出图单子不写，或 `gpt-image-2.6-sunburst` / `-flare` | 同名 | [gpt-image 2.6](cards/gpt-image-2.6.md) |

单子里也可以直接写 EvoLink 的模型全名，要和喂法对得上。每种喂法都用 `estimate` 报过价（2026-12-20），还没有真生成过。

## 怎么用

先装好、登录一次：`npm install -g @evolinkai/cli`，`evolink auth login`（浏览器登录，不要 key）。在项目目录里跑（单子里的相对路径从项目目录算起）：

```
python3 <本目录>/scripts/filmgen.py request jobs/v01.json jobs_img/k_s1.json     # 看会执行什么
python3 <本目录>/scripts/filmgen.py estimate jobs/v01.json jobs_img/k_s1.json    # 报价（免费），打出每张和总额
python3 <本目录>/scripts/filmgen.py run jobs_img/k_s1.json --out keys --budget-usd 0.10   # 人批准以后
python3 <本目录>/scripts/filmgen.py send . --budget-usd 12 --wait 540           # 可选：视频送到另一台机器上跑
```

1. 写单子，放进 `jobs/`（视频）、`jobs_img/`（图）。
2. `request` 看一眼：用哪个 EvoLink 模型、什么喂法、input JSON 是什么、单子里哪些字段 EvoLink 没有（`dropped`）。收不了的单子在这里就会说为什么。
3. `estimate`：本地文件先 `evolink upload`（免费，链接约 72 小时有效，回执记在 `logs/evolink/uploads.json`，下次直接用），再 `evolink estimate`，打出每张单子的美元和积分，最后一行是总额。**把这张表给人看，等人批准。**参考视频的秒数用 ffprobe 量好一起报；首帧写 `"@NAME"` 而 NAME 还没出片的，先用占位链接报价，真跑时截了尾帧再报一次。
4. `run --budget-usd <批准的总额>`：每张单子用报价（15 分钟内的报价直接用，过期就重报一次），累计不超过批准的总额才 `evolink generate … --quote … --confirm`；超了就停下，说要多少，回去问人。视频默认放 `clips/`，图默认放 `out/`，`--out` 可改。要让查看器读到，关键帧用 `--out keys`、参考图用 `--out refs`（[read_run.py](../formats/read_run.py) 只认这两个目录里的图）；已经出好的跳过；收不了的单子当场拒、不跑；有拒的或失败的，退出码 1。
5. `send`（可选）：只送 `jobs/*.json`；已经有成片或失败过的跳过，文件还没齐的先跳过；等到 `--wait` 秒还没完就退出（码 3），再调一次接着等。那台机器上要装好 EvoLink CLI 并登录过。
6. 要重来或换参数，存成一个新名字的单子。

## 登录、机器

- **登录**：只用 EvoLink CLI 自己的登录（`evolink auth login`，浏览器里登）。这里的代码不读、不写、不打印任何 key；`evolink auth status` 看登没登录。
- **CLI 在哪**：默认 PATH 里的 `evolink`，设 `EVOLINK_BIN` 换一个。
- **send 送到哪（可选）**：`FILM_SEND_HOST`（ssh 主机）、`FILM_SEND_REMOTE`（那台机器上放项目的目录，相对 home），这两个不设，`send` 说一句就退出；可选 `FILM_SEND_SESSION`（tmux 会话名，默认 `film_{project}`）、`FILM_SEND_PYTHON`（默认 `python3 -I`）。不用 `send` 就什么都不用设。
- **并发**：同时跑几条，在 [local/machine.py](local/machine.py) 的 `WORKERS`。

## 文件

| 在哪 | 是什么 |
|---|---|
| [scripts/](scripts/overview.md) | 命令、EvoLink 适配、送任务的 send、读单子的 sheets；每个文件留下什么记录 |
| [cards/](cards/overview.md) | 能力卡（每个模型收什么、几秒、多大、多少钱）和单价 prices.json |
| [local/machine.py](local/machine.py) | CLI 的位置、send 的机器、并发 |
| [examples/](examples/overview.md) | 例子单子、命令和报价结果 |
| [tests/](tests/overview.md) | 单元测试（不连网、不花钱） |
