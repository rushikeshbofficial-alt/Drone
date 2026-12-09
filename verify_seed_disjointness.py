import json
import glob
import numpy as np

historical_ranges = {
    "BC Expert Pretraining (pretrain_bc.py)": set(range(0, 300)),
    "PPO Training Workers (train.py base_seed=42+i*100)": {42 + i * 100 for i in range(12)},
    "Reference Seeds": {101, 202, 303, 404, 505},
    "Validation Seeds (pretrain_bc.py)": {42, 142, 242, 342, 442},
    "v1 Tuning Seeds": set(range(2000, 2030)),
    "v1 Held-Out Seeds (Gate 2/3)": set(range(1000, 1050)),
    "v1 DAgger Rollout Seeds (shield_dagger.py)": set(range(3000, 3120)),
}

for npz_file in ["bc_demos.npz", "bc_demos_25k.npz", "bc_demos_dagger_v1.npz"]:
    try:
        data = np.load(npz_file, allow_pickle=True)
        keys = list(data.keys())
        print(f"NPZ {npz_file} keys: {keys}")
        for k in ["seeds", "seed", "episode_seeds"]:
            if k in keys:
                s_arr = set(data[k].tolist())
                historical_ranges[f"NPZ {npz_file} ({k})"] = s_arr
                print(f"  Found seeds in {npz_file}: count={len(s_arr)}, min={min(s_arr)}, max={max(s_arr)}")
    except Exception as e:
        print(f"Could not load {npz_file}: {e}")

all_historical_seeds = set()
for name, s_set in historical_ranges.items():
    all_historical_seeds.update(s_set)
    print(f"[{name}]: {len(s_set)} seeds (range {min(s_set) if s_set else 'N/A'} - {max(s_set) if s_set else 'N/A'})")

test_ranges = {
    "Diagnosis & Tuning (4000-4059)": set(range(4000, 4060)),
    "Certified Final Held-Out (5000-5049)": set(range(5000, 5050)),
    "Fallback Final Held-Out (5100-5149)": set(range(5100, 5150)),
    "Total Final Held-Out Span (5000-5149)": set(range(5000, 5150)),
    "DAgger Procedural Layouts (6000-6999)": set(range(6000, 7000)),
}

print("\n=== OVERLAP VERIFICATION ===")
any_overlap = False
for test_name, test_set in test_ranges.items():
    overlap = test_set.intersection(all_historical_seeds)
    if overlap:
        print(f"FAIL: {test_name} has {len(overlap)} overlapping seeds: {sorted(list(overlap))}")
        any_overlap = True
    else:
        print(f"PASS: {test_name} has ZERO overlap with historical seeds (min={min(test_set)}, max={max(test_set)}).")

# Also check pairwise among test ranges
print("\n=== PAIRWISE DISJOINTNESS AMONG NEW RANGES ===")
test_list = list(test_ranges.items())
for i in range(len(test_list)):
    for j in range(i + 1, len(test_list)):
        n1, s1 = test_list[i]
        n2, s2 = test_list[j]
        if n1 == "Total Final Held-Out Span (5000-5149)" or n2 == "Total Final Held-Out Span (5000-5149)":
            continue
        inter = s1.intersection(s2)
        if inter:
            print(f"FAIL: {n1} and {n2} overlap: {len(inter)} seeds")
            any_overlap = True
        else:
            print(f"PASS: {n1} and {n2} are strictly disjoint.")

if not any_overlap:
    print("\nALL CANDIDATE SEED RANGES ARE 100% DISJOINT FROM ALL HISTORICAL SEEDS AND EACH OTHER!")
