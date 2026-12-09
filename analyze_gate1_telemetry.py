import json
import numpy as np
from collections import defaultdict, Counter

with open("reports/gate1_timeout_telemetry.json", "r") as f:
    data = json.load(f)

print(f"Loaded telemetry for {len(data)} seeds.")

episode_analyses = {}

for s_str, ep_data in data.items():
    seed = int(s_str)
    summary = ep_data["summary"]
    telemetry = ep_data["telemetry"]
    
    # Analyze state sequence
    states = [step["state_after"] for step in telemetry]
    positions = [step["pos"] for step in telemetry]
    y_coords = [p[1] for p in positions]
    x_coords = [p[0] for p in positions]
    dist_goals = [step["dist_goal"] for step in telemetry]
    nearest_obs = [step["nearest_obs_idx"] for step in telemetry]
    reroute_dirs = [step["reroute_dir"] for step in telemetry if step["reroute_dir"]]
    
    # Count transitions
    transitions = []
    for i in range(len(telemetry) - 1):
        s1 = telemetry[i]["state_after"]
        s2 = telemetry[i+1]["state_after"]
        if s1 != s2:
            transitions.append((s1, s2, i+1))
            
    # Check for ping-pong cycle: NOMINAL -> BRAKE -> SCAN -> REROUTE -> NOMINAL
    cycles = 0
    for i in range(len(transitions) - 4):
        t0, t1, t2, t3 = transitions[i][0], transitions[i+1][0], transitions[i+2][0], transitions[i+3][0]
        if t0 == "NOMINAL" and t1 == "BRAKE" and t2 == "SCAN" and t3 == "REROUTE":
            cycles += 1
            
    # Obstacle persistence: what % of steps spent near the same obstacle?
    obs_counter = Counter(nearest_obs)
    top_obs, top_obs_count = obs_counter.most_common(1)[0]
    top_obs_pct = top_obs_count / len(telemetry) * 100
    
    # Oscillation in reroute: direction flips
    dir_flips = 0
    for i in range(len(telemetry) - 1):
        d1 = telemetry[i]["reroute_dir"]
        d2 = telemetry[i+1]["reroute_dir"]
        if d1 and d2 and d1 != d2:
            dir_flips += 1
            
    # Trapped in BRAKE/SCAN?
    brake_scan_stuck = False
    brake_scan_run = 0
    max_brake_scan_run = 0
    for s in states:
        if s in ("BRAKE", "SCAN"):
            brake_scan_run += 1
            max_brake_scan_run = max(max_brake_scan_run, brake_scan_run)
        else:
            brake_scan_run = 0
    if max_brake_scan_run > 10:
        brake_scan_stuck = True
        
    # Goal-adjacent hover: dist_goal < 2.0m while stuck?
    final_dist = dist_goals[-1]
    min_dist_goal = min(dist_goals)
    goal_adjacent = (final_dist < 2.0 or min_dist_goal < 1.5)
    
    # vy=0 lock steps
    vy_locks = summary["vy_zero_locks"]
    amnesia_resets = summary["amnesia_resets"]
    retriggers = summary["retrigger_count"]
    
    # Speed governor creeping?
    # Steps in NOMINAL with speed < 0.5
    nominal_creep_steps = 0
    for step in telemetry:
        if step["state_after"] == "NOMINAL" and step["speed"] < 0.5:
            nominal_creep_steps += 1
            
    # Y-progress: did drone make progress or oscillate?
    y_start = y_coords[0]
    y_final = y_coords[-1]
    y_max = max(y_coords)
    y_min = min(y_coords)
    
    analysis = {
        "seed": seed,
        "steps": len(telemetry),
        "state_durations": summary["state_durations"],
        "retriggers": retriggers,
        "amnesia_resets": amnesia_resets,
        "vy_zero_locks": vy_locks,
        "top_obs_idx": top_obs,
        "top_obs_pct": round(top_obs_pct, 1),
        "dir_flips": dir_flips,
        "max_brake_scan_run": max_brake_scan_run,
        "brake_scan_stuck": brake_scan_stuck,
        "final_dist_goal": round(final_dist, 2),
        "min_dist_goal": round(min_dist_goal, 2),
        "goal_adjacent": goal_adjacent,
        "nominal_creep_steps": nominal_creep_steps,
        "y_span": [round(y_min, 2), round(y_max, 2)],
        "y_final": round(y_final, 2),
        "ping_pong_cycles": cycles,
    }
    episode_analyses[seed] = analysis
    print(f"Seed {seed:4d} | Retrig: {retriggers:2d} | Amnesia: {amnesia_resets:2d} | vy0: {vy_locks:3d} | Cycles: {cycles:2d} | TopObs%: {top_obs_pct:4.1f}% | Yspan: [{y_min:.1f}, {y_max:.1f}] | DistGoal: {final_dist:.2f}")

