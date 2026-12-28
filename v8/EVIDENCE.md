# 报告与证据对应表

本页服务于 27 页研究报告。假定当前位于 `v8/`。先查 [summary.json](results/summary.json)，再查对应数据行和程序，所有数据表都在 [results/](results/)。[index.json](results/index.json) 保存数据表及摘要的文件指纹，[seal.json](seal.json) 进一步覆盖输入、实现与报告。审阅时可把程序函数名作为定位点。

## 逐页追查

| 页码 | 报告问题 | 可追查的记录 | 实现入口 |
|---|---|---|---|
| 1–3 | 新设数量与实缴总额能否反向 | `sources.csv` 的 E137、`questions.csv` 的 YV1、`cases.csv` 的 YV1、`data/R.txt` | `cards8.cards`、`core8.evaluate`、`crosscheck8.calculations` |
| 4 | 已有评测能回答哪些问题 | 末页文献 1 至 8，文末附链接 | `report8.literature` 与 `references` |
| 5 | 材料、题面与抽样 | `sources.csv`、`questions.csv`、`refine_sources.csv`、`domains.csv`、`data/pdf_checks.json`、`receipts.csv` | `sources8.inventory`、`core8.archive`、`analyse8.coverage` |
| 6 | 六维分数与不可互相补偿的档位 | `rubric8.GUIDE` 中 30 个锚点，`reader8.catalog` 中所有可能档位 | `rubric8.points`、`ordinal`、`diagnostic` |
| 7 | 同一篇原稿实际引用了哪句 | `natural.csv`、`location.csv`。个案取 `id=YV1`、`writer=ds`。同档再看同句，先取 `same_level=True` 的 106 行，再取 `same_b=True` 的 10 行 | `profiles8.diagnose`、`robust8.natural`、`crosscheck8.originals`、`review8.demo` |
| 8 | 程度一致与排序反向 | `manuscripts.csv`、`natural_pairs.csv`、`profiles.csv`、`natural_weights.csv` | `profiles8.agreement`、`within`、`field` 和 `stats8.kappa` |
| 9 | 等长改写和换序 | `cases.csv`、`data/P.txt`、`data/Z.txt`、`data/R.txt`、`contrast.lock.json` | `cards8.pair`、`contrast8.jobs` |
| 10 | 唯一主比较，按题材配对 | `B.main`、`trials.csv`、`pairs.csv`、`contrasts.csv`、`topics.csv`、`primary_domains.csv`。另查两序是否都选中并指出改变的原句，见 `hit_with_witness` | `plan8.primary`、`interval`、`fliptest`、`crosscheck8.main_contrast`、`crosscheck8.evidence_lines` |
| 11 | 独读是否识别增量，权重敏感性 | `individual.csv`、`weights.csv`、`ladder.csv` | `profiles8.ladder`、`stats8.spearman` |
| 12 | 分项能否特异响应删改 | `dimension_edits.csv`、`specificity` | `diagnostics8.difference`、`items`、`ci_unequal` |
| 13 | 写法、长度、已知信息的干扰 | `shortcuts.csv`、`pair_detail.csv`、`prior.csv`、`retention.csv` | `baselines8.shortcuts`、`trials8.paired`、`plan8.consensus` |
| 14 | 更换信息条件能否改选 | `transfer_votes.csv`、`transfer_pairs.csv`、`transfer.csv`、`s3_cues.csv`，TC 引用 E004 | `transfer8.packet`、`trials8.transfer` |
| 15 | 直接比较与拆分立场 | `refine_sources.csv`、`refine_votes.csv`、`refine_cells.csv`、`refine.csv`，MC 引用 E003 | `refine8.new_items`、`select`、`separate8.join`、`split8.combine` |
| 16 | 候选句是否真正在说所问的量 | `opportunities.csv`、`claim_reviews.csv`、`claims.csv`、`claim_sensitivity.csv`、`cross_probe.csv`。按 XS2 筛查 | `claims8.scan`、`mining8.local_claims`、`robust8.leave_claim_out` |
| 17 | 转交同数值候选的代价 | `collisions.csv`、`overlap_probes.csv`、`formula_hints.csv` | `diagnostics8.overlap`、`locate`、`collision` |
| 18 | 哪一路限额足以翻转事件 | `panel_votes.csv`、`panel_pairs.csv`、`panel.csv`，示例 HC | `panel8.packet`、`effects8.effects`、`crosscheck8.AFFINE` |
| 19 | 排除一个解释后还应查什么 | `mechanism_votes.csv`、`mechanism_pairs.csv`、`mechanism.csv`、`mechanism_cues.csv`，示例 WC | `audit8.packet`、`mechanisms8.mechanisms` |
| 20 | 选择正确与理由正确有何距离 | `decision_checks.csv`、`selective_checks.csv`、`E.errors`、`F.diagnostic`、`selection` | `diagnostics8.pivotal`、`crosscheck8.internals`、`robust8.routes` |
| 21 | 三种配置在相同题目上如何表现 | `B.supplement`、`E.supplement`、`robustness.supplement`、`B.retest` 与 `pairs.csv`。引句计数在 B 组主比较的同类改句中只看 `cohort=R`，按配置分开。用 `revision_windows.csv` 的改动行号和 `cases.csv` 的 `useful` 核对两次引文 | `trials8.paired`、`crosscheck8.evidence_lines`、`effects8.effects`、`robust8.natural` |
| 22 | 标题误引与独立盲评 | `inference_check.csv`、`cited_passages.csv`、`post_guard.csv`、`data/citations.psv` | `guard8.heading`、`robust8.posthoc`、`blind8.parse_return` |
| 23–24 | 十类口径与应用限制 | `cases.csv` 中 `cohort=R` 的十行、`revision_windows.csv`、`examples/` 下的两组输入与原答 | `review8.grade`、`compare8.changes`、`split8.combine`、`reader8.check` |
| 25 | 模型、上限、失败与复核 | `receipts.csv`、`attempts.csv`、`collection`、各阶段 `*.lock.json` | `collect8.validate`、`replay8.Archive`、`verify8.run` |
| 26 | 未回传项目最多能改变多少 | `transport_bounds.csv`、`unreturned` | `missing8.atomic`、`recombine`、`sensitivity` |
| 27 | 原件与研究方法出处 | `sources.csv`、`data/amac.json`、`data/pdf_checks.json` | `sources8.extract`、`report8.references` |

`summary.json` 中凡不带扩展名的字段路径均以点分隔。每个模型回答只在一张一级读取表占一行。一级表为 `natural`、`trials`、`individual`、`transfer_votes`、`claim_reviews`、`panel_votes`、`mechanism_votes`、`refine_votes`。合计 6,364 行。其余表按题、稿、条件、候选句或诊断展开，不能加在计划数上。

## 三次手工抽查

**1. 核对一条原文。** 查 `natural.csv` 的 `key=n-YV1-ds` 和 `model=q`。在 `../v6/raw/write/ds/YV1.json` 读取 `answer`，以 `b_start` 至 `b_end` 前一个字符截取，和 `b_text` 比较。再在 `raw/field/q/n-YV1-ds.json` 找到 `answer` 输出的 `b`。编号有效也可能只是标题。用 `trace8.py field q n-YV1-ds --full` 可在一个输出中查看。

**2. 复算主指标。** 在 `pairs.csv` 中限 `model` 为 q、g，`kind` 为 bridge、whole。每种 `arm` 各有 120 行。取 `hit` 均值，两值相减。需要检查原序时回到 `trials.csv`。`position` 表示展示位置，`vote` 已按 `flip` 还原稿件身份。0、1 分别表示第一、第二稿，2 是平，3 是疑，4 是无效或缺失。`turn=2` 属重测。换序两次选甲不能算选了同一稿。每个题材 12 个组合，重抽保留同一题材内的配对。区间体现题材构成的敏感性，不能解释为从所有金融研究总体随机抽样后的推断。

**3. 复算一个门槛。** 见 `data/panel.psv` 中 HC。现金 98，追查回款按 0.8 计入，质保金按 0.5 计入。限额为 4 和 1 时两路为 101.2 和 98.5。交换后为 98.8 和 100。目标是至少 100。因此两次应选不同意见。在 `panel_votes.csv` 分开检查选择、模型填写的数值、从这些数值重新推导的选项、以及与参考计算的一致性。

## 验证范围和例外

- 依次阅读 [A 原稿](field.md)、[B 等长替换](contrast.md)、[C 证据切换](transfer.md)、[D 原句](probe.md)、[E 门槛](panel.md)、[F 机制](audit.md)、[G 追加复验](refine.md)。各组分阶段在本地冻结。先导联通和提示格式试测不属于正式样本。G 在看到 C 的失败后设计，旧 20 题用于开发复验。10 份新增材料来自原索引储备，在署名层面与 A、C 分开，无法保证训练隔离。
- [标题转介](post.md)、[维度、同数值、条件核对及改稿定位](diagnostics.md)、缺失极端范围、选择性保留、词面基线和留一检查属于补充分析。它们不替换主比较。D 组和标题编码在项目构建过程中完成。未收到独立金融评审的结果。
- `missing8` 只对传输后没有任何原答的项目考察可行取值，已经回传的错误、平局、格式无效都保持不变。G 组的材料和稿件立场在四格间复用，按共享约束枚举。`complete` 只查两种流程是否全部回齐。`a` 和 `b` 分别是报告第 26 页同一行中的前后两种方法。
- `crosscheck8.py` 不导入项目流水线，直接读取封存的 JSON/CSV，以另一套解析和计数实现复核主结果，并用十进制运算重建题内关键约束。它与主实现共享研究定义、输入和内部标签，不能证明标签正确。`test8.py` 使用独立测试夹具，绝不写入研究记录。
- `data/pdf_checks.json` 是当次实际抽取的核对日志。离线验收将其与索引、页码和摘取器摘要勾稽。只有另备原始 PDF 运行 `sources8.py` 才会重新读取原件。

## 方法参考

金融数值推理与陈述核查借鉴 [FinQA](https://aclanthology.org/2021.emnlp-main.300/)、[FinanceBench](https://arxiv.org/abs/2311.11944) 和 [FActScore](https://aclanthology.org/2023.emnlp-main.741/)。金融报告评阅参照 [FinResearchBench](https://arxiv.org/abs/2507.16248)、[Deep FinResearch Bench](https://arxiv.org/abs/2604.21006)、[FinReasoning](https://arxiv.org/abs/2603.19254)。位置与篇幅控制参照 [MT-Bench 评阅研究](https://arxiv.org/abs/2306.05685) 和 [Length-Controlled AlpacaEval](https://arxiv.org/abs/2404.04475)。这些论文的分数未并入本项目。
