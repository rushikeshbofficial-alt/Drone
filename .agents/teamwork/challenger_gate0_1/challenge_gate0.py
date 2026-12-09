"""
challenge_gate0.py - Empirical Adversarial Test Suite for Gate 0
Author: Challenger 1 (EMPIRICAL CHALLENGER)

Tests:
1. Property Accessor Isolation & Mutation Stress Tests (External Immutability):
   - Access each property (`drone_pos`, `drone_vel`, `drone_orientation`, `drone_orn`, `last_depth_image`,
     `last_depth_map`, `obstacle_positions`, `obstacle_geometries`, `obstacle_ids`, `goal_position`,
     `start_position`, `arena_bounds`).
   - Attempt aggressive mutation attacks (in-place index assignment, slice assignment, list clearing/mutating).
   - Check if internal state remains strictly isolated.
2. Stopping Dynamics Verification (0.000m Stopping Distance Claim):
   - Accelerate drone to maximum velocity across single and coupled 3D axes.
   - Command zero action [0, 0, 0, 0].
   - Measure immediate velocity drop (t = 1 step) and displacement distance.
   - Stress-test sustained zero action (50 steps) for any drift or physics instability.
3. Adversarial Property Encapsulation Side-Effect Probing:
   - Check if internal class methods that use subscript assignment (`self.drone_orn[2] += ...`)
     silently fail due to returning defensive copies.
   - Check if internal list accumulation (`self.obstacle_ids.append(...)`) silently fails
     due to returning defensive copies.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import numpy as np
from environment import IndoorDroneNavEnv, PYBULLET_AVAILABLE


class TestGate0EmpiricalChallenge(unittest.TestCase):

    def setUp(self):
        self.env = IndoorDroneNavEnv(gui=False, seed=42, max_steps=200)
        self.obs, self.info = self.env.reset(seed=42)

    def tearDown(self):
        self.env.close()

    # ══════════════════════════════════════════════════════════════════════════
    # 1. PROPERTY ACCESSOR MUTATION ATTACKS (DEFENSIVE COPY VERIFICATION)
    # ══════════════════════════════════════════════════════════════════════════

    def test_drone_pos_mutation_attack(self):
        """Adversarial mutation of drone_pos returned array must not affect env state."""
        pos = self.env.drone_pos
        self.assertIsInstance(pos, np.ndarray)
        self.assertEqual(pos.shape, (3,))
        self.assertEqual(pos.dtype, np.float32)

        original_pos = pos.copy()
        pos[0] = 999.0
        pos[1] = -888.0
        pos[2] = 777.0

        current_pos = self.env.drone_pos
        np.testing.assert_allclose(current_pos, original_pos, err_msg="Mutation of drone_pos leaked into env state!")
        if hasattr(self.env, "_drone_pos"):
            np.testing.assert_allclose(self.env._drone_pos, original_pos, err_msg="Internal _drone_pos was mutated!")

    def test_drone_vel_mutation_attack(self):
        """Adversarial mutation of drone_vel returned array must not affect env state."""
        self.env.step(np.array([0.5, 0.5, 0.0, 0.0], dtype=np.float32))
        vel = self.env.drone_vel
        original_vel = vel.copy()
        self.assertFalse(np.all(original_vel == 0.0))

        vel[:] = -999.0
        current_vel = self.env.drone_vel
        np.testing.assert_allclose(current_vel, original_vel, err_msg="Mutation of drone_vel leaked into env state!")
        if hasattr(self.env, "_drone_vel"):
            np.testing.assert_allclose(self.env._drone_vel, original_vel, err_msg="Internal _drone_vel was mutated!")

    def test_drone_orientation_mutation_attack(self):
        """Adversarial mutation of drone_orientation must not affect internal state."""
        orn = self.env.drone_orientation
        original_orn = orn.copy()
        orn[:] = 42.0

        current_orn = self.env.drone_orientation
        np.testing.assert_allclose(current_orn, original_orn, err_msg="Mutation of drone_orientation leaked into env state!")

    def test_drone_orn_mutation_attack(self):
        """Adversarial mutation of drone_orn must not affect internal state."""
        orn = self.env.drone_orn
        original_orn = orn.copy()
        orn[:] = 123.45

        current_orn = self.env.drone_orn
        np.testing.assert_allclose(current_orn, original_orn, err_msg="Mutation of drone_orn leaked into env state!")
        if hasattr(self.env, "_drone_orn"):
            np.testing.assert_allclose(self.env._drone_orn, original_orn, err_msg="Internal _drone_orn was mutated!")

    def test_last_depth_image_mutation_attack(self):
        """Adversarial mutation of last_depth_image must not affect internal state."""
        depth = self.env.last_depth_image
        self.assertEqual(depth.shape, (84, 84))
        self.assertEqual(depth.dtype, np.float32)

        original_depth = depth.copy()
        depth[:] = -1.0
        depth[0, 0] = 9999.0

        current_depth = self.env.last_depth_image
        np.testing.assert_allclose(current_depth, original_depth, err_msg="Mutation of last_depth_image leaked into env state!")

        self.env.step(np.array([0.0, 0.5, 0.0, 0.0], dtype=np.float32))
        depth_after_step = self.env.last_depth_image
        original_step_depth = depth_after_step.copy()
        depth_after_step[:] = 0.0
        np.testing.assert_allclose(self.env.last_depth_image, original_step_depth, err_msg="Post-step depth image mutated!")

    def test_last_depth_map_mutation_attack(self):
        """Adversarial mutation of last_depth_map must not affect internal state."""
        self.env.step(np.array([0.0, 0.1, 0.0, 0.0], dtype=np.float32))
        dmap = self.env.last_depth_map
        self.assertIsNotNone(dmap)
        orig_map = dmap.copy()
        dmap[:] = 999.0

        np.testing.assert_allclose(self.env.last_depth_map, orig_map, err_msg="last_depth_map mutated!")

    def test_obstacle_positions_mutation_attack(self):
        """Adversarial mutation of obstacle_positions list and elements must not affect env state."""
        positions = self.env.obstacle_positions
        self.assertIsInstance(positions, list)
        self.assertGreater(len(positions), 0)

        orig_first = positions[0].copy()
        positions[0][:] = 999.0
        positions.clear()

        new_positions = self.env.obstacle_positions
        self.assertGreater(len(new_positions), 0, "List clearing mutated internal obstacle positions!")
        np.testing.assert_allclose(new_positions[0], orig_first, err_msg="Element mutation leaked into obstacle positions!")

    def test_obstacle_geometries_deep_mutation_attack(self):
        """Adversarial deep mutation of obstacle_geometries must not affect internal specs."""
        geoms = self.env.obstacle_geometries
        self.assertIsInstance(geoms, list)
        self.assertGreater(len(geoms), 0)

        geoms[0]["pos"] = [999.0, 999.0, 999.0]
        geoms[0]["color"] = (0, 0, 0)
        geoms.append({"type": "fake_obstacle"})

        new_geoms = self.env.obstacle_geometries
        self.assertNotEqual(len(new_geoms), len(geoms))
        self.assertNotEqual(new_geoms[0]["pos"], [999.0, 999.0, 999.0])
        self.assertNotEqual(self.env.obstacle_specs[0]["pos"], [999.0, 999.0, 999.0])

    def test_obstacle_ids_mutation_attack(self):
        """Adversarial mutation of obstacle_ids list must not affect internal state."""
        ids = self.env.obstacle_ids
        self.assertIsInstance(ids, list)
        orig_ids = list(ids)

        ids.append(999999)
        if len(ids) > 1:
            ids[0] = -1

        self.assertEqual(self.env.obstacle_ids, orig_ids)

    def test_goal_and_start_position_mutation_attack(self):
        """Adversarial mutation of goal_position and start_position."""
        goal = self.env.goal_position
        orig_goal = goal.copy()
        goal[:] = 0.0
        np.testing.assert_allclose(self.env.goal_position, orig_goal)

        start = self.env.start_position
        orig_start = start.copy()
        start[:] = 0.0
        np.testing.assert_allclose(self.env.start_position, orig_start)

    def test_arena_bounds_mutation_attack(self):
        """Adversarial mutation of arena_bounds dictionary."""
        bounds = self.env.arena_bounds
        bounds["x_lim"] = 999.0
        bounds["new_key"] = "hacked"

        new_bounds = self.env.arena_bounds
        self.assertEqual(new_bounds["x_lim"], 4.6)
        self.assertNotIn("new_key", new_bounds)

    # ══════════════════════════════════════════════════════════════════════════
    # 2. STOPPING DYNAMICS VERIFICATION (0.000m STOPPING DISTANCE CLAIM)
    # ══════════════════════════════════════════════════════════════════════════

    def test_immediate_stopping_dynamics_forward(self):
        """Accelerate forward at max speed (vy = +3.0 m/s), then apply [0,0,0,0]."""
        accel_action = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)
        for _ in range(5):
            self.env.step(accel_action)

        vel_before_stop = self.env.drone_vel.copy()
        pos_before_stop = self.env.drone_pos.copy()

        self.assertAlmostEqual(float(vel_before_stop[1]), 3.0, places=4, msg="Drone failed to accelerate to 3.0 m/s")

        # Command instantaneous stop: [0, 0, 0, 0]
        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        obs, reward, term, trunc, info = self.env.step(zero_action)

        vel_after_stop = self.env.drone_vel.copy()
        pos_after_stop = self.env.drone_pos.copy()

        displacement = float(np.linalg.norm(pos_after_stop - pos_before_stop))
        speed_after = float(np.linalg.norm(vel_after_stop))

        self.assertEqual(speed_after, 0.0, f"Drone velocity not zero after stop: {vel_after_stop}")
        self.assertEqual(displacement, 0.0, f"Drone drifted during zero action step: displacement={displacement:.6f} m")

    def test_immediate_stopping_dynamics_diagonal_3d(self):
        """Accelerate along all 3 axes simultaneously, then apply [0,0,0,0]."""
        accel_action = np.array([1.0, 1.0, 1.0, 0.0], dtype=np.float32)
        for _ in range(3):
            self.env.step(accel_action)

        vel_before_stop = self.env.drone_vel.copy()
        pos_before_stop = self.env.drone_pos.copy()

        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(zero_action)

        vel_after_stop = self.env.drone_vel.copy()
        pos_after_stop = self.env.drone_pos.copy()

        displacement = float(np.linalg.norm(pos_after_stop - pos_before_stop))
        speed_after = float(np.linalg.norm(vel_after_stop))

        self.assertEqual(speed_after, 0.0)
        self.assertEqual(displacement, 0.0)

    def test_sustained_zero_action_stability(self):
        """Verify that holding [0,0,0,0] for 50 steps produces zero drift and constant position."""
        accel_action = np.array([-0.8, 0.6, 0.4, 0.0], dtype=np.float32)
        self.env.step(accel_action)

        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(zero_action)
        stopped_pos = self.env.drone_pos.copy()

        for step in range(50):
            self.env.step(zero_action)
            current_pos = self.env.drone_pos.copy()
            drift = float(np.linalg.norm(current_pos - stopped_pos))
            self.assertEqual(drift, 0.0, f"Drift detected at step {step}: drift={drift:.6f} m")
            self.assertEqual(float(np.linalg.norm(self.env.drone_vel)), 0.0)

    # ══════════════════════════════════════════════════════════════════════════
    # 3. ADVERSARIAL INTEGRITY PROBING (DEFECT REPRODUCTION)
    # ══════════════════════════════════════════════════════════════════════════

    def test_reproduce_defect_yaw_frozen_in_analytical_mode(self):
        """
        DEFECT REPRODUCTION:
        In environment.py line 469:
            `self.drone_orn[2] += yaw_rate * self.dt`
        Because drone_orn is a property returning a defensive copy, in-place subscript
        addition modifies the discarded copy and NEVER updates self._drone_orn.
        In analytical mode (PYBULLET_AVAILABLE=False), yaw rate actions have zero effect!
        """
        initial_orn = self.env.drone_orn.copy()
        yaw_rate_cmd = 1.0  # max positive yaw rate (action[3] = 1.0 -> yaw_rate = 1.0 rad/s)
        action = np.array([0.0, 0.0, 0.0, yaw_rate_cmd], dtype=np.float32)

        for _ in range(10):
            self.env.step(action)

        final_orn = self.env.drone_orn
        yaw_change = abs(float(final_orn[2] - initial_orn[2]))
        expected_yaw_change = yaw_rate_cmd * self.env.dt * self.env.physics_substeps * 10

        # Note: If this fails, the bug is reproduced.
        self.assertGreater(
            yaw_change, 0.001,
            f"REPRODUCED DEFECT: Drone yaw angle failed to change! "
            f"Observed yaw_change={yaw_change:.6f} rad (expected ~{expected_yaw_change:.4f} rad). "
            f"Root cause: line 469 `self.drone_orn[2] += yaw_rate * self.dt` modifies a discarded "
            f"copy returned by @property def drone_orn."
        )

    def test_reproduce_defect_obstacle_ids_append_dropped(self):
        """
        DEFECT REPRODUCTION:
        In environment.py lines 178, 198, 208:
            `self.obstacle_ids.append(body)`
        Because obstacle_ids is a property returning list(val), .append() modifies
        a discarded copy, leaving internal _obstacle_ids permanently empty.
        """
        # Simulate obstacle append call pattern used in _spawn_indoor_obstacles
        self.env.obstacle_ids = []
        self.env.obstacle_ids.append(999)

        # Note: If this fails, the bug is reproduced.
        self.assertIn(
            999, self.env.obstacle_ids,
            "REPRODUCED DEFECT: self.obstacle_ids.append() modified a discarded copy! "
            "Internal list remained empty."
        )


if __name__ == "__main__":
    unittest.main()
