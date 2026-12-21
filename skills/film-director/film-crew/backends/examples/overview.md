# examples：例子单子、命令和报价

| 在哪 | 是什么 |
|---|---|
| [smoke/](smoke/overview.md) | 几张最短的单子（Wan 3.0、MiniMax H3-Max、Seedance 2.6、gpt-image），拿来看 `request` 打印什么、`estimate` 报多少钱 |

单子格式的例子（每种喂法一张，还有一张交给 Seedance 的）在 [../../formats/examples/jobs/](../../formats/examples/jobs/overview.md)。

## 常用命令

都在项目目录里跑；`<本目录>` 是 backends 这个文件夹。先 `evolink auth login` 登录一次。

```
# 看会执行什么（不执行、不上传、不写文件）
python3 <本目录>/scripts/filmgen.py request jobs/*.json

# 报价（免费）：上传本地文件、每张单子一个报价，最后一行是总额，给人看
python3 <本目录>/scripts/filmgen.py estimate jobs_img/k_s01.json jobs_img/k_s02.json

# 人批准以后在这台机器上出图，放进 keys/；--budget-usd 是批准的总额
python3 <本目录>/scripts/filmgen.py run jobs_img/k_s01.json jobs_img/k_s02.json --out keys --budget-usd 0.15

# 可选：视频送到另一台机器上跑（要 FILM_SEND_HOST、FILM_SEND_REMOTE，那台机器上 EvoLink CLI 已登录）；没等完（退出码 3）就再调一次
python3 <本目录>/scripts/filmgen.py send . --budget-usd 5 --wait 540
```

单元测试怎么跑，在 [tests/overview.md](../tests/overview.md)。
