# Dead Ends Tracking

| Iteration | Approach Tried | Why It Failed | Files Touched |
|---|---|---|---|
| Gate 0 Iter 1 | Defining `@property` returning copies while internal class methods continue using `self.drone_orn[2] += ...` and `self.obstacle_ids.append(...)` | In-place subscription and list append on properties mutate ephemeral copies returned by the getter, leaving internal state `_drone_orn` and `_obstacle_ids` unmutated (freezing yaw and dropping obstacle registrations). | `environment.py` |
| Gate 0 Iter 1 | Copying baseline metrics from historical pre-commit JSON artifact into `RECON.md` | Caused discrepancies with live script execution on 5 reference seeds and 30 tuning seeds. Live execution must be the sole source of truth. | `RECON.md` |
