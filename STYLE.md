# 题面写法：对齐 Terminal-Bench-Science

本目录的 `instruction.md` 已按 [harbor-framework/terminal-bench-science](https://github.com/harbor-framework/terminal-bench-science)
的题面写法重写。参照其 `tasks/life-sciences/biology/*/instruction.md`（例如
`genomic-model-ranking`、`ambient-rna-correction`）后归纳出的规则如下。

## 结构

1. **第一句就是任务**，祈使句，一句话说清"对什么数据做什么、产出什么"。不写"本文献……"式的背景开场。
2. **紧接着给输入清单**：绝对路径、列名、形状、取值域、缺失约定。数据里不规整的地方（无表头、尾随空格、
   空单元格、并列）必须在题面里点名，因为它们是判分的一部分。
3. **计算方法写成可执行的规定**：只写会影响数值的约定（归一化、排序、同分处理、取整、缺失取舍），
   不写实现步骤式的"第一步、第二步"，也不给伪代码以外的提示。
4. **交付物用固定 schema**：路径、精确表头、行序、字段类型。允许的格式（空字段表示 NaN、六位有效数字）写死。
5. **判分口径直接写出**：验证器算什么、阈值多少、顺序算不算、容差多少。
6. **约束收尾**：可用依赖、无网络、保留哪些文件，然后固定结束句
   `You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.`

## 语气

- 全文陈述句，没有"我们将""你可以尝试""建议"。没有小标题、没有 bullet 堆叠、没有"背景/意义"段落。
- 每段一个主题：任务 → 输入 → 方法 → 交付 → 判分 → 约束。
- 不解释论文动机；论文只作为一句出处嵌进第一句。

## 反例与改写

改前（旧写法）：

```
# AUPRC of microbial detection: four profilers against the simulation truth

`/app/data/auprc_by_sample.csv` is the detection table behind *Challenges in benchmarking
metagenomic profilers* (Zheng, Huang et al., Nature Methods 2021).

The paper's detection question: if a profiler were used as a classifier of "is this taxon
present", how good is its precision–recall trade-off?

## What to compute
...
## Rules
- ...
```

改后（现写法）：第一段直接是 "Score the detection ability of four metagenomic profilers with average
precision against the simulation truth of Zheng, Huang et al. …"；随后一段把 150×482、`Tools` 取值、
25 个环境、正负类定义一次说完；AP 的阶跃定义写成一句话；交付物给精确表头与排序；判分与容差一段；约束一段；
固定结束句。删掉了标题、`## What to compute`、`## Rules`、反问句与所有"我建议"式表述。

## 自检清单

- [ ] 第一句能单独读懂并在 25 词内说清任务。
- [ ] 每个输入文件都有绝对路径、列名或形状、以及一处"数据不规整"的说明。
- [ ] 每个交付物都有精确表头、行序、类型。
- [ ] 判分段落覆盖：比什么、容差、顺序/并列是否计入。
- [ ] 没有小标题、没有反问、没有动机论述、没有"你可以"。
- [ ] 结尾有固定句，秒数与 `task.toml:agent.timeout_sec` 一致。

## 任务类型：只收复现型

2026-12-03 起新增任务的验收线变了。此前 9 道题里多数是"拿作者发布的结果表重算一个统计量"，这类题只考验表格算术，和论文本身无关，不再新增。

新题必须满足：作者仓库里发布了完整实验复现代码或可直接运行的脚本；题目要求跑那份代码复现论文报告的一个具体数值或表；参考解就是那几条命令；判定以论文/仓库发布的参考输出为准。

允许的形态：
1. 跑作者发布的包或 CLI，复现论文里与 R/参考实现对齐的数值（例：`pydeseq2-deseq2-parity` 复现 DESeq2 的对比表）。
2. 跑作者的 benchmark 脚本，复现论文某张表的一列。
3. 跑作者的示例 pipeline，复现其 README/tests 里冻结的参考输出。

不允许：把论文自己的结果表拆成"重算均值/排名/相关系数"的算术题；用自己编的口径生成答案。
