import json
import numpy as np
from environment import IndoorDroneNavEnv

with open("reports/gate1_timeout_telemetry.json") as f:
    tel_data = json.load(f)

seeds_to_check = [4000, 4015, 4018, 4021, 4024, 4026, 4036, 4048, 4052, 4053, 4055, 4056]

print(f"{'Seed':5s} | {'Y-Trapped':10s} | {'Obstacles Near Trap':35s} | {'Side Clearance (L/R)':25s} | {'Root Cause Pattern'}")
print("-" * 110)

for s in seeds_to_check:
    env = IndoorDroneNavEnv(gui=False, seed=s, max_steps=10)
    env.reset(seed=s)
    obs_specs = env.obstacle_geometries if hasattr(env, "obstacle_geometries") else env.obstacle_specs
    
    steps = tel_data[str(s)]["telemetry"]
    # Look at last 100 steps
    last_steps = steps[-100:]
    mean_x = np.mean([st["pos"][0] for st in last_steps])
    mean_y = np.mean([st["pos"][1] for st in last_steps])
    mean_speed = np.mean([st["speed"] for st in last_steps])
    mean_clr = np.mean([st["clearance"] for st in last_steps])
    mean_left = np.mean([st["left_clearance"] for st in last_steps])
    mean_right = np.mean([st["right_clearance"] for st in last_steps])
    state_counts = {}
    for st in last_steps:
        s_name = st["state_after"]
        state_counts[s_name] = state_counts.get(s_name, 0) + 1
        
    # Find obstacles within 2.5m of trap position
    near_obs_str = []
    for idx, ob in enumerate(obs_specs):
        pos = np.array(ob["pos"])
        if abs(pos[0]) >= 4.4 or abs(pos[1]) >= 9.4:
            continue
        dist = np.linalg.norm(np.array([mean_x, mean_y]) - pos[:2])
        if dist < 2.5:
            ob_type = ob.get("type", "box")
            near_obs_str.append(f"obs#{idx}({ob_type} @ [{pos[0]:.1f}, {pos[1]:.1f}])")
            
    # Classify the trap pattern
    trap_pattern = ""
    if abs(mean_x) > 3.6:
        trap_pattern += "WALL-PINCH (x~" + f"{mean_x:.1f}) "
    if state_counts.get("RETREAT", 0) > 30:
        trap_pattern += "RETREAT-LOOP "
    if state_counts.get("REROUTE", 0) > 50:
        trap_pattern += "REROUTE-LOCK "
    if state_counts.get("NOMINAL", 0) > 30:
        trap_pattern += "PING-PONG "
        
    obs_desc = "; ".join(near_obs_str[:2]) if near_obs_str else "None close"
    lr_desc = f"L={mean_left:.2f}m, R={mean_right:.2f}m"
    pos_desc = f"[{mean_x:.1f}, {mean_y:.1f}]"
    
    print(f"{s:5d} | {pos_desc:10s} | {obs_desc:35s} | {lr_desc:25s} | {trap_pattern} (States: {state_counts})")
    env.close()
