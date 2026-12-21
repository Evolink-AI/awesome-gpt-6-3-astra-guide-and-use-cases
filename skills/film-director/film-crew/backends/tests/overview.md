# tests：单元测试

| 文件 | 是什么 |
|---|---|
| [test_backends.py](test_backends.py) | 不连网、不花钱、不跑真的 `evolink`：Seedance、HappyHorse 的提示词改写做两遍和一遍一样；视频还是图片、喂法、混写拒收；每个模型名都交给 evolink、不认得的拒；家族 + 喂法选到哪个 EvoLink 模型、对不上的拒；各种 `problem()`；每个模型每种喂法的 input JSON 只用 [evolink-schemas.json](evolink-schemas.json) 里那个模型的字段、必填的都在、取值在枚举里；一条任务用假的 CLI 走完（上传 → 报价 → 生成一次 → 等 → 下载，写状态文件；超过批准总额、没有总额都不生成；生成的回执丢了不重发；失败照记；`"@NAME"` 首帧截帧再上传；出图几张都下回来）；`request` 不连网、不跑命令、不写文件 |
| [evolink-schemas.json](evolink-schemas.json) | 测试对照用的字段表：`evolink models schema <model>` 2026-12-20 的结果（Seedance 2.6、GPT Image 2.6 还没有 schema，照网页文档抄） |

## 怎么跑

在 backends 目录里：

```
python3 -B -m unittest discover -s tests -v
```
