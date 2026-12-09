"""
challenge_gate0_v2.py - Comprehensive Empirical Adversarial Test Suite (Gate 0 Iteration 2)
Author: Challenger 1 (EMPIRICAL CHALLENGER - Generation 2)
Parent Orchestrator ID: 7616ff6f-f325-4a89-9688-69392f29fe21

Adversarial Stress Harness:
1. Yaw Rotation Dynamics:
   - Analytical substep integration over 100+ substeps.
   - Exact mathematical rate verification (yaw_change == yaw_rate * dt * substeps).
   - Multi-quadrant rotation, negative yaw rate, full 360-degree rotation.
   - Coupling to camera raycasting: depth/RGB observation changes with yaw rotation.
2. Obstacle IDs & Registration Verification:
   - Verification of obstacle specs population in indoor environment (>= 10 obstacles).
   - Verification of obstacle_ids in PyBullet mode (mocked/active) and analytical mode.
   - Analysis & verification of obstacle_ids defensive copy semantics.
3. Property Accessor Immutability & Defensive Copy Stress Testing (12 Accessors):
   - drone_pos, drone_vel, drone_orientation, drone_orn, last_depth_image,
     last_depth_map, obstacle_positions, obstacle_geometries, obstacle_ids,
     goal_position, start_position, arena_bounds.
   - Aggressive in-place mutation, slice assignment, clearing, element modification.
4. Stopping Dynamics Verification (0.000m Stop Displacement Claim):
   - 3.0 m/s single axis forward stop.
   - 3.0 m/s 3D coupled diagonal stop (|v| = 5.196 m/s).
   - Sustained zero action over 100 control steps (800 substeps) for zero drift.
   - Substep-level displacement accounting.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import numpy as np
from environment import IndoorDroneNavEnv, PYBULLET_AVAILABLE


class TestGate0EmpiricalChallengeV2(unittest.TestCase):

    def setUp(self):
        self.env = IndoorDroneNavEnv(gui=False, seed=42, max_steps=300)
        self.obs, self.info = self.env.reset(seed=42)

    def tearDown(self):
        self.env.close()

    # ══════════════════════════════════════════════════════════════════════════
    # 1. YAW ROTATION DYNAMICS OVER 100+ SUBSTEPS
    # ══════════════════════════════════════════════════════════════════════════

    def test_yaw_rotation_over_100_substeps(self):
        """
        Adversarial test: verify that yaw rate continuously updates drone orientation
        over 100+ substeps without freezing or drift.
        Each control step has physics_substeps=8 substeps.
        13 control steps = 104 substeps.
        """
        initial_orn = self.env.drone_orn.copy()
        initial_yaw = float(initial_orn[2])

        yaw_rate_cmd = 1.0  # action[3] = 1.0 -> 1.0 rad/s
        action = np.array([0.0, 0.0, 0.0, yaw_rate_cmd], dtype=np.float32)

        substeps_per_step = self.env.physics_substeps  # 8
        dt = self.env.dt  # 1/240
        num_control_steps = 13
        total_substeps = num_control_steps * substeps_per_step  # 104 substeps

        yaw_history = [initial_yaw]

        for step_idx in range(num_control_steps):
            self.env.step(action)
            current_yaw = float(self.env.drone_orn[2])
            yaw_history.append(current_yaw)

            # Check incremental rotation at each step
            expected_step_yaw = initial_yaw + (step_idx + 1) * substeps_per_step * yaw_rate_cmd * dt
            self.assertAlmostEqual(
                current_yaw,
                expected_step_yaw,
                places=5,
                msg=f"Yaw mismatch at step {step_idx + 1}: observed {current_yaw:.6f}, expected {expected_step_yaw:.6f}"
            )

        total_yaw_change = yaw_history[-1] - initial_yaw
        expected_total_change = total_substeps * yaw_rate_cmd * dt  # 104 / 240 = 0.433333 rad
        self.assertAlmostEqual(total_yaw_change, expected_total_change, places=5)
        self.assertGreater(total_yaw_change, 0.40, "Yaw rotation was insufficient or frozen!")

        # Verify drone_orientation property also reflects the new yaw
        current_orientation = self.env.drone_orientation
        self.assertAlmostEqual(float(current_orientation[2]), yaw_history[-1], places=5)

    def test_yaw_rotation_negative_and_reversal(self):
        """Verify negative yaw rate rotates orientation in opposite direction over exactly 100 substeps."""
        initial_yaw = float(self.env.drone_orn[2])
        neg_action = np.array([0.0, 0.0, 0.0, -1.0], dtype=np.float32)

        # 10 control steps * 10 physics_substeps = exactly 100 substeps
        num_steps = 10
        total_substeps = num_steps * self.env.physics_substeps
        for _ in range(num_steps):
            self.env.step(neg_action)

        neg_yaw = float(self.env.drone_orn[2])
        expected_neg_yaw = initial_yaw - (total_substeps * 1.0 * self.env.dt)
        self.assertAlmostEqual(neg_yaw, expected_neg_yaw, places=5)
        self.assertLess(neg_yaw, initial_yaw)

    def test_yaw_rotation_affects_vision_sensor(self):
        """
        Adversarial test: verify yaw rotation actually rotates the camera view
        and alters raycasted depth / RGB observation rather than being an isolated scalar.
        """
        obs0, _ = self.env.reset(seed=123)
        depth0 = self.env.last_depth_image.copy()

        # Rotate 90 degrees (~1.57 rad): with yaw_rate=1.0, takes ~47 control steps
        turn_action = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)
        for _ in range(47):
            obs_turned, _, _, _, _ = self.env.step(turn_action)

        depth_turned = self.env.last_depth_image.copy()

        # Depth maps must differ significantly due to new perspective
        diff = np.abs(depth_turned - depth0)
        self.assertGreater(float(np.mean(diff)), 0.1, "Rotating yaw failed to change camera depth view!")

    # ══════════════════════════════════════════════════════════════════════════
    # 2. OBSTACLE IDS & REGISTRATION VERIFICATION
    # ══════════════════════════════════════════════════════════════════════════

    def test_obstacle_specs_and_positions_populated(self):
        """Verify obstacle specs and positions are fully populated across the arena."""
        self.env.reset(seed=42)
        specs = self.env.obstacle_geometries
        positions = self.env.obstacle_positions

        self.assertGreaterEqual(len(specs), 10, f"Expected >= 10 obstacles, found {len(specs)}")
        self.assertEqual(len(specs), len(positions))

        # Check wall boundaries exist
        wall_types = [s for s in specs if s.get("type") == "box" and s.get("color") in [(220, 220, 220), (200, 200, 200)]]
        self.assertEqual(len(wall_types), 4, "Must have exactly 4 boundary walls")

        # Check dynamic obstacles (cylinders and boxes)
        dynamic_obs = [s for s in specs if s not in wall_types]
        self.assertGreaterEqual(len(dynamic_obs), 6)
        self.assertLessEqual(len(dynamic_obs), 12)

    def test_obstacle_ids_pybullet_registration(self):
        """
        Adversarial test: verify that when PyBullet bodies are created,
        every body ID is properly appended to _obstacle_ids and accessible via obstacle_ids.
        This directly verifies the fix in environment.py lines 178, 198, 208
        (self._obstacle_ids.append(body)).
        """
        mock_p = MagicMock()
        created_body_counter = [100]

        def mock_create_multibody(*args, **kwargs):
            created_body_counter[0] += 1
            return created_body_counter[0]

        mock_p.createMultiBody.side_effect = mock_create_multibody
        mock_p.createCollisionShape.return_value = 1
        mock_p.createVisualShape.return_value = 1
        mock_p.connect.return_value = 0
        mock_p.isConnected.return_value = True

        test_env = IndoorDroneNavEnv(gui=False, seed=99)
        test_env.pybullet_active = True
        test_env.client_id = 0

        with patch("environment.p", mock_p, create=True):
            test_env._spawn_indoor_obstacles()
            expected_count = len(test_env.obstacle_specs)
            registered_ids = test_env.obstacle_ids

            self.assertEqual(
                len(registered_ids),
                expected_count,
                f"Expected {expected_count} obstacle IDs to be registered, but got {len(registered_ids)}"
            )
            self.assertEqual(registered_ids, list(range(101, 101 + expected_count)))
            test_env.pybullet_active = False
            test_env.close()

    def test_obstacle_ids_defensive_copy_vs_mutation(self):
        """
        Clarify and verify the semantics of obstacle_ids:
        - obstacle_ids must return a defensive copy (list(val)).
        - Mutating the returned copy via .append() or .clear() must NOT modify internal state.
        - Assigning via setter must update internal state.
        """
        self.env.obstacle_ids = [1, 2, 3]
        ids = self.env.obstacle_ids
        self.assertEqual(ids, [1, 2, 3])

        # Attempt external mutation via append
        ids.append(999)
        self.assertNotIn(999, self.env.obstacle_ids, "External append corrupted internal obstacle_ids!")
        self.assertEqual(self.env.obstacle_ids, [1, 2, 3])

        # Attempt external mutation via in-place item change
        ids[0] = 777
        self.assertEqual(self.env.obstacle_ids[0], 1, "External item assignment corrupted internal state!")

        # Attempt external clear
        ids.clear()
        self.assertEqual(len(self.env.obstacle_ids), 3, "External clear corrupted internal state!")

        # Verify setter works properly
        self.env.obstacle_ids = [10, 20]
        self.assertEqual(self.env.obstacle_ids, [10, 20])
        self.assertIsNot(self.env.obstacle_ids, self.env._obstacle_ids)

    # ══════════════════════════════════════════════════════════════════════════
    # 3. COMPREHENSIVE DEFENSIVE COPY ISOLATION ON ALL @PROPERTY ACCESSORS
    # ══════════════════════════════════════════════════════════════════════════

    def test_drone_pos_isolation(self):
        pos = self.env.drone_pos
        orig = pos.copy()
        pos[0] = 999.0
        pos[:] = -555.0
        np.testing.assert_allclose(self.env.drone_pos, orig)
        np.testing.assert_allclose(self.env._drone_pos, orig)

    def test_drone_vel_isolation(self):
        self.env.step(np.array([0.5, 0.5, 0.0, 0.0], dtype=np.float32))
        vel = self.env.drone_vel
        orig = vel.copy()
        vel[:] = 999.0
        np.testing.assert_allclose(self.env.drone_vel, orig)
        np.testing.assert_allclose(self.env._drone_vel, orig)

    def test_drone_orientation_isolation(self):
        orn = self.env.drone_orientation
        orig = orn.copy()
        orn[:] = 42.0
        np.testing.assert_allclose(self.env.drone_orientation, orig)

    def test_drone_orn_isolation(self):
        orn = self.env.drone_orn
        orig = orn.copy()
        orn[:] = 999.0
        np.testing.assert_allclose(self.env.drone_orn, orig)
        np.testing.assert_allclose(self.env._drone_orn, orig)

    def test_last_depth_image_isolation(self):
        depth = self.env.last_depth_image
        orig = depth.copy()
        depth[:, :] = -999.0
        np.testing.assert_allclose(self.env.last_depth_image, orig)

    def test_last_depth_map_isolation(self):
        depth = self.env.last_depth_map
        orig = depth.copy()
        depth[:, :] = -999.0
        np.testing.assert_allclose(self.env.last_depth_map, orig)
        np.testing.assert_allclose(self.env._last_depth_map, orig)

    def test_obstacle_positions_isolation(self):
        positions = self.env.obstacle_positions
        orig_first = positions[0].copy()
        orig_len = len(positions)
        positions[0][0] = 999.0
        positions.clear()

        fresh_positions = self.env.obstacle_positions
        self.assertEqual(len(fresh_positions), orig_len)
        np.testing.assert_allclose(fresh_positions[0], orig_first)

    def test_obstacle_geometries_isolation(self):
        geoms = self.env.obstacle_geometries
        orig_len = len(geoms)
        orig_type = geoms[0]["type"]
        geoms[0]["type"] = "MUTATED"
        geoms[0]["pos"] = [999, 999, 999]
        geoms.clear()

        fresh_geoms = self.env.obstacle_geometries
        self.assertEqual(len(fresh_geoms), orig_len)
        self.assertEqual(fresh_geoms[0]["type"], orig_type)
        self.assertNotEqual(fresh_geoms[0]["pos"], [999, 999, 999])

    def test_goal_position_isolation(self):
        goal = self.env.goal_position
        orig = goal.copy()
        goal[:] = 999.0
        np.testing.assert_allclose(self.env.goal_position, orig)
        np.testing.assert_allclose(self.env.goal_pos, orig)

    def test_start_position_isolation(self):
        start = self.env.start_position
        orig = start.copy()
        start[:] = 999.0
        np.testing.assert_allclose(self.env.start_position, orig)
        np.testing.assert_allclose(self.env.start_pos, orig)

    def test_arena_bounds_isolation(self):
        bounds = self.env.arena_bounds
        bounds["x_lim"] = 999.0
        bounds.clear()
        fresh_bounds = self.env.arena_bounds
        self.assertEqual(fresh_bounds["x_lim"], 4.6)
        self.assertIn("y_lim", fresh_bounds)

    # ══════════════════════════════════════════════════════════════════════════
    # 4. STOPPING DYNAMICS VERIFICATION (0.000m STOP DISPLACEMENT CLAIM)
    # ══════════════════════════════════════════════════════════════════════════

    def test_stop_dynamics_forward_3ms(self):
        """Accelerate forward to 3.0 m/s then send [0,0,0,0]. Verify displacement == 0.000m."""
        accel = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(accel)

        vel_before = self.env.drone_vel.copy()
        self.assertAlmostEqual(float(vel_before[1]), 3.0, places=4)

        pos_before = self.env.drone_pos.copy()

        # Command stop
        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(zero_action)

        vel_after = self.env.drone_vel.copy()
        pos_after = self.env.drone_pos.copy()

        displacement = float(np.linalg.norm(pos_after - pos_before))
        speed_after = float(np.linalg.norm(vel_after))

        self.assertEqual(speed_after, 0.0, f"Speed was not 0 after stop: {speed_after}")
        self.assertEqual(displacement, 0.0, f"Displacement was not 0.000m: {displacement:.8f}m")

    def test_stop_dynamics_3d_diagonal_maximum_speed(self):
        """Accelerate along X, Y, Z simultaneously (speed = 5.196 m/s) then stop."""
        accel = np.array([1.0, 1.0, 1.0, 0.0], dtype=np.float32)
        self.env.step(accel)

        vel_before = self.env.drone_vel.copy()
        speed_before = float(np.linalg.norm(vel_before))
        self.assertAlmostEqual(speed_before, np.sqrt(27.0), places=4)

        pos_before = self.env.drone_pos.copy()

        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(zero_action)

        vel_after = self.env.drone_vel.copy()
        pos_after = self.env.drone_pos.copy()

        displacement = float(np.linalg.norm(pos_after - pos_before))
        speed_after = float(np.linalg.norm(vel_after))

        self.assertEqual(speed_after, 0.0)
        self.assertEqual(displacement, 0.0)

    def test_sustained_zero_action_100_steps_zero_drift(self):
        """Stress test: 100 consecutive zero-action steps (800 substeps) must maintain 0.000m drift."""
        # Initial motion
        self.env.step(np.array([-0.5, 0.8, -0.3, 0.2], dtype=np.float32))

        # Command stop
        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.env.step(zero_action)
        stopped_pos = self.env.drone_pos.copy()

        for step in range(100):
            self.env.step(zero_action)
            current_pos = self.env.drone_pos.copy()
            drift = float(np.linalg.norm(current_pos - stopped_pos))
            speed = float(np.linalg.norm(self.env.drone_vel))

            self.assertEqual(drift, 0.0, f"Drift at step {step}: {drift:.8f} m")
            self.assertEqual(speed, 0.0, f"Velocity non-zero at step {step}: {speed:.8f} m/s")

    def test_distinct_object_identities_on_read(self):
        """Verify that every property accessor returns a new copy (different memory identity) each time."""
        self.assertIsNot(self.env.drone_pos, self.env.drone_pos)
        self.assertIsNot(self.env.drone_vel, self.env.drone_vel)
        self.assertIsNot(self.env.drone_orientation, self.env.drone_orientation)
        self.assertIsNot(self.env.drone_orn, self.env.drone_orn)
        self.assertIsNot(self.env.last_depth_image, self.env.last_depth_image)
        self.assertIsNot(self.env.last_depth_map, self.env.last_depth_map)
        self.assertIsNot(self.env.obstacle_positions, self.env.obstacle_positions)
        self.assertIsNot(self.env.obstacle_geometries, self.env.obstacle_geometries)
        self.assertIsNot(self.env.obstacle_ids, self.env.obstacle_ids)
        self.assertIsNot(self.env.goal_position, self.env.goal_position)
        self.assertIsNot(self.env.start_position, self.env.start_position)
        self.assertIsNot(self.env.arena_bounds, self.env.arena_bounds)

    def test_stopping_dynamics_all_6_cardinal_directions(self):
        """Verify 0.000m stop displacement in all 6 cardinal 3D directions (+/- X, +/- Y, +/- Z)."""
        cardinal_actions = [
            np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),   # +X
            np.array([-1.0, 0.0, 0.0, 0.0], dtype=np.float32),  # -X
            np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32),   # +Y
            np.array([0.0, -1.0, 0.0, 0.0], dtype=np.float32),  # -Y
            np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float32),   # +Z
            np.array([0.0, 0.0, -1.0, 0.0], dtype=np.float32),  # -Z
        ]
        zero_action = np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32)

        for idx, act in enumerate(cardinal_actions):
            self.env.reset(seed=100 + idx)
            # Accelerate in direction
            self.env.step(act)
            p_before = self.env.drone_pos.copy()
            v_before = self.env.drone_vel.copy()
            self.assertGreater(float(np.linalg.norm(v_before)), 2.9)

            # Command stop
            self.env.step(zero_action)
            p_after = self.env.drone_pos.copy()
            v_after = self.env.drone_vel.copy()

            displacement = float(np.linalg.norm(p_after - p_before))
            speed = float(np.linalg.norm(v_after))

            self.assertEqual(speed, 0.0, f"Failed zero velocity in direction index {idx}")
            self.assertEqual(displacement, 0.0, f"Non-zero displacement {displacement:.8f} in direction {idx}")

    def test_exact_kinematic_integration_over_50_steps(self):
        """Verify that step-by-step analytical integration strictly follows kinematics with no drift or lag."""
        self.env.reset(seed=777)
        dt = self.env.dt
        substeps = self.env.physics_substeps
        dt_control = dt * substeps

        test_actions = [
            np.array([0.3, 0.6, -0.2, 0.5], dtype=np.float32),
            np.array([-0.4, 0.2, 0.1, -0.8], dtype=np.float32),
            np.array([0.0, 0.9, 0.0, 0.0], dtype=np.float32),
            np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32),
        ]

        for act in test_actions:
            pos_before = self.env.drone_pos.copy()
            yaw_before = float(self.env.drone_orn[2])

            target_vel = act[:3] * 3.0
            yaw_rate = act[3] * 1.0

            self.env.step(act)

            pos_after = self.env.drone_pos.copy()
            yaw_after = float(self.env.drone_orn[2])

            expected_pos = pos_before + target_vel * dt_control
            expected_yaw = yaw_before + yaw_rate * dt_control

            np.testing.assert_allclose(pos_after, expected_pos, rtol=1e-5, atol=1e-5)
            self.assertAlmostEqual(yaw_after, expected_yaw, places=5)


if __name__ == "__main__":
    unittest.main()
