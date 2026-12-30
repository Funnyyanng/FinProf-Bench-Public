# FinProf-Bench 8.0

**中文金融研究报告评测基准**　·　10 类题材　·　50 项写作委托　·　150 篇模型原稿

**AI 能识别一篇金融研报中真正改变判断的那句话吗？** FinProf-Bench 既检查研报的事实、推理和决策价值，也检验自动评审能否找到支撑评分的原句。8.0 聚焦分析深度，把它拆成三个可验证的问题。报告增加了什么认识？哪条证据支持它？什么变化会让结论失效？

**[研究报告 · 27 页](output/pdf/FinProf-Bench_8.0_研究报告.pdf)**　·　[下载离线研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v8.0.0/FinProf-Bench-8.0.zip)　·　[逐页证据](v8/EVIDENCE.md)　·　[复现说明](v8/README.md)　·　[全部下载](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/v8.0.0)

公开版已去除个人署名与内部项目信息，保留研究设计、原始回答、失败记录和可复核的计算过程。

## 从一个研报判断开始

[投中信息的季度统计](https://pdf.dfcfw.com/pdf/H3_AP202510291771476189_1.pdf#page=3)显示，新设基金从 1,254 支增加到 1,475 支。能据此判断实际募资额回升吗？

| 两份稿件都算对了数字 | 读者从中知道了什么 |
| --- | --- |
| 新增 221 支，环比增长 **17.62%**。 | 确认支数增幅，能用来核对图文差异。 |
| 若各基金自成立起观察相同天数，平均实缴减少 20%，总实缴反而下降 **5.90%**。 | 给出了反例，说明需要逐支核对到账流水。 |

第二行是压力情景。实际到账额未知。按 `1,475 × 0.8 ÷ 1,254 − 1` 复算，只要平均实缴降幅超过约 14.98%，支数增加与总额下降就可以同时发生。[对照两份等长稿](v8/examples/paired.json) · [查看模型原答](v8/examples/paired-answers.json)

**自己试一次**　下载[证据核查页](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v8.0.0/FinProf-Bench-8.0-explorer.html)，保存后用浏览器打开。选择「哪句话有增量」→「整稿换句」→「查看依据与模型选择」。两篇各 1,726 个字符的稿件只改了第 41 句。先自己选，再看调换两稿顺序后，评审是否依然指向同一句。

## 实验发现

**给出相同档位的两位评审，可能依据不同。** 两种主评审都能解析的 135 篇原稿中，106 篇同档。其中只有 10 篇指向同一句新增推论。一篇报告可以有多条合理推论，因此不能把其余 96 篇都判为错误。[原稿评语](v8/results/natural.csv) · [逐篇引文对照](v8/results/location.csv)

**明确提示评审寻找增量，在本次主实验中未见改善。** 30 道题各做成短评和整稿，由两种主评审分别判断，合计 120 个组合。每个组合交换稿序再评一次，只有两轮都选中包含目标推论的稿件才算通过。

| 评阅流程 | 短评 | 整稿 | 两序均选对 | 两序均选对且指出替换句 |
| --- | ---: | ---: | ---: | ---: |
| 综合印象 | 10/60 | 2/60 | 12/120 | 8/120 |
| 增量核验 | 6/60 | 0/60 | 6/120 | 6/120 |

主比较相差 **−5.0 个百分点**。按题材配对重抽的 95% 区间为 [−9.2, −0.8]，但仅 4 类题材出现净变化，双侧符号翻转检验 p = 0.125。样本有限，无法断言该提示对新题有害。[实验设计](v8/contrast.md) · [逐题结果](v8/results/pairs.csv) · [统计汇总](v8/results/summary.json)

**选对答案时，计算或理由仍可能有误。** 图中第三行考察两条核查路径各自能否改变决定或区分剩余解释。最后一项还要核对具体数值或信号预测。

![逐步核对 240 次计划回答。定量题通过数从 92 到 51、26、2，定性题从 85 到 33、20、4。](docs/figures/depth-v8.svg)

例如，[现金门槛题的原答](v8/raw/panel/q/HC-west-compute-1.json)选中了正确路径，给出的两个数却是 98 和 84，均未达到 100。照它自己的数字应当判平。按本轮展示顺序复算，甲为 98.5，乙为 101.2，只有乙能跨过门槛。[核算记录](v8/results/decision_checks.csv) · [图表生成程序](tools/plot_v8.py)

<details>
<summary>为什么要换条件、换顺序、换评审？</summary>

- **文字线索**　只看相邻字对，逐一留出题材，也能选对 29/30 道等长短评。固定两稿、改变读者已知信息后，这条规则完整通过 0/30。另设的门槛和成因题在切换条件时保持单字与相邻字对频数相同。[对照结果](v8/results/shortcuts.csv)
- **顺序敏感**　增量核验的 60 个短评组合中，同序重问时没有变选。交换两个稿件的位置并还原身份后，有 49 个变选。同序重问可能命中缓存。[逐轮记录](v8/results/trials.csv)
- **评审配置**　主评审为 Qwen3-8B 和 GLM-4-9B-0414。另用 Kimi Code k3.1-pro 参加预设子集。在同一批 10 道机构题的短评和整稿上，增量核验要求两序均选对且指出替换句，三种配置分别通过 0/20、2/20、18/20。运行平台、推理模式、输出限制均有差别。这些结果不能作为模型总排名。

</details>

## 离线复现

只用 Python 标准库，已在 CPython 3.9 和 3.12 验证。无需密钥、联网或原始机构 PDF。

**从仓库运行**

```bash
git clone https://github.com/Funnyyanng/FinProf-Bench-Public.git
cd FinProf-Bench-Public
python3 -B v8/verify8.py
python3 -B v8/trace8.py panel q HC-west-compute-1 --full
```

**从[研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v8.0.0/FinProf-Bench-8.0.zip)运行**　完整解压，保留 `FinProf-Bench-8.0.pdf` 和 `code/` 的相对位置。在解压目录执行以下命令。

```bash
cd code
python3 -B verify.py
```

通过时末行含 `PASS  |  FinProf-Bench 8.0`。程序核对 6,754 项[文件指纹](v8/seal.json)，从 6,314 份已保存原答重建 55 张 CSV 和 2 份 JSON，再用[另一套实现](v8/crosscheck8.py)复算主要结果并运行 [166 项测试](v8/test8.py)。离线复现针对已保存的实验，重新请求远端模型可能得到不同结果。

## 评阅自己的研报

**用浏览器评阅**　下载[研报评阅页](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v8.0.0/FinProf-Bench-8.0-reader.html)，填入委托、已知材料和待评正文，标记关键原句。按机制、推理、证据、洞察、批判和决策逐项判断。页面根据[六维量表](v8/rubric8.py)生成描述分与五档结果。分数来自你的选择，页面在本机运行，导出文件包含原稿。

**用代码核查**　在仓库根目录或研究包的 `code/` 中运行。以下命令依次重放原稿评阅、定位两稿差异、核对指定算式。

```bash
python3 -B v8/review8.py demo
python3 -B v8/compare8.py v8/examples/paired.json
python3 -B v8/diagnostics8.py v8/examples/paired.json
```

自动评阅可使用已保存的模型回答。另行开启在线采集会把相关材料发送至外部服务，操作前请阅读[输入规范与联网说明](v8/README.md)。独立评审可使用[双人盲评包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v8.0.0/FinProf-Bench-8.0-blind.zip)，每人仅领取一套材料，各有 20 项核心任务和 97 项扩展任务。

## 数据与研究范围

[资料索引](v8/results/sources.csv)包含 101 份核对过的 PDF。50 项原稿委托中，30 项改编自机构材料，20 项为构造题。每题三份模型原稿，覆盖公司、行业、宏观、固收、市场策略、一级市场、基金、衍生品、量化及并购。机构研报全文未随附。

| 实验 | 检查内容 | 记录 |
| --- | --- | --- |
| [A 原稿](v8/field.md) | 评分、引文和同题排序是否一致 | [定位](v8/results/location.csv) |
| [B 等长换句](v8/contrast.md) | 只换一句后，能否稳定找到增量推论 | [主比较](v8/results/contrasts.csv) |
| [C 证据切换](v8/transfer.md) | 缺少必要前提时能否改判 | [选择](v8/results/transfer.csv) |
| [D 原句核查](v8/probe.md) | 相同数字是否代表同一财务关系 | [候选句](v8/results/claims.csv) |
| [E 决策门槛](v8/panel.md) | 哪个数值变化足以改变决定 | [计算](v8/results/panel_votes.csv) |
| [F 竞争解释](v8/audit.md) | 哪个信号能区分余下的解释 | [判断](v8/results/mechanism_votes.csv) |
| [G 追加复验](v8/refine.md) | 拆开事实和立场后，在新增机构上能否改进 | [复验](v8/results/refine.csv) |

**证据边界**　各组分阶段在本地冻结，未做第三方预注册。共 [6,364 个计划位置](v8/results/receipts.csv)，包括换序与重测。[50 项未返回](v8/results/transport_bounds.csv)保留在分母中。尚无独立金融专家的正式盲评回收，不能据局部受控题推断整篇报告的专家认可率。材料含刻意设置的错误和假设，仅供研究与教学。

## 引用及历史版本

引用时请注明 [FinProf-Bench 8.0 · 中文金融研究报告评测基准](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/v8.0.0) 和所用实验组。引用金融数据时请同时标明原始来源与页码。

[7.0 项目介绍](README_7.0.md) · [7.0 固定版本](https://github.com/Funnyyanng/FinProf-Bench-Public/tree/v7.0.0) · [7.0 研究报告](output/pdf/FinProf-Bench_7.0_研究报告.pdf)
