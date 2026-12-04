# 一道题应该长什么样

这份文件定义 `dataset/tasks/` 里每道题的结构。2026-12-03 按用户要求改写：题目复现的是**论文的研究问题本身**，参考解就是**作者开源的整套代码**。

## 三段式

| 部分 | 写什么 | 不写什么 |
|---|---|---|
| `instruction.md` | 论文提出的研究问题、给了什么数据、要交出什么结果、按什么口径判定 | 不写逐步算法、不写"先用 A 再调 B"的操作手册 |
| `solution/` | 作者仓库（`solution/repo/` 放 vendored 代码，或 `repo.toml` 记 pinned commit + 安装方式），`solve.sh` 调仓库自己的入口 | 不写自己重实现的近似版 |
| `tests/` | 论文/仓库发布的参考数值，容差与字段口径写死 | 不自造指标、不拿自己算的数当基准 |

## instruction 的四段

1. **研究问题**：一句话说清这篇论文要回答什么，以及为什么这个数据能回答它。例：*"纯 Python 的 DESeq2 实现能否在数值上替代 R 原版？"*
2. **手上的材料**：路径、文件、列名、缺失约定、样本量。只写事实。
3. **要交的结果**：交付物路径、表头、行序、类型。这是判定面。
4. **判定口径**：和谁比、容差多少、哪些选择会影响数值。收尾固定句：`You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.`

## solution 的两种合法形态

- **vendored**：`solution/repo/` 直接放作者代码（去掉 `.git`，保留 LICENSE），`solve.sh` 在该目录下跑 `main_example.py` / `run.sh` 之类入口。
- **pinned install**：`solution/repo.toml` 写 `url` + `commit` + 安装命令，`solve.sh` 按它安装后跑入口。适合包型仓库（PyDESeq2、CellTypist、harmonypy）。

两种都不允许把作者方法改写成"更简单的等价实现"，除非 instruction 明确允许。

## verifier 的底线

- 基准数值必须能追到论文正文/补充材料，或仓库里冻结的参考输出（`tests/data/*`、`results/*`、`expected/*`）。
- 容差按数值性质给：整数精确；浮点给 `rtol`/`atol` 并在 instruction 里写明。
- 至少要有一个负例能被判 0（错方向、错协变量、漏步骤），且这个负例在 `dataset/README.md` 里记下来。

## 当前 11 道题的合规情况

| 任务 | instruction 是否是研究问题 | solution 是否用作者 repo | 待办 |
|---|---|---|---|
| `pydeseq2-deseq2-parity` | 是 | 是，`solution/repo/` 为 v0.7.0 整仓 + `repo.toml` pin | 无 |
| `harmonypy-harmony2-parity` | 是 | 是，`solution/repo/` 为 v2.1.0 整仓 + `repo.toml` pin | 无 |
| `nlsdeconv-seqfish-nnls` | 是 | 是，`solution/repo/` 为 NLSDeconv 整仓子集，`Deconv.SLS()` 闭形式最小二乘；torch/依赖写进镜像 | 无 |
| `proteingym-taxon-transfer` | 是 | 是，`solution/repo/` 为 ProteinGym 仓库子集，复现仓库两级 UniProt→Taxon 汇总；基准为发布的 Summary leaderboard | 无 |
| `proteingym-assay-size-bias` | 是 | 是，同一仓库子集，复现 UniProt→Selection Type 两级汇总；基准为发布的 Function_* 列 | 无 |
| `profiling-braycurtis-errors` | 是 | 是，`solution/repo/` 为仓库 R 脚本，`vegan::vegdist(method="bray")` | 无 |
| `profilers-auprc-detection` | 是 | 是，`solution/repo/` 为仓库 notebook，`precision_recall_curve + auc` | 无 |
| `spatialprompt-benchmark-ranking` | 是 | 是，`solution/repo/` 为 SpatialPrompt 仓库 + 发布的 Figure2 benchmark xlsx；按发布 sheet 复现排名 | 无 |
| `celltypist-ortholog-asymmetry` | 是 | 是，`solution/repo/` 为 CellTypist 仓库子集，按 `Model.convert` 的读表与 1:1 过滤口径统计同源表结构 | 无 |
| `graphst-layer-spatial-coherence` | 否，仍是元数据统计题 | 否，自写晶格统计 | 阻塞：复现仓库聚类需要 `filtered_feature_bc_matrix.h5` 全表达矩阵与 torch 训练出的 domain 标签；当前题面只有 metadata 七列，仓库也未随附冻结 ARI 表 |
| `deepst-cortical-depth-axis` | 否，仍是元数据统计题 | 否，自写深度轴统计 | 阻塞：复现 DeepST domain 识别需要 12 张切片全表达矩阵（仓库 data/ 261 MB）与 500+500 epoch 训练出的 domain 标签；当前题面只有 metadata 六列，仓库 Results 仅 PDF 无冻结指标表 |

改造顺序按数据可得性推进。Dockerfile 负责独立环境与依赖安装（torch / R / sklearn 等都写进镜像），不以本机缺工具链为由阻塞改造。

改造进度：11 道题里已有 9 道完全合规（上表前 9 道）；`graphst-layer-spatial-coherence`、`deepst-cortical-depth-axis` 两道缺全表达矩阵与冻结训练产物，按阻塞登记，待补齐数据后再改成复现型。
