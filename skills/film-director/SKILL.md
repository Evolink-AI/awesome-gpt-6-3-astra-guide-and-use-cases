---
name: film-director
description: 照剧本当导演，用 AI 视频模型拍短片的合订版 skill，三部分：拍片的全流程（分镜、定妆与关键帧、生成与检查、剪辑，带接法库）；拍之前在 Blender 里把一场戏搭成白模，管住位置、朝向、机位和切点；从 Freesound 挑靠得住的音效。做法和具体模型无关，默认电影感。出图出视频全部经 EvoLink（Seedance 2.6、MiniMax H3、GPT Image 2.6、Wan 3.0、HappyHorse 1.1 等），先报价、人批准后再生成，用 EvoLink CLI 登录、不要 API key。Use when the user wants to make an AI film or short from a script, remake a film scene shot by shot, plan shots and cuts for AI video, join AI clips without visible seams, block a scene in Blender when positions, facing, eyelines or camera angles keep coming out wrong or several shots must show the same place from different cameras, or pick sound effects or reference recordings from Freesound — AI 电影 / 电影质感 / 大片感 / 分镜 / 定妆 / 参考图 / 台词 / 配音 / 补人声 / 口型 / 表演 / 打斗 / 复刻电影 / 进度页 / 镜头时长 / 升格 / 宽银幕 / 调色 / 声音设计 / 视频衔接 / 转场 / 首尾帧 / 续写 / 一镜到底 / 匹配剪辑 / 闪白 / J-cut / L-cut / 盲选 / 白模 / 预演 / previz / blocking / 机位 / 轴线 / 越轴 / 反打 / 视线 / 同一个地方几个机位 / 参考视频控制运镜 / 找音效 / 选音效 / 标准声音 / 参考录音 / 参考集 / Freesound / EvoLink.
---

# film-director

## 来源

改编自 [memoryoffish/film-director-skill-plugin](https://github.com/memoryoffish/film-director-skill-plugin)（commit `9b03472402770dbd3ad0ace022653818cfa9f2df`，2026-11-24），Apache-2.0，原作者版权保留，许可全文见 [LICENSE](LICENSE)。原仓库的 `skills/film-director/` 和 `plugins/film-crew/` 合进了这一个文件夹（film-crew 在 [film-crew/](film-crew/overview.md)）。分镜、接法库、白模、音效、审片这些方法和文字照原样；改的只是「把任务送给模型」这一层：原来直连阿里云百炼、火山方舟、MiniMax、OpenAI 的四个后端换成 EvoLink 一个，模型卡、价格、key 的说明跟着换。逐个文件改了什么写在 [NOTICE.md](NOTICE.md)。

安装（一条命令，装完就能用）：

```bash
npx skills add cheercheung/awesome-gpt-6-3-astra-guide-and-use-cases --skill film-director --agent claude-code --global && npm install -g @evolinkai/cli && evolink auth login
```

Codex:

```bash
npx skills add cheercheung/awesome-gpt-6-3-astra-guide-and-use-cases --skill film-director --agent codex --global && npm install -g @evolinkai/cli && evolink auth login
```

`evolink auth login` 在浏览器里登录，不要填 key；`evolink auth status` 看登没登录。EvoLink 账号在 [evolink.ai](https://evolink.ai/?utm_source=github&utm_medium=skill&utm_campaign=awesome-gpt-6-3-astra-guide-and-use-cases&utm_content=film-director_signup) 注册。

## 怎么用

一句话：拿到剧本，像导演一样先想清楚观众该看见什么，把片子设计好，再一段段生成、检查，最后剪成片。三部分各管一件事，路径都相对本目录。

| 要做什么 | 读哪份 |
| --- | --- |
| 从剧本拍一部片：分镜、定妆与关键帧、生成与检查、剪辑；两段之间怎么接 | [video-film-maker/GUIDE.md](video-film-maker/GUIDE.md) |
| 一场戏空间上容易错（几个机位要认得出是同一个地方、谁在谁左边、门往哪开、间距），先在 Blender 里搭白模，量清楚再拍，成片对着白模查 | [blender-previz/GUIDE.md](blender-previz/GUIDE.md) |
| 视频模型配的音效不满意，从 Freesound 挑现成的录音（只取 CC0 和 CC-BY，带署名） | [refsound/GUIDE.md](refsound/GUIDE.md) |
| 拍的时候用的工具：把任务单交给模型出片出图（经 EvoLink）、选模型的能力卡、进度页、展示台、接 ComfyUI | [film-crew/overview.md](film-crew/overview.md) |

- 拍片从 video-film-maker 读起，它会在要用白模、要找音效的地方指过来。白模和音效两部分也能单独用：手里有镜头表就能搭白模，有要找的声音就能挑录音。
- 三部分里提到「blender-previz skill」「video-film-maker skill」「refsound」，指的就是本目录下同名的子文件夹；提到「film-crew 插件」，指的是本目录下的 `film-crew/`。

## 出图出视频：先报价，批准了再生成

所有生成都经 EvoLink CLI，花钱之前一定先报价、等人点头：

1. 写任务单（`jobs/*.json` 视频、`jobs_img/*.json` 图），格式见 [film-crew/formats/job-sheet.md](film-crew/formats/job-sheet.md)。
2. `python3 film-crew/backends/scripts/filmgen.py request <单子…>`：看会执行哪些 `evolink` 命令、input JSON 是什么，什么都不执行。
3. `python3 film-crew/backends/scripts/filmgen.py estimate <单子…>`：本地图和视频先 `evolink upload`（免费），再 `evolink estimate` 给每张单子报价（免费），最后一行是总额。**把每张的价格和总额给人看，等人批准。**
4. `python3 film-crew/backends/scripts/filmgen.py run <单子…> --budget-usd <批准的总额>`：每张单子在总额以内才 `evolink generate … --quote <报价 ID> --confirm`，再 `evolink tasks wait`、`evolink download`；超了就停下来再问。报价最多 15 分钟有效，过期的会重报一次。
5. 本 skill 自己的脚本也走同一个后端：`video-film-maker/scripts/occut.py gen|chain`、`movie.py` 和 `blender-previz/scripts/gimg.py` 都要 `--budget-usd`（gimg 先 `--estimate`）。

手工跑一条时的四步也是这样：`evolink estimate --model <模型> --input-file job.json` 拿报价 ID → 给人看价格、人批准 → `evolink generate video --quote <报价 ID> --confirm --wait` → `evolink download <任务 ID> --output <文件>`。

参考价（2026-12-20 公开报价，5 秒一条）：Wan 3.0 1080p 约 0.75 美元，HappyHorse 1.1 720p 约 0.56 美元，Seedance 2.6 720p 约 1.56 美元，MiniMax H3-Max 768p 约 0.38 美元；GPT Image 2.6 一张 1536x864 high 约 0.06 美元。每个模型收什么、怎么选，看 [film-crew/backends/cards/](film-crew/backends/cards/overview.md)。
