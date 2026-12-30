# 实验二　同题研究的换序稳定性与维度分歧

报告第 12–14、17、19 页。在 `research/code/` 运行 `python3 -B research.py E2`。按 [筛选记录](../../../results/screen.csv) 取 38 对原稿，从[呈现位置](../../../results/positions.csv)单独取 `method=astra` 的 76 个补齐档有效位置。正序、倒序各一条。按显示顺序读取 d_accepted 和 q_accepted，倒序交换左右身份，平局保持。两票不一致转审，缺答与重复位置在此固定批次视为校验失败。

1. [38 对还原记录](pairs.csv)从原始位置独立合并，再与[原有交叉结果](../../../results/intersection.csv)对照。按原稿身份区分左和右。
2. [图 6 交叉表](matrix.csv)以深度为行、专业质量为列。两维均有 30 个稳定胜者、3 个稳定平局、5 次转审。每项稳定率含平局，为 33/38。
3. 两维都有稳定胜者的 26 对中，20 对相同、6 对不同，分歧率为 23.1%。其余 12 对中有 3 对含平局且无需转审，9 对至少一项转审。各维度的 5 次转审有一对重合。

分歧题是 XA2、XC2、XI1、XQ1、XV1 和 YC1。打开 [XC2 对照页](../../../results/评审对照.html#pair-XC2) 复核盈利来源与扭亏判断。原始理由和位置编号分别见 [positions.csv](../../../results/positions.csv) 与 [quotes.csv](../../../results/quotes.csv)。[尝试记录](../../../results/attempts.csv)含失败及补测，83 次请求对应 76 个位置。评委表现受推理和输出预算影响，没有独立专家结论可用于估计准确率。
