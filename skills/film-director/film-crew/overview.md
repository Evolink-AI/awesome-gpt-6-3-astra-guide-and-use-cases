# film-crew

一句话：拍片的方法管「怎么拍」，这里是拍的时候用的工具——调模型、看进度、拍完给人看。四块并排，各有自己的 `overview.md`；路径都相对本目录。

原作者把它做成一个单独的插件（`plugins/film-crew/`，入口是 `SKILL.md`）；改编时并进了 film-director 这个文件夹，一条命令装完就齐，入口改成这份 `overview.md`。backends 从各家官方接口换成了 EvoLink，其余三块的方法没动。

## 四块各管什么

| 块 | 管什么 | 什么时候用 | 先读 |
|---|---|---|---|
| `backends/` | 任务单进，片子和图出（全部经 EvoLink） | 要生成一段视频或一组图；想先看会执行什么、要花多少钱；要选模型 | [backends/overview.md](backends/overview.md) |
| `viewer/` | 运行目录 → 给人看的网页 | 拍片进行中看每一次生成（进度页）；拍完看每一镜喂了什么、出了什么（展示台、节点图） | [viewer/overview.md](viewer/overview.md) |
| `comfyui/` | 每一镜放进 ComfyUI | 人想在 ComfyUI 里看一镜是怎么做出来的，把关键帧和片拿去接着用 | [comfyui/overview.md](comfyui/overview.md) |
| `formats/` | 两份交接文件的格式 | 写或查任务单；把运行目录读成镜头清单 | [formats/overview.md](formats/overview.md) |

四块之间只靠两份文件来往：**任务单**（一次生成要什么）交给后端；**镜头清单**（一部片每一镜用了什么、出了什么）交给两个查看器。

## 拍一部片时它们在哪出场

1. **开拍**：进度页起在 tmux 里，之后每一次生成出来它都会列上——`python3 viewer/scripts/progress.py <输出目录> --jobs <项目>/clips --prices backends/cards/prices.json --every 60`。
2. **生成**：每一次生成写一张任务单放进 `<项目>/jobs/`（视频）、`<项目>/jobs_img/`（图）。先 `python3 backends/scripts/filmgen.py request <单子>` 看会执行什么，再 `estimate` 报价（免费），把总额给人看、人批准了再 `run --budget-usd <批准的总额>`。后端全部经 EvoLink CLI：Wan 3.0、HappyHorse 1.1、Seedance 2.6 / 2.5、MiniMax H3-Max、gpt-image 2.6。选哪个模型看 [backends/cards/](backends/cards/overview.md)。
3. **拍完**：在运行目录里写一份镜头表 `meta.json`（每一镜叫什么、在成片里从第几秒到第几秒、用的哪条生成），再 `python3 formats/read_run.py <配置> --out <清单目录>` 读成镜头清单，`python3 formats/check_manifest.py` 查一遍。
4. **给人看**：网页是 `python3 viewer/scripts/console.py <清单…> <输出目录>`；要进 ComfyUI 是 `python3 comfyui/scripts/shots2comfy.py <清单…> --comfy <ComfyUI 目录>`。网页上的节点图照 ComfyUI 那份工作流画，要它就先跑 `shots2comfy.py`，再给 `console.py` 加 `--workflows`。

要装的：Python 3.10 以上；EvoLink CLI（`npm install -g @evolinkai/cli`，要 Node.js 22 以上），装好后 `evolink auth login` 在浏览器里登录一次。`backends`、`formats`、进度页和 `shots2comfy.py` 只用标准库（`backends` 量时长、截尾帧时用 ffprobe / ffmpeg）；展示台（`console.py`）另要 Pillow 和 ffmpeg；可选的 `send` 要 ssh，对面机器上要有 tmux 和登录过的 EvoLink CLI；ComfyUI 节点包在 ComfyUI 自己的环境里跑（用它带的 Pillow、numpy）。

每一步的参数、做完查什么，在那一块的 `overview.md` 里。

## 规矩

- **不碰 key**：只用 EvoLink CLI 自己的登录（`evolink auth login`），这里的代码不读、不写、不打印任何 key。没登录时 `request` 照样能用。
- **查看器只读**：不改运行目录，不调生成接口。人在 ComfyUI 或网页上看到要调整的，告诉 agent，agent 改完再交一次。
- **先看、先报价，批准了再花钱**：每张单子先 `request`，再 `estimate`；把价格给人看，人批准了才 `run`，`--budget-usd` 写批准的总额，超了就停下来再问。要重来或换参数，存成一张新名字的单子。
- **做出来的页面照人的开法自己看一遍**，再交给人。
