## 2026-10-15T22:56:42Z
You are Worker A2_v2 (Shield Remediation Specialist) for the Stop, Hover & Re-Route (SHR) drone safety shield project.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

YOUR WORKING DIRECTORY:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a2_shield_2`

WORKSPACE ROOT:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`

OWNED FILE:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\drone_shield.py`

CRITICAL INPUT DOCUMENTS:
1. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\challenger_gate1_1\handoff.md` (Challenger 1 findings & failure trace)
2. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\stress_test_shield.py` (Challenger 1's adversarial stress test suite)
3. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\drone_shield.py`
4. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\environment.py`

THE DEFECT TO REMEDIATE:
Challenger 1's adversarial fuzzing test `stress_test_shield.py` revealed:
In `drone_shield.py:577-654` (`_apply_speed_governor`), the speed governor in NOMINAL state only caps horizontal velocities ($v_x, v_y$) against arena East/West and North/South walls. It leaves $v_z$ completely unconstrained (line 646: `governed_action[2] = np.clip(vz / 3.0, -1.0, 1.0)`).
Under 4D random action fuzzing $[-1, 1]^4$, negative vertical velocity drives the drone downward until it penetrates the floor boundary at $z = 0.150$ m (steps 115, 175, 480), tripping `out_of_bounds = True` and causing fatal collisions.

YOUR MISSION:
1. In `drone_shield.py`, update `_apply_speed_governor`:
   - Enforce vertical boundary protection and speed capping for $v_z$:
     * Floor boundary: `self.arena_z_min = 0.15` m.
     * Ceiling boundary: `self.arena_z_max = 3.5` m.
     * Calculate vertical clearance to floor:
       `d_floor = max(0.0, current_z - self.arena_z_min - self.body_radius)`
     * Calculate vertical clearance to ceiling:
       `d_ceil = max(0.0, self.arena_z_max - self.body_radius - current_z)`
     * If $v_z < 0$: cap negative velocity so $v_z \ge -\min(3.0, \sqrt{2 \cdot a_{dec} \cdot \max(d_{floor} - d_{safe}, 0)})$. If $d_{floor} \le d_{safe}$, cap downward velocity at $0.0$ m/s (or apply upward recovery velocity).
     * If $v_z > 0$: cap positive velocity so $v_z \le \min(3.0, \sqrt{2 \cdot a_{dec} \cdot \max(d_{ceil} - d_{safe}, 0)})$. If $d_{ceil} \le d_{safe}$, cap upward velocity at $0.0$ m/s.
     * Additionally, if the drone deviates significantly from nominal cruising altitude (e.g. $|current_z - target\_altitude| > 0.40$ m, where $target\_altitude = 1.5$ m), apply altitude restoration bias to keep the drone safely near cruising height.
     * Ensure `intervened = True` is set whenever $v_z$ is scaled or governed.
2. VERIFY:
   - Run `python stress_test_shield.py`. Confirm all 7 tests PASS with exit code 0 (`test_random_fuzzing_500_steps` and `test_vertical_boundary_vulnerability` must now PASS).
   - Run `python test_shield.py -v` (confirm 20/20 pass).
   - Run `python test_accessors.py` (9/9 pass) and `python test_drone_system.py` (10/10 pass).
   - Run reference seeds benchmark: `python eval_shield.py --seeds reference --shield --shield-mode oracle` (confirm 100% success, 0% collisions, standoff >= 0.45m).
3. DELIVERABLE:
   - Write handoff report in `.agents/teamwork/a2_shield_2/handoff.md`.
   - Use `send_message` to notify the orchestrator when complete.
