# FinProf-Bench 7.0 离线研究包

本项目评测给定材料下的中文 AI 金融研报。先检查可以复算的结论，再检查自动评审能否指出具体问题、在换序后保持判断、在委托改变时重新取舍。报告正文给出设计与发现，代码和保存的原始回答支持逐项复算。

## 最短复现路径

若下载的是 FinProf-Bench-7.0.zip，请完整解压，保留同层的 **FinProf-Bench-7.0.pdf** 和 **code/**。打开终端，进入 code 目录。使用 Python 3.9 或以上版本，不需要安装第三方包、设置密钥、下载研报或访问网络。

~~~bash
python3 -B verify.py
~~~

若下载或克隆 GitHub 仓库，请从仓库根目录运行 `python3 -B v7/verify.py`。下列其余命令在 code 目录或 GitHub 仓库根目录相同。若终端中文显示异常，可在解释器名称后加 -X utf8。

验证分四步。先按 v7/release.json 检查报告、源码和实验档案指纹，再从 586 份历史回答重建 7 张表和摘要，从本版保存的 953 份回答重建 21 张表和摘要，最后运行 100 项测试及示例。测试包含一份不导入主分析模块的独立计数程序。正常结束时可见 OK 和 PASS。失败会以非零状态退出，不会改写封存结果。

只想查一条结论时，先看 v7/EVIDENCE.md。各处的 JSON 为 UTF-8，CSV 带 UTF-8 BOM，PSV 使用竖线分列。表格导出对可能被电子表格当作公式的文本加前导单引号。原始 JSON 中的模型回答不做此转换。

## 从一份季度报告开始

~~~bash
python3 -B v7/demo7.py YV1
python3 -B v7/demo7.py YV1 --full
python3 -B v7/demo7.py YV1 --original
python3 -B v7/demo7.py HC1
python3 -B v7/demo7.py YC1 --original
python3 -B v7/demo7.py XD1
python3 -B v7/trace7.py q35 f190 --full
~~~

YV1 的季度支数由 1,254 升至 1,475，增幅为 17.62%。两份稿件开头一致。假设修正后的上季数为 1,250，增幅恰为 18%，可以反驳“至多 1,250 支就超过 18%”。--full 会显示完整文本。--original 查看未改写的三篇原稿。HC1 切换委托，YC1 检查误录的累计收入，XD1 检查中间量精度。trace7 可以按模型简称和请求号查看主试的原答、摘要和解析行。

## 如何检查一篇新稿

~~~bash
python3 -B v7/score7.py YV1
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --boundary
python3 -B v7/score7.py ZC1 v7/examples/ZC1.txt --boundary
python3 -B v7/score7.py v7/examples/custom.json v7/examples/custom.txt
~~~

第一行命令打印给作者的题面。其余命令按给定参考检查稿件。YV1 示例通过指定条件，ZC1 存在临界反例。新题 MC9 计算 (355−88)−(320−45) = −8 万元，题设判断 B。没有外部评阅时，描述性分数为 null，结果显示转复核。出现复核状态不等于整篇错误。

**自编委托**。以 v7/examples/custom.json 为模板另存，所有字段均为非空字符串。

| 字段 | 含义 |
| --- | --- |
| id、domain、brief | 新编号、题材、研究委托。题材从公司研究、行业研究、宏观研究、固定收益、市场策略、一级市场、基金研究、衍生品、量化策略、并购重组中选择 |
| s1、s2、s3、special | 三条给定材料和该题专门要核查的专业问题 |
| metric、unit、expr、expected | 主指标、单位、仅用阿拉伯数字与四则运算的参考式、对应数值。参考值必须与参考式一致 |
| yes、no、reference | 题设中的正确陈述、相反陈述与正确选项字母。reference 为 B 时，打印题面将正确陈述放在 B |

**稿件**。前两个非空行依次为“指标名=数值单位”和“判断=A”或“判断=B”，之后是正文。单位须与题面一致。按有理数核算，绝对误差不超过题示单位的 0.005 才通过。正文的显式算式及邻近引证仅作辅助提示。应另核对数据真实性、单位、时点、推论和风险。--boundary 只支持 data/insertions.psv 中的 20 个指定条件与预定句式。该条件须独占一行，以句号结尾，可带示例中的“敏感性补充”前缀。多条条件、同句中的转述、否定或附加限定会转交复核。只核对该句公式，不判断跨段引用和作者立场。

**三份新稿独立评阅表**。以下命令各建一个新文件夹。使用同一用途、同一稿位和不同评阅编号。默认用途为复核，另支持投委会、行业、风控、学术。

~~~bash
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --purpose 复核 --prepare r1 form1
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --purpose 复核 --prepare r2 form2
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --purpose 复核 --prepare r3 form3
~~~

每名评阅者只领取本人的待评稿和 review.json，按清单填写。scores 中的范围、证据、方法、机制、风险、洞察、边界、表达、领域分别给出 0 至 4 的整数，依次从缺失或相反到可交叉核验。另填 fit 和 severity 两个整数，取值范围相同，前者为用途适配，后者依次是无、轻微、局部、影响主判断、推翻结论。quote 复制两个首部字段之后的 6 至 24 个连续字符。source 填 S1、S2、S3、未提供或方法。reason 写明依据。不得更改稿件和量表绑定字段。全部填写后再合并。

~~~bash
python3 -B v7/score7.py YV1 v7/examples/YV1.txt --purpose 复核 --boundary --review form1/review.json --review form2/review.json --review form3/review.json
~~~

九项权重依次为 8、16、12、12、8、8、12、4、20。先按各项等级乘权重，求和除以 4 得百分制分数。用途适配、严重性另列。程序拒绝编号重复、同一引文与同一理由重复或绑定失配。评阅不足、正文引文未定位、任一严重性至少 2、任一用途适配至多 1 或分数极差至少 20 时需要复核。工具无法证明评阅者的真实身份和独立性。

## 两人盲评研究

这项验证针对基准中的固定任务。它与上面的三份新稿评阅表分开进行。目前仅有空白材料，研究结果中没有人工票。

~~~bash
python3 -B v7/human7.py --make blind.zip
~~~

输出路径必须尚不存在。解压后，每位金融背景评阅者只收到 A 或 B 中的一份，不接触结果表、代码和另一份材料。每人 20 道短文、10 对整稿、5 组三稿。两人独立完成，保留原始编号和摘要。收到真实填写的两份文件后，从两份材料的父目录指定回收表路径，例如在 code 下有 A 和 B 时运行下列命令。

~~~bash
python3 -B v7/human7.py --read A/回收.csv B/回收.csv
~~~

程序将镜像选项还原为同一稿件身份，按模块报告一致率、Cohen 的 kappa、分歧与无法判断项。与模型比较时只用两人都能判断且达成共识的题，单列模型覆盖率与分母。两人一致也不能证明所有专业判断客观正确。

## 数据边界与故障处理

- v7/protocol.md、design.lock.json 记录主试的本地事前设计。v7/probe.md、mode.md 为看到主试现象后提出的两项探索。历史样本分层、附加算式、理由核读、句式线索属于事后分析。
- 主试 672 次调用。另有标签复查 240 次和开关复查 41 条已保存回答。开关复查还包含 40 次错误、2 笔缺用量、77 次未发。详见报告第 20 页。未保存的部分不作为有效答案或零成本。
- 原始机构 PDF 不随研究包分发。v6/reports.json 提供 100 个文件指纹、页码和可用网址。30 份材料改编自 28 家机构。其他材料仅用于档案盘点。其余 20 个写作委托为教学题。
- v4、v5、v6、fpbench 和 extensions 只保留重建历史结果所需的依赖。v7/archive/mode7.py.txt 保留停用程序的原始字节以核对设计。复算不运行在线采集器。请将模型原文、题面与历史提示视为研究数据。
- 如果清单不符，先在空目录重新解压并保留报告文件名。若需要另存重算结果，可运行 python3 -B v7/analyse7.py --write --out 新目录。手动修改封存结果会导致下次校验失败。
- 研究 PDF 已随包提供。若需修改排版，请在副本中运行 `python3 -B v7/report7.py`，以免覆盖仓库中已校验的 PDF。重新排版是可选步骤，另需 ReportLab 和中文字体。v7/style7.py 默认使用 macOS 字体，也支持以 FP_FONT_S、FP_FONT_B、FP_FONT_H、FP_FONT_R、FP_FONT_A 指定对应的常规中文、粗体中文、宋体、常规西文和粗体西文字体文件。排版环境不影响离线验证。
