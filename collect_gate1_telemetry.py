import os
import sys
import time
import json
import math
import numpy as np
import torch

from environment import IndoorDroneNavEnv
from model import PhysicsInformedActorCritic
from drone_shield import StopAndRerouteShield, ShieldState, point_obstacle_distance_2d

LOCK_FILE = ".compute.lock"

def acquire_lock(task_name="gate1_telemetry"):
    if os.path.exists(LOCK_FILE):
        with open(LOCK_FILE, "r") as f:
            content = f.read().strip()
        print(f"[!] Warning: Lock file {LOCK_FILE} already exists: {content}")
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

def get_nearest_obstacle(pos, obstacles):
    min_dist = float("inf")
    nearest_idx = -1
    nearest_obs = None
    for idx, obs in enumerate(obstacles):
        obs_pos = np.asarray(obs.get("pos", [0, 0, 0]), dtype=np.float32)
        # Skip arena walls if any
        if abs(obs_pos[0]) >= 4.4 or abs(obs_pos[1]) >= 9.4:
            continue
        d = float(np.linalg.norm(pos[:2] - obs_pos[:2]))
        if d < min_dist:
            min_dist = d
            nearest_idx = idx
            nearest_obs = obs
    return nearest_idx, nearest_obs, min_dist

def run_episode_telemetry(env, shield, model, device, seed, max_steps=500):
    obs, info = shield.reset(seed=seed)
    
    # Track raw obstacles
    unwrapped = env.unwrapped if hasattr(env, "unwrapped") else env
    obstacles = shield._get_obstacle_specs()
    goal_pos = shield._get_goal_pos()
    
    episode_telemetry = []
    state_durations = {s.name: 0 for s in ShieldState}
    
    prev_state = shield.state.name
    retrigger_count = 0
    amnesia_resets = 0
    vy_zero_locks = 0
    reroute_activations = 0
    retreat_activations = 0
    
    total_reward = 0.0
    terminated = False
    truncated = False
    step_idx = 0
    
    while step_idx < max_steps and not (terminated or truncated):
        step_idx += 1
        
        # Policy action
        with torch.no_grad():
            v_t = torch.tensor(obs["visual"], dtype=torch.float32, device=device).unsqueeze(0)
            vel_t = torch.tensor(obs["velocity"], dtype=torch.float32, device=device).unsqueeze(0)
            policy_action = model(v_t, vel_t).squeeze(0).cpu().numpy()
        
        # Sense before action to capture exact clearances & conditions
        sense_data = shield._sense(policy_action=policy_action)
        pos = sense_data["pos"].copy()
        vel = sense_data["vel"].copy()
        speed = float(math.hypot(vel[0], vel[1]))
        dist_goal = float(np.linalg.norm(pos - goal_pos))
        
        near_idx, near_obs, near_dist = get_nearest_obstacle(pos, obstacles)
        
        # State before step
        state_before = shield.state.name
        deadlock_before = shield.deadlock_attempts
        cooldown_before = shield.cooldown_counter
        
        # Execute shield step
        next_obs, reward, terminated, truncated, step_info = shield.step(policy_action)
        total_reward += reward
        
        state_after = shield.state.name
        state_durations[state_after] += 1
        
        # Detect state transitions & telemetry events
        if state_before == "NOMINAL" and state_after == "BRAKE":
            retrigger_count += 1
        if state_before != "REROUTE" and state_after == "REROUTE":
            reroute_activations += 1
        if state_before != "RETREAT" and state_after == "RETREAT":
            retreat_activations += 1
            
        # Check amnesia reset condition:
        # Line 942: self.state = NOMINAL, self.deadlock_attempts = 0 inside REROUTE exit
        if state_before == "REROUTE" and state_after == "NOMINAL" and deadlock_before > 0:
            amnesia_resets += 1
            
        # Check vy=0 forward lock in REROUTE:
        # Line 962: in REROUTE, effective_fwd <= d_min -> vy_cmd = 0.0
        vy_cmd = step_info.get("executed_action", [0, 0, 0, 0])[1] * 3.0
        is_vy_locked = False
        if state_before == "REROUTE" and abs(vy_cmd) < 1e-5:
            fwd_corr = sense_data.get("fwd_corridor_clearance", sense_data["clearance"])
            d_north = max(0.0, (shield.arena_y_lim - shield.body_radius) - pos[1])
            effective_fwd = min(fwd_corr, d_north)
            if effective_fwd <= shield.d_min:
                is_vy_locked = True
                vy_zero_locks += 1
                
        step_record = {
            "step": step_idx,
            "state_before": state_before,
            "state_after": state_after,
            "pos": [round(float(x), 4) for x in pos],
            "vel": [round(float(v), 4) for v in vel],
            "speed": round(speed, 4),
            "dist_goal": round(dist_goal, 4),
            "clearance": round(float(sense_data["clearance"]), 4),
            "ttc": round(float(sense_data["ttc"]), 4),
            "left_clearance": round(float(sense_data["left_clearance"]), 4),
            "right_clearance": round(float(sense_data["right_clearance"]), 4),
            "rear_clearance": round(float(sense_data["rear_clearance"]), 4),
            "fwd_corridor_clearance": round(float(sense_data.get("fwd_corridor_clearance", 0.0)), 4),
            "omni_clearance": round(float(sense_data.get("omni_clearance", 0.0)), 4),
            "nearest_obs_idx": near_idx,
            "nearest_obs_pos": [round(float(x), 3) for x in near_obs.get("pos", [0, 0, 0])] if near_obs else None,
            "nearest_obs_dist": round(near_dist, 4) if near_obs else None,
            "reroute_dir": shield.reroute_direction,
            "reroute_steps": shield.reroute_steps,
            "deadlock_attempts": shield.deadlock_attempts,
            "cooldown_counter": shield.cooldown_counter,
            "policy_action": [round(float(a), 4) for a in policy_action],
            "executed_action": [round(float(a), 4) for a in step_info.get("executed_action", policy_action)],
            "intervened": bool(step_info.get("intervened", False)),
            "is_vy_locked": is_vy_locked,
        }
        episode_telemetry.append(step_record)
        obs = next_obs

    outcome = "SUCCESS" if (terminated and dist_goal < 0.8) else ("TIMEOUT" if truncated else "COLLISION")
    
    summary = {
        "seed": seed,
        "outcome": outcome,
        "steps": step_idx,
        "reward": round(float(total_reward), 2),
        "final_dist_goal": round(float(dist_goal), 4),
        "state_durations": state_durations,
        "retrigger_count": retrigger_count,
        "reroute_activations": reroute_activations,
        "retreat_activations": retreat_activations,
        "amnesia_resets": amnesia_resets,
        "vy_zero_locks": vy_zero_locks,
        "min_clearance": min([r["clearance"] for r in episode_telemetry]) if episode_telemetry else None,
        "min_omni_clearance": min([r["omni_clearance"] for r in episode_telemetry]) if episode_telemetry else None,
    }
    return summary, episode_telemetry

def main():
    acquire_lock("gate1_timeout_diagnostics")
    try:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"[*] PyTorch device: {device}")
        
        # Load baseline model
        model = PhysicsInformedActorCritic().to(device)
        model.load_state_dict(torch.load("best_model_baseline.pt", map_location=device, weights_only=True))
        model.eval()
        print("[*] Loaded best_model_baseline.pt")
        
        timeout_seeds = [4000, 4015, 4018, 4020, 4021, 4023, 4024, 4026, 4036, 4048, 4049, 4052, 4053, 4055, 4056]
        print(f"[*] Diagnosing {len(timeout_seeds)} Oracle Timeout Seeds: {timeout_seeds}")
        
        results = {}
        for s in timeout_seeds:
            t0 = time.time()
            base_env = IndoorDroneNavEnv(gui=False, seed=s, max_steps=500)
            shield = StopAndRerouteShield(base_env, enabled=True, sensor_mode="oracle")
            summary, telemetry = run_episode_telemetry(base_env, shield, model, device, seed=s, max_steps=500)
            base_env.close()
            dt = time.time() - t0
            print(f"  Seed {s:4d} | Outcome: {summary['outcome']:7s} | Steps: {summary['steps']:3d} | Retriggers: {summary['retrigger_count']:2d} | Amnesia Resets: {summary['amnesia_resets']:2d} | vy=0 Locks: {summary['vy_zero_locks']:3d} | ({dt:.1f}s)")
            results[s] = {
                "summary": summary,
                "telemetry": telemetry,
            }
            
        out_file = os.path.join("reports", "gate1_timeout_telemetry.json")
        with open(out_file, "w") as f:
            json.dump(results, f, indent=2)
        print(f"[+] Saved full per-step telemetry to {out_file}")
        
    finally:
        release_lock()

if __name__ == "__main__":
    main()
