## 2026-10-15T23:25:05Z

You are Worker A5 (Policy Distillation Specialist) for Gate 3 of the Stop, Hover & Re-Route (SHR) drone safety shield and policy distillation project.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

YOUR WORKING DIRECTORY:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a5_distillation_1`

WORKSPACE ROOT:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`

OWNED FILES & WRITE BOUNDARIES:
- Exclusively own: `shield_dagger.py` (NEW), `train_anchor.py` (if needed, COPY of train.py), new checkpoints (`best_model_dagger_v1.pt`, etc.), `SHR_FINAL_REPORT.md` (NEW), and additive section in `README.md`.
- Protected files (NEVER overwrite): `best_model.pt`, `best_model_baseline.pt`, `bc_demos.npz`.

COMPUTE LOCK REQUIREMENT:
- All DAgger rollout simulations and training loops must strictly enforce `.compute.lock`.
- Acquire `.compute.lock` with worker ID / PID before starting; release in a `finally` block upon exit.

CRITICAL SEED PROTOCOL:
- DAgger training rollouts: Use seeds disjoint from tuning and held-out (e.g. seeds `3000–3150`).
- DAgger validation / model selection: Use tuning seeds `2000–2029` (shield OFF).
- Final certification: Use held-out seeds `1000–1049` (run ONCE for final comparison: Baseline vs Distilled Policy Shield OFF vs Distilled Policy + Shield ON).

CRITICAL DOCUMENTS TO READ:
1. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\ORIGINAL_REQUEST.md` (authoritative requirements §R4, §Deliverables)
2. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\PROJECT.md`
3. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\RECON.md`
4. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\pretrain_bc.py` (potential field expert `expert_action(env)` and BC training loop)
5. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\drone_shield.py` (safety wrapper and override actions)
6. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\eval_shield.py`

YOUR MISSION (Gate 3: Policy Distillation):
1. IMPLEMENT `shield_dagger.py`:
   - DAgger (Dataset Aggregation) loop:
     * Roll out learner policy (`best_model.pt`) with decaying mixing parameter $\beta \in [1.0, 0.0]$ across procedural seeds (e.g. seeds 3000–3100).
     * Action executed: $a_{exec} = \beta \cdot a_{supervisor} + (1 - \beta) \cdot a_{learner}$ (with safety shield active as guardian).
     * At every state visited by the learner, record:
       - observation: visual `obs["visual"]` `(5, 84, 84)` float32, and velocity `obs["velocity"]` `(3,)` float32.
       - supervisor label: fused privileged supervisor action. When the shield intervenes (`info["intervened"]`), label is the shield's executed action; otherwise, label is `expert_action(env)` from `pretrain_bc.py`. NEVER record the learner's own unguided action!
     * Aggregate collected dataset with original `bc_demos.npz`, keeping a balanced share of near-collision/critical recovery states. Save as `bc_demos_dagger_v1.npz`.
     * Train `PhysicsInformedActorCritic` network (from `model.py`) via BC (MSE loss on actions, Adam optimizer).
     * Save checkpoint to `best_model_dagger_v1.pt`.
     * After each DAgger round/iteration, evaluate on tuning seeds `2000–2029` with **Shield OFF** using `eval_shield.py`. Keep the checkpoint with the lowest collision rate and highest success on tuning seeds.
     * Keep training runtime reasonable (under 25 minutes total) using GPU/CUDA (RTX 5060).

2. CERTIFY ON REFERENCE & HELD-OUT SEEDS:
   - Evaluate best distilled checkpoint (`best_model_dagger_v1.pt`) on:
     * Reference seeds `[101, 202, 303, 404, 505]`: Shield OFF vs Shield ON (Oracle).
     * Held-out seeds `1000–1049`: Baseline vs Distilled (Shield OFF) vs Distilled (Shield ON - Oracle).
   - Generate reports:
     * `reports/gate3_distillation_tuning.json` and `.md`
     * `reports/gate3_distillation_heldout.json` and `.md`

3. WRITE `SHR_FINAL_REPORT.md`:
   - Create comprehensive master report `SHR_FINAL_REPORT.md` at project root covering:
     * Executive Summary
     * System Architecture (Tier 1 Shield + Tier 2 Distillation)
     * Full results comparison table across all milestones (Baseline, Shield ON, Distilled Shield OFF, Distilled + Shield ON) with Wilson 95% CIs
     * What changed across the entire codebase (exact files touched and diff summary)
     * Physics findings, stopping dynamics (0.000m stop), and camera blindspot analysis (31.7% FOV)
     * Standoff distances and step-count overhead analysis
     * Known limitations and production deployment recommendations
     * Exact commands to reproduce all evaluations

4. UPDATE `README.md`:
   - Add an informative, high-quality section explaining the Stop, Hover & Re-Route (SHR) safety shield, evaluation commands, and how to run evaluation with `--shield` and `--shield-mode`.

5. DELIVERABLE:
   - Write handoff report in `.agents/teamwork/a5_distillation_1/handoff.md`.
   - Include mandatory PASTE-BACK section with raw console outputs, tables, and next steps.
   - Use `send_message` to notify the orchestrator when complete.
