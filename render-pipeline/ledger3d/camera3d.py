"""ledger3d.camera3d — a perspective camera that keeps the existing 2D layout intact.

World convention (matches the Pillow pipeline's screen space):
  * x grows right (0..1920), y grows DOWN (0..1080), GROUND y = 812.
  * z grows TOWARD the viewer.  The data board lives on the z = 0 plane and the
    default camera is placed so that the z = 0 plane projects 1:1 onto the
    1920x1080 frame — every existing scene coordinate keeps its meaning and the
    claim checker stays valid.  Depth comes from the room (z < 0, behind the
    board) and from the presenter (z > 0, in front of it).

Camera moves are keyframed (eye, target, fov) with eased interpolation, so a
shot is a pure function of time — scrub-safe like everything else in the repo.
"""
from __future__ import annotations

import math

W, H = 1920, 1080

BOARD_Z = 0.0            # the data plane
STAGE_Z = 90.0           # where the presenter stands (in front of the board)
WALL_Z = -620.0          # the back wall


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _norm(a):
    d = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) or 1e-9
    return (a[0] / d, a[1] / d, a[2] / d)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 3 * x * x - 2 * x * x * x


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


class Cam3D:
    """Perspective camera.  fov is vertical; f = (H/2) / tan(fov/2)."""

    def __init__(self, eye, target, fov=42.0):
        self.set(eye, target, fov)

    def set(self, eye, target, fov=42.0):
        self.eye = tuple(map(float, eye))
        self.target = tuple(map(float, target))
        self.fov = float(fov)
        self.f = (H / 2) / math.tan(math.radians(self.fov) / 2)
        fwd = _norm(_sub(self.target, self.eye))
        up_hint = (0.0, 1.0, 0.0)                       # y is DOWN in world; keep the camera upright
        right = _norm(_cross(fwd, up_hint))             # right-handed, screen-consistent (+x right)
        up = _cross(right, fwd)                         # +y down: matches world/screen y
        self._r, self._u, self._f = right, up, fwd

    # ── projection ────────────────────────────────────────────────────────
    def project(self, p, dz_hold=0.0):
        """World point -> (sx, sy, scale, z_cam).  scale = pixels per world unit
        at that depth (multiply stroke widths by it)."""
        rel = _sub(p, self.eye)
        cz = _dot(rel, self._f)
        if cz < 40.0:                                   # at/behind the camera: clamp to the
            cz = 40.0                                   # near plane so coords stay finite
        cx = _dot(rel, self._r)
        cy = _dot(rel, self._u)
        s = self.f / cz
        return (W / 2 + cx * s, H / 2 + cy * s, s, cz)

    def project_plane_point(self, x: float, y: float, z: float):
        """A point given as (layout x, layout y, z) — layout x/y keep their 2D meaning."""
        return self.project((float(x), float(y), float(z)))

    # ── the default shot: board plane maps 1:1 to the frame ──────────────
    @staticmethod
    def board_distance(fov: float = 42.0) -> float:
        """Eye z that makes the z = BOARD_Z plane fill the frame exactly 1:1."""
        return (H / 2) / math.tan(math.radians(fov) / 2)

    @staticmethod
    def board_shot(z_eye=None, fov=42.0, dx=0.0, dy=0.0):
        """Eye position such that the z = BOARD_Z plane fills the frame exactly.
        `dx/dy` pan the FRAME CONTENT (world pans opposite), like the old cam_dx/dy."""
        if z_eye is None:
            z_eye = Cam3D.board_distance(fov)
        eye = (W / 2 - dx, H / 2 - dy, z_eye)
        return Cam3D(eye, (W / 2 - dx, H / 2 - dy, BOARD_Z), fov)

    # ── keyframed moves ───────────────────────────────────────────────────
    @staticmethod
    def move(shots, t: float) -> 'Cam3D':
        """shots: list of (t0, cam).  Between keys the eye/target/fov ease
        (ease_in_out); before the first / after the last key the nearest holds."""
        if t <= shots[0][0]:
            return shots[0][1]
        for i in range(len(shots) - 1):
            ta, ca = shots[i]
            tb, cb = shots[i + 1]
            if ta <= t <= tb:
                u = ease_in_out((t - ta) / max(1e-6, tb - ta))
                eye = tuple(ca.eye[k] + (cb.eye[k] - ca.eye[k]) * u for k in range(3))
                tgt = tuple(ca.target[k] + (cb.target[k] - ca.target[k]) * u for k in range(3))
                fov = ca.fov + (cb.fov - ca.fov) * u
                return Cam3D(eye, tgt, fov)
        return shots[-1][1]


def punch_window(t: float, t0: float, dur: float, base_z: float, amount: float = 0.10):
    """A dolly punch-in: eye z drops by `amount` (closer = bigger) with ease in/out
    and a clean release — the 3D version of the old cam_scale punch, now with a
    true change of perspective, not just scale."""
    u_in = ease_in_out(max(0.0, min(1.0, (t - t0) / 0.5)))
    u_out = ease_in_out(max(0.0, min(1.0, (t0 + dur - t) / 0.6)))
    k = min(u_in, u_out) if t >= t0 else 0.0
    return base_z * (1.0 - amount * k)
