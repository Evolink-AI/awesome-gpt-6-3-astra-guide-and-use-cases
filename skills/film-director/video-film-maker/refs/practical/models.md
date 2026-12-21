# 用过的几个视频模型

方法正文和模型无关。换模型时先看这里：各家能用的模式不一样，接法也要跟着换。单价在 [budget-data.json](budget-data.json)（EvoLink 美元价），Wan 3.0 的毛病在 [wan3-notes.md](wan3-notes.md)。所有模型都经 EvoLink 调（`evolink auth login` 登录，不要 key）：本 skill 的 `scripts/wan.py`，或同一个文件夹里 film-crew 的 backends（[../../../film-crew/backends/](../../../film-crew/backends/overview.md)，先 `request` 看、`estimate` 报价、人批准后 `run`），任务单格式一样；每个模型收什么看它的[能力卡](../../../film-crew/backends/cards/overview.md)。下表的「模式」「审核」「接下一段」是原作者 2026-11 在各家官方接口上的实测，改编时只改了「怎么调」和 EvoLink 上不一样的地方。

| | Wan 3.0（`wan3.0-video`） | HappyHorse 1.1 | Seedance 2.5（经 EvoLink 首选 2.6，写法一样） |
|---|---|---|---|
| 怎么调 | EvoLink，`scripts/wan.py`（不写 `model` 就是它） | EvoLink，`scripts/wan.py` 写 `"model": "happyhorse-1.1"` | EvoLink，`scripts/wan.py` 或 film-crew 的 `filmgen.py` 写 `"model": "seedance-2.6"`（或 `seedance-2.5`） |
| 模式 | 文生、首帧、首尾帧、参考图、参考视频（续写、动作参考） | 文生、首帧、参考图；`wan.py` 按输入自动选 EvoLink 上对应的模型 | 文生、首帧、首尾帧、参考图（最多 30 张）；经 EvoLink 还能给参考视频，另有专门的续写模型（`seedance-2.6-video-extend`） |
| 没有的 | — | 尾帧、首尾帧、参考视频（续写） | 原作者那时：方舟的参考视频只收公网链接或素材 ID，脚本不送，Seedance 的镜头用参考图或首尾帧。经 EvoLink：本地视频先 `evolink upload` 就能送（参考视频的秒数也计费）；2.6 没有 480p |
| 单次时长 | 我们定 ≤ 15 秒（接口到 30 秒） | 3–15 秒 | 4–30 秒 |
| 声音 | 有，`audio` 开关 | 有（一次试调两段都带声音），没有开关 | 有，请求里 `generate_audio` 打开 |
| 参考图在提示词里叫 | 图1、图2 | [Image 1]、[Image 2]，要写明是图里的哪个东西；EvoLink 上叫 character1、character2，后端自动改 | 看官方提示词 skill（[sd25-pe](prompt-skills/overview.md)）；EvoLink 上叫 @image1、@video1，后端把 图N、视频N 自动改过去 |
| 接下一段 | 续写、首尾帧 | 首帧：用上一段的最后一帧 | 原作者在方舟上用官方返回的尾帧（`return_last_frame`，链接 24 小时有效）当下一段的首帧；自己在本地截的帧会被审核拦下。EvoLink 不回官方尾帧：首帧写 `"@上一段"` 时后端只能本地截最后一帧再上传，被拦就用下面这个办法。首帧和参考图不能一起用：既要接上一段、又要锁住人物时，就把尾帧当一张参考图给，提示词里写「作为首帧」（《雨停之前》实测） |
| 审核 | — | — | 输入图里有写实的人脸会被拒（不计费）；动漫、插画、背影能过 |

## 按类型选哪家（比过 9 部片之后，11-17）

- 生活化的写实片：Wan 3.0（《末班车》《沙发》）。
- 动画：Seedance 2.5（《纸飞机》《雨停之前》，二维手绘）。
- HappyHorse 1.1：拍了同剧本的写实片《末班车》和动画《纸飞机》，都不如上面两家。
- 打斗：Wan 3.0 一般（《停车场》）；别家还没拍过打斗。

- HappyHorse 首帧模式的画幅跟着首帧走，没有画幅参数。它也没有提示词扩写开关。它输出 24 fps（Wan 是 30 fps），config 里按 30 fps 写的帧数，用在它上面要换算。
- 没有续写和首尾帧的模型，衔接只能靠剪辑和首帧：[续写](../../transitions/extension.md)、[首尾帧过渡段](../../transitions/bridge.md) 换成 [切镜拼接](../../stages/4-edit/cut-not-chain.md) 或用上一段的最后一帧当首帧。
- 各模型上什么事件、什么写法和种子被用户选中，记在 [经验账本](experience.md)。
- 除了 Wan 3.0，别的模型都只试过几次：上表里的「没有」是照接口文档写的，「有」多半只实际调过一两次。
