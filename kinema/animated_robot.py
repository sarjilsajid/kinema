"""An animated 2-link arm.

`AnimatedRobot` runs a program exactly like `TextRobot` (it prints the same
log), but also records the joint angles over time. After the program has
finished, `play()` shows the motion in a window and `save_gif()` writes it
to a file.

Motion is planned in joint space, like a real robot's joint move: both
joints start and stop together, with smooth acceleration (a cosine
profile), and `speed` sets how fast the joints turn.
"""

import math
from dataclasses import dataclass

from kinema.kinematics import forward_kinematics, inverse_kinematics_elbow_above, shortest_angle
from kinema.robot import TextRobot, format_number

FPS = 25
MAX_JOINT_SPEED = math.radians(180)   # rad/s at speed 100
GRIP_FRAMES = 6


@dataclass
class Frame:
    theta1: float
    theta2: float
    gripper: str
    caption: str
    target: tuple | None


class AnimatedRobot(TextRobot):
    def __init__(self, *args, **kwargs):
        self.frames = []
        self.targets = []
        self._caption = "start"
        super().__init__(*args, **kwargs)
        self.theta1, self.theta2 = inverse_kinematics_elbow_above(*self.position, self.upper_arm, self.forearm)
        self._hold(FPS // 2)

    # --- commands ------------------------------------------------------------

    def home(self, line):
        self._caption = f"line {line}: home"
        super().home(line)
        self._move_joints(*self.position)

    def move_to(self, x, y, line):
        self._caption = f"line {line}: move_to({format_number(x)}, {format_number(y)})"
        super().move_to(x, y, line)   # checks reach and prints
        self.targets.append((x, y))
        self._move_joints(x, y)

    def grip(self, state, line):
        self._caption = f"line {line}: grip {state}"
        super().grip(state, line)
        self._hold(GRIP_FRAMES)

    def wait(self, seconds, line):
        self._caption = f"line {line}: wait {format_number(seconds)}"
        super().wait(seconds, line)
        self._hold(round(seconds * FPS))

    def say(self, text, line):
        self._caption = f'line {line}: say "{text}"'
        super().say(text, line)
        self._hold(FPS)

    # --- motion planning ---------------------------------------------------

    def _move_joints(self, x, y):
        goal1, goal2 = inverse_kinematics_elbow_above(x, y, self.upper_arm, self.forearm)
        delta1 = shortest_angle(self.theta1, goal1)
        delta2 = shortest_angle(self.theta2, goal2)

        joint_speed = MAX_JOINT_SPEED * self.speed_percent / 100
        duration = max(abs(delta1), abs(delta2)) / joint_speed
        steps = max(2, math.ceil(duration * FPS))

        start1, start2 = self.theta1, self.theta2
        for step in range(1, steps + 1):
            # Cosine easing: smooth start and stop instead of a sudden jerk.
            s = (1 - math.cos(math.pi * step / steps)) / 2
            self.theta1 = start1 + delta1 * s
            self.theta2 = start2 + delta2 * s
            self._record()

    def _hold(self, count):
        for _ in range(max(0, count)):
            self._record()

    def _record(self):
        target = self.targets[-1] if self.targets else None
        self.frames.append(Frame(self.theta1, self.theta2, self.gripper, self._caption, target))

    # --- drawing -------------------------------------------------------------

    def _build_animation(self, title):
        import matplotlib.pyplot as plt
        from matplotlib.animation import FuncAnimation
        from matplotlib.patches import Circle

        reach = self.upper_arm + self.forearm
        fig, ax = plt.subplots(figsize=(6, 5.4))
        ax.set_xlim(-reach * 1.15, reach * 1.15)
        ax.set_ylim(-reach * 0.45, reach * 1.15)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.grid(True, color="#dddddd", linewidth=0.6)

        # Workspace: the ring of points the tool can reach.
        ax.add_patch(Circle((0, 0), reach, fill=False, linestyle="--", color="#9ab", linewidth=1))
        inner = abs(self.upper_arm - self.forearm)
        if inner > 0:
            ax.add_patch(Circle((0, 0), inner, fill=False, linestyle="--", color="#9ab", linewidth=1))
        ax.axhspan(-reach, -12, color="#eceff1", zorder=0)                                # table
        ax.plot([-30, 30], [-8, -8], color="#444", linewidth=6, solid_capstyle="butt")  # base

        for tx, ty in dict.fromkeys(self.targets):
            ax.plot(tx, ty, marker="x", color="#c44", markersize=8, mew=2)

        trail, = ax.plot([], [], color="#f39c12", linewidth=1.2, alpha=0.7)
        links, = ax.plot([], [], color="#2c3e50", linewidth=7, solid_capstyle="round")
        joints, = ax.plot([], [], "o", color="#e8eef3", markeredgecolor="#2c3e50", markersize=9, mew=2)
        finger_a, = ax.plot([], [], color="#2c3e50", linewidth=3)
        finger_b, = ax.plot([], [], color="#2c3e50", linewidth=3)
        caption = ax.text(0.02, 0.97, "", transform=ax.transAxes, va="top", family="monospace", fontsize=9,
                          bbox=dict(boxstyle="round", facecolor="white", edgecolor="#ccc"))

        trail_x, trail_y = [], []

        def draw(index):
            frame = self.frames[index]
            (ex, ey), (tx, ty) = forward_kinematics(frame.theta1, frame.theta2, self.upper_arm, self.forearm)
            if index == 0:
                trail_x.clear()
                trail_y.clear()
            trail_x.append(tx)
            trail_y.append(ty)
            trail.set_data(trail_x, trail_y)
            links.set_data([0, ex, tx], [0, ey, ty])
            joints.set_data([0, ex], [0, ey])

            # Two-finger gripper at the tool, pointing along the forearm.
            angle = frame.theta1 + frame.theta2
            ux, uy = math.cos(angle), math.sin(angle)
            px, py = -uy, ux
            half_gap = 4 if frame.gripper == "close" else 11
            for finger, side in ((finger_a, 1), (finger_b, -1)):
                bx, by = tx + side * half_gap * px, ty + side * half_gap * py
                finger.set_data([bx, bx + 14 * ux], [by, by + 14 * uy])

            caption.set_text(f"{frame.caption}\ngripper: {frame.gripper}")
            return trail, links, joints, finger_a, finger_b, caption

        animation = FuncAnimation(fig, draw, frames=len(self.frames), interval=1000 / FPS, blit=False, repeat=False)
        return fig, animation

    def play(self, title="Kinema"):
        import matplotlib.pyplot as plt

        _, animation = self._build_animation(title)
        plt.show()
        return animation

    def save_gif(self, path, title="Kinema"):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.animation import PillowWriter

        fig, animation = self._build_animation(title)
        animation.save(path, writer=PillowWriter(fps=FPS), dpi=80)
        plt.close(fig)
