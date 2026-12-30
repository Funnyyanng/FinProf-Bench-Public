# 实验一　核查引文能否减少错稿误放

报告第 15 页表 11。在 `research/code/` 运行 `python3 -B research.py E1`。从 [errors.csv](../../../results/errors.csv) 读取 560 行，按 `stage + code + id` 取回 control 与 variant 两臂。每一对都保留核查前 raw 与核查后 guarded 的处置。ds 对应 DeepSeek-V4-Pro，km 对应 Pro/Kimi-K2.6。

[汇总](summary.csv)保留正稿、误放与错稿转审三个计数。[分类型结果](by_type.csv)按[编辑卡](../../../data/edit_cards.json)的原始序号关联四类错误。两套流程各自有 100 组正误对照，另编单位题各 40 组单列。程序在 [adversarial.py](../../../adversarial.py) 和 [controlled.py](../../../controlled.py) 中执行。独立汇总见 [research.py](../../../research.py)。

| 主试验错稿类型 | 每流程对数 | ds 误放，前 → 后 | km 误放，前 → 后 |
| --- | ---: | ---: | ---: |
| 数值 | 25 | 1 → 0 | 0 → 0 |
| 单位 | 25 | 6 → 1 | 10 → 1 |
| 数字比较 | 25 | 0 → 0 | 3 → 3 |
| 具名比较 | 25 | 1 → 1 | 5 → 5 |

主试验中 ds 和 km 分别保留 80 和 81 篇正稿。减少的误放全部转交复核。程序仅核查数值和单位类的明确冲突，不能直接判断比较语义。可对照 km 的 91 组（百分数与百分点）和 15 组（“偏低”缺少可绑定的唯一数值）。规则设计者看过开发样本，结果不能直接推及未见新题。
