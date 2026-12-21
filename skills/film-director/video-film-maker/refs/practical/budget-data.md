# 预算用的典型值（原子时间和单价）

一句话：这些是估预算、判断「这次是不是慢了、贵了」时用的参照值。数字会过时：换了模型、地域、网络或机器，先重测再用。数字都在 [budget-data.json](budget-data.json)，[scripts/budget.py](../../scripts/budget.py) 用它算；这里只记 json 里没有的说明。

测的时间和来源：调用时间、重抽系数、agent 时间是原作者 2026-11-10 至 11-16 记的（视频调用是 744 次直接调百炼 wan3.0-video 的记录，本地操作和网络在 2026-11-16 实测）；单价是改编时换成的 EvoLink 公开默认价（2026-12-20 查）。经 EvoLink 调用的时间没有重测。

## 一次生成调用要多久（`wan_calls`）

wan3.0-video 普通队列，从提交到出结果的总时间（秒）；「典型」是中位数（`p50`），「正常范围」是 10%–90%（`p10`–`p90`）。这几天普通队列基本不排队（提交即开始），时间几乎全在生成上。

- 时长越长越慢，大致按「每秒视频约 17–27 秒」（`wall_per_output_s`）估；续写和参考图最慢。
- 下载结果另算：一段 15 秒 1080P 视频几十 MB，按 `network` 的速度估。
- HappyHorse 1.1 一次试调：生成 480P 3 秒的视频，文生用了 71 秒、首帧用了 128 秒。
- Seedance 2.5 / 2.6、MiniMax H3-Max：典型调用时间还没测，估时间时暂用 Wan 的数字。

## 单价（`price_usd_per_s`，美元 / 秒）

- 键是 EvoLink 模型 ID（`wan3.0-text-to-video` 这样，一种喂法一个），`list` 里按清晰度；`budget.py estimate` 的计划里 `model` 写这里的键。
- 出处：`evolink models pricing --model <id> --view full`，2026-12-20 查；是公开默认价，不含账户折扣和促销。和 [film-crew 的 prices.json](../../../film-crew/backends/cards/prices.json) 是同一组数。
- wan3.0-prime-* 是快队列，贵约一半。
- 参考视频、续写：Wan 3.0 按（参考视频秒数 + 输出秒数）计、单价不变；Seedance 带视频时换成 `with_video_input` 那一档、也按（输入 + 输出）秒数计；MiniMax 参考视频另按输入秒数计。
- 每个模型每个任务都有最低收费，按秒数乘出来的数比它小时按最低收费算；所以这里乘出来的只是参照，开拍前用 film-crew 的 `filmgen.py estimate` 给每张任务单报一次实价，把总额给用户看。

## agent 自己（`agent_per_film`）

接口断线后等着续跑的时间不算在内。

## 网络（`network`）

用 `budget.py netcheck` 现场测一次，和这里的数字比：慢到两倍算偏慢，慢到四倍算很慢。这里的典型值是原作者测的百炼接口；`netcheck` 现在测的是 EvoLink 的接口（`api.evolink.ai`，没登录会回 401，不花钱），换了接口以后先当参照。

## 怎么重测

- 生成调用：统计各次调用状态文件里的提交、开始、结束时间（`timing`）和计费秒数（`usage.duration`）。
- 单价：`evolink models pricing --model <id> --view full`，或直接 `evolink estimate` 报价。
- 本地处理：把 `local_ops_s` 里的操作各跑一次。
- 网络：`budget.py netcheck`。
