# Contributing to Frontier Life Science

This benchmark exists for one reason: to measure whether an agent can **execute a frontier life-science
method on real data** and land on the result the authors reported. A contribution is accepted only if it
does that. Tasks that reduce to reading a table and doing arithmetic are rejected, however clean the code.

Read this whole file before opening a pull request. **Every item in §2 and §4 is a merge blocker**, not a
suggestion.

---

## 1. What a task in this benchmark is

One task = one paper = one question the paper answered with a computation the authors released code for.

The agent receives the paper's **inputs** (raw matrices, structures, embeddings, count tables — whatever the
method consumes), not the paper's outputs. The reference solution is the authors' released code, run on
those inputs. The verifier compares the agent's output against a value that the paper or the repository
publishes, or against a result the released code produces deterministically.

If the answer can be obtained without executing the authors' method, the task is not a task — it is a
spreadsheet exercise.

---

## 2. Hard requirements (a PR that misses any one of these is closed)

### 2.1 The reference solution runs the authors' code

- Either **vendored**: the released repository sits in `solution/repo/` (no `.git`, `LICENSE` kept), and
  `solve.sh` calls the authors' own entry point.
- Or **pinned install**: `solution/repo.toml` records `url`, `commit` and the install command; `solve.sh`
  installs that commit and calls the authors' entry point.
- The adapter between the shipped data and the authors' API may only do I/O: read files, build the input
  objects the API expects, call it, write the declared deliverable. It must not contain the method.
- Rewriting the method "more simply", "more efficiently", or "equivalently" is prohibited. So is replacing a
  released model with a cheaper surrogate, or replacing an optimisation with a closed form the authors did
  not ship.

**Automatic rejection:** the PR's `solution/` contains any statistical or numerical routine that is not
present in the authors' repository, or that routine is load-bearing for the graded values.

### 2.2 The graded values are traceable

- Every expected number must trace to one of: a table in the paper (figure/table number cited in the PR),
  the repository's frozen test output (`tests/data/*`, `results/*`), or a deterministic run of the released
  code that the verifier can regenerate.
- A number this project computed on its own, with no published counterpart, is not a reference value.
- Tolerance must be justified by the numerical nature of the quantity (`rtol`/`atol` for floats, exact for
  integers, a top-K/rank criterion for rankings), and must be stated in `instruction.md`.

### 2.3 The task is executable offline in Docker

- `bash tools/verify_in_docker.sh dataset/tasks/<task>` must end with `DONE <task> reward=1.0` on a clean
  machine, `linux/arm64`, `network_mode = "no-network"`.
- The Dockerfile must build from public resources with versions pinned. No `pip install <pkg>` without a
  version, no `latest`, no download at solve time.
- Any large artifact the method needs (checkpoint, GRN, index) ships in `environment/`, not fetched.
- `bash tools/check_reproducibility.sh dataset/tasks/<task>` shows the two runs bit-identical (equal SHA-256
  of every declared artifact) and `reward=1.0`. If the method is stochastic, the random seed **and** the
  thread count must be pinned; multi-threaded BLAS reductions are the usual source of 1e-5 drift.

### 2.4 At least one negative case is graded 0

- The PR must demonstrate a wrong-but-plausible submission scoring `0.0`, and record it in
  `dataset/README.md` ("Negative cases checked").
- Acceptable negative cases: the wrong contrast, the uncorrected matrix, the shuffled row order, a ranking
  driven by a property the question excludes, a result produced without running the method.
- A verifier that only checks "file exists and has the right header" is not a verifier.

### 2.5 The instruction is a specification, not an essay

- First sentence is the task, imperative, ≤ 25 words, no background, no motivation, no "we".
- Then, in order: inputs (absolute paths, shapes, column names, missing-value conventions, and one
  irregularity the contributor must handle), the required computation stated as constraints that affect the
  numbers, the deliverable (exact header, row order, types), the grading rule (what is compared, tolerance,
  whether order counts), and the constraints (dependencies, no network).
- Fixed closing line, exactly:
  `You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.`
  with `N` equal to `task.toml:[agent].timeout_sec`.
- `task.toml:artifacts` must list exactly the deliverables the instruction names.

---

## 3. Rejected task families (the reason this benchmark exists)

These have been tried in this project and are **no longer accepted**, even with a published reference value:

| Rejected family | Why it fails | Concrete example from our history |
|---|---|---|
| Recompute a summary statistic over a published leaderboard table | The method is a `groupby().mean()`; the agent never executes the science | ProteinGym per-taxon and per-selection-type leaderboards |
| Rank tools by copying numbers out of a released workbook | Pure table transcription | SpatialPrompt rOAUC ranking |
| Count the structure of a released mapping/reference file | No model runs at all; the answer is a row count | CellTypist human↔mouse 1:1/1:N ortholog counts |
| Statistic over released spot metadata | Author code absent; "coherence" of a hex lattice is invented by us, not the paper | GraphST layer coherence, DeepST depth-axis |
| Differential expression when the paper's claim is a network perturbation | The question the paper answers is not answered by a DE table | A DE test cannot reach the required TREM2 target overlap |

The common failure: **the agent's work is arithmetic on someone's results rather than execution of someone's
method.** If you cannot state which released function the agent must call, the task is not ready.

---

## 4. Review checklist

A reviewer merges only when every line is verifiable from the PR itself.

- [ ] `instruction.md` — first sentence imperative and ≤ 25 words; four sections present; closing line with
      the timeout in `task.toml`.
- [ ] `task.toml` — `[metadata]` carries `source_paper`, `source_url` (DOI), `source_code` (repo URL + commit
      in the PR description), `data_origin`, `derivation`; `artifacts` equals the instruction's deliverables;
      resources pinned; `network_mode = "no-network"`.
- [ ] `solution/` — authors' code present (vendored or pinned); adapter does I/O only; PR explains in one
      sentence which released function performs the computation.
- [ ] `tests/expected/` — reference artifact present; PR states its origin (paper table/figure, repo frozen
      output, or regeneration command).
- [ ] `tests/verify.py` — writes `reward.txt`, returns 0/1, checks content not just shape, and contains the
      documented negative case.
- [ ] Docker log attached: `reward=1.0`, plus the negative case at `reward=0.0`.
- [ ] `dataset/README.md` entry added: paper, code commit, inputs, deliverable, grading, negative cases,
      observed numbers.
- [ ] Licence: vendored code keeps its `LICENSE`; shipped data is redistributable or is a documented
      derivative of a redistributable file.

---

## 5. Definition of done

A task is done when all of the following are true at once:

1. A reviewer can read `instruction.md` and reproduce the paper's question without opening the paper.
2. A reviewer can point to the released function the agent must call.
3. The reference solution scores `1.0` in Docker, offline, from a clean build.
4. A plausible wrong answer scores `0.0`.
5. Every graded number traces to the paper or the repository.

If any of the five is missing, the task ships as a draft outside `dataset/tasks/`, or does not ship.

---

## 6. Practical notes for this repository

- Verification helper: `tools/verify_in_docker.sh dataset/tasks/<task>` (logs in `/tmp/p2h_run/`).
- Large data: files above ~50 MB are allowed (the current set ships a 66 MB GRN artifact) but must be
  justified in the PR and must be load-bearing for the method.
- Report the numbers you observed (top-K hits, AUC, RMSE, correlation) in `dataset/README.md` so reviewers
  can see the margin between a faithful run and the pass threshold.
- Paper-style constraints live in `STYLE.md`; structural conventions live in `TASK_ANATOMY.md`. Where this
  file and those disagree, this file wins for acceptance decisions.
