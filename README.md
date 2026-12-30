# FinProf-Bench · 中文金融研报评测基准

**一份研报算对了数字，提出的判断就可靠吗？** FinProf-Bench 用同一组金融材料考察大模型写出的研报。程序复算指定数值和方向，评审者对照原句判断推理是否成立、是否考虑其他解释，以及什么证据会改变结论。读者可以从每项判断追到原稿、材料和评审依据。

[阅读研究报告（22 页）](research/FinProf-Bench.pdf) · [下载独立离线包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/research-2026.12/FinProf-Bench-research-2026.12.zip) · [查看 50 道研究题](research/code/study/01_materials/tasks.csv) · [运行和评阅指南](research/code/README.md) · [逐页证据索引](research/code/EVIDENCE.md)

| 研究任务 | 现有样本 | 单篇评阅 | 同题比较 |
| --- | --- | --- | --- |
| 10 类题材，50 项委托 | 150 篇模型原稿 | 8 个维度，24 项判据 | 38 对原稿，匿名交换顺序 |

## 一个分母如何改变研报结论

2025 年一季度，新成立的 52 只主动权益基金中有 43 只偏股混合基金，占 **82.69%**。存量中该比例为 2,572 / 4,536，即 **56.70%**。[来源为天风证券原报告第 1 页](https://pdf.dfcfw.com/pdf/H301_AP202504221660638244_1.pdf#page=1)。

[XU2 的一篇原稿](research/code/examples/XU2/L.txt)算对了两个比例。它又提出，若有 14 只因重复计数或分类偏差而剔除，新发占比将降至存量以下。这个判断把两种处理混在了一起。

![新发偏股混合基金占比。重分类 14 只后为 55.77%，去重 14 只后为 76.32%，分处存量基准 56.70% 的两侧。](docs/figures/xu2-sensitivity.svg)

- **重分类**保留这 14 只基金，只改变类别。新发总数仍为 52，29 / 52 = **55.77%**，结论反转。
- **去重**从分子和分母同时扣除 14 只。新发总数变成 38，29 / 38 = **76.32%**，结论保持。

两种情境均为敏感性检验，未断言原始统计存在重复。按[逐项评分示例](research/code/examples/ratings.psv)，第 25 句的分母错误使 M3 得 0 档。第 8 句假设新发基金均留存至季末，据此推算既有存量中有 2,529 只偏股混合基金，I2 得 4 档。两项意见分别保留，读者可以逐句质疑和复核。[查看计算明细](research/code/results/case_XU2.csv) · [查看八维结果](research/code/results/dimensions.csv)

## 怎样用同一套标准评不同题材

题材覆盖公司、行业、宏观、固定收益、市场策略、一级市场、基金、衍生品、量化策略和并购重组。30 项委托改编自 28 家机构的公开材料，另有 20 项使用构造情境。写作者只获得题面，评审者另有参考算式和题目专属指引。

| 环节 | 核心问题 | 可复核的输出 |
| --- | --- | --- |
| 给定材料 | 各篇回答的研究问题、时点和计量单位是否一致？ | [委托、来源与原页](research/code/study/01_materials/) |
| 限定核验 | 指定数值与判断能否复算？正文是否出现可解析的矛盾？ | [通过、矛盾或待核](research/code/README.md) |
| 单篇评阅 | 哪句原文、哪条材料支持这个档位？ | [统一量表](research/code/data/rubric.tsv)与[逐题指引](research/code/data/guides.psv) |
| 同题比较 | 交换两稿顺序后，评委是否还选择同一篇？ | [稳定胜负、平局与转审](research/code/study/03_experiments/E2/pairs.csv) |

**分析深度**考察能否拆解现象、说明作用机制、提出并区分竞争解释。结论边界另查何时应当改判。例如基金题要找出改变分母的操作，[期货套保题 PD1](research/code/examples/PD1/R.txt)要区分到期前的现金缺口与最终损益。追加资金需 20 万元，按时可用的只有 15 万元，迟到的 5 万元无法弥补截止时点的缺口。[复算现金与损益](research/code/results/case_PD1.csv)

单篇评阅覆盖研究目标、事实证据、专业方法、分析深度、全面性、研究洞察、结论边界和表达复核。每维 3 项，各评 0–4 档，三项齐全后才给出维度均值。**不合成总分**。两份完整示例由 AI 辅助编写，用于演示如何从证据得到档位，独立金融专家回收仍为 0 份。

## 离线复现与评阅新稿

克隆仓库后进入 `research/code`，或完整解压[独立研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/research-2026.12)后进入其中的 `code`。保留同级 PDF。复算只需 Python 标准库，已在 CPython 3.9 和 3.12 验证。以下命令不访问模型服务。

```sh
python3 -B verify.py
python3 -B bench.py demo
python3 -B bench.py worked XU2
```

第一条命令校验输入和报告指纹，重建 32 份结果、7 张研究表，核对 21 个图表与关键结论并运行 80 项测试。成功时末行显示 `校验通过`。后两条分别重放已收集的双序评审、复算一份单篇示例。也可以用本机浏览器打开 `results/` 下的 `基准题本.html`、`评分示例.html` 和 `评审对照.html`。

**评阅一份自己的报告**时，先让写作者按同一委托作答。下面用已有稿件演示，`one` 必须是新目录。

```sh
python3 -B bench.py card XU2
python3 -B bench.py prepare XU2 one examples/XU2/L.txt
python3 -B bench.py collect one
```

查看 `one/screen.json` 的限定核验结果。评审者参照 `one/rubric.tsv` 和带分句编号的原稿填写 `one/answers/M001.json` 后，再运行 `collect`。未评项目保持空白。批量写作可用 `prompts` 导出无答案题面，使用 `suite` 汇总交稿与缺稿。详见[使用指南](research/code/README.md)。

## 两项实验分别验证了什么

**核查引文能减少多少错稿放行？** 两套流程分别回放同样的 100 组正误对照。下表三列分别以 100 篇错稿、100 篇正稿和 100 篇错稿为分母，箭头表示核查前后。

| 评审流程 | 错稿放行 | 正稿保留 | 错稿转审 |
| --- | ---: | ---: | ---: |
| DeepSeek-V4-Pro | 8 → 2 | 80 → 80 | 0 → 6 |
| Pro/Kimi-K2.6 | 18 → 9 | 81 → 81 | 1 → 10 |

此前被放行、后来被拦下的错稿全部转入待复核，比较关系错误仍有遗漏。规则制定时看过这批错误，结果只反映开发集回放。另编的 40 组单位题单独列示。[实验一与分类明细](research/code/study/03_experiments/E1/)

**分析更深的稿件，专业质量是否也更高？** 150 篇中有 125 篇同时通过指定数值和方向核验。按完稿、同题、长度和每题取一对的规则，50 题中有 38 题入选。对这 38 对稿件交换呈现顺序，两个维度各有 30 对稳定选出胜者、3 对稳定平局、5 对转审。

两项都选出稳定胜者的 **26 对**中，20 对选中同一稿，**6 对选中不同稿**。这说明两项判断可能分离。换序稳定率 33/38（86.8%）衡量特定配置下评委的自洽程度，无法据此推断专家认可率或基准准确率。[筛选过程](research/code/study/02_data/) · [实验二交叉表](research/code/study/03_experiments/E2/matrix.csv) · [逐对记录](research/code/study/03_experiments/E2/)

## 数据、复核与引用

[研究报告源稿](research/code/paper/研究报告.md)按研究背景、基准构建、跨题材案例、实验验证和研究展望组织。[研究目录](research/code/study/)把章节与输入、脚本和结果逐一关联。[相关工作](research/code/RELATED.md)对照金融问答及整篇研报评测方法。[首页图表生成脚本](tools/plot_research.py)直接读取随附复算表。

- 当前研究快照为 **`research-2026.12`**。公开数据保留生成稿、可见评语、失败状态与补测顺序。可离线重算已有记录，无法重现模型采样过程。详见[数据字典](research/code/DATA.md)和[文件校验清单](research/code/SHA256SUMS)。
- 任务基于给定材料，不能把题目专属答案直接套用到任意外部研报。引用材料时请一并标明[原始来源及页码](research/code/data/sources.csv)。样本包含假设和刻意设置的错误，仅供研究复核。
- 引用本版可写作 **FinProf-Bench. 中文金融研报评测基准，跨题材研究版，2026 年 12 月**，并附[固定版本](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/research-2026.12)。历史研究保留在 [8.0 分析深度评测](README_8.0.md)和 [7.0 整稿评测](README_7.0.md)，各版实验分母及协议分别列示。
