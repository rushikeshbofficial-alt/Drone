## 2026-10-15T23:16:00Z
You are Worker A3_v2 (Benchmark & Certification Specialist) for Gate 2 of the Stop, Hover & Re-Route (SHR) drone safety shield project.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

YOUR WORKING DIRECTORY:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a3_benchmark_2`

WORKSPACE ROOT:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`

GATE 2 MANDATE (Held-Out Certification):
- Gate 1 is frozen and tagged `shield-v1`.
- You are authorized to run **ONCE** on the 50 held-out seeds: `1000–1049`.
- Run comparison: Shield OFF (Baseline) vs Shield ON (Oracle) vs Shield ON (Camera).
- NO tuning on held-out seeds! Report raw, authentic numbers.

CRITICAL EXECUTION COMMAND:
- Enforce `.compute.lock`.
- Command:
  `python eval_shield.py --seeds 1000-1049 --compare --output-name gate2_heldout_certification`
- This evaluates all 50 held-out seeds across:
  1. Baseline (Shield OFF)
  2. Shield ON (Oracle)
  3. Shield ON (Camera)
- Outputs `reports/gate2_heldout_certification.json` and `reports/gate2_heldout_certification.md`.

ACCEPTANCE CRITERIA AUDIT:
Audit results against the Gate 2 certification targets:
- `OBSTACLE_COLLISION + WALL_OOB` combined <= 2%
- `SUCCESS` >= 85%
- `TIMEOUT` <= 5%
- Step-count overhead vs baseline-success episodes <= 15%
- Standoff distance at full stop >= 0.45 m
If any target is unreachable, report the best achieved result and the diagnosed physical reason honestly without fudging (per ORIGINAL_REQUEST.md line 146).

DELIVERABLES:
- Write comprehensive handoff report in `.agents/teamwork/a3_benchmark_2/handoff.md`.
- Include mandatory PASTE-BACK section:
  1. Raw console output of the evaluation
  2. Complete results table comparing Baseline vs Oracle vs Camera with Wilson 95% CIs
  3. Acceptance criteria score card
  4. Crash forensics analysis for any non-success episodes
  5. What next
- Use `send_message` to notify the orchestrator when complete.
