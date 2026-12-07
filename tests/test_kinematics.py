"""Tests for the arm's kinematics and motion planning (no window needed)."""

import math
import unittest

from kinema.animated_robot import AnimatedRobot
from kinema.interpreter import Interpreter
from kinema.kinematics import (
    forward_kinematics,
    inverse_kinematics,
    inverse_kinematics_elbow_above,
    shortest_angle,
)
from kinema.parser import parse

L1, L2 = 120.0, 100.0


class TestKinematics(unittest.TestCase):
    def test_inverse_then_forward_returns_the_same_point(self):
        for x, y in [(120, 80), (-100, 60), (150, 130), (0, 220), (0, -50), (30, 20)]:
            for elbow_up in (True, False):
                with self.subTest(point=(x, y), elbow_up=elbow_up):
                    t1, t2 = inverse_kinematics(x, y, L1, L2, elbow_up)
                    _, (tx, ty) = forward_kinematics(t1, t2, L1, L2)
                    self.assertAlmostEqual(tx, x, places=6)
                    self.assertAlmostEqual(ty, y, places=6)

    def test_straight_arm_has_no_elbow_bend(self):
        t1, t2 = inverse_kinematics(220, 0, L1, L2)
        self.assertAlmostEqual(t1, 0)
        self.assertAlmostEqual(t2, 0)

    def test_elbow_up_and_down_are_mirror_images(self):
        _, up = inverse_kinematics(120, 80, L1, L2, elbow_up=True)
        _, down = inverse_kinematics(120, 80, L1, L2, elbow_up=False)
        self.assertAlmostEqual(up, -down)

    def test_elbow_stays_above_the_table(self):
        for x, y in [(120, 80), (-100, 60), (-150, 20), (150, 130), (-60, 150)]:
            with self.subTest(point=(x, y)):
                t1, t2 = inverse_kinematics_elbow_above(x, y, L1, L2)
                (ex, ey), (tx, ty) = forward_kinematics(t1, t2, L1, L2)
                self.assertGreaterEqual(ey, 0)
                self.assertAlmostEqual(tx, x, places=6)
                self.assertAlmostEqual(ty, y, places=6)

    def test_out_of_reach_raises(self):
        with self.assertRaises(ValueError):
            inverse_kinematics(300, 0, L1, L2)
        with self.assertRaises(ValueError):
            inverse_kinematics(5, 5, L1, L2)

    def test_shortest_angle_goes_the_short_way_round(self):
        self.assertAlmostEqual(shortest_angle(math.radians(170), math.radians(-170)), math.radians(20))


class TestAnimatedRobot(unittest.TestCase):
    def run_program(self, source):
        robot = AnimatedRobot(echo=False)
        Interpreter(robot).run(parse(source))
        return robot

    def test_motion_ends_exactly_on_target(self):
        robot = self.run_program("move_to(120, 80)")
        last = robot.frames[-1]
        _, (x, y) = forward_kinematics(last.theta1, last.theta2, L1, L2)
        self.assertAlmostEqual(x, 120, places=6)
        self.assertAlmostEqual(y, 80, places=6)

    def test_slower_speed_means_more_frames(self):
        start = len(AnimatedRobot(echo=False).frames)   # frames before any command
        fast = len(self.run_program("speed 100\nmove_to(120, 80)").frames) - start
        slow = len(self.run_program("speed 25\nmove_to(120, 80)").frames) - start
        self.assertGreater(slow, fast * 3)   # a quarter of the speed takes about 4x as long

    def test_wait_holds_still(self):
        robot = self.run_program("move_to(120, 80)\nwait 1")
        last_second = robot.frames[-25:]
        self.assertTrue(all(f.theta1 == last_second[0].theta1 for f in last_second))

    def test_gripper_state_is_recorded(self):
        robot = self.run_program("grip close")
        self.assertEqual(robot.frames[-1].gripper, "close")

    def test_text_log_is_unchanged(self):
        robot = self.run_program("home\nmove_to(120, 80)")
        self.assertEqual(robot.log, ["home     arm at (0, 220)", "move_to  arm at (120, 80)"])


if __name__ == "__main__":
    unittest.main()
