"""Kinematics for a 2-link planar arm.

The shoulder sits at the origin. Joint angles are in radians:

    theta1  angle of the upper arm, measured from the +x axis
    theta2  angle of the forearm relative to the upper arm

Forward kinematics: joint angles -> positions of the elbow and the tool.
Inverse kinematics: a tool position (x, y) -> the joint angles that reach it.
"""

import math


def forward_kinematics(theta1, theta2, upper_arm, forearm):
    """Return ((elbow_x, elbow_y), (tool_x, tool_y))."""
    elbow = (upper_arm * math.cos(theta1), upper_arm * math.sin(theta1))
    tool = (
        elbow[0] + forearm * math.cos(theta1 + theta2),
        elbow[1] + forearm * math.sin(theta1 + theta2),
    )
    return elbow, tool


def inverse_kinematics(x, y, upper_arm, forearm, elbow_up=True):
    """Return (theta1, theta2) that put the tool at (x, y).

    Uses the law of cosines. A reachable point usually has two solutions,
    elbow-up and elbow-down; `elbow_up` picks between them.
    Raises ValueError if (x, y) is out of reach.
    """
    distance_sq = x * x + y * y
    cos_theta2 = (distance_sq - upper_arm**2 - forearm**2) / (2 * upper_arm * forearm)

    if cos_theta2 < -1 - 1e-9 or cos_theta2 > 1 + 1e-9:
        raise ValueError(f"({x}, {y}) is out of reach")
    cos_theta2 = max(-1.0, min(1.0, cos_theta2))   # guard against rounding

    theta2 = math.acos(cos_theta2)
    if elbow_up:
        theta2 = -theta2

    theta1 = math.atan2(y, x) - math.atan2(
        forearm * math.sin(theta2), upper_arm + forearm * math.cos(theta2)
    )
    return theta1, theta2


def shortest_angle(start, end):
    """The signed change from `start` to `end` along the shorter way round."""
    return (end - start + math.pi) % (2 * math.pi) - math.pi


def inverse_kinematics_elbow_above(x, y, upper_arm, forearm):
    """Like inverse_kinematics, but always picks the solution whose elbow is
    higher, so the arm never folds down into the table it stands on."""
    options = [inverse_kinematics(x, y, upper_arm, forearm, elbow_up=choice) for choice in (True, False)]
    return max(options, key=lambda angles: math.sin(angles[0]))
