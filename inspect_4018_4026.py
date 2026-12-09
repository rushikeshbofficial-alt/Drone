import json

with open("reports/gate1_timeout_telemetry.json") as f:
    data = json.load(f)

for s in [4018, 4026]:
    tel = data[str(s)]["telemetry"]
    print(f"=== Seed {s} State Transitions ===")
    for i in range(len(tel)-1):
        if tel[i]["state_after"] != tel[i+1]["state_after"]:
            print(f"  Step {tel[i+1]['step']}: {tel[i]['state_after']} -> {tel[i+1]['state_after']} | Pos={tel[i+1]['pos']} | Clr={tel[i+1]['clearance']:.2f}")
            
    print(f"\nSample REROUTE steps with vy=0 lock for Seed {s}:")
    count = 0
    for step in tel:
        if step["is_vy_locked"]:
            count += 1
            if count <= 8:
                print(f"  Step {step['step']:3d}: State={step['state_after']}, Pos={step['pos']}, Vel={step['vel']}, Act={step['executed_action']}, Clr={step['clearance']:.2f}, L={step['left_clearance']:.2f}, R={step['right_clearance']:.2f}")
    print(f"Total vy=0 locked steps in Seed {s}: {count}\n")
