# FinProf-Bench　跨题材金融研报评测基准

公开研究版 · 专业质量、分析深度与评审一致性

[五章研究目录](study/README.md)　·　[八维评分示例](results/评分示例.html)　·　[浏览基准题本](results/基准题本.html)　·　[研究报告](../FinProf-Bench.pdf)　·　[可编辑报告](paper/研究报告.md)　·　[证据索引](EVIDENCE.md)　·　[数据字典](DATA.md)　·　[文献对照](RELATED.md)

FinProf-Bench 评估大模型在给定材料下撰写中文金融研报的表现。10 类题材共用 8 个维度、24 项判据。50 项委托分别规定材料、核算口径和结论方向，另给出专业方法、竞争解释与改判条件的评审指引。

**先看一个例子。** 用浏览器直接打开 [基准题本](results/基准题本.html#XU2)，展开基金题 XU2 的评审指引，再打开[两篇原稿](results/评审对照.html#pair-XU2)。两篇都算对了新发占比 43/52。左稿第 25 句把两种处理放在一起。若只重分类 14 只，新占比为 29/52，低于存量的 56.70%。若剔除 14 只重复计数，分母也要减 14，29/38 仍高于存量。这一反例说明，核对一个正确数字后还要检查作者据此主张了什么。

| 想做的事 | 入口 | 产出 |
| --- | --- | --- |
| 查委托和评审口径 | `bench.py catalog`、`bench.py card XU2` | 材料、参考、来源、三条指引 |
| 核对两份完整的示例评分 | `bench.py worked XU2`、`bench.py worked PD1` | 每稿 24 项理由和引句、8 个维度均值 |
| 评阅一份新稿 | `bench.py prepare`、`bench.py collect` | 限定检查、分项证据与未评项 |
| 比较同题多稿 | `prepare` 加 `--complete`，再用 `collect` | 择对理由、双序答卷、分维度判断和转审原因 |
| 评测一套生成稿 | `bench.py prompts`、`bench.py suite` | 写作题面、缺稿、限定项逐题和分题材结果 |
| 复核研究报告所用结果 | `verify.py`、`run.py` | 逐项重建结果、对照报告、运行测试 |

程序只读取本地文件，不调用模型。算式与指定字段由程序核对。开放推理由评审者读稿判断，程序检查答卷、关联原句并汇总。独立金融专家正式回收为 **0 份**。对既有稿件的评委比较仅是应用示例，换序稳定率不能用作基准准确率。

## 运行环境与快速复核

从仓库进入 research，或解压对应研究包。请保留同级的 `FinProf-Bench.pdf` 与 `code/`。以下命令均在 `code/` 下运行。离线评测和验证只需标准库，已在 CPython 3.9.6 和 3.12.16 验证。使用 UTF-8，Windows 可将 `python3` 换为 `py -3 -X utf8`。交互题本、评分示例和原稿对照页均可直接在本机浏览器打开。

```sh
python3 -B verify.py
python3 -B bench.py demo
```

第一条命令核对文件清单与同版 PDF，按输入重建 32 份输出和 7 张研究表，逐字节比对，检查 22 页源稿中 21 个图表的关键字段与结论，再运行 80 项测试。成功时末行显示“校验通过”。第二条重放 XU2 的两份现有回执，两个限定检查均为 `verified`，深度与专业质量均为 `right`。这两个选择来自既有的双序判断。

`prepare`、`prompts`、`rebuild` 要求目标目录尚不存在。请为不同实验另起目录，保留原始输入与回收。以下示例的命令行只使用相对路径。

## 按五章报告复核

在[研究目录](study/)按题号查材料和分母，按实验查结果。验证时用公开评审记录重算，脚本不会发起网络请求。若只需要浏览，直接打开[错误类型明细](study/03_experiments/E1/by_type.csv)与[深度和专业质量交叉表](study/03_experiments/E2/matrix.csv)。

```sh
python3 -B research.py check
python3 -B research.py E1
python3 -B research.py E2
```

`research.py export ../按研究用途导出` 可将材料与结果按目录另存到新位置。原始路径、归属和文件指纹见[文件登记表](study/inventory.csv)。按用途导出的目录含评审答案，不能当作发给写作者的无答案题面。

## 先重现两份单篇评分

[离线评分页](results/评分示例.html)按维度展开原句、档位描述和材料。XU2 左稿是基金结构研究，PD1 右稿是商品期货套保。两篇都是既有原稿。本次研究整理时由生成式 AI 依据量表逐项拟定示例档位，已知既有评语。程序复核档位与证据的对应关系并计算均值。示例不能验证评委准确率，也没有进入历史回执或独立专家样本。

```sh
python3 -B bench.py worked XU2
python3 -B bench.py worked PD1
```

两条命令直接读取[48 条示例记录](examples/ratings.psv)，从原文提取分句，返回完整的 `profile`。若希望通过与新稿完全相同的收表流程复核，按下列命令在两个新目录中装入随包给出的示例答卷。仅替换这两个新目录里未填写的空表。

```sh
python3 -B bench.py prepare XU2 fund examples/XU2/L.txt
cp results/form_XU2.json fund/answers/M001.json
python3 -B bench.py collect fund
python3 -B bench.py prepare PD1 hedge examples/PD1/R.txt
cp results/form_PD1.json hedge/answers/M001.json
python3 -B bench.py collect hedge
```

- 每一批都只有一篇稿件。`profiles.M001.n_scored` 为 24，`pair` 为空。[维度表](results/dimensions.csv)按量表原始顺序列出三个档位和等权平均。无跨维度总分。
- XU2 的 M3 关联第 25 句和 S1，三项专业方法为 3、3、0，均值 2.00。去重时分母也要调整。[基金条件试算](results/case_XU2.csv)提供两种处理的数值。
- PD1 的 J3 关联第 26 句和 S3。按时多取得 5 万元才足以覆盖原缺口。假设改用第 25 句的结算价，次日须补 28 万元。在两种平仓价格下，最终合并节约分别为负 18 万元与正 2 万元。见[现金与损益试算](results/case_PD1.csv)。
- `worked` 的 `profile` 对应 `collect` 的 `profiles.M001`。前者额外给出展示用的检查项名称和短摘录。`demo` 则是已有双序选择，不能与以上分项均值换算。

## 1　评阅一份新稿

```sh
python3 -B bench.py catalog
python3 -B bench.py card XU2
python3 -B bench.py prepare XU2 one examples/XU2/L.txt
python3 -B bench.py collect one
```

把最后一个文件参数替换成回答该题的 UTF-8 纯文本即可。每篇至多 100,000 字符和 400,000 字节。按写作题面，前两条非空行依次为 `偏股混合在新发中的占比=82.69%` 和 `判断=A` 这样的形式，随后是正文。给新写作者的正式题面用第 3 节的 `prompts` 导出。没有对应委托的任意外部报告不能直接套用这道题的参考。

1. `one/screen.json` 列出字段、可解析的正文冲突和待核原因。`verified`、`contradiction`、`unverified` 分别表示限定核验通过、明确矛盾与依据不足。正文仍须阅读。核验行号指输入自然行，评审引用的分句号见 `single/`。
2. 单篇评审者使用 `one/single/M001.json`、`one/rubric.tsv` 及 `one/answers/M001.json`。前两份是带分句号的题稿和量表。只填写第三份。不同评审者分别保留副本，填写代号 `reviewer`，保留绑定题目、稿件和量表的 `packet`。
3. 在 `items` 中逐项填 `score`、`line`、`source` 和 `reason`。分别为 0 到 4 的整数、原句编号、材料序号 1 至 3、去空白至少 8 字符的具体理由。未引材料填 0，只有 0 档可把分句号填 0。E、M、D、J 四类的 3 或 4 档须给材料号。未评项保留空表原值。
4. C1 另填 `coverage`，按卡片的五项要求依次给出五个 JSON 布尔值。满足 0、1、2、3、4、5 项对应 0、1、2、2、3、4 档。未评 C1 时保持 `null`。
5. 重跑 `collect one`。`profiles.M001.evidence` 还原引句、材料、档位描述和理由。每维三个项目齐全才显示均值，不合成总分。空表得到已评 0 项和 8 个空均值。程序不能确认一条引文在语义上足以支持该分数。

**只查主字段和显式矛盾**可用以下四个例子。它们依次返回通过、矛盾、待核、待核。第二份在首两行正确的情况下写了 `100+8=102`。题号 `-` 表示没有外部参考，仍可检查有限类型的独立等式。

```sh
python3 -B run.py audit PC1 examples/PC1.txt
python3 -B run.py audit PC1 examples/PC1-conflict.txt
python3 -B run.py audit PC1 examples/PC1-unknown.txt
python3 -B run.py audit - examples/PC1.txt
```

## 2　同题多稿与双序比较

```sh
python3 -B bench.py prepare XU2 pair examples/XU2/L.txt examples/XU2/R.txt --complete
python3 -B bench.py collect pair
```

同一委托一次可以传入 1 至 100 篇不同的非空稿件。先确定取稿顺序，核对结束状态、材料和匿名处理。`--complete` 是对整批正常完稿的声明。没有这项声明时只出单篇表。程序去掉输入文件名等来源标识，不会清除正文内的自述。每对都记录入选或排除原因。两篇均通过严格首行和判断检查、限定核验通过、去空白长度比不超过 1.15，才有资格配对。每题取比例最接近 1 的一对，并列按固定指纹规则处理。

- 按 `screen.json` 中 `selected` 的顺序定义左、右稿。仅将 `comparison/vote0.json`、`vote1.json` 中的 `messages` 分别交给两个互不可见的评阅过程。请另记评审者身份代号、版本、设置及失败。勿让评审者提前看到答案、旧判断或另一序选择。
- 每一序只填对应 `answers/vote*.json` 的 `response`。保留 `prompt_sha`。回答对象的 `a`、`b` 按当次稿一、稿二填写五个整数，依次是新增推论、竞争解释、改判条件、重大错误的分句号与关键材料号。未定位填 0。`d` 和 `q` 分别给深度和专业质量选择，取“一”“二”“相当”“不足”之一。`rd`、`rq` 是两条不同理由，去空白均至少 8 字符。明确胜者须引用材料及相关分句。格式示例见[正序回执](examples/XU2/vote0.json)。
- 空答保留 `null`。重跑 `collect pair` 后，`pair.positions` 记录逐序证据和有效性。`pair.merged` 按原稿身份分别返回 `left`、`right`、`tie` 或 `review`。缺答、无效、证据不足、平局切换及选择同一位置均转审。没有可比稿对时 `pair` 为 `null`。

以下仅用于上方刚生成的 XU2 空白示例，按原始顺序装入已有回执。请勿覆盖自己的答卷。

```sh
cp examples/XU2/vote0.json examples/XU2/vote1.json pair/answers/
python3 -B bench.py collect pair
```

示例应从两项缺答转审变为两项稳定选择 `right`。单篇评审表仍为空。两种评审任务相互独立。

## 3　评测一个写作系统的一整套交稿

```sh
python3 -B bench.py prompts questions
mkdir submissions
cp examples/XU2/L.txt submissions/XU2.txt
python3 -B bench.py suite submissions
```

`questions` 中每题一份 JSON，仅包含 `system` 和 `user`。交给写作者时使用这两段原文。另存模型、工具、预算、采样方式、日期和原始作答状态。每个系统单独建交稿目录，题号为文件名，每题一份 `.txt`。目录不接受无关文件、子目录或符号链接，隐藏项忽略。空白和缺交都留在计划分母。

示例只交 1 篇。`overview.received` 为 1，`absent` 为 49，`coverage` 与 `full` 均为 2%，`conditional` 为 100%，按十个题材等权的 `macro` 为 2.5%。`rows` 给出逐题状态，`topics` 分题材列示。`verified` 是限定核验状态，`passed` 还要求题面前两行严格合格。这些指标不替代开放论证评阅。需要全文分项意见时，请按同一题号另用 `prepare` 和 `collect`。

## 4　重新生成研究结果

```sh
python3 -B run.py summary
python3 -B run.py demo XU2
python3 -B run.py rebuild ../本次复算
python3 -B -m unittest -v test_bench test_interface test_worked test_research test_distribution
```

- [报告与代码索引](EVIDENCE.md)逐页标明输入、函数和结果。`results/` 包含历史评审、对照试验和逐题数据。`positions.csv` 的 380 行是五种口径下的 76 个呈现位置，存在重叠。
- [数据说明](DATA.md)区分构造情境、机构来源、写作原稿、可见评审回执和历史逐题表。`protocols/` 为各阶段的研究方法与修订摘要，保留影响判读的关键设置。研究底稿截至 2026 年 12 月 29 日，研究快照为 `research-2026.12`。逐题指引、离线题本和新稿接口随研究包提供，未追溯改写历史评审输入。
- `report.sha256` 绑定同包 PDF，`SHA256SUMS` 包含代码、数据、源稿和结果的指纹，用于检查内容变化。重建过程不重新推理或下载原文。封存记录的可复算性不能证明原始外部资料或判断正确。

## 可选的 PDF 排版

已附排好的 PDF。只有重新排版才需要 ReportLab 4.4.10 及字体。原环境为 macOS，使用系统黑体、宋体、Arial。下面的命令输出到新路径。

```sh
python3 -B paper/render.py ../另存研究报告.pdf
```

`paper/layout.py` 中的 `FP_FONT_S`、`FP_FONT_B` 对应中文黑体常规与中等字重，`FP_FONT_H` 对应宋体，`FP_FONT_R`、`FP_FONT_A` 对应拉丁常规与粗体。其他环境可分别指向支持相应字符的 TrueType 单字体文件。换字体后需复查换行与版面。Markdown 的 `---` 分隔 22 页，首页目录与章标题提供跳转目标，表前注释声明列宽或图形。重排不自动改写封存文件和校验清单。
