# smoke：几张最短的单子

一个小项目目录，几张最短的单子，没有人。换了机器、换了账号或改了适配以后，先 `request`、`estimate` 各跑一遍，再（人批准后）每个模型真跑一条最短的。

## 单子

| 文件 | EvoLink 模型 | 要什么 |
|---|---|---|
| jobs/smoke_wan.json | wan3.0-text-to-video（单子里写 `wan3.0-video`） | 文生，2 秒（最短），480P，窗边冒热气的茶壶 |
| jobs/smoke_h3.json | minimax-h3-max-text-to-video（单子里写 `minimax-h3`） | 文生，5 秒（最短），768P，同一个画面 |
| jobs/smoke_sd26.json | seedance-2.6-text-to-video（单子里写 `seedance-2.6`） | 文生，4 秒（最短），720P，同一个画面 |
| jobs_img/smoke_img.json | gpt-image-2.6-sunburst（不写 `model` 时的默认） | 改图：把 media/box_wm.png（白模里一个方块）画成照片里的木箱，1536x864，high |

## 命令（在这个文件夹里）

```
python3 ../../scripts/filmgen.py request jobs/*.json jobs_img/*.json    # 先看会执行什么
python3 ../../scripts/filmgen.py estimate jobs/*.json jobs_img/*.json   # 报价，免费
python3 ../../scripts/filmgen.py run jobs/smoke_wan.json --budget-usd 0.10        # 人批准后，一条视频
python3 ../../scripts/filmgen.py run jobs_img/smoke_img.json --out keys --budget-usd 0.10  # 一张图
```

## 结果

2026-12-20 用 `estimate` 报过价（公开默认价，没有真生成）：

| 单子 | 报价 |
|---|---|
| smoke_wan | 0.075 美元（2 秒 480p，按每个任务最低 0.075 计；表里四舍五入显示 0.07） |
| smoke_h3 | 0.38 美元 |
| smoke_sd26 | 1.25 美元（4 秒 × 0.3124） |
| smoke_img | 0.064 美元（1 张输入图，按 token 粗估，按实际用量结算） |

各模型每种喂法的报价在各自的能力卡（[../../cards/](../../cards/overview.md)）。原作者在百炼上真跑过 smoke_wan（2026-11-20、11-22，854×480、30 fps、2.02 秒），那是改编前的接口，结果文件没有搬过来。

## 留下的

| 文件 | 是什么 |
|---|---|
| media/box_wm.png | 改图的输入：脚本画的白模静帧 |
