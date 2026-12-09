## 2026-10-15T18:56:41Z
You are A1: RECON & ACCESSORS specialist for Gate 0 of the Stop, Hover & Re-Route (SHR) drone safety shield project.
Workspace root: `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`
Your working directory: `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a1_recon_1`
Parent Orchestrator ID: `7616ff6f-f325-4a89-9688-69392f29fe21`

CRITICAL CONSTRAINTS:
- DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.
- You own: additive `@property` accessors in `environment.py`, and `RECON.md` at workspace root.
- Existing files may ONLY receive additive changes: read-only `@property` accessors in `environment.py` (returning copies, zero effect on dynamics/step/reward). DO NOT modify physics, reward weights, termination rules, collision detection, arena size, goal radius, episode length, observation/action spaces, model architecture, or flag defaults.
- Always use headless mode (`--no-gui`). NEVER run `overnight_train.bat` or any shutdown command.
- Only ONE heavy job at a time via `.compute.lock`. Check if `.compute.lock` exists before running heavy simulations/evaluations; create `.compute.lock` before starting, and delete it immediately after completion.
- Seed protocol:
  * Reference seeds: [101, 202, 303, 404, 505]
  * Tuning seeds: 2000–2029 (30 seeds)
  * DO NOT TOUCH held-out seeds (1000–1049) under any circumstances!

TASK INSTRUCTIONS:
1. Immediately read `ORIGINAL_REQUEST.md` at `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\ORIGINAL_REQUEST.md` and `PROJECT.md` at `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\PROJECT.md`.
2. Check git status and branch. Create and switch to git branch `shr-shield` if not already on it (`git checkout -b shr-shield` or `git checkout shr-shield`).
3. Check `best_model.pt` at workspace root. Copy `best_model.pt` to `best_model_baseline.pt` (do not overwrite if already copied). NEVER overwrite `best_model_baseline.pt`.
4. Inspect the codebase (e.g. `environment.py`, `evaluate_and_visualize.py`, `train.py`, `pretrain_bc.py`, `model.py`) to investigate and document file:line evidence answering:
   - Point a: Frames/units of velocity, position, depth. What exactly is returned by the camera depth, does it include floor/walls?
   - Point b: Does the drone yaw? Is camera attached to body heading? How does vx/vy map (world vs body frame)? Quantify how often velocity direction falls outside camera FOV in baseline rollouts.
   - Point c: Measured open-loop stopping behaviour: from 3 m/s forward, command zero action; record velocity per substep/control step and stopping distance. Same for lateral. Write a small measurement script if needed to log velocity decay and stopping distance.
   - Point d: Where collisions are detected and what info is available at impact.
   - Point e: Verified answers to Trust Rules 1–6:
     1. Whether `train.py` uses `multiprocessing.shared_memory` (vs `SubprocVecEnv` with Pipes).
     2. Whether a `--bc-anchor-coef` flag exists anywhere.
     3. Note claimed SPS of 1,200–2,500 on 12 workers (A4 is profiling SPS in parallel).
     4. Address hypothesis that the shield gives "0% collisions by design".
     5. That the drone "lacks active braking": actions are velocity setpoints (x3 m/s) re-applied via `resetBaseVelocity` on every one of the 8 substeps — zero-action braking may be near-instant. Report your empirical stopping measurements from Point c.
     6. Attribute names `drone_pos`, `drone_vel`, `last_depth_map`. Confirm real names/semantics (world vs body frame, units).
   - Point f: Reproduce the 5-seed baseline on [101, 202, 303, 404, 505] using `evaluate_and_visualize.py --no-gui`. Verify whether it matches 20% success / 80% collision. Then run baseline on the 30 tuning seeds (2000–2029). Compute Wilson 95% confidence intervals for both.
5. Implement read-only `@property` accessors in `environment.py` (e.g. `drone_pos`, `drone_vel`, `drone_orientation`, `last_depth_image`, `obstacle_ids`, etc.). Ensure each returns a copy (e.g. `np.copy(...)`) and has zero side-effects.
6. Write full, authoritative report with file:line evidence, empirical tables, and answers to `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\RECON.md`.
7. Update your `progress.md` after each step.
8. When finished, write your `handoff.md` and send a message back to parent orchestrator (`7616ff6f-f325-4a89-9688-69392f29fe21`) with key findings and summary.
