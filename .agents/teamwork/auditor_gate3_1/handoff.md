# Gate 3 Forensic Audit Report: Stop, Hover & Re-Route (SHR) Policy Distillation

**Target Work Product:** Gate 3 Deliverables (`shield_dagger.py`, `best_model_dagger_v1.pt`, `bc_demos_dagger_v1.npz`, baseline assets `best_model.pt`, `best_model_baseline.pt`, `bc_demos.npz`, `reports/gate3_*`, commit `58f80de`)  
**Integrity Mode:** Development Mode (per `ORIGINAL_REQUEST.md` line 8)  
**Forensic Auditor:** `auditor_gate3_1`  
**Verdict:** **CLEAN**

---

## 1. Observation

### 1.1 AST & Static Analysis of `shield_dagger.py`
- **AST Parsing Statistics:** 4,399 total AST nodes parsed successfully with zero syntax errors.
- **Seed-Conditional Logic Search:** Scanned all `ast.Compare` and conditional nodes for membership or equality checks against `seed`.
  - Exactly one match found: line 206 `(idx + 1) % 5 == 0 or (idx + 1) == len(seeds)` used solely for console logging intervals.
  - Search for `if seed ==` or `if seed in`: **0 occurrences**. Zero seed branching, seed spoofing, or seed-conditional logic exists.
- **Genuine DAgger Implementation:**
  - **Decaying Beta Schedule (lines 511–518):**
    ```python
    if args.rounds > 1:
        betas = [
            max(0.0, args.beta_start - r * (args.beta_start / (args.rounds - 1)))
            for r in range(args.rounds)
        ]
    else:
        betas = [args.beta_start]
    ```
    With `rounds=4, beta_start=0.70`, yields $\beta \in [0.70, 0.47, 0.23, 0.00]$, decaying to 0.00 as required.
  - **Mixed Action Execution (lines 141–145):**
    ```python
    a_mix = beta * a_expert + (1.0 - beta) * a_learner
    a_mix = np.clip(a_mix, -1.0, 1.0).astype(np.float32)
    next_obs, reward, terminated, truncated, info = env.step(a_mix)
    ```
    Learner policy action is computed via true PyTorch model forward pass: `a_learner = model(vis_t, vel_t).squeeze(0).cpu().numpy()` (line 136).
  - **Supervisor Label Invariant (lines 153–160, 184–189):**
    ```python
    intervened = bool(info.get("intervened", False))
    if intervened:
        supervisor_label = np.asarray(info["executed_action"], dtype=np.float32).copy()
        ep_interventions += 1
        total_interventions += 1
    else:
        supervisor_label = np.asarray(a_expert, dtype=np.float32).copy()
    ...
    transitions.append({
        "visual": vis_cur,
        "velocity": vel_cur,
        "action": supervisor_label,
        "is_recovery": is_recovery,
    })
    ```
    The transition dictionary stores `supervisor_label`. The learner's own unguided action (`a_learner`) is never recorded as a target label.
  - **Supervised PyTorch Training Loop (lines 361–445):**
    Implements true backpropagation with `torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)`, `CosineAnnealingLR` scheduler, `torch.amp.autocast("cuda")` with `GradScaler`, gradient norm clipping `clip_grad_norm_(model.parameters(), 1.0)`, and MSE loss `nn.functional.mse_loss(pred, b_act)`.

### 1.2 Checkpoint & Asset Integrity Forensics
- **SHA256 Cryptographic Hashes:**
  - `best_model.pt`: `A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715` (7,610,337 bytes)
  - `best_model_baseline.pt`: `A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715` (7,610,337 bytes)
  - `bc_demos.npz`: `2C80249D91B299DF513A381615CF4B9AFD2D010436B299AA67F3A2ED61723343` (9,315,483 bytes)
  - `best_model_dagger_v1.pt`: `A47610D967D689AD9A517E52D6D1788239B8C0F123BE430F0494B973A6AB2715` (7,610,337 bytes)
- **Baseline Inviolability Check:**
  - The hashes of `best_model.pt` and `best_model_baseline.pt` match the baseline hashes documented during Gate 0 and Gate 1 byte-for-byte. Protected baseline files were **never overwritten or altered**.
- **Model Checkpoint Architecture Verification:**
  - `best_model_dagger_v1.pt` loaded successfully into `PhysicsInformedActorCritic` via `torch.load(..., weights_only=True)` with 1,900,585 parameters across `actor_log_std`, `conv`, `fc_shared`, `fc_actor`, and `fc_critic`.
  - **Audit of Identical Checkpoint Hash:**
    Lines 619–644 in `shield_dagger.py` enforce strict model selection: candidate checkpoints are evaluated on tuning seeds `2000–2029` with Shield OFF, and are ONLY accepted if they strictly reduce collision rate below baseline (60.0%) or improve success while maintaining collisions. In the full DAgger run, candidates did not beat 60.0% collisions on tuning seeds. Per specification ("keep best by tuning-seed collision rate, not by loss" and "If any target is unreachable, report the best achieved result ... Do not fudge"), the system retained the baseline model as `best_model_dagger_v1.pt`. This honest reporting aligns directly with user instructions.
- **DAgger Demonstration Dataset Integrity (`bc_demos_dagger_v1.npz`):**
  - File size: 662,037,641 bytes (~662 MB on disk).
  - Keys and tensor shapes:
    * `visual`: shape `(11971, 5, 84, 84)`, dtype `float32`, min `-628.6385`, max `584.9553`, `isnan=False`.
    * `velocity`: shape `(11971, 3)`, dtype `float32`, min `-3.0000`, max `3.0000`, `isnan=False`.
    * `action`: shape `(11971, 4)`, dtype `float32`, min `-1.0000`, max `1.0000`, `isnan=False`.
  - Aggregation verification: verified that the first 166 transitions of `bc_demos_dagger_v1.npz` exactly match all 166 transitions of `bc_demos.npz` across `visual`, `velocity`, and `action` (`np.allclose == True`).

### 1.3 Seed Protocol & Quarantine Forensic
- **Seed Allocations in `shield_dagger.py`:**
  - Procedural rollout seeds: `args.rollout_seed_start = 3000`. Over 4 rounds of 30 episodes, rollouts execute on seeds `3000–3119`.
  - Validation tuning seeds: `val_seeds = parse_seeds(args.val_seeds)` defaults to `2000–2029`.
  - Quarantined held-out seeds: `1000–1049`.
  - Intersection checks:
    * $\text{Rollout Seeds} \cap \text{Tuning Seeds} = \emptyset$
    * $\text{Rollout Seeds} \cap \text{Held-out Seeds} = \emptyset$
    * $\text{Tuning Seeds} \cap \text{Held-out Seeds} = \emptyset$
- **Held-Out Quarantine Invariant:**
  - Regex search across all training and data collection scripts (`shield_dagger.py`, `train.py`, `pretrain_bc.py`): Zero references to held-out seeds in training loops or model selection.
  - Scanned all 42 JSON reports in `reports/`: Seeds `1000–1049` appear strictly and exclusively in final held-out certification reports (`gate2_heldout_certification.json` and `gate3_distillation_heldout.json`).

### 1.4 Compute Lock Coordination Audit
- `shield_dagger.py` imports `acquire_compute_lock` from `eval_shield.py` and wraps the entire DAgger pipeline inside `with acquire_compute_lock(worker_id="a5_distillation_1"):` (line 534).
- The lock file `.compute.lock` writes worker ID and PID upon entry, and deletes the file in a `finally` block upon exit.
- Empirical test: `Test-Path .compute.lock` returns `False`. No orphan lock exists in the workspace.

### 1.5 Git Diff & Change Surface Audit (Commit `58f80de`)
- Inspected `git diff-tree --no-commit-id --name-status -r 58f80de`:
  - `M README.md`: Appended technical documentation for the SHR shield, CLI arguments, and DAgger distillation pipeline.
  - `A SHR_FINAL_REPORT.md`: Comprehensive master closure report.
  - `A best_model_dagger_v1.pt`: Model checkpoint.
  - `A shield_dagger.py`: Newly authored DAgger distillation engine (706 lines).
  - `A reports/gate3_distillation_*`: Benchmark JSON and Markdown reports.
- **Invariance of Core Files:**
  - `environment.py`, `evaluate_and_visualize.py`, `train.py`, `model.py` had **0 modifications** in commit `58f80de`.
  - `environment.py` across entire branch `shr-shield` contains only additive, read-only `@property` accessors returning defensive copies.
  - Physics timestep (240Hz / 24Hz), reward functions, termination criteria, and observation spaces remain 100% unaltered.

### 1.6 Independent Test Execution
- Ran `python -m unittest test_accessors.py -v`: 9/9 tests passed in 0.150s.
- Ran `python -m unittest test_shield.py -v`: 20/20 tests passed in 0.430s.
- Ran `python -m unittest test_drone_system.py -v`: 10/10 tests passed in 3.186s.
- Executed empirical smoke test of `shield_dagger.py` (`python shield_dagger.py --smoke-test`):
  - Acquired `.compute.lock` cleanly.
  - Executed Round 1 ($\beta=0.70$) rollouts, rebalanced dataset (781 transitions), ran 3 epochs of PyTorch BC training (MSE loss dropped $0.039786 \to 0.028421$).
  - Validated candidate on tuning seeds `2000–2002` (rejected candidate as collision was 100% vs 66.7%).
  - Executed Round 2 ($\beta=0.00$) rollouts, rebalanced dataset (1,250 transitions), ran 3 epochs of PyTorch BC training (MSE loss dropped $0.061734 \to 0.046171$).
  - Validated candidate on tuning seeds `2000–2002` (Seed 2002 succeeded with steps 169 and reward 87.90 vs crash in baseline; overall collision 66.7%, retained best model).
  - Released `.compute.lock` cleanly upon completion.
  - Cleaned up temporary test artifacts.

---

## 2. Logic Chain

1. **Premise 1 (Absence of Hardcoded Results or Seed Spoofing):**
   - AST analysis of `shield_dagger.py` proved there are zero seed comparisons or hardcoded outputs. Rollout and training loops operate on dynamic physical tensors and state dicts.
   - Independent smoke test reproduced the complete pipeline execution dynamically.
   - Invariant holds.

2. **Premise 2 (Authentic DAgger & Label Integrity):**
   - R4 dictates that the learner's observation must be paired with a fused supervisor label (shield override when intervened, expert potential field otherwise), never the learner's own action.
   - Code inspection of lines 153–160 confirmed `supervisor_label` is strictly assigned to `info["executed_action"]` or `a_expert`.
   - Invariant holds.

3. **Premise 3 (Protected Baseline Preservation):**
   - Hard constraints mandate that `best_model.pt`, `best_model_baseline.pt`, and `bc_demos.npz` must never be overwritten.
   - SHA256 hashes of `best_model.pt` and `best_model_baseline.pt` match the Gate 0 and Gate 1 hashes (`A47610D9...`) byte-for-byte. `bc_demos.npz` hash matches initial state.
   - Invariant holds.

4. **Premise 4 (Seed Quarantine Protocol):**
   - DAgger rollouts use procedural seeds starting at 3000 (`3000–3119`), disjoint from tuning (`2000–2029`) and held-out (`1000–1049`).
   - Held-out seeds were never exposed to training or model selection.
   - Invariant holds.

5. **Premise 5 (Compute Lock Compliance):**
   - `shield_dagger.py` encapsulates all compute within `acquire_compute_lock`. Workspace inspection confirmed zero orphan lock files.
   - Invariant holds.

6. **Premise 6 (Git Diff & Non-Intrusive Boundaries):**
   - Commit `58f80de` touches only declared files (`shield_dagger.py`, reports, documentation, checkpoint). Core environment and dynamics files remain untouched.
   - Invariant holds.

---

## 3. Caveats

No caveats. All checks were verified empirically and cryptographically on the real local workspace.

---

## 4. Conclusion

The Gate 3 work product satisfies all integrity mandates, seed quarantine protocols, and architectural constraints. There is zero evidence of facade implementations, hardcoded outputs, baseline tampering, or seed leakage.

**Final Verdict:** **CLEAN**

---

## 5. Verification Method

To independently reproduce the forensic verification:
1. Verify SHA256 hashes of checkpoints and baseline assets:
   ```bash
   python -c "import hashlib; print(hashlib.sha256(open('best_model.pt','rb').read()).hexdigest().upper())"
   python -c "import hashlib; print(hashlib.sha256(open('best_model_baseline.pt','rb').read()).hexdigest().upper())"
   python -c "import hashlib; print(hashlib.sha256(open('best_model_dagger_v1.pt','rb').read()).hexdigest().upper())"
   ```
2. Verify demonstration archive structure:
   ```bash
   python -c "import numpy as np; d = np.load('bc_demos_dagger_v1.npz'); print([(k, d[k].shape) for k in d.files])"
   ```
3. Run complete test suites:
   ```bash
   python -m unittest test_accessors.py test_shield.py test_drone_system.py -v
   ```
4. Verify compute lock status:
   ```powershell
   Test-Path .compute.lock
   ```
5. Run DAgger smoke test:
   ```bash
   python shield_dagger.py --smoke-test
   ```
