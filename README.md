<div align="center">

# 🛸 Autonomous Indoor Drone Navigation & SHR Safety Shield

**Monocular Vision (`84×84 RGB + Optical Flow`) · Physics-Informed PPO & BC · Real-Time Captum XAI · Stop, Hover & Re-Route (`SHR v2`)**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch 2.0+](https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Gymnasium 0.29+](https://img.shields.io/badge/Gymnasium-0.29%2B-008080?style=for-the-badge)](https://gymnasium.farama.org/)
[![CUDA 12.8 sm_120](https://img.shields.io/badge/CUDA-12.8%20%7C%20sm__120-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://developer.nvidia.com/cuda-zone)
[![Captum XAI](https://img.shields.io/badge/XAI-Captum-6B4FBB?style=for-the-badge)](https://captum.ai/)
[![Held-Out Collisions](https://img.shields.io/badge/Held--Out%20Collisions-0.0%25%20(0%2F50)-2EA44F?style=for-the-badge)](#benchmarks)
[![Held-Out Success](https://img.shields.io/badge/Held--Out%20Success-100.0%25%20(50%2F50)-2EA44F?style=for-the-badge)](#benchmarks)

[Overview](#overview) · [Tactical Console](#console) · [Architecture](#architecture) · [Shield v1 → v2](#shr-shield) · [Benchmarks](#benchmarks) · [Quick Start](#quick-start) · [Math](#math) · [Reports & Docs](#repository)

</div>

---

An end-to-end autonomous robotics research stack for indoor UAV navigation across cluttered 3D arenas (`10m × 20m` corridor with cylindrical and box obstacles). It unifies **240 Hz PyBullet / vectorized 3D raycasting simulation**, **5-channel RGB + Farneback Dense Optical Flow perception**, a **Physics-Informed Actor-Critic PPO/BC policy**, **real-time Captum XAI threat attribution**, and the **Stop, Hover & Re-Route (`SHR v2`) deterministic safety shield**.

---

<a id="overview"></a>

## 📊 Impact at a Glance

An unshielded PPO+BC policy (`best_model_baseline.pt`) achieves fast point-to-point flight when corridors are open, but **crashes in 72%–80% of unseen obstacle layouts** by skimming obstacles at `2.3–3.4 m/s` or drifting sideways out of its camera cone. Adding the **Tier 1 SHR Safety Shield (`shield-v2`)** eliminates collisions without altering environment physics, rewards, or observation spaces:

| Metric | Unshielded Baseline (`Shield OFF`) | SHR Shield v1 (`Oracle`) | SHR Shield v2 (`Oracle, Privileged`) |
|---|:---:|:---:|:---:|
| **Reference Seeds** (`[101, 202, 303, 404, 505]`) | `20.0%` Success · `80.0%` Collision | `100.0%` Success · `0.0%` Collision | `100.0%` Success · `0.0%` Collision |
| **Held-Out Seeds** (`5000–5049`, 50 episodes) | `28.0%` Success · `72.0%` Collision | `86.0%` Success · `14.0%` Timeout | **`100.0%` Success · `0.0%` Collision · `0.0%` Timeout** |
| **Mean Standoff Distance at Full Stop** | N/A (no braking) | `1.99 m` | **`1.84 m`** *(Target $\ge 0.45\text{ m}$)* |
| **Training Pipeline Throughput** (`12` workers) | `1,550.7 Rollout SPS` (`1,253.8 Train SPS`) | Zero-copy `SharedMemory` IPC | BF16 AMP PPO Updates |

### Key Empirical Discoveries

1. **Instantaneous Active Braking (`0.000 m` stopping displacement):** Because [`environment.py`](environment.py) enforces velocity setpoints via `resetBaseVelocity` on every physics substep at `240 Hz`, commanding zero horizontal velocity from full `3.0 m/s` cruise halts the drone on substep `0` with `0.000 m` displacement.
2. **The `31.7%` Camera Blindspot:** Policy actions command **world-frame velocities** $(v_x, v_y)$ independently of body yaw $\psi$. During lateral obstacle dodges, the flight trajectory diverges $>32.5^\circ$ outside the front $65^\circ$ monocular camera FOV in **`31.7%` of all steps** (up to `38.4%` in Seed `202`), making pure camera-only shielding structurally blind (`46%–56%` collisions) and motivating omnidirectional geometric sensing.
3. **Why Heuristic Escapes Hit a Ceiling:** On the `15` layouts where `SHR v1` timed out (`seeds 4000–4059`), pure BFS confirmed `100%` had physically traversable paths. Combining anti-amnesia history tracking, forward-creep cornering, guided obstacle bypass, goal-proximity homing, and 2D inflated-grid A\* escalation raised resolution from **`13.3%` (`2/15`) → `100.0%` (`15/15`)**.

---

<a id="console"></a>

## 🖥️ Tactical C2 Navigation Console

<div align="center">

![Tactical C2 Navigation Console](tactical_c2_console.png)

*Live 6-panel HUD rendered by [`tactical_renderer.py`](tactical_renderer.py) & [`evaluate_and_visualize.py`](evaluate_and_visualize.py) on GPU (`RTX 5060`)*

</div>

| Panel | Function |
|---|---|
| **`CAM-01 // FORWARD EO`** | 1st-person perspective feed with live altitude, airspeed, heading, goal range, and obstacle clearance telemetry |
| **`CAM-02 // TACTICAL CHASE`** | 3rd-person chase camera tracking quadrotor attitude and dynamic obstacle geometry |
| **`MAP-01 // TACTICAL OVERVIEW`** | `1:1` metric `10m × 20m` arena map displaying drone pose, cylinders, cuboids, and objective sphere |
| **`SENSOR FUSION // UAV-01`** | Synchronized `84×84` depth map, dense Farneback optical flow + $\tau^{-1}$, and world velocity vector gauge |
| **`AI DECISION // WHY THIS ACTION?`** | Live 4D continuous action bars alongside Captum **Threat Attention XAI** heatmap and **Spatial IoU Fidelity** |
| **`MISSION TELEMETRY & LOG`** | Episode step counter, cumulative reward, min clearance, and timestamped mission event log |

---

<a id="architecture"></a>

## 🏗️ System Architecture

The system enforces **strict separation of concerns** between neural navigation, deterministic safety guarding, and simulation physics:

```mermaid
flowchart LR
    ENV["3D Indoor Environment - 240 Hz Physics / 24 Hz Control"] -->|"Visual 5x84x84 RGB+Flow & World Vel"| POL["PhysicsInformedActorCritic - NatureCNN + Kinematic MLP"]
    ENV -->|"Depth Map & Obstacle Geometry"| SHD["Tier 1: StopAndRerouteShield - Governor + SHR v2 FSM"]
    POL -->|"Proposed 4D Action"| SHD
    SHD -->|"Safe Governed or Escalated Action"| ENV
    POL -.->|"Captum Saliency / IG"| XAI["Tactical C2 Console + Spatial IoU Audit"]
    SHD -.->|"Interventions & State Labels"| DAG["Tier 2: DAgger Distillation"]
```

### Dual-Input Policy Network ([`model.py`](model.py))

- **Visual Branch:** NatureCNN (`Conv2d(5→32→64→64)` + `Linear(3136→512)`) processing `3` RGB channels + `2` optical flow channels $(u, v)$.
- **Kinematic Branch:** MLP (`Linear(3→64)`) encoding world-frame linear velocity $(v_x, v_y, v_z)$.
- **Latent Fusion & Heads:** Concatenated `576-d` representation → `256-d` fusion layer → `Tanh` continuous 4D Actor $(\bar{v}_x, \bar{v}_y, \bar{v}_z, \dot{\psi}) \in [-1, 1]^4$ + scalar Critic $V(s)$, with a pure NumPy fallback engine for restricted Windows environments.

---

<a id="shr-shield"></a>

## 🛡️ Stop, Hover & Re-Route (SHR) Safety Shield

Implemented in [`drone_shield.py`](drone_shield.py) as a drop-in `gymnasium.Wrapper` (`StopAndRerouteShield`), the shield intercepts unsafe policy commands without modifying `environment.py` physics, reward terms, or termination conditions.

```mermaid
stateDiagram-v2
    [*] --> NOMINAL
    NOMINAL --> BRAKE : "TTC < 0.28s or clearance < 0.45m"
    BRAKE --> SCAN : "0.000m stop (speed < 0.08 m/s)"
    SCAN --> REROUTE : "Argmax L/R (clearance + goal - wall - history)"
    REROUTE --> NOMINAL : "Guided bypass cleared obstacle edge"
    REROUTE --> RETREAT : "Blocked or max reroute steps (40)"
    RETREAT --> SCAN : "Reverse complete (up to 8 steps)"
    SCAN --> PLANNER : "Deadlock escalation (attempts >= 2)"
    REROUTE --> PLANNER : "Wall pinch / repeated blockage"
    PLANNER --> NOMINAL : "2D A* escaped deadlock (+2.0m progress)"
```

### Evolution from SHR v1 → SHR v2 (`shield_version="v2"`)

Forensic auditing of the `15` timeouts encountered by `SHR v1` across `seeds 4000–4059` revealed **zero** physically blocked arenas (`15/15` passed 2D BFS traversability) and three software limit cycles: **Amnesia & Ping-Pong (`53.3%`)**, **Forward Velocity Lock `vy = 0` (`33.3%`)**, and **Wall-Pinch Traps (`13.3%`)**.

| Remediation Switch | Targeted Root Cause | Mechanism in `StopAndRerouteShield` |
|---|---|---|
| **`anti_amnesia`** | Ping-pong re-triggering (`8/15`) | Preserves `deadlock_attempts` across brief clearance spikes until `+1.5 m` real forward progress |
| **`forward_creep`** | Pure lateral stagnation (`5/15`) | Replaces zeroed forward locks with smooth `vy >= 0.35 m/s` forward-tangential cornering |
| **`guided_bypass`** | Immediate policy turn-back | Holds `REROUTE` until drone passes the obstacle's far boundary (`y_drone >= y_obs_far + 0.30 m`) |
| **`goal_proximity`** | Near-goal hover stalls | Within `1.6 m` of goal, suppresses retreat and smoothly homes into the `0.8 m` terminal sphere |
| **`oracle_planner`** *(Privileged)* | Concave / wall-pinch traps (`2/15`) | Escalates on `deadlock_attempts >= 2` to a `0.15 m`-grid 2D A\* planner over inflated obstacle footprints |

---

<a id="benchmarks"></a>

## 🧪 Certified Benchmarks & Empirical Findings

All rates include exact binomial counts and **Wilson 95% Confidence Intervals**.

### 1. Final Held-Out Certification (`Seeds 5000–5049`, 50 Unseen Episodes — Tag `shield-v2`)

| Metric | Baseline Policy (`OFF`) | SHR v1 (`Oracle`) | SHR v2 (`Oracle, Privileged`) | SHR v2 (`Camera, Report-Only`) | Target | Status |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Success Rate** | `28.0%` `[17.5, 41.7]` (`14/50`) | `86.0%` `[73.8, 93.0]` (`43/50`) | **`100.0%`** `[92.9, 100.0]` (`50/50`) | `52.0%` `[38.5, 65.2]` (`26/50`) | $\ge 85.0\%$ | ✅ **PASS** |
| **Total Collisions** | `72.0%` `[58.3, 82.5]` (`36/50`) | `0.0%` `[0.0, 7.1]` (`0/50`) | **`0.0%`** `[0.0, 7.1]` (`0/50`) | `46.0%` `[33.0, 59.6]` (`23/50`) | $\le 2.0\%$ | ✅ **PASS** |
| **Wall OOB Collisions** | `0.0%` (`0/50`) | `0.0%` (`0/50`) | **`0.0%`** (`0/50`) | `0.0%` (`0/50`) | $0$ | ✅ **PASS** |
| **Timeout Rate** | `0.0%` `[0.0, 7.1]` (`0/50`) | `14.0%` `[7.0, 26.2]` (`7/50`) | **`0.0%`** `[0.0, 7.1]` (`0/50`) | `2.0%` `[0.4, 10.5]` (`1/50`) | $\le 5.0\%$ | ✅ **PASS** |
| **Standoff at Stop** | N/A | `1.99 m` | **`1.84 m`** | `0.57 m` | $\ge 0.45\text{ m}$ | ✅ **PASS** |
| **Step Overhead** *(vs Baseline Succ, n=14)* | Reference (`151.8 steps`) | `+57.77%` (`241.9 steps`) | `+45.79%` (`221.8 steps`) | `+51.72%` (`230.3 steps`) | $\le +15.0\%$ | ⚠️ **MISSED** |
| *Step Overhead vs SHR v1* | — | Reference (`245.8 steps`) | **`-3.46%`** (`233.6 steps`) | — | *Info* | ⚡ **3.5% Faster** |

> [!IMPORTANT]
> **Transparent Audit — Step Overhead (`+45.79%` vs `<= +15.0%` Target):**
> The baseline policy survives its `14/50` successful runs only by flying unregulated at `~3.0 m/s` and skimming obstacles at `0.13 m` mean clearance. In a controlled **obstacle-free corridor test**, simply running the `v_cap` speed governor adds `+5.56%` (`v1`) to `+12.96%` (`v2`) steps; on baseline-successful cluttered runs with **zero avoidance detours** (Seeds `5006, 5015, 5045`), speed throttling alone adds `+23.9%` to `+26.6%`. Eliminating `72%` crashes and ensuring `0.55 m` clearance inherently trades extra detour distance against raw reckless speed. Meanwhile, `SHR v2` runs **3.46% faster than `SHR v1`** while eliminating every timeout.

> [!NOTE]
> **Tier 2 DAgger Distillation Honesty (`shield_dagger.py` → `best_model_dagger_v1.pt`):**
> `4` full DAgger rounds (`seeds 3000–3119`) aggregated `11,971` balanced recovery + expert transitions into `bc_demos_dagger_v1.npz` (`631 MB`). Under **unshielded flight**, the reactive feedforward CNN lacks global position and suffers from the `31.7%` camera blindspot, causing candidate policies to hit perimeter walls at `>= 60.0%` collision rate on tuning seeds (`2000–2029`). The automated validation gate rejected candidate degradation and preserved the verified baseline weights as `best_model_dagger_v1.pt` — empirically proving that **omnidirectional Tier 1 shielding (or 360° LiDAR/ToF hardware + recurrent memory)** is required for zero-collision guarantees.

<details>
<summary><strong>📈 Click to expand: Ablation Study on 15 Former v1 Timeouts & Performance Profiling Breakdown</strong></summary>

### Per-Fix Ablation on the 15 Former v1 Timeouts (`Seeds 4000–4059`)

| Configuration | Remediations Enabled | Timeouts Resolved | Timeouts Remaining | A\* Planner Calls |
|---|---|:---:|:---:|:---:|
| **SHR v1 Baseline** | None | `0 / 15` (`0.0%`) | `15 / 15` | `0 / 15` |
| **Alone: `anti_amnesia`** | History retention only | `1 / 15` (`6.7%`) | `14 / 15` | `0 / 15` |
| **Alone: `forward_creep`** | Remove `vy = 0` locks | `2 / 15` (`13.3%`) | `13 / 15` | `0 / 15` |
| **Alone: `guided_bypass`** | Far-edge clearance hold | `1 / 15` (`6.7%`) | `14 / 15` | `0 / 15` |
| **Alone: `goal_proximity`** | `<1.6m` direct homing | `0 / 15` (`0.0%`) | `15 / 15` | `0 / 15` |
| **Alone: `oracle_planner`** | 2D A\* escalation only | `14 / 15` (`93.3%`) | `1 / 15` | `14 / 15` |
| **Full SHR v2 Stack** | **All 5 Remediations** | **`15 / 15` (`100.0%`)** | **`0 / 15` (`0.0%`)** | `15 / 15` |

### Training Throughput & Per-Step Profiling (`i7-14700HX` + `RTX 5060`)

| Step Component | Mean Latency | Share |
|---|---:|---:|
| Vectorized 3D Camera Raycasting (`84×84`) | `0.7835 ms` | `44.44%` |
| Farneback Dense Optical Flow (`cv2`) | `0.6272 ms` | `35.58%` |
| Step Remainder (Collisions & Rewards) | `0.1264 ms` | `7.17%` |
| Physics Stepping (`240 Hz` substeps) | `0.1170 ms` | `6.64%` |
| Obs Assembly + Divergence $\tau^{-1}$ + Grayscale | `0.1077 ms` | `6.11%` |
| **Total Instrumented Step Cycle** | **`1.7630 ms`** | **`100.0%`** |

| Workers ($N$) | Rollout SPS | Training SPS *(10 epochs, batch 1024)* | Scaling Efficiency |
|:---:|:---:|:---:|:---:|
| `1` | `221.3 SPS` | `206.0 SPS` | `100.0%` |
| `2` | `419.2 SPS` | `395.6 SPS` | `94.7%` |
| `4` | `809.2 SPS` | `724.0 SPS` | `91.4%` |
| `8` | `1,221.6 SPS` | `1,041.3 SPS` | `69.0%` |
| **`12`** | **`1,550.7 SPS`** | **`1,253.8 SPS`** | `58.4%` |

*(Full data in [`PERF.md`](PERF.md) and [`GATE3_SHIELD_V2_CERTIFICATION.md`](GATE3_SHIELD_V2_CERTIFICATION.md).)*

</details>

---

<a id="quick-start"></a>

## 🚀 Quick Start

### 1. Prerequisites & Installation

Requires **Python 3.10+** on Windows 10/11 (or Linux headless). Install dependencies:

```powershell
pip install -r requirements.txt
```

> [!TIP]
> **NVIDIA RTX 50-Series (Blackwell `sm_120`) Users:** Install PyTorch Nightly with CUDA 12.8 support for full hardware acceleration:
> ```powershell
> pip install --pre torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cu128
> ```

> [!NOTE]
> **PyBullet Runtime Fallback:** When `pybullet` C++ bindings are unavailable (e.g., Python 3.12 on Windows without MSVC Build Tools), [`environment.py`](environment.py) automatically engages its built-in vectorized 3D perspective raycaster and substep kinematics engine with identical action/observation semantics.

### 2. Interactive Windows Launcher ([`run_project.bat`](run_project.bat))

Run `.\run_project.bat` to open the 14-option (`[0–13]`) launcher covering training, evaluation, testing, ablation, and profiling:

| Option | Action | Underlying Command |
|:---:|---|---|
| **`[0]`** | Expert BC Pretraining (~5 min) | `pretrain_bc.py --n-demo-envs 300 --target-demo-steps 80000 --bc-epochs 60` |
| **`[1]`** | PPO Fine-Tuning + Live Dashboard | `train.py --total-timesteps 500000 --n-envs 12 --n-steps 512 --batch-size 1024 --update-epochs 10 --dashboard` |
| **`[2]`** | Evaluate Baseline (Training Seeds, GUI) | `evaluate_and_visualize.py --checkpoint best_model.pt --eval-mode training --gui` |
| **`[3]`** | Launch TensorBoard (`:6006`) | `python -m tensorboard.main --logdir runs` |
| **`[4]`** | Quick Headless Smoke Test | `evaluate_and_visualize.py --checkpoint best_model.pt --max-steps 500 --headless` |
| **`[5]`** | Overnight 4M-Step Training ⚠️ | Calls [`overnight_train.bat`](overnight_train.bat) *(triggers `shutdown /s /f /t 60` after completion; requires typing `SHUTDOWN`)* |
| **`[7]`** | **SHR Shield v2 Live GUI Demo** | `evaluate_and_visualize.py --checkpoint best_model_baseline.pt --eval-mode unseen --gui --shield --shield-mode oracle --shield-version v2` |
| **`[8]`** | Unshielded Baseline Live GUI | `evaluate_and_visualize.py --checkpoint best_model_baseline.pt --eval-mode unseen --gui` |
| **`[9]`** | **SHR v2 Reference A/B Benchmark** | `eval_shield.py --checkpoint best_model_baseline.pt --seeds reference --compare --shield-version v2` |
| **`[10]`** | SHR Unit & Adversarial Stress Suites | Runs `test_shield.py`, `stress_test_shield.py`, and `stress_test_dagger.py` |
| **`[11]`** | System Regression Suites | Runs `test_drone_system.py` and `test_accessors.py` |
| **`[12]`** | SHR v2 Timeout Ablation Study | `run_gate3_ablation.py` (15 former v1 timeout layouts) |
| **`[13]`** | Performance Profiling Suite | `profile_perf.py` (`--mode micro \| gpu \| all`) |

### 3. Essential CLI Commands

```powershell
# 1. Watch SHR Shield v2 live in the Tactical C2 GUI on unseen reference layouts:
python evaluate_and_visualize.py --checkpoint best_model_baseline.pt --eval-mode unseen --gui --shield --shield-mode oracle --shield-version v2

# 2. Reproduce the 50-episode Held-Out Certification (Seeds 5000-5049):
python eval_shield.py --checkpoint best_model_baseline.pt --seeds 5000-5049 --compare --shield-version v2

# 3. Reproduce the 15-episode Timeout Ablation Study:
python run_gate3_ablation.py

# 4. Run Safety Shield & System Test Suites:
python -m pytest test_shield.py test_accessors.py test_drone_system.py
python stress_test_shield.py
python stress_test_dagger.py

# 5. Run DAgger Policy Distillation Pipeline:
python shield_dagger.py --rounds 4 --episodes-per-round 30 --rollout-seed-start 3000 --anchor-samples 5000 --recovery-share 0.35 --val-seeds tuning
```

---

<a id="math"></a>

## 🔬 Mathematical Formulations

<details>
<summary><strong>Click to expand: Optical Flow TTC, Speed Governor, Reward Shaping, and Spatial IoU</strong></summary>

1. **Bounded Optical Flow Time-to-Collision ($\tau^{-1}_{\text{bounded}}$)** — [`environment.py`](environment.py):

$$\tau^{-1}_{\text{bounded}} = \min\left(\max\left(0, \frac{1}{|N_{\text{ROI}}|} \sum_{(x,y) \in \text{ROI}} \left(\frac{\partial u}{\partial x} + \frac{\partial v}{\partial y}\right)\right), \tau^{-1}_{\text{max}}\right), \quad \tau^{-1}_{\text{max}} = 5.0\text{ s}^{-1}$$

2. **Shield Predictive Trigger & Smooth Nominal Speed Governor** — [`drone_shield.py`](drone_shield.py):

$$\text{TTC} = \frac{d_{\text{clearance}}}{\max(v_{\text{closing}}, \epsilon)} < t_{\text{brake}} \ (0.28\text{ s}) \quad \text{or} \quad d_{\text{clearance}} < d_{\text{min}} \ (0.45\text{ m})$$

$$v_{\text{cap}}(d) = \min\left(3.0, \sqrt{2 \cdot a_{\text{dec}} \cdot \max(d - d_{\text{safe}}, 0)}\right), \quad a_{\text{dec}} = 4.5\text{ m/s}^2, \ d_{\text{safe}} = 0.55\text{ m}$$

3. **Multi-Objective Physics Reward Function** — [`environment.py`](environment.py):

$$R = 6.0 (d_{\text{prev}} - d_{\text{curr}}) + 2.5 (\mathbf{v}_{\text{drone}} \cdot \hat{\mathbf{d}}_{\text{goal}}) \cdot \text{clip}\left(\frac{d_{\min} - 0.8}{1.0}, 0, 1\right) - 2.0 \tau^{-1}_{\text{bounded}} - 0.5(|\phi| + |\theta|) + R_{\text{proximity}} + R_{\text{terminal}}$$

where $R_{\text{proximity}} = -5.0(1.2 - d_{\min})^2$ for $d_{\min} < 1.2\text{ m}$, and $R_{\text{terminal}} = +100$ on goal ($d < 0.8\text{ m}$) or $-100$ on collision / OOB.

4. **Spatial IoU Explanation Fidelity** — [`explainability.py`](explainability.py):

$$\text{Spatial IoU} = \frac{|\mathcal{M}_{\text{attr}} \cap \mathcal{M}_{\text{obstacle}}|}{|\mathcal{M}_{\text{attr}} \cup \mathcal{M}_{\text{obstacle}}|}$$

comparing the top `15%` Captum saliency mask $\mathcal{M}_{\text{attr}}$ against the ground-truth depth obstacle mask ($d < 1.5\text{ m}$).

</details>

---

<a id="repository"></a>

## 📁 Repository Map & Reports

<details>
<summary><strong>Click to expand: Complete File Directory & Technical Reports</strong></summary>

### Core Simulation, Policy, Shield & Distillation Modules

| File | Role |
|---|---|
| [`environment.py`](environment.py) | `IndoorDroneNavEnv` (`240 Hz` physics / `24 Hz` control, RGB-D + 60% ROI Farneback flow, non-intrusive read-only `@property` accessors) |
| [`model.py`](model.py) | `PhysicsInformedActorCritic` (NatureCNN + Kinematic MLP fusion + pure NumPy inference fallback) |
| [`drone_shield.py`](drone_shield.py) | Tier 1 `StopAndRerouteShield` wrapper (`v1`/`v2`, `oracle`/`camera` sensing, speed governor, SHR FSM, 2D A\* planner) |
| [`shield_dagger.py`](shield_dagger.py) | Tier 2 DAgger dataset aggregation, critical recovery rebalancing, and validation selection pipeline |
| [`pretrain_bc.py`](pretrain_bc.py) | Potential-field expert demonstrator and Behavioral Cloning supervised pre-trainer |
| [`train.py`](train.py) | Multi-worker PPO trainer (`multiprocessing.shared_memory`, GAE-$\lambda$, BF16 AMP, `--bc-anchor-coef`) |
| [`explainability.py`](explainability.py) | Captum Saliency & Integrated Gradients XAI engine + TURBO overlays + Spatial IoU metric |
| [`tactical_renderer.py`](tactical_renderer.py) | 6-panel Tactical C2 Navigation Console HUD renderer |
| [`evaluate_and_visualize.py`](evaluate_and_visualize.py) | Live GUI / headless evaluation runner (`--shield`, `--shield-mode`, `--shield-version`) |
| [`eval_shield.py`](eval_shield.py) | Automated A/B benchmark harness with Wilson 95% CIs and 10-step crash forensics |
| [`profile_perf.py`](profile_perf.py) | Micro-step timing, GPU forward/backward, IPC overhead, and worker scaling profiler |
| [`run_gate3_ablation.py`](run_gate3_ablation.py) | Isolated & cumulative ablation suite over the 15 former `SHR v1` timeout seeds |

### Verification Suites & Model Checkpoints

| File | Role |
|---|---|
| [`test_shield.py`](test_shield.py) · [`stress_test_shield.py`](stress_test_shield.py) | Shield FSM unit tests and 4D random-action / corner-trap adversarial fuzzing |
| [`stress_test_dagger.py`](stress_test_dagger.py) | DAgger distillation latency, memory, and safety verification suite |
| [`test_drone_system.py`](test_drone_system.py) · [`test_accessors.py`](test_accessors.py) | Core environment regression tests and defensive-copy property accessor tests |
| [`best_model_baseline.pt`](best_model_baseline.pt) · [`best_model.pt`](best_model.pt) | Protected baseline PPO+BC weights (SHA-256 verified identical) |
| [`best_model_dagger_v1.pt`](best_model_dagger_v1.pt) | Validated Tier 2 output checkpoint (retains baseline weights after validation gate) |

### Engineering & Certification Reports

| Document | Contents |
|---|---|
| [`SHR_FINAL_REPORT.md`](SHR_FINAL_REPORT.md) | Master end-to-end technical report covering Tier 1 (`v1` & `v2`), Tier 2 DAgger, benchmarks, and audit summary |
| [`GATE3_SHIELD_V2_CERTIFICATION.md`](GATE3_SHIELD_V2_CERTIFICATION.md) | Frozen `shield-v2` certification on held-out seeds `5000–5049`, A\* audit, and overhead root-cause forensics |
| [`GATE2_SHIELD_V2_REPORT.md`](GATE2_SHIELD_V2_REPORT.md) | Tuning/validation certification on `4000–4059` (`100%` success, `0%` collisions, `0%` timeouts) |
| [`GATE1_TIMEOUT_ANALYSIS.md`](GATE1_TIMEOUT_ANALYSIS.md) | Step-by-step telemetry classification of the `15` former `SHR v1` timeouts |
| [`RECON.md`](RECON.md) · [`RECON_V2.md`](RECON_V2.md) | Physics/frame reconnaissance, `0.000 m` stopping measurements, and `31.7%` FOV blindspot quantification |
| [`PERF.md`](PERF.md) | Complete micro-timing breakdown and `1–12` worker scaling benchmark (`1,550.7` Rollout SPS) |
| [`Documentation/`](Documentation/) | Full technical treatise (`TECHNICAL_DOCUMENTATION.md`, `.docx` manuals, and verification harness) |

</details>

---

<div align="center">

Developed for Autonomous Robotics & Explainable Physics-Informed Reinforcement Learning Research · MIT License

</div>
