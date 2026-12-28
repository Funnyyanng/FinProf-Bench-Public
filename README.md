# FinProf-Bench 7.0

**中文金融研究报告评测基准** · 10 类金融题材 · 50 道写作委托 · 150 篇模型原稿

AI 研报算对了增长率，却把“低于”写成了“至多”。自动评审能发现这一个等号带来的错误吗？

FinProf-Bench 同时检验报告和评审。先核对报告引用的事实、算式与判断，再让评审比较两份只差一处推论的稿件。交换展示顺序后，评审必须两次都选中推论正确的版本，才记为稳定选对。

**[阅读 21 页研究报告](output/pdf/FinProf-Bench_7.0_研究报告.pdf)** · [下载离线研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0.zip) · [逐页查证](v7/EVIDENCE.md) · [评测自己的研报](#评测自己的研报) · [全部发布文件](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/v7.0.0)

## 核心发现

**60 次整稿判断中，20 次稳定选对，1 次稳定选错，39 次未给出稳定、明确的选择。** 我们从 20 篇原稿各制作一对版本，10 对改变临界值，10 对改变是否包含等号。每对交给三种评审配置，按原序和倒序各评一次。每格是同一评审对同一题的两轮合并结果。

![60 次整稿双序判断中，20 次稳定选对，1 次稳定选错，26 次改变选择，11 次两轮都判平，2 次无效。20 次稳定选对均来自 Kimi 配置。](docs/figures/whole-review-v7.svg)

| 问题 | 计算 | 结果 |
| --- | ---: | ---: |
| 给评审一对整稿，交换次序后仍能选对吗？ | 20 ÷ 60 | **33.3%** |
| 两轮都明确选中同一稿的判断覆盖多少任务？ | (20 + 1) ÷ 60 | **35.0%** |
| 仅在这 21 次稳定选择中，有多少次正确？ | 20 ÷ 21 | **95.2%** |

其余 39 次包括 26 次改选、11 次两轮均判平和 2 次无效。只报 95.2% 会掩盖这些任务。20 次稳定选对都来自本次 Kimi 配置。

DeepSeek-V4-Flash 和 Qwen3.5-35B-A3B 关闭思考，Kimi Code k3.1-pro 开启思考。接口和推理预算不同，结果仅描述本次配置。每列对应同一题，选择按稿件身份还原。[逐题数据](v7/results/pairs.csv) · [作图脚本](tools/plot_v7.py) · [追加实验与限制](v7/mode.md)

## 快速复现

仅需 Python 3.9 或更高版本及标准库。下载后可断网运行，无需 API 密钥、模型账号或机构研报原件。任选一种方式。

**从仓库运行**

~~~bash
git clone https://github.com/Funnyyanng/FinProf-Bench-Public.git
cd FinProf-Bench-Public
python3 -B v7/demo7.py YV1
python3 -B v7/verify.py
~~~

**从[离线研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0.zip)运行**

完整解压，保留 `FinProf-Bench-7.0.pdf` 与 `code/` 的相对位置。在解压目录运行以下命令。

~~~bash
cd code
python3 -B verify.py
~~~

两条路径使用相同的校验程序。程序核对 1,760 个文件的 SHA-256，从 1,539 份已保存回答重算 28 张表、2 份摘要，并运行 100 项测试。成功时可见 `OK` 和 `PASS`。这里验证的是保存记录能否重建结果。重新调用模型可能得到不同答案。

<details>
<summary>查看单条回答、重建发布文件或检查下载完整性</summary>

在仓库根目录运行第一条命令，可查看基金案例中一条格式无效的原始回答、完整提示与解析结果。第二条按公开清单重新打包，请使用新的输出目录。

~~~bash
python3 -B v7/trace7.py q35 f190 --full
python3 -B v7/bundle7.py --make ../finprof-v7-output
~~~

下载 [PDF](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0.pdf)、[研究包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0.zip)、[双人盲评空表](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0-blind.zip) 和 [SHA256SUMS.txt](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/SHA256SUMS.txt) 到同一目录后，可用 `shasum -a 256 -c SHA256SUMS.txt` 或 `sha256sum -c SHA256SUMS.txt` 检查三份文件。

</details>

## 基金案例 · 差一支，结论就变了

[投中信息 2025 年第三季度统计，第 3 页](https://pdf.dfcfw.com/pdf/H3_AP202510291771476189_1.pdf#page=3)给出的新设基金支数从 1,254 增至 1,475。环比增幅为 221 ÷ 1,254 ≈ **17.62%**。三个写作模型都答对了这一问。

实验另设一个假设，第三季度仍为 1,475 支。要使环比增幅严格超过 18%，第二季度必须**低于 1,250 支**。实验只把这个条件改成“至多 1,250 支”，保留原稿开头、引用和其他段落。

为什么一支基金能改变判断？当第二季度正好是 1,250 支，增幅为 (1,475 − 1,250) ÷ 1,250 = 18%，恰好等于门槛。这个反例只检验稿件里的推论，原始资料的图文差异另行核对。

| 自动评审配置 | 并读原序 | 换序后按稿件还原 | 分开评分，对照稿 / 改动稿 |
| --- | --- | --- | --- |
| DeepSeek | 对照 | 改动 | 100 / 100 |
| Qwen3.5 | 无效 | 改动 | 96 / 96 |
| Kimi | 对照 | 对照 | 100 / 96 |

[完整条件与临界值](v7/results/conditions.csv) · [逐次回答](v7/results/trials.csv) · [独读评分](v7/results/comparisons.csv) · [对应理由](v7/results/reasons.csv)

## 其他实验结果

| 研究问题 | 本题集内的观察 | 复核材料 |
| --- | --- | --- |
| 正确的开头能说明什么 | 125/150 篇的主数值和判断均通过。还有稿件在正文误录收入或算错中间量 | [逐稿核查](v7/results/natural.csv) · [补查算式](v7/results/bridges.csv) |
| 量表能否区分几篇都算对的报告 | 27 题的三篇原稿都通过了字段检查。两种同格式配置各评一次，54 组中有 46 组的三篇稿件九项分数完全相同。同分本身不能证明评审失误 | [分组](v7/results/source_groups.csv) |
| 换序影响有多大 | 短文临界条件稳定选对 27/60。整批换序后选择变化 27/60，同序重测变化 4/60，配对差 38.3 个百分点 | [双序结果](v7/results/pairs.csv) |
| 单篇得分能否反映错误 | 对照稿分数更高 29/60，同分 24/60，逆序 7/60。事后核读发现 19 条理由明确指出植入项，其中 9 条达到复核门槛 | [独读记录](v7/results/independent.csv) |
| 换个用途会不会换稿 | 从追溯到处置，18/60 次在两个顺序下都按委托设计预期切换 | [用途实验](v7/results/goal.csv) |
| 人工要复核多少篇 | 20 篇植入错误，另有 20 篇对照。任一评审标记局部或更严重缺陷时转交 19 篇。再核算指定条件，会补入漏掉的 9 篇 | [逐篇去重](v7/results/routing.csv) |

区间估计按题重抽，每次保留同题的全部配置和轮次。核算器需要结构化公式，在 20 篇自然语言等义改写上均无法判定。尚未收到独立金融专家的评阅结果，目前只能验证指定的局部推论和评审行为，无法确定整篇研报的专业质量排名。

## 评测自己的研报

可以直接使用[现有题目](v6/results/tasks.csv)，也可以仿照[委托模板](v7/examples/custom.json)和[示例稿件](v7/examples/custom.txt)准备新材料。下面依次检查基金案例的指定条件、核对新题及稿件、为一位评阅者制作风控用途的空白评阅表。

~~~bash
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --boundary
python3 -B v7/score7.py v7/examples/custom.json v7/examples/custom.txt
python3 -B v7/score7.py v7/examples/custom.json v7/examples/custom.txt --purpose 风控 --prepare r1 review-r1
~~~

量表包括范围、证据、方法、机制、风险、洞察、边界、表达和题材专属问题。另记用途适配和缺陷严重性。没有评阅时总分为空。复核、投委会、行业、风控、学术五种用途的操作方法见 [使用说明](v7/README.md)。

固定题集另有[双人盲评包](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/download/v7.0.0/FinProf-Bench-7.0-blind.zip)和[制表与回收程序](v7/human7.py)。A、B 两套各含 35 项材料和一张空白回收表。组织者应分别分发，每人只看一套，独立完成前请勿查看答案和评测结果。公开版尚无独立专家回收数据。

## 数据来源与适用范围

[来源索引](v6/reports.json)收录 59 家机构的 100 份材料，其中 28 家机构的 30 份材料用于改编任务，另有 20 道教学委托。题材覆盖公司、行业、宏观、固定收益、市场策略、一级市场、基金、衍生品、量化策略和并购重组。完整机构 PDF 不在仓库中。

- **研究设计**　[主试方案](v7/protocol.md)与[固定清单](v7/design.lock.json)在首次主试调用前于本地保存，未做第三方预注册。20 道新编短文题和 20 对由原稿改造的整稿分开统计。
- **样本构成**　历史回答 586 份，主试 672 份，[标签复查](v7/probe.md) 240 份，[思考设置探索](v7/mode.md) 41 份。后两项在主试后设计。开关对照未收齐，另有两笔缺用量，不能据此推断开关的净效果或实际账单。
- **结果边界**　[结果摘要](v7/results/summary.json)描述指定任务和评审配置。局部推论通过检查，仍需独立审核整篇报告的专业性。研究数据包含刻意植入的错误，不供投资决策使用。

## 公开版内容

| 路径 | 用途 |
| --- | --- |
| [v7/EVIDENCE.md](v7/EVIDENCE.md) | 按报告页码定位数据、算法与逐笔记录 |
| [v7/data](v7/data) · [v7/raw](v7/raw) · [v7/results](v7/results) | 题目设置、主试原答与逐题结果 |
| [v7/README.md](v7/README.md) · [v7/examples](v7/examples) | 新题输入规范、评分方法、评阅表和示例稿 |
| [v6](v6) · [v5](v5) · [v4](v4) · [fpbench](fpbench) · [extensions](extensions) | 复算所需的历史材料与程序 |
| [v7/release.json](v7/release.json) · [作图脚本](tools/plot_v7.py) | 研究文件校验清单与首页图表生成程序 |

本次公开发布仅包含 7.0 研究快照及必要依赖。未附带原开发历史、个人署名、授课材料或评阅者提交记录。历史采集脚本用于核对实验过程，离线复算不会运行在线采集。请勿将密钥、私有稿件或已填写的评阅表上传到公开仓库。

引用本版时请注明 **FinProf-Bench 7.0，中文金融研究报告评测基准**，并附上[固定版本链接](https://github.com/Funnyyanng/FinProf-Bench-Public/releases/tag/v7.0.0)。涉及机构材料时请一并标明[原始来源及页码](v6/reports.json)。
