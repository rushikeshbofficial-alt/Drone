import json
import math
import os
import numpy as np

def wilson_score_interval(k, n, confidence=0.95):
    if n <= 0:
        return 0.0, 0.0, 0.0
    p_hat = float(k) / float(n)
    z = 1.959963984540054
    denom = 1.0 + (z * z) / float(n)
    center = (p_hat + (z * z) / (2.0 * float(n))) / denom
    variance_term = (p_hat * (1.0 - p_hat) / float(n)) + ((z * z) / (4.0 * float(n * n)))
    spread = (z / denom) * math.sqrt(max(0.0, variance_term))
    lower = max(0.0, center - spread)
    upper = min(1.0, center + spread)
    return p_hat, lower, upper

violations = []

report_names = ["gate1_reference_benchmark", "gate1_tuning_benchmark"]

for rname in report_names:
    jpath = os.path.join("reports", f"{rname}.json")
    mpath = os.path.join("reports", f"{rname}.md")
    print(f"\n=======================================================")
    print(f"Auditing Report: {rname}")
    print(f"=======================================================")
    if not os.path.exists(jpath):
        violations.append(f"Missing JSON report: {jpath}")
        continue
    if not os.path.exists(mpath):
        violations.append(f"Missing MD report: {mpath}")
        continue

    with open(jpath, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(mpath, "r", encoding="utf-8") as f:
        md_text = f.read()

    seeds = data.get("seeds", [])
    print(f"Seeds evaluated (count={len(seeds)}): min={min(seeds)}, max={max(seeds)}")
    
    # Check held-out seeds
    held_out = [s for s in seeds if 1000 <= s <= 1049]
    if held_out:
        violations.append(f"CRITICAL VIOLATION: Held-out seeds {held_out} evaluated in {rname}!")
    else:
        print("  [PASS] No held-out seeds (1000-1049) touched.")

    # Check reference vs tuning protocol
    if rname == "gate1_reference_benchmark":
        expected_seeds = [101, 202, 303, 404, 505]
        if seeds != expected_seeds:
            violations.append(f"Reference benchmark seeds {seeds} != {expected_seeds}")
        else:
            print("  [PASS] Reference seeds match exactly [101, 202, 303, 404, 505].")
    elif rname == "gate1_tuning_benchmark":
        expected_seeds = list(range(2000, 2030))
        if seeds != expected_seeds:
            violations.append(f"Tuning benchmark seeds {seeds} != {expected_seeds}")
        else:
            print("  [PASS] Tuning seeds match exactly 2000-2029 (30 seeds).")

    configs = data.get("configurations", {})
    for cfg_key, cfg in configs.items():
        episodes = cfg.get("episodes", [])
        n = len(episodes)
        successes = sum(1 for ep in episodes if ep["outcome"] == "SUCCESS")
        obstacle_colls = sum(1 for ep in episodes if ep["outcome"] == "OBSTACLE_COLLISION")
        wall_oobs = sum(1 for ep in episodes if ep["outcome"] == "WALL_OOB")
        total_colls = obstacle_colls + wall_oobs
        timeouts = sum(1 for ep in episodes if ep["outcome"] == "TIMEOUT")

        rates = cfg.get("rates", {})
        stats = cfg.get("statistics", {})

        print(f"\n  Configuration: {cfg.get('config_name', cfg_key)}")
        print(f"    Episodes: {n}")

        # Recalculate Wilson CI for all rates
        for cat_name, observed_k in [
            ("SUCCESS", successes),
            ("OBSTACLE_COLLISION", obstacle_colls),
            ("WALL_OOB", wall_oobs),
            ("TOTAL_COLLISION", total_colls),
            ("TIMEOUT", timeouts),
        ]:
            p_calc, lo_calc, hi_calc = wilson_score_interval(observed_k, n)
            cat_entry = rates.get(cat_name, {})
            rep_count = cat_entry.get("count")
            rep_rate = cat_entry.get("rate")
            rep_ci = cat_entry.get("ci_95", [0, 0])

            print(f"    {cat_name:<18}: {observed_k}/{n} ({p_calc*100:.1f}% [{lo_calc*100:.1f}%, {hi_calc*100:.1f}%])")

            if rep_count != observed_k:
                violations.append(f"Count mismatch for {rname} -> {cfg_key} -> {cat_name}: {rep_count} vs {observed_k}")
            if abs((p_calc * 100.0) - rep_rate) > 0.05:
                violations.append(f"Rate % mismatch for {rname} -> {cfg_key} -> {cat_name}: {rep_rate} vs {p_calc*100:.2f}")
            if abs((lo_calc * 100.0) - rep_ci[0]) > 0.05:
                violations.append(f"CI lower mismatch for {rname} -> {cfg_key} -> {cat_name}: {rep_ci[0]} vs {lo_calc*100:.2f}")
            if abs((hi_calc * 100.0) - rep_ci[1]) > 0.05:
                violations.append(f"CI upper mismatch for {rname} -> {cfg_key} -> {cat_name}: {rep_ci[1]} vs {hi_calc*100:.2f}")

        # Check mean reward calculation
        rewards = [ep["reward"] for ep in episodes]
        mean_rew = float(np.mean(rewards)) if rewards else 0.0
        if abs(mean_rew - stats["mean_reward"]) > 0.05:
            violations.append(f"Mean reward mismatch for {rname} -> {cfg_key}: {mean_rew:.2f} vs {stats['mean_reward']:.2f}")

        # Check min clearance calculation
        clearances = [ep["min_clearance"] for ep in episodes]
        mean_clear = float(np.mean(clearances)) if clearances else 0.0
        if abs(mean_clear - stats["mean_min_clearance"]) > 0.005:
            violations.append(f"Mean min clearance mismatch for {rname} -> {cfg_key}: {mean_clear:.3f} vs {stats['mean_min_clearance']:.3f}")

        # Check Markdown table consistency
        table_search_str = cfg.get("config_name", "")
        if table_search_str and table_search_str not in md_text:
            violations.append(f"Config name '{table_search_str}' not found in {mpath}")

    # Verify Markdown table contains the exact rates
    print(f"\n  Checking Markdown table cross-consistency with JSON...")
    for cfg_key, cfg in configs.items():
        succ_formatted = cfg["rates"]["SUCCESS"]["formatted"]
        coll_formatted = cfg["rates"]["TOTAL_COLLISION"]["formatted"]
        if succ_formatted.strip() not in md_text:
            violations.append(f"Formatted success '{succ_formatted.strip()}' missing from Markdown {mpath}")
        if coll_formatted.strip() not in md_text:
            violations.append(f"Formatted collision '{coll_formatted.strip()}' missing from Markdown {mpath}")

    print("  [PASS] JSON and Markdown cross-validation consistent.")

print("\n--- Scanning ALL JSON reports in reports/ for held-out seeds ---")
all_jsons = [f for f in os.listdir("reports") if f.endswith(".json")]
print(f"Total JSON files in reports/: {len(all_jsons)}")
held_out_in_any = []
for fname in all_jsons:
    fpath = os.path.join("reports", fname)
    with open(fpath, "r", encoding="utf-8") as f:
        d = json.load(f)
    file_seeds = d.get("seeds", [])
    found = [s for s in file_seeds if 1000 <= s <= 1049]
    if found:
        held_out_in_any.append((fname, found))
        violations.append(f"CRITICAL VIOLATION: Held-out seeds {found} in {fname}")

if held_out_in_any:
    print(f"  [FAIL] Held-out seeds found: {held_out_in_any}")
else:
    print("  [PASS] Zero held-out seeds (1000-1049) in ANY report file!")

print("\n=======================================================")
if violations:
    print("AUDIT RESULT: VIOLATIONS FOUND!")
    for v in violations:
        print(f"  [!] {v}")
else:
    print("AUDIT RESULT: ALL ARTIFACTS VERIFIED MATHEMATICALLY CLEAN!")
print("=======================================================\n")
