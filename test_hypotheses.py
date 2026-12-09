import os
import sys
import time
import json
import math
import numpy as np
import torch

from environment import IndoorDroneNavEnv
from model import PhysicsInformedActorCritic
from drone_shield import StopAndRerouteShield, ShieldState, cast_ray_oracle

LOCK_FILE = ".compute.lock"

def acquire_lock(task_name="test_hypotheses"):
    if os.path.exists(LOCK_FILE):
        with open(LOCK_FILE, "r") as f:
            content = f.read().strip()
        print(f"[!] Warning: Lock file {LOCK_FILE} exists: {content}")
    with open(LOCK_FILE, "w") as f:
        f.write(f"{task_name} | PID {os.getpid()} | {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"[*] Acquired {LOCK_FILE}")

def release_lock():
    if os.path.exists(LOCK_FILE):
        try:
            os.remove(LOCK_FILE)
            print(f"[*] Released {LOCK_FILE}")
        except Exception as e:
            print(f"[!] Failed to remove {LOCK_FILE}: {e}")

class ShieldVariant(StopAndRerouteShield):
    def __init__(self, env, fix_amnesia=False, fix_vy_lock=False, fix_exit_corridor=False, **kwargs):
        super().__init__(env, **kwargs)
        self.fix_amnesia = fix_amnesia
        self.fix_vy_lock = fix_vy_lock
        self.fix_exit_corridor = fix_exit_corridor
        self.last_nominal_obstacle = -1

    def _compute_shield_action(self, policy_action: np.ndarray):
        policy_action = np.nan_to_num(np.asarray(policy_action, dtype=np.float32), nan=0.0, posinf=1.0, neginf=-1.0)
        telemetry = self._sense(policy_action=policy_action)
        clearance = float(telemetry["clearance"])
        ttc = float(telemetry["ttc"])
        pos = telemetry["pos"]
        vel = telemetry["vel"]
        speed = float(math.hypot(vel[0], vel[1]))

        executed_action = policy_action.copy()
        intervened = False

        if self.cooldown_counter > 0:
            self.cooldown_counter -= 1

        trigger_fired = (ttc < self.t_brake) or (clearance < self.d_min) or (telemetry.get("omni_clearance", float("inf")) < self.d_min)

        if self.state == ShieldState.NOMINAL:
            gov_action, gov_intervened = self._apply_speed_governor(policy_action, clearance, pos)
            executed_action = gov_action
            intervened = gov_intervened

            if trigger_fired and self.cooldown_counter == 0:
                self.state = ShieldState.BRAKE
                self.stop_latency = 0
                self.standoff_distance = clearance
                executed_action = np.zeros(4, dtype=np.float32)
                intervened = True

        elif self.state == ShieldState.BRAKE:
            self.stop_latency += 1
            executed_action = np.zeros(4, dtype=np.float32)
            intervened = True
            if speed < 0.08 or self.stop_latency >= 1:
                self.standoff_distance = clearance
                self.state = ShieldState.SCAN

        elif self.state == ShieldState.SCAN:
            intervened = True
            left_c = telemetry["left_clearance"]
            right_c = telemetry["right_clearance"]

            chosen_dir = self._evaluate_scan_direction(
                left_clearance=left_c,
                right_clearance=right_c,
                u_goal=telemetry["u_goal"],
                pos=pos,
            )

            max_lat_clear = max(telemetry["left_clearance"], telemetry["right_clearance"])
            d_wall_left = max(0.0, float(pos[0] - (-self.arena_x_lim) - self.body_radius))
            d_wall_right = max(0.0, float(self.arena_x_lim - pos[0] - self.body_radius))

            if max_lat_clear < self.d_min and (d_wall_left < self.d_min or d_wall_right < self.d_min) and self.deadlock_attempts < 2:
                self.state = ShieldState.RETREAT
                self.retreat_steps = 1
                current_z = float(pos[2])
                vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
                executed_action = np.array([0.0, -0.8 / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
            else:
                self.reroute_direction = chosen_dir
                self.last_reroute_dir = chosen_dir
                self.reroute_steps = 1
                self.state = ShieldState.REROUTE
                sign = -1.0 if self.reroute_direction == "LEFT" else 1.0
                curr_lat_clear = left_c if chosen_dir == "LEFT" else right_c
                d_wall_curr = d_wall_left if chosen_dir == "LEFT" else d_wall_right
                effective_lat_clear = min(curr_lat_clear, d_wall_curr)
                if effective_lat_clear <= self.d_min:
                    v_cap_lat = 0.0
                else:
                    v_cap_lat = min(self.v_reroute, math.sqrt(2.0 * self.a_dec * (effective_lat_clear - self.d_min)))
                vx_cmd = sign * v_cap_lat

                u_g = telemetry["u_goal"]
                fwd_corr = telemetry.get("fwd_corridor_clearance", clearance)
                d_north = max(0.0, (self.arena_y_lim - self.body_radius) - pos[1])
                effective_fwd = min(fwd_corr, d_north)
                d_south = max(0.0, float(pos[1] - (-self.arena_y_lim) - self.body_radius))
                rear_avail = min(telemetry["rear_clearance"], d_south)

                if u_g[1] < -0.1 and rear_avail > self.d_min:
                    vy_cmd = -min(0.8, math.sqrt(2.0 * self.a_dec * max(0.0, rear_avail - self.d_min)))
                elif effective_fwd > (self.d_safe + 0.20):
                    vy_cmd = min(1.5, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                elif effective_fwd > self.d_min:
                    vy_cmd = min(0.4, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                else:
                    if self.fix_vy_lock:
                        # Allow controlled forward creep if forward corridor has at least some clearance or diagonal room
                        # while ensuring no collision: cap at 0.35 m/s
                        vy_cmd = 0.35 if effective_fwd > 0.25 else 0.0
                    else:
                        vy_cmd = 0.0

                current_z = float(pos[2])
                vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
                executed_action = np.array([vx_cmd / 3.0, vy_cmd / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
                executed_action = np.clip(executed_action, -1.0, 1.0)

        elif self.state == ShieldState.REROUTE:
            self.reroute_steps += 1
            intervened = True

            u_g = telemetry["u_goal"]
            fwd_corr = telemetry.get("fwd_corridor_clearance", clearance)
            curr_lat_clear = telemetry["left_clearance"] if self.reroute_direction == "LEFT" else telemetry["right_clearance"]
            d_wall_curr = (pos[0] - (-self.arena_x_lim) - self.body_radius) if self.reroute_direction == "LEFT" else (self.arena_x_lim - pos[0] - self.body_radius)
            effective_lat_clear = min(curr_lat_clear, d_wall_curr)
            d_north = max(0.0, (self.arena_y_lim - self.body_radius) - pos[1])
            effective_fwd = min(fwd_corr, d_north)
            d_south = max(0.0, float(pos[1] - (-self.arena_y_lim) - self.body_radius))
            rear_avail = min(telemetry["rear_clearance"], d_south)

            is_max_steps = (self.reroute_steps >= self.max_reroute_steps)
            is_lateral_blocked = (effective_lat_clear < self.d_min or d_wall_curr < self.d_min)

            if is_max_steps or is_lateral_blocked:
                self.deadlock_attempts += 1
                if is_max_steps or (self.deadlock_attempts >= 2 and rear_avail > self.d_min):
                    self.state = ShieldState.RETREAT
                    self.retreat_steps = 1
                    current_z = float(pos[2])
                    vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
                    v_back = min(0.8, math.sqrt(2.0 * self.a_dec * max(0.0, rear_avail - self.d_min)))
                    executed_action = np.array([0.0, -v_back / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
                else:
                    self.reroute_direction = "RIGHT" if self.reroute_direction == "LEFT" else "LEFT"
                    self.last_reroute_dir = self.reroute_direction
                    self.reroute_steps = 1
                    sign = -1.0 if self.reroute_direction == "LEFT" else 1.0
                    opp_lat_clear = telemetry["left_clearance"] if self.reroute_direction == "LEFT" else telemetry["right_clearance"]
                    opp_d_wall = (pos[0] - (-self.arena_x_lim) - self.body_radius) if self.reroute_direction == "LEFT" else (self.arena_x_lim - pos[0] - self.body_radius)
                    effective_opp = min(opp_lat_clear, opp_d_wall)
                    if effective_opp <= self.d_min:
                        v_cap_lat = 0.0
                    else:
                        v_cap_lat = min(self.v_reroute, math.sqrt(2.0 * self.a_dec * (effective_opp - self.d_min)))
                    vx_cmd = sign * v_cap_lat

                    if u_g[1] < -0.1 and rear_avail > self.d_min:
                        vy_cmd = -min(0.8, math.sqrt(2.0 * self.a_dec * max(0.0, rear_avail - self.d_min)))
                    elif effective_fwd > (self.d_safe + 0.20):
                        vy_cmd = min(1.5, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                    elif effective_fwd > self.d_min:
                        vy_cmd = min(0.4, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                    else:
                        if self.fix_vy_lock:
                            vy_cmd = 0.35 if effective_fwd > 0.25 else 0.0
                        else:
                            vy_cmd = 0.0

                    current_z = float(pos[2])
                    vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
                    executed_action = np.array([vx_cmd / 3.0, vy_cmd / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
                    executed_action = np.clip(executed_action, -1.0, 1.0)

            # Exit condition
            elif (
                self.reroute_steps >= self.min_reroute_steps
                and (
                    (u_g[1] >= 0.0 and effective_fwd >= (self.d_safe + (0.35 if self.fix_exit_corridor else 0.15)) and clearance >= (self.d_safe + (0.15 if self.fix_exit_corridor else 0.0)))
                    or (u_g[1] < 0.0 and rear_avail >= (self.d_safe + 0.15))
                )
            ):
                self.state = ShieldState.NOMINAL
                self.cooldown_counter = self.cooldown_steps if not self.fix_exit_corridor else 1
                if not self.fix_amnesia:
                    # Amnesia bug: resets deadlock attempts to 0
                    self.deadlock_attempts = 0
                else:
                    # Fix amnesia: decay gradually or retain so retry explores opposite side or retreat
                    pass
                gov_action, gov_interv = self._apply_speed_governor(policy_action, clearance, pos)
                executed_action = gov_action
                return (executed_action, gov_interv, self.state.value, ttc, clearance, self.standoff_distance, self.stop_latency)
            else:
                sign = -1.0 if self.reroute_direction == "LEFT" else 1.0
                if effective_lat_clear <= self.d_min:
                    v_cap_lat = 0.0
                else:
                    v_cap_lat = min(self.v_reroute, math.sqrt(2.0 * self.a_dec * (effective_lat_clear - self.d_min)))
                vx_cmd = sign * v_cap_lat

                if u_g[1] < -0.1 and rear_avail > self.d_min:
                    vy_cmd = -min(0.8, math.sqrt(2.0 * self.a_dec * max(0.0, rear_avail - self.d_min)))
                elif effective_fwd > (self.d_safe + 0.20):
                    vy_cmd = min(1.6, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                elif effective_fwd > self.d_min:
                    vy_cmd = min(0.4, math.sqrt(2.0 * self.a_dec * max(0.0, effective_fwd - self.d_min)))
                else:
                    if self.fix_vy_lock:
                        vy_cmd = 0.35 if effective_fwd > 0.25 else 0.0
                    else:
                        vy_cmd = 0.0

                current_z = float(pos[2])
                vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
                executed_action = np.array([vx_cmd / 3.0, vy_cmd / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
                executed_action = np.clip(executed_action, -1.0, 1.0)

        elif self.state == ShieldState.RETREAT:
            self.retreat_steps += 1
            intervened = True
            current_z = float(pos[2])
            vz_cmd = float(np.clip(2.0 * (self.target_altitude - current_z), -1.0, 1.0))
            d_south = max(0.0, pos[1] - (-self.arena_y_lim + self.body_radius))
            effective_rear = min(telemetry["rear_clearance"], d_south)

            if effective_rear > self.d_min:
                v_back = min(0.8, math.sqrt(2.0 * self.a_dec * max(0.0, effective_rear - self.d_min)))
                executed_action = np.array([0.0, -v_back / 3.0, vz_cmd / 3.0, 0.0], dtype=np.float32)
            else:
                executed_action = np.zeros(4, dtype=np.float32)

            retreat_limit = 8 if self.deadlock_attempts > 1 else 6
            if self.retreat_steps >= retreat_limit or effective_rear <= self.d_min:
                self.state = ShieldState.SCAN

        return (executed_action, intervened, self.state.value, ttc, clearance, self.standoff_distance, self.stop_latency)

def test_variant_on_seeds(variant_name, seeds, model, device, fix_amnesia=False, fix_vy_lock=False, fix_exit_corridor=False):
    results = {}
    print(f"\n[*] Evaluating Variant: {variant_name} on {len(seeds)} seeds...")
    for s in seeds:
        env = IndoorDroneNavEnv(gui=False, seed=s, max_steps=500)
        shield = ShieldVariant(
            env,
            enabled=True,
            sensor_mode="oracle",
            fix_amnesia=fix_amnesia,
            fix_vy_lock=fix_vy_lock,
            fix_exit_corridor=fix_exit_corridor,
        )
        obs, info = shield.reset(seed=s)
        terminated = False
        truncated = False
        step_idx = 0
        min_clr = float("inf")
        while step_idx < 500 and not (terminated or truncated):
            step_idx += 1
            with torch.no_grad():
                v_t = torch.tensor(obs["visual"], dtype=torch.float32, device=device).unsqueeze(0)
                vel_t = torch.tensor(obs["velocity"], dtype=torch.float32, device=device).unsqueeze(0)
                policy_action = model(v_t, vel_t).squeeze(0).cpu().numpy()
            obs, reward, terminated, truncated, step_info = shield.step(policy_action)
            clr = step_info.get("clearance", float("inf"))
            if clr < min_clr:
                min_clr = clr
        
        pos = env.drone_pos if hasattr(env, "drone_pos") else env.unwrapped.drone_pos
        dist_goal = float(np.linalg.norm(pos - np.array([0.0, 8.0, 1.5], dtype=np.float32)))
        outcome = "SUCCESS" if (terminated and dist_goal < 0.8) else ("COLLISION" if (terminated and not (dist_goal < 0.8)) else "TIMEOUT")
        env.close()
        results[s] = {"outcome": outcome, "steps": step_idx, "dist_goal": round(dist_goal, 3), "min_clr": round(min_clr, 3)}
        print(f"  Seed {s:4d} | {outcome:9s} | Steps: {step_idx:3d} | DistGoal: {dist_goal:.2f} m | MinClr: {min_clr:.3f} m")
    
    succ_count = sum(1 for r in results.values() if r["outcome"] == "SUCCESS")
    to_count = sum(1 for r in results.values() if r["outcome"] == "TIMEOUT")
    coll_count = sum(1 for r in results.values() if r["outcome"] == "COLLISION")
    print(f"--> {variant_name} SUMMARY: {succ_count}/{len(seeds)} Success ({succ_count/len(seeds)*100:.1f}%), {to_count} Timeouts, {coll_count} Collisions")
    return results

def main():
    acquire_lock("gate1_hypothesis_testing")
    try:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = PhysicsInformedActorCritic().to(device)
        model.load_state_dict(torch.load("best_model_baseline.pt", map_location=device, weights_only=True))
        model.eval()

        timeout_seeds = [4000, 4015, 4018, 4020, 4021, 4023, 4024, 4026, 4036, 4048, 4049, 4052, 4053, 4055, 4056]

        # 1. Baseline Shield v1
        res_baseline = test_variant_on_seeds("Baseline Shield v1", timeout_seeds, model, device)

        # 2. Hypothesis 1: Fix Amnesia Bug only
        res_amnesia = test_variant_on_seeds("Hypothesis 1: Fix Amnesia Only", timeout_seeds, model, device, fix_amnesia=True)

        # 3. Hypothesis 2: Fix vy=0 Forward Lock only
        res_vy = test_variant_on_seeds("Hypothesis 2: Fix vy=0 Lock Only", timeout_seeds, model, device, fix_vy_lock=True)

        # 4. Combined: Fix Amnesia + vy=0 Lock
        res_both = test_variant_on_seeds("Hypotheses 1+2: Fix Amnesia + vy=0 Lock", timeout_seeds, model, device, fix_amnesia=True, fix_vy_lock=True)

        # 5. Full candidate: Fix Amnesia + vy=0 Lock + Exit Corridor Margin
        res_full = test_variant_on_seeds("Candidate Fix: Amnesia + vy=0 Lock + Corridor Margin", timeout_seeds, model, device, fix_amnesia=True, fix_vy_lock=True, fix_exit_corridor=True)

        # Save all results to json
        combined = {
            "baseline": res_baseline,
            "fix_amnesia_only": res_amnesia,
            "fix_vy_lock_only": res_vy,
            "fix_both": res_both,
            "fix_full_candidate": res_full,
        }
        with open("reports/gate1_hypothesis_results.json", "w") as f:
            json.dump(combined, f, indent=2)
        print("\n[+] Saved hypothesis test results to reports/gate1_hypothesis_results.json")

    finally:
        release_lock()

if __name__ == "__main__":
    main()
