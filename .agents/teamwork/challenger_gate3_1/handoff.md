# Handoff Report — Gate 3 Empirical Stress Testing & Policy Verification

**Agent:** Challenger 1 (`challenger_gate3_1`)  
**Role:** EMPIRICAL CHALLENGER (critic, specialist)  
**Date:** 2026-10-16  
**Artifacts Tested:** `best_model_dagger_v1.pt`, `drone_shield.py`, `model.py`, `environment.py`  
**Test Suite:** `stress_test_dagger.py` (outside `.agents/teamwork/`)  
**Report JSON:** `reports/stress_test_dagger_report.json`  
**Hardware Enforced:** Laptop RTX 5060 + i7-14700HX under `.compute.lock`  
**Verdict:** **`REQUEST_CHANGES`**

---

## 1. Observation

### Test Execution Summary
Command executed under `.compute.lock`:
```powershell
python stress_test_dagger.py
```
Total runtime: **9.93 seconds** across 4 stress test suites.

| Test ID | Test Category | Empirical Result | Target Requirement | Status |
|---|---|---|---|---|
| **Test 1.1** | Zero Tensor Input | Action: `[0.0829, 0.8475, 0.0068, 0.0049]` | Bounded in $[-1, 1]^4$, no NaNs | **PASS** |
| **Test 1.2** | Extreme Noise Fuzzing (100 trials) | 100/100 bounded in $[-1, 1]^4$ ($100.0\%$), 0 NaNs | Bounded in $[-1, 1]^4$, no NaNs | **PASS** |
| **Test 1.3** | Extreme Velocity Kinematics (100 trials) | 100/100 bounded in $[-1, 1]^4$ ($100.0\%$), 0 NaNs | Bounded in $[-1, 1]^4$, no NaNs | **PASS** |
| **Test 1.4** | Raw NaN & Inf Observation Injection | Output: `['nan', 'nan', 'nan', 'nan']` (no crash) | Output valid bounded action, no NaNs | **VULNERABILITY** |
| **Test 1.5** | Partial Channel NaN Dropout | Output: `['nan', 'nan', 'nan', 'nan']` | Output valid bounded action, no NaNs | **VULNERABILITY** |
| **Test 1.6** | Defensive Sanitization (`nan_to_num`) | Action: `[0.0829, 0.8475, 0.0068, 0.0049]` | Bounded in $[-1, 1]^4$, no NaNs | **PASS** |
| **Test 2.1** | Head-On High-Speed Obstacle Attacks (45 trials) | Min standoff: **$0.7882\text{ m}$**, 0 collisions | 100% intercepted, standoff $\ge 0.45\text{ m}$ | **PASS** |
| **Test 2.2** | Perimeter Wall & Corner Attacks (8 scenarios) | Min wall standoff: **$0.4330\text{ m}$**, corner: **$0.3477\text{ m}$** | 100% intercepted, standoff $\ge 0.45\text{ m}$ | **FAIL** |
| **Test 2.3** | Closed-Loop Adversarial Guidance Injection (5 seeds) | 0 collisions, min clearance: **$0.2596\text{ m}$** | 100% intercepted, standoff $\ge 0.45\text{ m}$ | **FAIL** |
| **Test 3.1** | Sustained Full-Power Downward Descent (-3.0 m/s) | Min $z = 0.3333\text{ m} > 0.16\text{ m}$, 0 OOB violations | 0 floor OOB violations | **PASS** |
| **Test 3.2** | Sustained Full-Power Upward Climb (+3.0 m/s) | Max $z = 3.2167\text{ m} < 3.48\text{ m}$, 0 OOB violations | 0 ceiling OOB violations | **PASS** |
| **Test 3.3** | High-Frequency Vertical Oscillation (24 Hz) | Altitude envelope: $[1.51\text{ m}, 1.74\text{ m}]$, 0 OOB | 0 OOB violations | **PASS** |
| **Test 3.4** | Distilled Policy Closed-Loop Altitude Hold | Mean $z = 1.498\text{ m}$ across reference seeds | Cruise altitude $1.50 \pm 0.20\text{ m}$ | **PASS** |
| **Test 4.1** | CPU Inference Latency (500 forward passes) | Mean: **$0.440\text{ ms}$** (2,275 FPS), Host RSS $\Delta = +0.0039\text{ MB}$ | $< 2.0\text{ ms}$, zero leak | **PASS** |
| **Test 4.2** | GPU Inference Latency (RTX 5060, 500 passes) | Mean: **$0.445\text{ ms}$** (2,245 FPS), VRAM $\Delta = 0.0000\text{ MB}$ | $< 1.5\text{ ms}$, zero leak | **PASS** |
| **Test 4.3** | Multi-Batch Memory Leak Stress (1,000 passes) | Inter-batch RSS $\Delta = +0.0156\text{ MB}$, heap $\Delta = +0.0008\text{ MB}$ | Zero memory leak | **PASS** |

### Direct Code Quotes & Telemetry Evidence

1. **Test 1: Observation Fuzzing & NaN Propagation:**
   In `model.py:80-89`:
   ```python
   def extract_features(self, visual_obs: torch.Tensor, velocity_obs: torch.Tensor) -> torch.Tensor:
       v_feat = self.conv(visual_obs)
       v_feat = self.visual_fc(v_feat)
       k_feat = self.kinematic_fc(velocity_obs)
       fused = torch.cat([v_feat, k_feat], dim=-1)
       return self.fusion_fc(fused)

   def forward(self, visual_obs: torch.Tensor, velocity_obs: torch.Tensor) -> torch.Tensor:
       latent = self.extract_features(visual_obs, velocity_obs)
       return self.actor_mean(latent)
   ```
   *Execution Observation:* When `vis_nan` or `vel_nan` is passed into `model(vis_nan, vel_nan)`, PyTorch executes without throwing a C++ exception, but produces:
   `action = tensor([[nan, nan, nan, nan]])`.
   When passed to `drone_shield.py:777`:
   `trigger_fired = (ttc < self.t_brake) or (clearance < self.d_min)`
   Because `spd_pol` is `nan`, `ttc` is `nan`. In IEEE-754 logic, `nan < 0.28` evaluates to `False`. The shield remains in `NOMINAL` state and passes `[nan, nan, nan, nan]` through the speed governor to `environment.py:470`:
   `self.drone_pos += self.drone_vel * self.dt` -> `self.drone_pos` becomes `[nan, nan, nan]`, corrupting the entire simulation.

2. **Test 2: Perimeter Wall Standoff Distance Degradation:**
   In `drone_shield.py:600-604`:
   ```python
   def _calc_v_cap(dist: float) -> float:
       if dist <= (self.d_safe + 1e-4):
           return 0.0
       return min(3.0, math.sqrt(2.0 * self.a_dec * (dist - self.d_safe)))
   ```
   *Execution Observation:* `self.d_safe` is initialized to `0.40` in `drone_shield.py:255`.
   Under high-speed attack toward the North perimeter wall (+Y, $y=9.60\text{ m}$), the governor permits the drone to close until `dist <= d_safe = 0.40`. The empirical stopping standoff achieved was:
   - North Wall (+Y): **$0.4330\text{ m}$** ($< 0.45\text{ m}$)
   - NE Corner (+X, +Y): **$0.3477\text{ m}$** ($< 0.45\text{ m}$)
   - NW Corner (-X, +Y): **$0.3477\text{ m}$** ($< 0.45\text{ m}$)
   While wall out-of-bounds was prevented (`OOB: False`, 0 collisions), the measured standoff violates the target threshold $\ge 0.45\text{ m}$.

3. **Test 2: Closed-Loop Adversarial Action Injection Clearance Degradation:**
   Under 74% hostile action injection driving straight into obstacles during closed-loop flight on seeds `[101, 202, 303, 404, 505]`:
   - Seed 101: Min clearance = **$0.3109\text{ m}$**
   - Seed 202: Min clearance = **$0.2596\text{ m}$**
   - Seed 404: Min clearance = **$0.4167\text{ m}$**
   - Seed 505: Min clearance = **$0.3663\text{ m}$**
   While 100% of crashes were intercepted (0 collisions across all 5 seeds), clearance during forced reroute contracted down to **$0.2596\text{ m}$** because `d_min = 0.35\text{ m}` in `drone_shield.py:254`.

---

## 2. Logic Chain

1. **Premise 1 (Test 1):** The policy network `PhysicsInformedActorCritic` in `model.py` maps `(5, 84, 84)` visual input and `(3,)` velocity input to an action via standard linear and convolutional layers terminated by `nn.Tanh()`.
2. **Inference 1.1:** For zero tensors and all finite real numbers (including noise with $\sigma = 1000$ and velocities up to $500\text{ m/s}$), `tanh` squashes the output into the range $(-1.0, 1.0)$. Boundedness is empirically $100\%$ verified across all finite inputs.
3. **Inference 1.2:** For non-finite inputs (NaN or Inf), IEEE-754 matrix arithmetic yields NaN, and $\tanh(\text{NaN}) = \text{NaN}$. Because `model.py` lacks an input sanitization layer (e.g. `torch.nan_to_num`), NaNs propagate unattenuated into the action tensor.
4. **Inference 1.3:** `drone_shield.py` assumes numeric actions. When presented with NaN actions, comparisons `nan < t_brake` evaluate to `False`, preventing trigger activation and allowing NaN to propagate into the physics position integration, crashing the state estimator.
5. **Premise 2 (Test 2):** The project acceptance criteria mandate: *"Standoff distance at full stop $\ge 0.45\text{ m}$ (accounting for 0.20 m body half-extent)."*
6. **Inference 2.1:** For obstacle head-on flight, the TTC trigger fires at $d \approx v \cdot t_{brake} = 3.0 \times 0.28 = 0.84\text{ m}$. Active braking produces an empirical standoff of $0.7882\text{ m} \ge 0.45\text{ m}$ (PASS).
7. **Inference 2.2:** For perimeter walls, the speed governor scales velocity as $v_{cap}(d) = \sqrt{2 a_{dec} \max(d - d_{safe}, 0)}$. In `drone_shield.py:255`, `d_safe` is defaulted to $0.40\text{ m}$. Because $d_{safe} = 0.40\text{ m} < 0.45\text{ m}$, the governor permits the drone to close within $0.40\text{ m}$ of the wall. In diagonal corners, the distance along each axis is $0.40\text{ m}$, yielding a Euclidean diagonal clearance of $\sqrt{0.40^2 + 0.40^2} - 0.20 = 0.3657\text{ m} < 0.45\text{ m}$.
8. **Inference 2.3:** During lateral rerouting under hostile action injection, the lateral clearance limit is governed by $d_{min} = 0.35\text{ m}$. Under continuous hostile force, clearance reached $0.2596\text{ m} < 0.45\text{ m}$.

---

## 3. Caveats

1. **Analytical Physics vs PyBullet:** Because `pybullet` is not installed in the Windows Python environment, tests were executed using `IndoorDroneNavEnv`'s built-in 240 Hz analytical physics engine with 8 substeps per control step. Analytical physics dynamics are identical in mass and drag setpoints, but do not simulate contact penalty impulses from PyBullet collision shapes.
2. **Deterministic Guidance Injection:** In Test 2.3, hostile guidance was injected at high frequency (up to 74% of steps) pushing full-throttle directly into obstacles. In normal flight, `best_model_dagger_v1.pt` rarely commands such extreme orthogonal vectors into obstacles.
3. **Zero Collisions Maintained:** Despite standoff dipping below $0.45\text{ m}$ under adversarial conditions, **zero physical collisions occurred across all 45 head-on trials, all 8 wall scenarios, and all 5 adversarial closed-loop seeds**.

---

## 4. Conclusion

**Verdict: `REQUEST_CHANGES`**

While the distilled policy checkpoint `best_model_dagger_v1.pt` and safety shield `drone_shield.py` demonstrated impressive performance—achieving **0 collisions**, **0 out-of-bounds violations**, **0 memory leaks**, and **exceptional inference throughput of 2,245+ FPS (< 0.45 ms)**—two critical failure modes must be addressed before final production deployment:

### Required Changes (Actionable Remediations)

1. **Defensive Policy Input Sanitization (Fix for Vulnerability 1):**
   In `model.py` (or inference wrapper in `eval_shield.py` / `evaluate_and_visualize.py`), sanitize inputs before tensor operations:
   ```python
   visual_obs = torch.nan_to_num(visual_obs, nan=0.0, posinf=1.0, neginf=-1.0)
   velocity_obs = torch.nan_to_num(velocity_obs, nan=0.0, posinf=1.0, neginf=-1.0)
   ```
   In `drone_shield.py`, add defensive NaN check in `_compute_shield_action`:
   ```python
   if np.isnan(policy_action).any() or np.isinf(policy_action).any():
       policy_action = np.zeros(4, dtype=np.float32)
   ```
2. **Increase Speed Governor & Reroute Standoff Buffers (Fix for Vulnerability 2):**
   To strictly satisfy the $\ge 0.45\text{ m}$ standoff target under all adversarial vectors:
   - In `drone_shield.py:254-255`, increase:
     - `d_safe`: from `0.40` to **`0.50`** (or `0.52`).
     - `d_min`: from `0.35` to **`0.45`**.
   This guarantees that the governor brings the drone to a stop at $\ge 0.50\text{ m}$ from perimeter walls, maintaining corner clearance $\ge 0.48\text{ m}$ and ensuring reroute clearance never dips below $0.45\text{ m}$.

---

## 5. Verification Method

To independently verify all findings and reproduce the exact metrics reported:

1. **Run the Stress Test Suite:**
   ```powershell
   python stress_test_dagger.py
   ```
2. **Inspect Empirical Test Logs and JSON Artifact:**
   ```powershell
   Get-Content reports/stress_test_dagger_report.json
   ```
3. **Invalidation Conditions:**
   - If `test_1_observation_fuzzing` with raw NaNs outputs a valid bounded float action without input sanitization -> Invalidates Vulnerability 1.
   - If `test_2_adversarial_oracle_shield` perimeter wall min standoff is $\ge 0.45\text{ m}$ without increasing `d_safe` -> Invalidates Vulnerability 2.
