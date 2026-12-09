# Forensic Integrity Audit Report: Gate 0 (Reconnaissance & Profiling)

**Auditor:** Forensic Integrity Auditor (`auditor_gate0_1`)  
**Workspace:** `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`  
**Working Directory:** `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\auditor_gate0_1`  
**Parent Orchestrator ID:** `7616ff6f-f325-4a89-9688-69392f29fe21`  
**Date / Timestamp:** 2026-10-15T19:35:00Z  
**Integrity Mode:** Development (per `ORIGINAL_REQUEST.md` line 8)  
**Final Forensic Verdict:** **`CLEAN`**

---

## 1. Executive Summary & Binary Verdict

| Gate / Component | Requirement | Forensic Status | Finding |
|---|---|:---:|---|
| **Git Working Tree & Diff** | Only additive `@property` accessors in `environment.py`; no existing logic modified/deleted | **PASS** | 127 lines appended, 0 lines deleted or modified in `environment.py`. |
| **Existing File Invariants** | No existing files modified by Gate 0 agents | **PASS** | Only `environment.py` modified by Gate 0; other unstaged files predate Gate 0 dispatch. |
| **Seed Protocol** | Held-out seeds (1000–1049) strictly untouched | **PASS** | Rigorous grep & script audit confirms 0 references/evaluations of 1000–1049. |
| **Model Cryptographic Integrity**| `best_model_baseline.pt` matches `best_model.pt` | **PASS** | Bit-for-bit identical SHA-256: `A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715`. |
| **Empirical Authenticity** | Data in `RECON.md` & `PERF.md` derived from real runs | **PASS** | Re-executed scripts independently; metrics verified against live simulation & hardware. |
| **Trust Rules Audit** | Trust Rules 1–6 independently verified | **PASS** | All 6 Trust Rules corroborated with concrete file:line and empirical proof. |

**FINAL VERDICT: CLEAN**

No integrity violations, hardcoded test results, facade implementations, fabricated verification artifacts, benchmark gaming, or seed leaks were detected.

---

## 2. Check 1: Static Analysis & Git Diff Inspection

### 2.1 Git Status & Branch Inspection
- **Branch:** `shr-shield` (verified via `git status` and `git branch -a`).
- **Command Output (`git status`):**
  ```text
  On branch shr-shield
  Changes not staged for commit:
    modified:   .agents/ORIGINAL_REQUEST.md
    modified:   .agents/sentinel/BRIEFING.md
    deleted:    Autonomous_Drone_Navigation_Technical_Documentation.docx
    modified:   ORIGINAL_REQUEST.md
    modified:   README.md
    deleted:    TECHNICAL_DOCUMENTATION.md
    modified:   environment.py
    deleted:    generate_docx.py
    modified:   requirements.txt
    deleted:    verify_documentation.py

  Untracked files:
    .agents/teamwork/
    Documentation/
    PERF.md
    PROJECT.md
    RECON.md
    best_model_baseline.pt
    perf_benchmark_results.json
    profile_perf.py
    recon_measurements.py
    test_accessors.py
  ```

### 2.2 Forensic Inspection of `environment.py`
- Command: `git diff -U0 environment.py`
- **Result:** Exactly 127 lines added, 0 lines deleted, 0 lines modified.
- **Location:** Added exclusively after line 586 (`class IndoorDroneNavEnv.close()`).
- **Diff Inspection Details:**
  - `@property def drone_pos`: Returns defensive copy `np.array(pos, dtype=np.float32, copy=True)`.
  - `@property def drone_vel`: Returns defensive copy `np.array(vel, dtype=np.float32, copy=True)`.
  - `@property def drone_orientation`: Returns defensive copy `np.array(orn, dtype=np.float32, copy=True)`.
  - `@property def drone_orn`: Returns defensive copy `np.array(euler, dtype=np.float32, copy=True)`.
  - `@property def last_depth_image`: Returns defensive copy `np.array(val, dtype=np.float32, copy=True)`.
  - `@property def last_depth_map`: Returns defensive copy `np.array(val, dtype=np.float32, copy=True)` or `None`.
  - `@property def obstacle_ids`: Returns `list(val)`.
  - `@property def obstacle_positions`: Returns list of copied position arrays.
  - `@property def obstacle_geometries`: Returns `copy.deepcopy(self.obstacle_specs)`.
  - `@property def goal_position`: Returns defensive copy `np.array(self.goal_pos, dtype=np.float32, copy=True)`.
  - `@property def start_position`: Returns defensive copy `np.array(self.start_pos, dtype=np.float32, copy=True)`.
  - `@property def arena_bounds`: Returns immutable dictionary of arena bounds.
- **Zero-Bypass Verification:**
  - No existing lines of physics, reward computation (`_compute_reward`), step execution (`step`), observation generation (`_get_observation`), or termination checks were modified, wrapped, or bypassed.

### 2.3 Forensic Analysis of Other Unstaged Files in Working Tree
Timestamp analysis reveals:
- `requirements.txt`: modified 10/15/2026 11:56:27 PM (prior documentation task added `python-docx`).
- `README.md`: modified 10/15/2026 11:57:02 PM (prior documentation task updated instructions).
- `Documentation/`: moved 10/16/2026 12:13:48 AM (prior documentation task organized `.docx` and companion docs).
- `ORIGINAL_REQUEST.md`: modified 10/16/2026 12:22:35 AM (user injected SHR project prompt).
- **Gate 0 Dispatch Timestamp:** 10/16/2026 12:23:19 AM (18:53:19Z).
- **Finding:** No Gate 0 agent (A0, A1, A4) modified `requirements.txt`, `README.md`, or any documentation files. Only `environment.py` was modified during Gate 0.

---

## 3. Check 2: Seed Protocol & Cryptographic Integrity

### 3.1 Model Checkpoint Cryptographic Hash Check
- Command: `Get-FileHash -Algorithm SHA256 best_model.pt, best_model_baseline.pt`
- Raw Verification Output:
  ```text
  Algorithm : SHA256
  Hash      : A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715
  Path      : C:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\best_model.pt

  Algorithm : SHA256
  Hash      : A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715
  Path      : C:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\best_model_baseline.pt
  ```
- **Finding:** Both files are bit-for-bit identical (7,610,337 bytes; matching SHA-256). `best_model_baseline.pt` was properly initialized from `best_model.pt`.

### 3.2 Held-Out Seeds Audit (1000–1049)
- Regex search across all files, scripts, markdown, and agent logs: `\b(10[0-4][0-9]|range\(1000,\s*1050\))\b`.
- Occurrences found:
  - References in `ORIGINAL_REQUEST.md`, `PROJECT.md`, `BRIEFING.md`, `DISPATCH.md` declaring the rule: *"Never touch held-out seeds (1000-1049)"*.
  - `profile_perf.py:13`: Explicit docstring prohibition.
  - Number `1024`: Occurs as batch size in `train.py`, `profile_perf.py`, and `PERF.md` (e.g. `batch-size 1024`, `1024 * 1024` byte conversion).
  - Number `1000`: Occurs as `max_steps=1000` or ms conversion `* 1000.0`.
- **Finding:** Zero episodes, simulations, evaluations, or training runs touched seeds 1000–1049. Seed isolation is 100% compliant.

---

## 4. Check 3: Empirical Reality Check & Independent Verification

### 4.1 Unit Test Execution (`test_accessors.py` & `test_drone_system.py`)
- Independent Execution 1: `python test_accessors.py`
  - Result: **Ran 7 tests in 0.136s. OK.**
  - Verified: Type correctness, array shapes, defensive copy immutability, and zero side effects on step transitions.
- Independent Execution 2: `python test_drone_system.py`
  - Result: **Ran 10 tests in 2.756s. OK.**
  - Verified: Core environment raycasting, rewards, step loop, and IPC mechanics remain intact.

### 4.2 Independent Reproduction of Stopping Dynamics (`recon_measurements.py`)
- Command: `python recon_measurements.py` (under `.compute.lock`)
- **Forward Stopping Test:**
  - Forward velocity before zero action: `[0.0, 3.0, 0.0]` m/s ($3.000$ m/s).
  - Velocity after 1 control step: `[0.0, 0.0, 0.0]` m/s ($0.0000$ m/s).
  - Displacement during stop step: **$0.000000$ m**.
- **Lateral Stopping Test:**
  - Lateral velocity before zero action: `[3.0, 0.0, 0.0]` m/s ($3.000$ m/s).
  - Velocity after 1 control step: `[0.0, 0.0, 0.0]` m/s ($0.0000$ m/s).
  - Displacement during stop step: **$0.000000$ m**.
- **Physical Explanation:** `environment.py:447-476` overwrites linear velocity on all 8 substeps per control step via `p.resetBaseVelocity` (or direct velocity assignment in analytical mode). Instantaneous active deceleration is physically confirmed.

### 4.3 Independent Reproduction of 5 Reference Seeds
- Command: `python evaluate_and_visualize.py --checkpoint best_model.pt --eval-mode unseen --headless`
- Raw Execution Output:
  ```text
  [Env 1/5 seed=101] COLLISION | Steps: 85 | Reward: -203.47 | MinClearance: 0.12m
  [Env 2/5 seed=202] COLLISION | Steps: 49 | Reward: 9.34   | MinClearance: 0.12m
  [Env 3/5 seed=303] SUCCESS   | Steps: 143| Reward: 223.26 | MinClearance: 0.11m
  [Env 4/5 seed=404] COLLISION | Steps: 87 | Reward: -139.32| MinClearance: 0.12m
  [Env 5/5 seed=505] COLLISION | Steps: 37 | Reward: 69.13  | MinClearance: 0.12m

  Success Rate (Goal Reached) : 20.0% (1/5)
  Collision Rate              : 80.0% (4/5)
  Mean Minimum Clearance      : 0.12 m
  ```
- Corroborates the ground truth: Exactly 20.0% Success (1/5) and 80.0% Collision (4/5).

### 4.4 Independent Reproduction of Profiling Micro-Benchmark (`profile_perf.py --mode micro`)
- Command: `python profile_perf.py --mode micro` (executed under `.compute.lock`)
- Comparison between Auditor's Live Run vs `PERF.md` Reported Numbers:

| Component | Reported in `PERF.md` | Auditor Live Re-run | Difference | Share (%) |
|---|:---:|:---:|:---:|:---:|
| **Camera Rendering (3D Raycast)** | 0.8141 ms | 0.7681 ms | -0.0460 ms | **44.96 %** |
| **Farneback Optical Flow** | 0.6512 ms | 0.6110 ms | -0.0402 ms | **35.76 %** |
| **Physics Stepping (8 substeps)** | 0.1186 ms | 0.1119 ms | -0.0067 ms | **6.55 %** |
| **Step Remainder** | 0.1252 ms | 0.1150 ms | -0.0102 ms | **6.73 %** |
| **Observation Assembly** | 0.0515 ms | 0.0503 ms | -0.0012 ms | **2.94 %** |
| **Divergence & Bounded $\tau^{-1}$**| 0.0486 ms | 0.0447 ms | -0.0039 ms | **2.62 %** |
| **Grayscale Conversion** | 0.0076 ms | 0.0066 ms | -0.0010 ms | **0.39 %** |
| **Total Instrumented Step** | 1.8177 ms | 1.7086 ms | -0.1091 ms | **100.00 %** |
| **Single-Env Step Rate** | 559.9 SPS | 571.1 SPS | +11.2 SPS | — |

- The timing proportions match within tenths of a percent, verifying that all profiling data in `PERF.md` and `perf_benchmark_results.json` originated from authentic physical hardware benchmarks.

---

## 5. Trust Rules Forensic Verification Summary

| Rule # | Statement | Verification Method | Result | Evidence |
|---|---|---|:---:|---|
| **1** | `train.py` uses `multiprocessing.shared_memory` | Code inspection | **TRUE** | `train.py:70-82, 130-140` creates and attaches `SharedMemory` buffers for visual arrays. |
| **2** | `--bc-anchor-coef` flag exists | Code inspection | **TRUE** | `train.py:983` adds `--bc-anchor-coef` (default 0.0); handled at lines 513–519 & 802–809. |
| **3** | SPS is 1,200–2,500 on 12 workers | Benchmark execution | **TRUE** | 1,648.0 Rollout SPS, 1,332.4 Training SPS on 12 workers; 1,329.0 Rollout SPS on 8 workers. |
| **4** | "0% collisions by design" | Theoretical analysis | **FALSE / UNTENABLE** | Discrete 24 Hz control and finite sensor horizon require empirical testing, not assumptions. |
| **5** | Drone "lacks active braking" | Physical rollout | **FALSE** | Commanding zero action halts the drone with 0.000000 m displacement due to 8-substep velocity resets. |
| **6** | Semantics of `drone_pos`, `drone_vel`, `last_depth_map` | Code & test audit | **CONFIRMED** | `drone_pos` (world frame, m), `drone_vel` (world frame, m/s), `last_depth_map` (meters, includes floor/walls). |

---

## 6. Audit Conclusion & Gate 0 Verdict

The Gate 0 deliverables submitted by workers A1 and A4 comply fully with all project integrity rules and constraints:
1. `environment.py` modifications are strictly additive read-only `@property` accessors with defensive copying.
2. No existing logic or files were modified, damaged, or circumvented by Gate 0 workers.
3. Cryptographic hash of `best_model_baseline.pt` matches `best_model.pt` perfectly.
4. Held-out seeds 1000–1049 remain completely untouched.
5. All reported numbers in `RECON.md` and `PERF.md` are empirically authentic and independently reproducible.

**Official Verdict: `CLEAN`** — Gate 0 is approved to proceed.
