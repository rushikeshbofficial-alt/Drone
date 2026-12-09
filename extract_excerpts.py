import json

with open("reports/gate1_timeout_telemetry.json") as f:
    data = json.load(f)

def print_telemetry_slice(seed, start_step, end_step, label):
    tel = data[str(seed)]["telemetry"]
    print(f"\n=======================================================")
    print(f"[{label}] Seed {seed} - Steps {start_step} to {end_step}")
    print(f"=======================================================")
    print(f"{'Step':4s} | {'State':8s} | {'Pos [x, y, z]':21s} | {'Vel [vx, vy]':14s} | {'Spd':4s} | {'Clr':5s} | {'L_Clr':5s} | {'R_Clr':5s} | {'Obs':3s} | {'Act Executed [vx, vy]':22s} | {'Notes'}")
    print("-" * 115)
    for step in tel[start_step-1:end_step]:
        s_idx = step["step"]
        st = step["state_after"]
        p = f"[{step['pos'][0]:5.2f}, {step['pos'][1]:5.2f}, {step['pos'][2]:4.2f}]"
        v = f"[{step['vel'][0]:5.2f}, {step['vel'][1]:5.2f}]"
        spd = f"{step['speed']:4.2f}"
        clr = f"{step['clearance']:5.2f}"
        l_c = f"{step['left_clearance']:5.2f}"
        r_c = f"{step['right_clearance']:5.2f}"
        obs = f"#{step['nearest_obs_idx']}" if step['nearest_obs_idx'] is not None else "N/A"
        act = f"[{step['executed_action'][0]:5.2f}, {step['executed_action'][1]:5.2f}]"
        notes = []
        if step.get("is_vy_locked"):
            notes.append("vy=0 LOCK")
        if step["state_before"] == "REROUTE" and step["state_after"] == "NOMINAL":
            notes.append("EXIT->NOMINAL (Amnesia reset)")
        if step["state_before"] == "NOMINAL" and step["state_after"] == "BRAKE":
            notes.append("RE-TRIGGER BRAKE")
        if step["state_after"] == "RETREAT":
            notes.append("RETREAT")
        n_str = ", ".join(notes)
        print(f"{s_idx:4d} | {st:8s} | {p:21s} | {v:14s} | {spd:4s} | {clr:5s} | {l_c:5s} | {r_c:5s} | {obs:3s} | {act:22s} | {n_str}")

# Excerpt 1: Seed 4000 (Amnesia & Re-trigger Ping-Pong)
# Find a transition cycle in Seed 4000
print_telemetry_slice(4000, 110, 130, "Category A/D: Seed 4000 Amnesia & Ping-Pong Cycle")

# Excerpt 2: Seed 4023 (Repeated Re-trigger Cycle)
print_telemetry_slice(4023, 75, 95, "Category A/D: Seed 4023 Policy Steering Back into Obstacle")

# Excerpt 3: Seed 4018 (Forward Lock vy=0)
print_telemetry_slice(4018, 50, 70, "Category G1: Seed 4018 vy=0 Forward Lock")

# Excerpt 4: Seed 4026 (Forward Lock vy=0)
print_telemetry_slice(4026, 100, 120, "Category G1: Seed 4026 vy=0 Forward Lock")

# Excerpt 5: Seed 4021 (Wall-Pinch Retreat Oscillation)
print_telemetry_slice(4021, 140, 160, "Category G2: Seed 4021 Wall-Pinch & Retreat Trap")

# Excerpt 6: Seed 4053 (Wall-Pinch Retreat Oscillation)
print_telemetry_slice(4053, 160, 180, "Category G2: Seed 4053 Wall-Pinch & Retreat Trap")

