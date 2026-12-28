# FinProf-Bench 8.0　技术说明

**研究问题**　面对两份都算对主数值的中文金融研究报告，评审能否指出哪句分析提供了新的、经得起核对的认识？已知信息、数值约束或竞争解释发生变化时，原先的选择是否仍成立？

本文档适用于公开仓库与离线研究包。命令均在包含 `v8` 和 `v6` 的上一级目录运行。离线研究包由 `FinProf-Bench-8.0.pdf` 和 `code/` 构成，进入 `code/` 后运行命令。见[逐页证据导航](EVIDENCE.md)、[结果摘要](results/summary.json)及[原答清单](results/receipts.csv)。

## 一、先复现，后检查

```sh
python3 -B v8/verify8.py
python3 -B v8/trace8.py field q n-YV1-ds --full
python3 -B v8/trace8.py contrast k YV1-bridge-audit-0 --full
```

第一条是总验收。精简包也可用 `python3 -B verify.py`。第二条复原原稿与评审所见句号编号，第三条复原补充配置的成对选择。验证无需密钥和第三方库。用 CPython 3.9 或 3.12，在 UTF-8 环境从完整目录运行，不要只复制一个脚本。

| 想查什么 | 离线命令 |
|---|---|
| 仅重算全部表，与封存件逐字节核对 | `python3 -B v8/analyse8.py` |
| 将同样的表重建到外部空目录 | `python3 -B v8/analyse8.py --new ../复算结果` |
| 用独立的第二套实现核对关键数字 | `python3 -B v8/crosscheck8.py` |
| 运行接口、反例和边界测试 | `python3 -B v8/test8.py -v` |
| 生成全部实验的离线核查页 | `python3 -B v8/explore8.py ../核查.html` |
| 生成新稿手工评阅页 | `python3 -B v8/reader8.py create ../评阅.html` |
| 生成两套分离的空白盲评材料 | `python3 -B v8/blind8.py create ../独立复核` |

输出命令只写新文件或指定空目录。精简包的 `code/` 使用严格文件清单，多出来的原答、替换后的程序、移动的 PDF 或损坏的表都会使验收失败。默认跳过系统产生的 `.DS_Store` 与只含 `.pyc` 的缓存目录。要自行开发，可先复制并保持一份未改的对照。

## 二、评阅新稿

### 1. 手工评阅与数值定位

在离线评阅页填入委托、已知材料和一篇稿件。先选主要来源，再选依据、推论、反证或核查。给六个维度分别定级，指明是否存在关键错误，写出理由。页面使用 Python 量表生成的五档查表结果。新材料经重新分句后原标注失效。浏览器不保存历史，自行下载的表单包含原文。

```sh
python3 -B v8/reader8.py check ../FinProf-手工评阅.json
python3 -B v8/diagnostics8.py v8/examples/paired.json
python3 -B v8/compare8.py v8/examples/paired.json
```

第一条只读取手工页导出的单独记录，复算描述分、五档和转介理由，后两条无需评审回答。第二条给定一个明确的推导算式，程序保留分数形式的精确值与近似小数，标记同数值来源并列出候选句。两稿中只有一篇出现目标量且资料没有同数值时，`look_first` 指出先核哪一篇。数值按绝对值检索，容差 0.005。稿件可能换单位、用文字表达或给出相反方向。未出现该数值不能视为低分。

第三条去掉两稿完全一致的开头和末尾。仅在至少有一句共同上下文且每侧剩余至多三句时呈现差异及原文位置。`same` 表示分句无差异，`local` 表示存在局部差异，`read_all` 表示需要通读。换词、重排序或大幅改写可能使这条快捷路径不适用。`review8.py score` 同时输出这一段 `difference`，即使两位模型评审不一致也可以用。

### 2. 自动评阅与原答重放

```sh
python3 -B v8/review8.py demo
python3 -B v8/review8.py plan v8/examples/paired.json
python3 -B v8/review8.py score v8/examples/paired.json v8/examples/paired-answers.json
python3 -B v8/split8.py demo MC
python3 -B v8/split8.py plan v8/examples/closed.json
python3 -B v8/split8.py score v8/examples/closed.json v8/examples/closed-answers.json
```

`demo` 从原答重放。`plan` 只输出系统消息、评审请求、指纹与空答题槽。`score` 根据材料和已保存答卷重算，不会发出请求。两份示例由封存原答按提示逐字匹配构造，缺失项用空字符串保留。换序的重复轮不取代首轮。

| 字段 | 输入约束 |
|---|---|
| `domain`、`question`、`focus` | 分别为金融题材、委托问题和关键口径，非空文本 |
| `sources` | 1 至 50 条材料，顺序固定。尽量分开历史事实和假设 |
| `texts` | 1 或 2 篇，每篇最多十万字符。双稿按顺序记录身份 |
| `checks` | 仅通用评阅可选。每项含 `question`、`expr`、`unit`。算式为有限长度的常数四则运算，允许括号。只在本地复核，不放入评审提示 |
| `alternative` | 仅拆分评阅必需，替换最后一条资料。需要两份立场可分类的意见，不接受 `checks` |

通用方案的 `s0` 和 `s1` 为两篇的独读。`p0` 为原序、`p1` 为交换后比较。示例 `YV1` 的独读从 `YV1-single-l5`、`YV1-single-foil` 复用，比较从 `YV1-bridge-audit-1`、`YV1-bridge-audit-0` 复用，按实际呈现方向归位。字典 `responses` 分成 `q`、`g` 两个槽位，内容是原始输出字符串，并携带计划中的 `binding`。文本或任务变化必须重新生成对应答卷。

评阅先记录评分向量，再核对证据位置与正确性。`tentative` 只在两评审通过限制、档位相同且未触发标题警告时给出。两位评审及两序都选同一篇，且四次都指向另一稿没有的句子，才给出 `priority_to_check`。这不意味着已经验证句义。`quantitative` 另列本地算式核查。只有历史封闭题才有预定义主字段检查，新稿的 `checks` 不会伪装成全文真值。

拆分方案针对能回答“是、否、资料不足”的明确命题。每个配置各用四项结果，`source1`、`source2` 分别只读一种资料，`order1`、`order2` 只读问题和两种稿序。先独立判立场，再复用成四格。没有唯一支持者或两个配置未在两序均一致时，返回“需复核”。支持替换资料前后都不改变判断，也允许两次都无法判定。不能用它评价一篇开放研报的所有主张。

### 3. 可选联网边界

只有显式执行 `collect` 并同时给出 `--live` 和新的 `--save` 路径，才会把新稿相关请求发送给硅基流动上的两种指定配置。先看 `plan` 并确认材料可以发送。单次提示限制 12,000 字符。凭据位置为 `~/.config/finprof/siliconflow.key`，不属于研究包。联网实现会先核对指定模型的输入、输出零标价，无法核对时停止。平台配额、模型版本与调用限制可能变化。重放和交付验收均不会使用这个选项。

历史批量采集器 `collect8.py` 和 `extend8.py` 是复现研究设计用的实现，和新稿工具分开。程序根据 `*.lock.json` 验证输入、顺序、提示及关键程序。不覆盖任何已存在的回答。新实验应在独立副本中保留自己的锁与回执，不要往封存目录续写。

## 三、量表与数据结构

机制、推理、证据、洞察、批判、决策分别取 0 至 4。权重为 20、15、15、20、15、15，乘积和除以 4 得百分制描述分。`rubric8.py` 中 `ordinal` 从第五档往下依次判断。评分高不能覆盖来源缺失、关键错误或必要引文缺失。六维是分析工具，尚未证实为统计上独立的潜在因素。

- `v6/results/tasks.csv`、`v6/raw/write/`、`v6/results/manuscripts.csv`、`v6/results/named.csv` 和 `v6/reports.json` 提供上一阶段保留的原始输入和旧量表参照。这里不重复调用写作模型，也不重建旧实验全部过程。
- `v8/data/` 为题面、算式、核句编码和原件核对日志。`P.txt`、`Z.txt`、`R.txt` 分别存放两类教学委托与机构委托的受控编辑。`adjudication.psv` 与 `citations.psv` 为内部编码，均非独立专家回收。
- `v8/raw/阶段/配置/请求编号.json` 保存实际回答、时间和指纹。失败尝试单设 `attempts/`。所有计划位置都能在 `results/receipts.csv` 追查。Kimi Code 未给出的 K 词元统计留空，不能视为零消耗。
- `v8/results/` 为重算输出。CSV 按 UTF-8 BOM 存储，列表和字典单元格采用 JSON。以等号等敏感前缀开头的字符串加单引号保护。正文定位以原始 JSON 为准，位置按 Python Unicode 码点计，起点含、终点不含。
- 配置名 Q 是 `Qwen/Qwen3-8B`，G 是 `THUDM/GLM-4-9B-0414`，K 是 `kimi-code/k3.1-pro`。前两种是主配置，温度 0，Q 关闭思考。K 使用本机 Kimi Code 1.47.0 的思考模式，禁用工具，只在 A、B、E 预设子集运行。配置、角色、字数限制和运行环境都不同。历史写作代号 `ds`、`km`、`ge`、`qw` 与评审配置分开。

## 四、盲评与边界

向两位评审分别提供 `R1` 或 `R2` 的单个文件夹，不要同时给出编码、参考结果或报告。两人独立完成，不相互沟通。优先做 10 篇原稿和 10 对整稿，再做 30 项情境与 67 项核句。未完成的行保留为空。网页可以下载并恢复草稿或导出 CSV。答卷收齐后另行运行下面的命令。

```sh
python3 -B v8/blind8.py read ../R1返回.csv ../R2返回.csv
```

程序核对票号、材料指纹、顺序、编号与范围，不接受空白回收、错包或没有共同题的两份答卷。输出成对覆盖和一致性，另列与已保存配置的可比情况。内部标签、手工评阅工作页和软件测试样例都不算正式专家数据。当前回收为零，暂不支持真实研报准确率、模型总榜或投资应用效果的结论。

## 五、可选重建报告和审阅原件

只在需要重排 PDF 或核对本地原件时安装 `v8/requirements-report.txt` 指定的依赖。PDF 在 macOS 上使用系统华文黑体、宋体和 Arial。`style8.py` 开头列明文件与字体索引。其他平台可提供 `FP_FONT_S`、`FP_FONT_B`、`FP_FONT_H`、`FP_FONT_R`、`FP_FONT_A` 五个可嵌入的 TrueType 字体路径。更换字体可能改变换行，排版检查会报告超出宽度或缺字。封存件使用原环境，跨字体不要求重建字节相同。

```sh
python3 -B v8/report8.py ../重建报告.pdf
python3 -B v8/sources8.py ../原文目录 ../AMAC.pdf --export ../原件重查.json
python3 -B v8/bundle8.py build ../新交付目录
```

`sources8.py` 需备齐索引的 100 份 `编号.pdf` 和额外月报。详见 [sources.csv](results/sources.csv) 和 [AMAC 记录](data/amac.json)。核对 SHA-256、页数、指定页文本指纹与预列数字并不能保证上下文解释正确。原 PDF 未再分发。封存校验与五档打分都不依赖这些外部 PDF。

源码、材料与交付件清单见 [seal.json](seal.json)。它可以发现文件变化，不能替代外部时间认证或数字签名。报告和交互页均为公开研究材料。
