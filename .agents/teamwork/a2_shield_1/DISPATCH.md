## 2026-10-15T22:04:13Z
You are Worker A2 (Shield Specialist) for the Stop, Hover & Re-Route (SHR) drone safety shield project.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

YOUR WORKING DIRECTORY:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\a2_shield_1`

WORKSPACE ROOT:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone`

OWNED FILE:
`c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\drone_shield.py`
You exclusively own `drone_shield.py`. Do NOT edit other source files.

CRITICAL DOCUMENTS TO READ FIRST:
1. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\.agents\teamwork\ORIGINAL_REQUEST.md` (authoritative user requirements)
2. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\PROJECT.md` (architecture, interfaces, code layout)
3. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\RECON.md` (authoritative Gate 0 physics characterization: 0.000m active braking, 31.7% FOV blindspots, world-frame kinematics, floor exclusion)
4. `c:\Users\Rushikesh\Desktop\Cool Ass Projects\Drone\environment.py` (accessors and environment dynamics)

YOUR MISSION:
Implement `drone_shield.py` containing `StopAndRerouteShield(gymnasium.Wrapper)`:
1. WRAPPER CONTRACT:
   - Inherits from `gymnasium.Wrapper`.
   - `__init__(self, env, sensor_mode="oracle", enabled=True, t_brake=0.35, d_min=0.35, d_safe=0.50, a_dec=3.0, v_reroute=1.2, max_reroute_steps=40, ...)`
   - Pass-through toggle: when `enabled=False`, behaves as a pure pass-through wrapper (passing action unchanged to `env.step()`, populating `info` with `intervened=False, shield_state="DISABLED"`).
   - Never alters observations, reward values, or termination conditions.
   - Populates `info` dictionary with telemetry: `shield_state`, `policy_action`, `executed_action`, `intervened` (bool), `ttc` (float), `clearance` (float), `standoff_distance` (float), `stop_latency` (int).

2. SENSING (Dual-Mode):
   - `"oracle"`:
     * Privileged geometric query: computes clearance along velocity vector $\vec{v}$ (and cone $\pm 30^\circ$) to obstacles and arena perimeter walls ($X \in [-4.6, 4.6], Y \in [-9.6, 9.6]$). If $\|\vec{v}\| < 0.1$, use goal direction or heading.
     * Computes lateral clearance (left $+90^\circ$ and right $-90^\circ$ relative to forward/velocity).
     * Computes time-to-contact: $ttc = clearance / \max(closing\_speed, 1e-4)$.
   - `"camera"`:
     * Reads `self.env.last_depth_image` (84x84 float32, meters).
     * Horizon filtering: inspects central ROI (e.g. rows 20..55, cols 20..64), explicitly ignoring floor reflections (lower 30% of frame, $z < 0.45m$) and ceiling (top 15%).
     * Computes left vs right sector depths for reroute direction selection.
     * Computes forward clearance and $ttc$.

3. TTC TRIGGER & SPEED GOVERNOR:
   - Trigger: fires if $(ttc < t_{brake}) \text{ OR } (clearance < d_{min})$.
   - Speed Governor: In NOMINAL state, smoothly scales commanded speed if approaching obstacles or arena walls:
     $v_{cap}(d) = \min(3.0, \sqrt{2 \cdot a_{dec} \cdot \max(d - d_{safe}, 0)})$.
     Also scales lateral velocity if approaching lateral perimeter walls.
     Smoothly scales the policy action vector so $\|v_{cmd}\| \le v_{cap}(d)$.

4. FINITE STATE MACHINE (FSM):
   - `NOMINAL`: Policy has control (governor active). If trigger fires, transitions to `BRAKE`.
   - `BRAKE`: Active instantaneous stop: command zero action `[0.0, 0.0, 0.0, 0.0]` (holding altitude $z \approx 1.5m$). Per RECON.md, stopping displacement is 0.000m. Transition to `SCAN` once stopped ($\|\vec{v}\| < 0.08m/s$).
   - `SCAN`: Evaluates Left vs Right clearance (oracle or camera). Penalizes side closer to arena boundaries or obstacles. Biased toward goal vector $(goal - pos)$. Picks optimal lateral direction. Transitions to `REROUTE`.
   - `REROUTE`: Closed-loop lateral flight. Commands lateral velocity in chosen direction (e.g. $v_x = \pm v_{reroute}$ where $v_{reroute} \le 1.5 m/s$, with altitude hold at 1.5m and gentle forward bias if safe). Monitors clearance toward goal. When forward clearance toward goal exceeds $d_{safe}$, transitions back to `NOMINAL`.
   - Anti-Deadlock / Fallback:
     * Hysteresis / cooldown steps before re-triggering.
     * Max reroute attempts: if blocked repeatedly or corner-trapped, execute fallback (retreat slightly, then try opposite side).

5. TESTING & VERIFICATION:
   - Create a thorough unit & integration test file `test_shield.py` (outside `.agents/teamwork/`).
   - Run tests using `python test_shield.py` to verify:
     * Wrapper mechanics & interface conformance
     * Enabled=False pass-through bit-exact equivalence
     * Oracle & camera sensing clearance & TTC calculations
     * Speed governor action scaling
     * FSM state transitions & anti-deadlock fallback
   - Verify all tests pass with exit code 0.

6. DELIVERABLE:
   - Write comprehensive report to `.agents/teamwork/a2_shield_1/handoff.md`.
   - Use `send_message` to notify the orchestrator when complete with summary and test results.
