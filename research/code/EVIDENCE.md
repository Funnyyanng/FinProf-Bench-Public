# 报告与证据索引

页码以[研究报告](../FinProf-Bench.pdf)为准。输入文件在 `data/`，重算输出在 `results/`，点号路径从 `results/summary.json` 开始。函数名与所在文件成对列出。[五章目录与实验入口](study/)贯穿研究问题、基准构建、案例、验证和局限。第 17 页是匿名双序的核心结果，附录 A 另列配置与补测。

## 第一章　研究背景与问题提出

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 1–2 图 1、表 1 | 写作者、评审者、评测基准的输入与职责 | `writer_system.json`，`full_prompt.json` | `suite.py · stimuli`、`bench.py · create`、`bench.py · collect` | 将导出的写作题与单篇卡、匿名成对题逐一比较。答卷留空不会产生专业等级 |
| 2 | 150 篇中 142 篇方向正确，125 篇两项通过。ZV1 的首行与正文 | `drafts.json`、`tasks.csv` | `research.py materials` | [逐题样本表](study/02_data/sample.csv)，`results/drafts.csv` 的 number、option |
| 3 表 2 | 五项金融基准与本项目采用什么评价单位及证据 | `related.psv`，[文献索引](RELATED.md) | `worked.py · related`、`consistency.py · check` | 两个问答基准、三个报告基准，表内文字逐列比对。外部内容可按论文页码复核 |

## 第二章　评测原理与基准构建

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 4 表 3 | 10 类共 50 题。30 项机构改编，20 项构造情境 | `tasks.csv`，`sources.csv`，`guides.psv` | `dataset.py · population`、`bench.py · definitions`、`book.py · build` | [题本](results/基准题本.html)，[逐题材统计](results/task_coverage.csv)。以 `task_A` 关联任务，按 `issuer` 去重 |
| 5 表 4 | 任务卡与原始写作题面的边界 | `tasks.csv` 中 XU2，`sources.csv` 中 XU2 的第 1 页 | `dataset.py · writer`、`bench.py · card`、`core.py · evaluate` | `bench.py card XU2`。题面不含参考算式，评审卡含算式与指引 |
| 6–7 表 5、表 6 | 八维 24 项及 D3 的五档行为 | `rubric.tsv`，`guides.psv`，XU2 两稿 | `bench.py · profile`、`book.py · scales`、`core.py · segments` | [量表](data/rubric.tsv)的 D3 和右稿第 19–23 句。表 5 为标尺说明，无新收分数 |
| 8 表 7 | 规范字段、正文矛盾和核验不足 | `routing.csv`，`drafts.json`，`examples/PC1*.txt` | `audit.py · bound_fields`、`audit.py · equations`、`audit.py · verify`、`history.py · levels` | `history.v8.route`。旧普通入口的 81 篇中 11 篇被撤，保留 70 篇。历史暂定等级与当前新稿表分列 |

## 第三章　评测案例与跨题材适配

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 9 图 2 | 重分类、去重及存量惯性 | XU2 的 S1、S2、S3 和原稿 | `suite.py · audit_example`、`conditions.py · examples` | [反例算式](results/case_XU2.csv)，[原句与历史评审](results/评审对照.html#pair-XU2)。只数来自原页，分类修订与四季假设是推演 |
| 10 图 3 | 两篇报告的分项证据与八维平均 | `examples/ratings.psv`，示例原稿与量表 | `worked.py · make_form`、`bench.py · profile`、`worked.py · review` | [16 项维度值](results/dimensions.csv)、[完整单稿输出](results/profiles.json)。两篇均为方法演示 |
| 10 图 3 | 题稿绑定、引句合法性、必要覆盖、缺项 | `examples/XU2/L.txt`，量表和专属指引 | `bench.py · template`、`bench.py · profile`、`bench.py · collect` | `profiles.M001`。空表应有 0 个已评项。`test_interface.py` 中填写的等级仅用于测试 |
| 11 表 8 | 次日的 20 万元追保、5 万元缺口以及两个不同平仓情境 | `examples/PD1/R.txt` 第 5 至 9、14、18 至 27 句，任务卡 S1 至 S3 | `worked.py · margin`、`worked.py · at_exit`、`worked.py · scenarios` | [补款和损益](results/case_PD1.csv)中最后两行均须补 28 万元。平仓价不同，终局净节约分别为负 18 万元及正 2 万元 |

## 第四章　实验设计与结果分析

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 12 图 4 | 同题组合 150 → 102 → 48 → 38。长度上限改为 1.10、1.20 后分别为 29、43 对 | `drafts.json`，`pairs_reference.csv` | `core.py · select`、`dataset.py · historical`、`bench.py · screen` | `sample`、`drafts.csv`、`screen.csv`。新稿另要求正文限定核验通过 |
| 13 表 9 | 匿名双序还原，平局与转审 | `full_prompt.json`，`examples/XU2/vote0.json`、`vote1.json` | `dataset.py · prompt_pair`、`rules.py · score_visible`、`rules.py · merge`、`bench.py · pair_review` | `bench.py demo`、`positions.csv`、`quotes.csv`、`judgments.csv`。两个选择分别合并 |
| 14 表 10 | 单系统 50 题分母、分题材等权、历史稿汇总 | 每个系统的题号文本或 `drafts.json` | `suite.py · read_set`、`suite.py · measure`、`suite.py · replay` | `task_coverage.csv` 中各行先汇总再相除为 125/150，先按行相除再平均为 83.05%。缺交时分母为计划量 |
| 14 图 5 | 20/21 与 20/60 的分母差异 | `whole7.csv` | `history.py early` | `history.v7` 统计全部 60 个计划判断 |
| 15 | 历史字段检查与先报引文的定位结果 | `audit3.csv`、`locator5.csv` | `history.py early` | `history.v3`、`history.v5`，两项试验分开 |
| 15 表 11 | 主试验 100 对、另编单位题 40 对。保留、误放、转审 | `edit_cards.json`、`amounts.json`、`unit_cards.json`、`archive.json` | `adversarial.py · errors`、`controlled.py · check_quote` | `errors.csv`、`error_pairs.csv`、`controlled.errors`。规则设计与另编样本分开 |
| 15 表 11 | 少放过的错稿集中在哪些类型 | `edit_cards.json`、`errors.csv` | `research.py error_study` | [按类复算](study/03_experiments/E1/by_type.csv)，主样本和另编单位题分开 |
| 16 表 12 | 字对与长度捷径、10 个机构区组、120 次呈现 | `shortcuts8.csv`、`holdout_cases.json`、`holdout_conditions.csv` | `history.py · levels`、`history.py · holdout`、`audit.py · rule` | `history.v8.lexical`、`history.v8.both`、`history.v81.conditions`。固定语法本身可解题 |
| 16 | 反转、平局和不足。50 组的四次与八次判据 | `prompts.json`、`reverse_truth.json`、`archive.json` | `adversarial.py · reversal`、`controlled.py · extract`、`controlled.py · compute`、`controlled.py · literal` | `groups.csv`、`states.csv`、`controlled.flip`。直接、延长、抽取辅助、规则分开 |
| 17 图 6 | 30 稳定选出胜者、3 稳定平局、5 转审，26 对中 6 对胜者不同 | `positions.csv` 取补齐档 | `research.py paired_study`、`matrix` | [38 对](study/03_experiments/E2/pairs.csv)与[交叉表](study/03_experiments/E2/matrix.csv) |
| 17 | 135 篇共同有效、106 同级，κ 约 0.121 | `levels8.csv` | `history.py levels` | `history.v8.rank` 含 36/80 同向，旧档位与双序分列 |
| 17 | 文风识别与写作组合集中 | 76 篇入组稿，写作来源与材料分组 | `style.py · admissible`、`style.py · vector`、`style.py · probe` | `style.csv`、`bias.csv` 和 `summary.json` 中的 `bias`。文风可识别不证明评审使用了文风 |

## 第五章　研究总结与未来展望

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 18 | 90 个结构练习，另拟 20 句，60 次长文附注 | `holdout_field_checks.csv`、`holdout_prose.csv`、`holdout_long.json` | `audit.py · probes`、`history.py · holdout` | `history.v81`。长文重算记录统计，不重抽原始 PDF。专家样本量与目标为后续计划 |

## 附录　评委配置、完整评分与复现

| 页码与图表 | 可复核内容 | 输入 | 代码 | 输出或核查办法 |
| --- | --- | --- | --- | --- |
| 19 表 13 | 旧批两流程与重评三口径。83 次尝试、76 个位置、38 对 | `plan.json`、`archive.json`、`max.json`、`attempt_order.json` | `receipts.py · verify_receipts`、`evidence.py · collection`、`evidence.py · score`、`triage.py · comparable` | `attempts.csv`、`positions.csv`、`shared.csv`、`methods`。重评三种口径重叠，不相加 |
| 19 | 换序、区间、跨维度分歧、引文一致 | 上述票、`prior_targets.json`、`boundary.csv` | `core.py · interval`、`experiments.py · joint`、`evidence.py · compare_quotes`、`analysis.py · paired` | `intersection.csv`、`anchors.csv`、`quotes.csv`、`joint`。按来源组重抽，无法估计专家准确率 |
| 20–21 表 14、表 15 | 每个给定档位绑定分句摘录与材料。逐条检查 48 个项目 | `examples/ratings.psv`，两篇原稿及第 6 页量表 | `worked.py · labels`、`worked.py · original`、`worked.py · artifacts`、`worked.py · html` | [评分与证据](results/评分示例.html)，`form_XU2.json` 与 `form_PD1.json`，`test_worked.py` 通过标准收表流程复核 |
| 22 | 报告、题本、结果的同版性 | `provenance.json`、`paper/研究报告.md`、`protocols/` | `run.py · build`、`consistency.py · check`、`verify.py · verify` | `SHA256SUMS`、`report.sha256`。逐字节校对派生结果并检查图表主要内容。文字论证须读原稿 |

## 从一个结论追溯到一条原始记录

1. 在 [XU2 两篇原稿](results/评审对照.html#pair-XU2) 阅读左稿第 24、25 句。先对照 S3 检查计量口径，再用 [case_XU2.csv](results/case_XU2.csv) 比较 29/52 与 29/38。
2. 在 `anchors.csv` 选 `method=astra`、`id=XU2`、`task=error`。历史问题位置为左稿 25，两序的错误栏都填 24。对照 `rationale0` 和 `rationale1` 能发现两段理由都提及 25。逐句定位和理由文本各有信息。
3. 在 `positions.csv` 查题号、流程及 `order`。按 `key` 结合 [数据字典](DATA.md) 查回执。`judgments.csv` 的 `decision` 已还原身份。`win_error` 表示至少一序标出胜者的错误候选，尚须逐句核实。

**延伸复核。** `history.v31`、`history.v6` 保存角色与跨机构探索。`control.csv` 记录同稿和缺稿，`leaveout.csv` 与 `topics.csv` 提供分组诊断。`复核清单.csv` 用于定位争议。它们属于不同任务，不能合并成一个准确率。
