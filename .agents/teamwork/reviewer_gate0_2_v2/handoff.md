# Gate 0 Review & Adversarial Critic Report (Reviewer 2, Generation 2)

**Reviewer Agent**: Reviewer 2 (`reviewer_gate0_2_v2`)  
**Parent Orchestrator ID**: `7616ff6f-f325-4a89-9688-69392f29fe21`  
**Timestamp**: 2026-10-15T20:00:00Z  
**Verdict**: `REQUEST_CHANGES`

---

## Review Summary

| Evaluation Dimension | Assessment | Status |
|---|---|:---:|
| **Strategy 2 OpenCV Throttling Synchronization** | `PERF.md` table and text match `perf_benchmark_results.json["ab_cv2_threads"]` exactly to the decimal point (+26.0% for 8 workers, +1.5% for 12 workers) | **PASS** |
| **Code Modification Boundary (`train.py`)** | `train.py` remains completely untouched (`git diff train.py` is empty, 0 lines changed) | **PASS** |
| **Per-Control-Step Timing Breakdown Consistency** | Numerical discrepancy between `PERF.md` Section 4 table and `perf_benchmark_results.json["micro_breakdown"]` across all 7 components | **FAIL (MAJOR)** |
| **SPS Scaling Curves (1, 2, 4, 8, 12 workers)** | Key `worker_scaling` is completely missing from `perf_benchmark_results.json` (wiped out during partial profiling run) | **FAIL (MAJOR)** |
| **Top 3 Bottlenecks Substantiation** | Conceptually sound and documented, but quantitative millisecond values cite the desynchronized `PERF.md` run rather than current JSON | **FAIL (MINOR)** |
| **Baseline Test Suite Execution** | `test_accessors.py` (9/9 passed) and `test_drone_system.py` (10/10 passed) execute cleanly | **PASS** |

**Final Verdict**: `REQUEST_CHANGES`  
*Rationale*: While Strategy 2 OpenCV thread throttling synchronization was successfully remediated by A4 and `train.py` was strictly unedited, `perf_benchmark_results.json` suffered partial data loss (missing `worker_scaling`, `gpu_passes`, and `ipc_overhead`) when an individual micro-benchmark mode was run, causing a direct contradiction with `PERF.md`'s per-step breakdown and leaving the 1–12 worker SPS scaling curve without backing data in the JSON artifact.

---

## 1. Observation

### Observation 1.1: Strategy 2 (`cv2.setNumThreads(1)`) Exact Decimal Synchronization
Inspection of `perf_benchmark_results.json` lines 118–129:
```json
"ab_cv2_threads": {
  "workers_8": {
    "default_sps": 1116.3980724471646,
    "opt_sps": 1406.8050070712545,
    "speedup_pct": 26.01284808630247
  },
  "workers_12": {
    "default_sps": 1425.360721355194,
    "opt_sps": 1446.5516130745734,
    "speedup_pct": 1.4867037797443745
  }
}
```
Inspection of `PERF.md` Section 9 (Strategy 2) lines 212–221:
```markdown
| Worker Count | Default (28 OpenCV Threads) | Optimized (`cv2.setNumThreads(1)`) | Speedup (%) | Analysis |
|---|---|---|---|---|
| **8 Workers** | 1,116.4 SPS | **1,406.8 SPS** | **+26.0%** | Massive thread contention relief on 8 physical P-cores |
| **12 Workers** | 1,425.4 SPS | **1,446.6 SPS** | **+1.5%** | Marginal speedup; E-core stragglers dominate VecEnv barrier |

  - 8 Workers: Default 1,116.4 SPS $\to$ Optimized **1,406.8 SPS (+26.0% speedup)**.
  - 12 Workers: Default 1,425.4 SPS $\to$ Optimized **1,446.6 SPS (+1.5% speedup)**.
```
- **8 Workers**: `1116.398...` $\to$ `1,116.4 SPS`; `1406.805...` $\to$ `1,406.8 SPS`; `26.0128...%` $\to$ `+26.0%`.
- **12 Workers**: `1425.360...` $\to$ `1,425.4 SPS`; `1446.551...` $\to$ `1,446.6 SPS`; `1.4867...%` $\to$ `+1.5%`.
- **Result**: Exactly synchronized to the single decimal place across both table and narrative text.

### Observation 1.2: Immutability of `train.py`
Running git diff and log inspection:
```powershell
git diff HEAD -- train.py
git status --porcelain train.py
```
- Standard output: Empty (0 bytes).
- `train.py` is completely untouched. Commit history shows last commit is `46b066c`.

### Observation 1.3: SPS Scaling Curve Missing from `perf_benchmark_results.json`
`PERF.md` lines 150–156 features a comprehensive 5-condition scaling table:
```markdown
| Workers ($N$) | Total Transitions | Rollout Time (s) | **Rollout SPS** | Update Time (s) | **Training SPS** | Speedup Factor | Scaling Efficiency (%) | Env Step (ms) | GPU Infer (ms) |
|---|---|---|---|---|---|---|---|---|---|
| **1** | 512 | 2.10 s | **244.4 SPS** | 0.13 s | **230.3 SPS** | 1.00x | **100.0 %** | 1.92 ms | 2.17 ms |
| **2** | 1,024 | 2.37 s | **432.7 SPS** | 0.15 s | **406.1 SPS** | 1.77x | **88.5 %** | 2.23 ms | 2.39 ms |
| **4** | 2,048 | 2.50 s | **818.0 SPS** | 0.33 s | **723.9 SPS** | 3.35x | **83.7 %** | 2.44 ms | 2.45 ms |
| **8** | 4,096 | 3.08 s | **1,329.0 SPS** | 0.57 s | **1,121.0 SPS** | 5.44x | **68.0 %** | 3.27 ms | 2.75 ms |
| **12** | 6,144 | 3.73 s | **1,648.0 SPS** | 0.88 s | **1,332.4 SPS** | 6.74x | **56.2 %** | 4.32 ms | 2.96 ms |
```
However, inspecting `perf_benchmark_results.json`:
```powershell
python -c "import json; d=json.load(open('perf_benchmark_results.json')); print('Keys:', list(d.keys()))"
```
Output:
```text
Keys: ['hardware_info', 'profiling_timestamp', 'micro_breakdown', 'ab_cv2_threads']
```
- `worker_scaling` is **absent** (`d.get('worker_scaling') == None`).
- `gpu_passes` is **absent** (`d.get('gpu_passes') == None`).
- `ipc_overhead` is **absent** (`d.get('ipc_overhead') == None`).

### Observation 1.4: Per-Control-Step Breakdown Discrepancy
Comparing `PERF.md` lines 65–73 against `perf_benchmark_results.json["micro_breakdown"]` (lines 17–116):

| Component | `perf_benchmark_results.json` (`mean_ms`) | `PERF.md` Table 4 (`mean_ms`) | Difference (ms) | `perf_benchmark_results.json` Share | `PERF.md` Share |
|---|---|---|---|---|---|
| **Camera Rendering (3D Raycast)** | 0.7681 ms (`0.7681192`) | **0.8141 ms** | +0.0460 ms | 44.96 % | **44.79 %** |
| **Farneback Optical Flow (`cv2`)** | 0.6110 ms (`0.6110002`) | **0.6512 ms** | +0.0402 ms | 35.76 % | **35.83 %** |
| **Physics Stepping (8 substeps)** | 0.1119 ms (`0.1119444`) | **0.1186 ms** | +0.0067 ms | 6.55 % | **6.52 %** |
| **Step Remainder (Collisions & Rew)** | 0.1150 ms (`0.1149512`) | **0.1252 ms** | +0.0102 ms | 6.73 % | **6.89 %** |
| **Observation Assembly & Concat** | 0.0503 ms (`0.0502760`) | **0.0515 ms** | +0.0012 ms | 2.94 % | **2.83 %** |
| **Divergence & Bounded $\tau^{-1}$** | 0.0447 ms (`0.0447336`) | **0.0486 ms** | +0.0039 ms | 2.62 % | **2.67 %** |
| **Grayscale Conversion (`cvtColor`)** | 0.0066 ms (`0.0066264`) | **0.0076 ms** | +0.0010 ms | 0.39 % | **0.42 %** |
| **Total Instrumented Step Cycle** | 1.7086 ms (`1.7085838`) | **1.8177 ms** | +0.1091 ms | 100.00 % | **100.00 %** |
| **Uninstrumented Baseline `step()`** | 1.7509 ms (`1.7509388`) | **1.7860 ms** | +0.0351 ms | N/A (571.1 SPS) | **N/A (559.9 SPS)** |

Every single component value in `PERF.md` diverges from the JSON artifact.
- In `perf_benchmark_results.json`: `profiling_timestamp` is `"2026-10-15T19:37:48Z"`.
- In `PERF.md`: Header timestamp is `2026-10-15T19:18:00Z`.

### Observation 1.5: Top 3 Bottlenecks Consistency Check
`PERF.md` Section 8 lines 178–199 cites:
1. Bottleneck 1: Camera Image Rendering: `0.8141 ms (44.79%)`
2. Bottleneck 2: Farneback Optical Flow: `0.6512 ms (35.83%)`
3. Bottleneck 3: CPU Thread Contention & E-core Stragglers: scaling drops from `83.7% (4 workers) to 56.2% (12 workers)`.
- The root cause analysis and conceptual ranking align with the profiling architecture.
- However, the cited numerical values (0.8141 ms, 0.6512 ms, 83.7%, 56.2%) do not correspond to the numbers in `perf_benchmark_results.json` (where camera is 0.7681 ms, flow is 0.6110 ms, and scaling is completely missing).

### Observation 1.6: Automated Test Suite Execution
- `python test_accessors.py`: Ran 9 tests in 0.193s $\to$ `OK` (all tests passed).
- `python test_drone_system.py`: Ran 10 tests in 2.952s $\to$ `OK` (all tests passed).

---

## 2. Logic Chain

1. **Root Cause Analysis (Observations 1.3 & 1.4):**
   In Gen 1, A4 initially ran `profile_perf.py --mode all` and populated all sections. In Gen 2, A4 sought to resolve the Strategy 2 discrepancy. Before A4 implemented defensive JSON merging in `profile_perf.py` lines 853–863, an isolated run of `profile_perf.py --mode micro` was executed at `19:37:48Z`. This run overwrote `perf_benchmark_results.json` with only `micro_breakdown`.
2. **Defensive Merge Operation:**
   A4 then updated `profile_perf.py` to defensively load existing JSON, and executed `python profile_perf.py --mode ab`. This appended `ab_cv2_threads` to `perf_benchmark_results.json`, and A4 updated `PERF.md` lines 212–221 to match `ab_cv2_threads` (+26.0% and +1.5%).
3. **Artifact Desynchronization:**
   Because `--mode scaling`, `--mode gpu`, and `--mode ipc` were not subsequently run, the keys `worker_scaling`, `gpu_passes`, and `ipc_overhead` were permanently lost from `perf_benchmark_results.json`.
   Furthermore, because the `micro_breakdown` in `perf_benchmark_results.json` was overwritten with data from the 19:37:48Z run (total step 1.7086 ms), it no longer matched the 19:18:00Z values preserved in `PERF.md` Table 4 (total step 1.8177 ms).
4. **Mandate Evaluation:**
   The dispatch instructions explicitly command:
   `Verify that the per-control-step timing breakdown, SPS scaling curve (1, 2, 4, 8, 12 workers), and top 3 bottlenecks are consistent across both artifacts.`
   Because:
   - `worker_scaling` is missing from `perf_benchmark_results.json`,
   - Per-control-step timings differ across all 7 metrics,
   the artifacts are directly inconsistent. Approving this would violate verification and integrity standards.
5. **Verdict Deduction:**
   Therefore, the verdict must be `REQUEST_CHANGES`.

---

## 3. Caveats

- **No Integrity Violation / Cheating:** The discrepancy is not a fraudulent fabrication; it is an unintentional data clobber caused by running `--mode micro` before the file-merging fix was applied to `profile_perf.py`.
- **Read-Only Constraint Respected:** Reviewer 2 did not modify `PERF.md` or `perf_benchmark_results.json`, in accordance with strict review-only boundaries and single-job compute lock requirements.
- **Hardware Dynamics:** The variance between the 19:18:00Z micro-run (1.8177 ms) and the 19:37:48Z micro-run (1.7086 ms) is ~6.0%, which is well within normal laptop CPU thermal/frequency modulation.

---

## 4. Conclusion & Required Actions

**Verdict**: `REQUEST_CHANGES`

### Concrete Remediation Steps for A4:
To achieve 100% synchronization and pass Gate 0 review, A4 needs to perform one simple sequence:

1. **Re-populate Full Benchmark Artifact via Single Complete Run**:
   Under `.compute.lock`, execute:
   ```powershell
   python profile_perf.py --mode all --num-steps 500 --rollout-steps 512 --out-json perf_benchmark_results.json
   ```
   *Rationale*: Because `profile_perf.py` now supports all modes cleanly, running `--mode all` populates all keys (`micro_breakdown`, `gpu_passes`, `ipc_overhead`, `worker_scaling`, `ab_cv2_threads`) simultaneously in one cohesive JSON file under consistent hardware state.

2. **Synchronize `PERF.md` with the Generated JSON**:
   Update `PERF.md`:
   - Table 4 (lines 65–73): Copy the exact mean, std, p50, p95, and pct values from `perf_benchmark_results.json["micro_breakdown"]`.
   - Table 7.1 (lines 150–156): Verify that Rollout SPS, Training SPS, and efficiencies match `perf_benchmark_results.json["worker_scaling"]`.
   - Section 8 (Bottlenecks): Ensure cited millisecond latencies match the updated Table 4.
   - Strategy 2 (lines 212–221): Ensure the numbers continue to match `perf_benchmark_results.json["ab_cv2_threads"]`.

---

## 5. Verification Method

To independently verify remediation:

```powershell
# 1. Verify JSON contains all required keys:
python -c "import json; d=json.load(open('perf_benchmark_results.json')); required=['micro_breakdown', 'worker_scaling', 'ab_cv2_threads']; missing=[k for k in required if k not in d]; assert not missing, f'Missing keys: {missing}'; print('JSON keys OK:', list(d.keys()))"

# 2. Check exact numerical match between PERF.md and JSON for Strategy 2 and Micro breakdown:
python -c "import json; d=json.load(open('perf_benchmark_results.json')); print('8w opt SPS:', d['ab_cv2_threads']['workers_8']['opt_sps'], 'Camera mean ms:', d['micro_breakdown']['camera_rendering']['mean_ms'])"

# 3. Verify train.py was not modified:
git diff HEAD -- train.py
```

- **Invalidation Condition**: If `worker_scaling` is still null/absent in `perf_benchmark_results.json`, or if Table 4 in `PERF.md` does not match `perf_benchmark_results.json["micro_breakdown"]`.
