import json
import math
import re

def wilson_score_interval(k: int, n: int, confidence: float = 0.95):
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

def check_report(json_path, md_path):
    print(f"\n==================================================")
    print(f"Auditing: {json_path} vs {md_path}")
    print(f"==================================================")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    with open(md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    configs = data["configurations"]
    for cfg_key, cfg_data in configs.items():
        cfg_name = cfg_data["config_name"]
        print(f"\nConfiguration: {cfg_name} ({cfg_data['num_episodes']} episodes)")
        rates = cfg_data["rates"]
        for outcome, o_data in rates.items():
            k = o_data["count"]
            n = cfg_data["num_episodes"]
            p, lo, hi = wilson_score_interval(k, n)
            expected_p = round(p * 100.0, 1)
            expected_lo = round(lo * 100.0, 1)
            expected_hi = round(hi * 100.0, 1)
            
            actual_p = round(o_data["rate"], 1)
            actual_lo = round(o_data["ci_95"][0], 1)
            actual_hi = round(o_data["ci_95"][1], 1)

            p_match = math.isclose(expected_p, actual_p, abs_tol=0.1)
            lo_match = math.isclose(expected_lo, actual_lo, abs_tol=0.1)
            hi_match = math.isclose(expected_hi, actual_hi, abs_tol=0.1)

            if not (p_match and lo_match and hi_match):
                print(f"  [MISMATCH] {outcome}: count={k}/{n}. Calculated: {expected_p}% [{expected_lo}%, {expected_hi}%], JSON: {actual_p}% [{actual_lo}%, {actual_hi}%]")
            else:
                print(f"  [OK] {outcome:18s}: {actual_p:5.1f}% [{actual_lo:4.1f}%, {actual_hi:4.1f}%] ({k}/{n})")

            # Check markdown occurrence
            formatted_ci = f"[{actual_lo:4.1f}%, {actual_hi:4.1f}%]"
            # loose check in MD
            if f"({k}/{n})" not in md_text:
                print(f"    [WARN] Count ({k}/{n}) not found in MD text")

if __name__ == "__main__":
    for report_name in ["gate3_distillation_reference", "gate3_distillation_tuning", "gate3_distillation_heldout"]:
        check_report(f"reports/{report_name}.json", f"reports/{report_name}.md")
