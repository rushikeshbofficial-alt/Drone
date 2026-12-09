## 2026-10-15T22:20:45Z
Worker A3 (Benchmark & Forensics Specialist) Dispatch Assignment:

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

YOUR WORKING DIRECTORY:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a3_benchmark_1`

WORKSPACE ROOT:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`

OWNED FILES & MODIFICATION BOUNDARIES:
- Exclusively own: `eval_shield.py` (NEW), and directory `reports/*`.
- Additive modification ONLY: `evaluate_and_visualize.py` (add optional `--shield` default OFF, and `--shield-mode` choices oracle/camera, default oracle). Do NOT modify existing logic, defaults, or flags.
- You may tune shield parameters in `drone_shield.py` or pass optimal parameters through `eval_shield.py`.

CRITICAL SEED PROTOCOL:
- Reference seeds: `[101, 202, 303, 404, 505]`
- Tuning seeds: `2000–2029` (30 seeds) — ALL parameter tuning and intermediate validation occurs HERE ONLY.
- HELD-OUT SEEDS: `1000–1049` (50 seeds) — STRICTLY FORBIDDEN TO TOUCH OR READ AT GATE 1. NEVER EVALUATE ON SEEDS 1000–1049 NOW.

COMPUTE LOCK REQUIREMENT:
- All simulation runs must enforce `.compute.lock`.
- Check if `.compute.lock` exists. If so, wait.
- Create `.compute.lock` containing your worker ID and PID.
- Run simulation (headless `--no-gui`).
- Remove `.compute.lock` in a `finally:` block.

CRITICAL DOCUMENTS TO READ:
1. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\ORIGINAL_REQUEST.md` (authoritative requirements §R2, §Acceptance Criteria)
2. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\PROJECT.md`
3. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\RECON.md`
4. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\drone_shield.py` (newly implemented gymnasium wrapper)
5. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\evaluate_and_visualize.py`

YOUR MISSION:
1. ADDITIVE CLI FLAGS IN `evaluate_and_visualize.py`
2. IMPLEMENT `eval_shield.py`
3. TUNE & BENCHMARK ON TUNING SEEDS (2000–2029)
4. VERIFY ON 5 REFERENCE SEEDS
5. DELIVERABLES (handoff.md with PASTE-BACK section and send_message)
