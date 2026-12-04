# Frontier Life Science 1.0 (initial) 中文版

[English](README.md) | [中文](README.zh-CN.md)

六道前沿生命科学的 Harbor 任务。每道题对应一篇论文提出的研究问题，参考解就是**作者自己开源的代码**：agent 必须在论文发布的数据上跑论文发布的方法，交出一个结果，而不是把论文已经公布的结果表重新算一遍。六道题全部在 Docker（linux/arm64）里端到端跑过，用该参考解都能拿到 `reward = 1.0`。

```
dataset/tasks/<task>/
├── instruction.md        # 研究问题、输入、交付物、判分口径
├── task.toml             # Harbor 任务清单
├── environment/          # Dockerfile + 数据（发布包不在 PyPI 上时，作者代码也放在这里）
├── solution/             # 参考解：作者自己的入口（整仓 vendored，或 pin 住 commit 安装）
└── tests/                # verifier + 冻结的参考输出
```

## 任务总表

| 任务 | 论文 | agent 要做什么 | 判分 |
|---|---|---|---|
| `pydeseq2-deseq2-parity` | Muzellec et al., *Bioinformatics* 2023 | 用发布的 PyDESeq2 拟合 `~condition`、`~condition + group`，再跑一次 `lfc_shrink` | 三张表对照仓库里冻结的 R（DESeq2 1.34.0）输出，`rtol=1e-2` |
| `harmonypy-harmony2-parity` | Korsunsky et al., *Nat Methods* 2019 | 用发布的 harmonypy 跑 PBMC 3,500 的嵌入 | 与仓库的 R 参考嵌入逐主成分相关 ≥ 0.99，均值 ≥ 0.995 |
| `nlsdeconv-seqfish-nnls` | Chen & Chen, *Bioinformatics* 2025 | 用发布的 NLSDeconv 软阈值最小二乘跑一张 seqFISH+ 切片 | 对冻结的 SLS 输出 RMSE ≤ 1e-6，每行和为 1 |
| `sctenifoldknk-trem2-target-genes` | Osorio et al., *Patterns* 2022 | 用发布的 R 包重建小胶质细胞 GRN，在计算机里敲除 TREM2，对下游基因排序 | 论文 128 个 TREM2 依赖基因中，top 20 命中 ≥ 12，top 50 命中 ≥ 20 |
| `genki-microglia-trem2-virtual-ko` | Yang et al., *Nucleic Acids Res* 2023 | 用发布的 GenKI 图自编码器在野生型小胶质细胞上虚拟敲除 TREM2，对基因排序 | 论文 128 个靶点中，top 20 命中 ≥ 8，top 50 命中 ≥ 12 |
| `gero-polypharmacology-lopac-lifespan` | Avchaciov et al., *Aging Cell* 2025 | 用发布的 29 靶点胺能 GPCR checkpoint 给 LOPAC1280 打分，按多靶点药理学排序 | top 20 中 ≥ 2、top 50 中 ≥ 7 是实测延寿化合物；rank AUC ≥ 0.58（标签不在镜像里） |

## 六道题逐条说明

### 1. `pydeseq2-deseq2-parity`

- **研究问题**：纯 Python 的 DESeq2 实现，能不能落在 R 原版落在的位置？
- **输入**：`/app/data/counts.csv`（10 基因 × 100 样本）与 `/app/data/metadata.csv`，都随论文的合成基准原样发布。
- **参考解**：按 `solution/repo.toml` 从 pin 住的 commit 安装 `pydeseq2==0.7.0`，`solve.sh` 调包自己的入口，不重写任何方法。
- **参考输出**：`tests/expected/*_reference.csv`，由包自带 `tests/data` 里 DESeq2 v1.34.0 的结果生成。
- **已验证的负例**：把单因素表当双因素结果 → 0；反转 contrast → 0；漏掉 `lfc_shrink` → 0。
- **实测**：对 R 的 LFC 差 2e-6、p 值差 1.4e-4。

### 2. `harmonypy-harmony2-parity`

- **研究问题**：一个独立实现的 Harmony，会不会落到和参考 R 跑出来的同一个校正嵌入上？
- **输入**：harmonypy 仓库发布的 PBMC 3,500 个 30 维 PC 嵌入与 donor 元数据。
- **参考解**：`harmonypy` v2.1.0 整仓 vendored（`solution/repo/`），`solution/solve.py` 只是 I/O 适配层；参考嵌入就是仓库自测 `test_run_harmony_small` 对齐的那份。
- **判分**：与该参考嵌入逐主成分相关 ≥ 0.99、均值 ≥ 0.995；`parity.json` 还要报出本次运行自己的簇数、迭代次数与目标函数值。
- **已验证的负例**：直接交未校正嵌入（PC4 相关 0.825）→ 0；把簇数写成 50 → 0。
- **实测**：最小相关 0.998455，均值 0.999138。

### 3. `nlsdeconv-seqfish-nnls`

- **研究问题**：发布的软阈值最小二乘估计器，能不能还原 seqFISH+ 切片每个 spot 的细胞类型组成？
- **输入**：`deconv_input.npz`，71 spots × 2,000 个 marker 基因，外加 1,691 个细胞的参考矩阵、细胞类型标签、基因名。
- **参考解**：NLSDeconv 整仓 vendored（`solution/repo/`），`solve.py` 调 `Deconv(...).SLS()`，即仓库自己的闭式路径。
- **判分**：对冻结的 SLS 输出 RMSE ≤ 1e-6，非负，每行和 = 1 ± 1e-6。
- **已验证的负例**：打乱列顺序 → 0；打乱行顺序 → 0。
- **实测**：RMSE 5.05e-9。

### 4. `sctenifoldknk-trem2-target-genes`

- **研究问题**：在小胶质细胞的调控网络里，哪些基因位于 TREM2 下游？
- **输入**：发布的 GSE130626 计数矩阵（Trem2 WT vs KO，cuprizone 模型）；agent 只拿到计数，拿不到差异表达结论。
- **参考解**：scTenifoldKnk 整仓 vendored，R 工具链写进镜像；`solve.R` 驱动发布包自己的入口——建网络、张量分解、在计算机里敲除、流形对齐。
- **判分**：排序文件对论文的 128 个显著 TREM2 依赖基因，top 20 命中 ≥ 12、top 50 命中 ≥ 20，且至少交 50 行。
- **为什么不是 DE 题**：verifier 的靶点集来自网络扰动结果，普通两组差异表达达不到要求的重合度。

### 5. `genki-microglia-trem2-virtual-ko`

- **研究问题**：在调控网络内部，哪些基因位于 TREM2 下游，网络对它的依赖有多强？
- **输入**：`/app/data/microglial_wt.h5ad`，1,139 个野生型小胶质细胞、3,000 个高变基因、对数归一化。镜像里没有敲除细胞，所以结构上就不可能做组间比较。
- **参考解**：GenKI 整仓 vendored（`solution/repo/`），`solve.py` 通过发布包的 `GenKI` 门面对 TREM2 做敲除并写出排序。
- **判分**：论文 128 个靶点中 top 20 命中 ≥ 8、top 50 命中 ≥ 12，TREM2 本身必须出现在前五行，至少 30 行。
- **参考输出**：`tests/expected/trem2_targets.txt`。

### 6. `gero-polypharmacology-lopac-lifespan`

- **研究问题**：一个化合物延寿的概率，是否随它作用的胺能 GPCR 数量上升——这个多靶点打分能不能用来筛化合物库？
- **输入**：`/app/data/lopac_compounds.csv`，1,256 个 LOPAC1280 化合物结构，没有任何活性标注。
- **参考解**：作者的 Chemprop fork 与 29 靶点 checkpoint 都随镜像发布（`/opt/gero_code`，`model.pt` 10.5 MB）；`solve.py` 调作者的 `predict.py`，按化合物聚合命中靶点数。1,256 个化合物推理 11 秒。
- **判分**：verifier 握着论文实测的线虫延寿标签（1,256 个里 57 个延寿，base rate 4.5%），这些标签不在镜像里：top 20 中 ≥ 2、top 50 中 ≥ 7 必须是真实延寿化合物，且整体 rank AUC ≥ 0.58。发布 checkpoint 实测 3/20、9/50、AUC 0.6543，忠实跑有裕量，靠结构性质排序过不了。
- **已验证的负例**：按脂溶性、分子量、名称或 `pert_id` 排序 → 0；score 不随 rank 单调不增 → 0。

## 贡献规则

提交 PR 之前请先读 [`CONTRIBUTING.md`](CONTRIBUTING.md)：那是验收门，尺度很硬。概括起来，同时满足下面五条才能合：

1. 参考解**跑作者发布的代码**（整仓 vendored，或 pin 住 commit）。不许重实现，不许换廉价替代模型，不许写"等价简化版"。
2. agent 拿到的是论文的**输入**，不是论文的结果。每个被判分的数值，都要能追到论文表格、仓库冻结输出，或发布代码的一次确定性重跑。
3. `bash tools/verify_in_docker.sh dataset/tasks/<task>` 在干净的 `linux/arm64` 构建上、离线跑到 `reward=1.0`，所有版本 pin 死。
4. 必须演示至少一个"看起来合理但错误"的提交被判 `reward=0.0`。
5. `instruction.md` 必须是规范：第一句祈使句说清任务，输入带路径与不规整之处，交付 schema 精确，判分规则写死，结尾固定句与 `[agent].timeout_sec` 一致。

**自动拒收**：对已发布排行榜重算均值/排名/相关系数；从发布的工作簿里抄数字排序；统计发布映射文件的行数；对发布的元数据算统计量；以及任何"不跑论文方法也能得出答案"的题。agent 的工作必须是"执行谁的方法"，不能是"对谁的结果做算术"。

## 本套题遵循的规则

`TASK_ANATOMY.md` 与 `STYLE.md` 随仓库发布，具有规范效力。

- 参考解永远是作者代码——整仓 vendored，或从 pin 住的 commit 安装。不允许"等价简化实现"。
- verifier 的参考值只来自论文，或仓库自己冻结的输出；不拿本项目自己算出来的数当基准。
- 交付物是排序表或矩阵，所以判分用 top-K 命中、rank AUC 或带明示容差的数值对照——绝不用"逐行等于论文里抄来的表"。
- 每道题都写了固定结尾句，秒数与 `task.toml:[agent].timeout_sec` 相同。

## 跑一道题

```bash
# 构建任务镜像，在容器里跑参考解，然后判分
bash tools/verify_in_docker.sh dataset/tasks/gero-polypharmacology-lopac-lifespan
# → 构建镜像（DOCKER_BUILDKIT=0，linux/arm64），跑 solution，reward 写在
#   /tmp/p2h_run/<task>/logs/verifier/reward.txt
```

每道题的 `task.toml` 都 pin 了 CPU、内存、存储，并设 `network_mode = "no-network"`；agent 超时统一 1800 秒，`gero-polypharmacology-lopac-lifespan` 例外（3600 秒，1,256 个化合物要过一遍消息传递网络）。

## 可复现性

`tools/check_reproducibility.sh dataset/tasks/<task>` 会把同一道题的参考解在**同一个镜像里跑两遍**，对每个声明的交付物算 SHA-256、比对两次结果，然后再判分。六道题全部通过：

| 任务 | 第 1 次 | 第 2 次 | 交付物哈希 | reward |
|---|---|---|---|---|
| `pydeseq2-deseq2-parity` | rc=0 | rc=0 | 一致 | 1.0 |
| `harmonypy-harmony2-parity` | rc=0 | rc=0 | 一致 | 1.0 |
| `nlsdeconv-seqfish-nnls` | rc=0 | rc=0 | 一致 | 1.0 |
| `sctenifoldknk-trem2-target-genes` | rc=0 | rc=0 | 一致 | 1.0 |
| `genki-microglia-trem2-virtual-ko` | rc=0 | rc=0 | 一致 | 1.0 |
| `gero-polypharmacology-lopac-lifespan` | rc=0 | rc=0 | 一致 | 1.0 |

这一步真的抓到了一个不稳定项。`genki-microglia-trem2-virtual-ko` 最初两次运行的**基因顺序完全相同**，但 score 在第 5 位有效数字上就不一样了（APOE 1.10619e6 vs 1.10621e6），原因是多线程 torch 归约的求和顺序每次不同。现在适配层固定了 `OMP_NUM_THREADS=1`、`MKL_NUM_THREADS=1` 和 `torch.set_num_threads(1)`，两次运行逐位一致，哈希稳定。

**已知缺口**：双跑只证明“同一个已构建的镜像内稳定”，不证明“几个月后重新构建能得到同一套环境”。基础镜像用的是浮动 tag（`python:3.11-slim`、`python:3.12-slim`），`genki`、`gero`、`nlsdeconv` 的部分间接依赖没锁版本。重构建可能会解析到不同版本，届时必须用同一个脚本重验。下一步硬化是把 base image 固定到 digest、并给每个任务补 `requirements.lock`。

## 数据来源与许可

每道题都随仓库发布作者公开的数据（或与之逐字节一致的派生文件），以及作者代码，并保留其原始许可证。论文 DOI 与仓库地址记在各 `task.toml` 的 `[metadata]` 里。两个数据文件偏大：`genki-microglia-trem2-virtual-ko` 带一个 66 MB 的 GRN 产物，`sctenifoldknk-trem2-target-genes` 带一个 22 MB 的计数矩阵。
