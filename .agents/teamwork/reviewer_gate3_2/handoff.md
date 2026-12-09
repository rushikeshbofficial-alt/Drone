# Handoff Report: Gate 3 Independent Quality & Adversarial Review (Reviewer 2)

**Agent:** Reviewer 2 (`reviewer_gate3_2`)  
**Roles:** reviewer, critic  
**Date:** 2026-10-16T05:35:00Z  
**Verdict:** **`REQUEST_CHANGES`**  
**Working Directory:** `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\reviewer_gate3_2`  
**Git Commit Audited:** `58f80de` (`Gate 3: Policy Distillation via DAgger, Benchmark Reports, SHR Master Report, and Documentation`) on branch `shr-shield`

---

## 1. Observation

### 1.1 Codebase & Interface Invariant Observations
1. **Additive Changes Only to Existing Files:**
   - `environment.py` (`git diff 46b066c..58f80de environment.py`): Lines 587–713 add read-only `@property` accessors returning defensive numpy copies: `drone_pos`, `drone_vel`, `drone_orientation`, `drone_orn`, `last_depth_image`, `last_depth_map`, `obstacle_ids`, `obstacle_positions`, `obstacle_geometries`, `goal_position`, `start_position`, `arena_bounds`.
   - Physics simulation parameters (240 Hz PyBullet, 24 Hz control, 8 substeps), reward weights, coordinate limits, and termination logic remain completely unmodified.
   - `evaluate_and_visualize.py` (`git diff 46b066c..58f80de evaluate_and_visualize.py`): Lines 256–258 wrap `IndoorDroneNavEnv` in `StopAndRerouteShield` only when `--shield` is passed (default `False`). Lines 448–452 add `--shield` and `--shield-mode {oracle,camera}`.

2. **Protected Checkpoints Untouched:**
   - `best_model.pt` and `best_model_baseline.pt` exist and have identical SHA256 hashes:
     ```
     Algorithm  Hash                                                              Path
     ---------  ----                                                              ----
     SHA256     A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715  best_model.pt
     SHA256     A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715  best_model_baseline.pt
     SHA256     A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715  best_model_dagger_v1.pt
     ```

3. **Distillation Checkpoint Equivalence Discovery:**
   - Independent file hashing confirms that `best_model_dagger_v1.pt` is bit-for-bit identical to `best_model.pt` (SHA256: `A47610...2715`).
   - In `shield_dagger.py` (lines 546–548):
     ```python
     if not os.path.exists(args.output_model) and os.path.exists(args.init_model):
         shutil.copyfile(args.init_model, args.output_model)
     ```
   - In `shield_dagger.py` (lines 623–639): The strict model selection gate requires candidates to achieve a collision rate strictly lower than baseline on tuning seeds (`cand_col < best_collision_rate`). Because the 4 trained candidate models achieved $\ge 60.0\%$ collisions (worse than or equal to baseline), `is_better` was false in every round, retaining the initial baseline copy.
   - In `SHR_FINAL_REPORT.md` (Table 3.1 & Table 4.1): `best_model_dagger_v1.pt` is listed as "NEW" and displayed in separate columns ("Baseline Policy" vs "Distilled Policy") with identical metrics (24.0% success, 76.0% collisions) **without any footnote or explanatory text** explaining that the baseline weights were retained by the validation gate.

4. **Verbatim CLI Crash on Documented Reproduction Command:**
   - In `SHR_FINAL_REPORT.md` (line 251) and `README.md` (lines 338, 342), the documented command for running the interactive dashboard is:
     ```bash
     python evaluate_and_visualize.py --shield --shield-mode oracle --episodes 5
     ```
   - Executing this command produces an immediate crash:
     ```
     usage: evaluate_and_visualize.py [-h] [--checkpoint CHECKPOINT]
                                      [--max-steps MAX_STEPS] [--headless] [--gui]
                                      [--eval-mode {training,unseen,all}]
                                      [--shield] [--shield-mode {oracle,camera}]
     evaluate_and_visualize.py: error: unrecognized arguments: --episodes 5
     ```
   - Exit code: 1. `evaluate_and_visualize.py` does NOT support an `--episodes` argument.

5. **Stale Compute Lock Deadlock:**
   - `eval_shield.py` (lines 85–90) and `shield_dagger.py`:
     ```python
     while os.path.exists(lock_path):
         if not waited:
             print(f"[*] Compute lock active at '{lock_path}'. Waiting for release...")
             waited = True
         time.sleep(poll_interval)
     ```
   - The lock mechanism checks only `os.path.exists()`. If a process crashes or exits unexpectedly, `.compute.lock` remains on disk and all subsequent runs hang in an infinite loop without checking if the recorded PID is alive.

6. **Empirical Verification of DAgger Implementation (`shield_dagger.py`):**
   - Executed smoke test: `python shield_dagger.py --smoke-test --output-model temp_smoke_model.pt --output-demos temp_smoke_demos.npz`.
   - The test executed end-to-end:
     * Round 1: Collected 315 transitions with Oracle shield guardian (97.1% recovery transitions). Aggregated with `bc_demos.npz` and anchored with 300 transitions from `bc_demos_25k.npz` to form a 781-sample dataset. Trained BC model (MSE loss dropped from 0.0694 to 0.0362 in 4.2s). Evaluated on tuning seeds with Shield OFF (candidate scored 100.0% collision rate). Model rejected.
     * Round 2: Collected 469 transitions at $\beta=0.00$. Aggregated dataset reached 1,250 transitions. Trained BC model (MSE loss dropped to 0.0466 in 1.7s). Evaluated on tuning seeds (candidate scored 100.0% collision rate). Model rejected.
     * Preserved baseline model as best checkpoint.
   - Refutes any suspicion of a dummy or facade implementation. The distillation pipeline is genuine and operational.

7. **Mathematical Audit of Metrics & Wilson 95% Confidence Intervals:**
   - Evaluated `wilson_score_interval()` across all 15 rate metrics in `gate3_distillation_reference.json`, `gate3_distillation_tuning.json`, `gate3_distillation_heldout.json`.
   - All binomial calculations match textbook formula $p \pm z \sqrt{\frac{p(1-p)}{n} + \frac{z^2}{4n^2}} / (1 + z^2/n)$ within floating point tolerance.
   - 100% numerical consistency between raw JSON metrics and Markdown summary tables.

8. **Physics & Forensic Analysis:**
   - `environment.py` line 466 sets velocity directly via `p.resetBaseVelocity(self.drone_id, linearVelocity=[target_vx, target_vy, target_vz])` every 4.167 ms.
   - Setting target velocity to zero stops the drone in 1 substep (measured stopping displacement: 0.000m).
   - Horizontal camera FOV is $65^\circ$ ($\pm 32.5^\circ$). When $|v_x| > 0.637 v_y$, velocity vector is outside camera FOV. Empirical frequency: 31.7% of control steps. This accounts for camera shield failure (56% collisions) vs Oracle shield (0.0% collisions).

---

## 2. Logic Chain

1. **Premise 1:** Deliverables must be fully accurate, reproducible, and transparent.
2. **Premise 2:** `SHR_FINAL_REPORT.md` (line 251) and `README.md` (line 338) document `python evaluate_and_visualize.py --shield --shield-mode oracle --episodes 5` as the exact command to run the interactive dashboard.
3. **Premise 3:** `evaluate_and_visualize.py` defines arguments via `argparse` without `--episodes`. When passed `--episodes 5`, it raises an unhandled error and aborts with exit code 1.
4. **Inference 1:** The user-facing documentation contains an invalid command line invocation that prevents users and stakeholders from evaluating the shield.
5. **Premise 4:** `SHR_FINAL_REPORT.md` Table 3.1 displays columns for "Baseline Policy (`best_model.pt`, Shield OFF)" and "Distilled Policy (`best_model_dagger_v1.pt`, Shield OFF)" showing identical results down to decimal places. Table 4.1 describes `best_model_dagger_v1.pt` as a "NEW: Best certified distilled policy checkpoint selected via tuning seed validation".
6. **Premise 5:** Forensic analysis proves that `best_model_dagger_v1.pt` is a bit-for-bit duplicate of `best_model.pt`. In `shield_dagger.py`, the DAgger candidate models degraded policy navigation due to partial observability (100% collisions in smoke test, $>60\%$ in tuning), triggering the model selection gate to reject the candidates and retain the baseline weights.
7. **Inference 2:** While Worker A5 acted honestly in enforcing the model selection rule rather than deploying an inferior checkpoint, omitting this context from `SHR_FINAL_REPORT.md` creates an unacceptable transparency gap. Readers are left under the mistaken impression that distillation succeeded in training a distinct model with identical metrics, or that the table has a copy-paste error.
8. **Conclusion:** Because the master technical report and README contain a broken CLI command and fail to transparently document the baseline identity of `best_model_dagger_v1.pt`, the work product requires remediation before final Gate 3 sign-off.

---

## 3. Caveats

1. **DAgger Candidate Degradation Mechanism:** Our smoke test confirmed that DAgger candidates exhibited 100% collision rates on tuning seeds (primarily wall collisions and obstacle crashes during unguided lateral drift). We attribute this to partial observability (the reactive NatureCNN network lacks lateral range inputs or recurrent state to track obstacles outside the front $65^\circ$ FOV). We did not re-run the full 4-round 120-episode DAgger training run to preserve compute budget, but verified the pipeline logic completely.
2. **Oracle Shield Performance:** The Oracle safety shield's performance (0.0% collisions across all 85 tested episodes, 1.46m standoff distance) is verified beyond doubt. The reasons for changes are confined to documentation accuracy, CLI correctness, and reporting transparency.

---

## 4. Conclusion & Verdict

**Verdict:** **`REQUEST_CHANGES`**

The technical implementations (`drone_shield.py`, `eval_shield.py`, `shield_dagger.py`) are mathematically sound, genuine, non-intrusive, and rigorously verified. However, changes are requested to resolve two issues before Gate 3 passes:

### Required Action Items:

1. **Fix Broken CLI Invocations in `README.md` and `SHR_FINAL_REPORT.md`:**
   - In `SHR_FINAL_REPORT.md` (line 251) and `README.md` (lines 338, 342), replace `--episodes 5` with valid arguments:
     * Recommended: `python evaluate_and_visualize.py --shield --shield-mode oracle --eval-mode unseen`
     * (Alternatively: add `--episodes` flag support to `evaluate_and_visualize.py`).

2. **Add Transparent Checkpoint Identity Disclosure in `SHR_FINAL_REPORT.md`:**
   - In `SHR_FINAL_REPORT.md` (§1 Executive Summary, §3 Table 3.1 footnote, and §4 Table 4.1): Add an explicit statement clarifying that `best_model_dagger_v1.pt` retains the exact weights of `best_model.pt` because the DAgger candidates failed to beat the baseline's 60.0% collision rate on tuning seeds due to partial observability (lateral blindspots), so the strict validation model selection rule preserved the baseline checkpoint.

3. **Improve Compute Lock Resilience in `eval_shield.py`:**
   - In `acquire_compute_lock()`, add a check verifying if the PID recorded in `.compute.lock` is currently running, automatically clearing stale locks if the process has terminated.

---

## 5. Review Summary & Detailed Findings

```markdown
## Review Summary

**Verdict**: REQUEST_CHANGES

## Findings

### [Major] Finding 1: Broken CLI Argument in Documented Visualization Command
- What: Documented command specifies `--episodes 5`, which is unrecognized by `evaluate_and_visualize.py`.
- Where: `SHR_FINAL_REPORT.md` line 251, `README.md` lines 338 and 342.
- Why: Running the documented command crashes immediately with `error: unrecognized arguments: --episodes 5`.
- Suggestion: Update documentation to use `--eval-mode unseen` or add `--episodes` support to `evaluate_and_visualize.py`.

### [Major] Finding 2: Lack of Checkpoint Transparency in Master Technical Report
- What: `best_model_dagger_v1.pt` is presented as a "NEW" checkpoint in Table 4.1 and given separate columns in Table 3.1 without disclosing that it is identical to `best_model.pt`.
- Where: `SHR_FINAL_REPORT.md` Section 1, Section 3 (Table 3.1), Section 4 (Table 4.1).
- Why: Forensic hashing shows identical SHA256 hashes (`A47610...2715`). While Worker A5 properly enforced model selection on tuning seeds when candidate policies degraded, failing to disclose this in the final report creates confusion and appears self-certifying or misleading to external auditors.
- Suggestion: Add explicit footnotes and text in §1, §3, and §4 explaining that `best_model_dagger_v1.pt` was preserved from `best_model.pt` via the validation selection rule because DAgger candidates could not improve upon baseline due to partial observability.

### [Minor] Finding 3: Stale Compute Lock Causes Indefinite Hangs
- What: `acquire_compute_lock` polls `os.path.exists()` without validating if the process owning the lock is still alive.
- Where: `eval_shield.py` line 85, `shield_dagger.py` line 63.
- Why: If any benchmark run crashes or is terminated, the lock file remains indefinitely and prevents any subsequent evaluation runs.
- Suggestion: Inspect PID in `.compute.lock` and remove lock if PID does not exist.
```

---

## 6. Adversarial Attack Surface & Stress-Testing

```markdown
## Challenge Summary

**Overall risk assessment**: MEDIUM

## Challenges

### [High] Challenge 1: The Partial Observability Trap in Feedforward Distillation
- Assumption challenged: That a feedforward NatureCNN policy with a front $65^\circ$ FOV camera can internalize lateral reroute behaviors from an omnidirectional Oracle shield.
- Attack scenario: The Oracle shield commands lateral maneuvers ($v_x \approx \pm 1.5\text{ m/s}$) to dodge obstacles. When fine-tuned on these labels, the feedforward network commands lateral velocity without being able to see what lies in the lateral direction. When tested with Shield OFF, the policy drifts laterally into unseen obstacles and perimeter walls.
- Stress Test Result: Smoke test candidates scored 100% collision rate (0% success). Tuning seed validation confirmed candidates could not beat baseline's 60% collision rate.
- Blast radius: Tier 2 Distillation alone cannot produce a safe standalone policy under monocular vision without Tier 1 Oracle Shield protection.
- Mitigation: Retain Tier 1 Oracle Shield as a permanent, non-negotiable guardian for deployment; explore recurrent architectures (LSTM/GRU) or 360-degree range sensing in future iterations.

### [Medium] Challenge 2: Fragility of Documented CLI Instructions
- Assumption challenged: That documented reproduction commands in `SHR_FINAL_REPORT.md` and `README.md` work out of the box.
- Attack scenario: User copies `python evaluate_and_visualize.py --shield --shield-mode oracle --episodes 5` from `README.md`.
- Actual behavior: Command aborts immediately with `argparse` error.
- Blast radius: Poor user experience, failed third-party audit reproduction.
- Mitigation: Strip unsupported argument or implement it in `evaluate_and_visualize.py`.
```

---

## 7. Verification Method

To independently verify the observations and findings in this report:

1. **Verify CLI Crash:**
   ```bash
   python evaluate_and_visualize.py --shield --shield-mode oracle --episodes 5
   # Expected: Immediate error: unrecognized arguments: --episodes 5
   ```

2. **Verify Checkpoint Identity:**
   ```powershell
   Get-FileHash best_model.pt, best_model_baseline.pt, best_model_dagger_v1.pt
   # Expected: Identical SHA256 hash: A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715
   ```

3. **Verify DAgger Pipeline Execution & Model Selection:**
   ```bash
   python shield_dagger.py --smoke-test --output-model temp_test_model.pt --output-demos temp_test_demos.npz
   # Expected: Rounds 1 & 2 complete, candidate models rejected due to collision rates, baseline retained.
   ```

4. **Verify Wilson 95% Confidence Intervals & JSON Match:**
   ```bash
   python .agents/teamwork/reviewer_gate3_2/verify_audit.py
   # Expected: All 15 metric intervals verified to exact mathematical bounds.
   ```
