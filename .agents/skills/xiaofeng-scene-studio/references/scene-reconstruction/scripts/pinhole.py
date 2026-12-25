"""Projection with horizontal sensor fit, square pixels, +Y forward and Z up.

Supports full camera orientation (pitch, yaw, roll) and Blender-compatible lens
shift (shift_x, shift_y), while remaining backward-compatible with the original
pitch-only Camera(width, height, focal_px, pitch_deg, origin) signature.
"""
from dataclasses import dataclass
from math import radians, sin, cos, hypot, isfinite


def _xyz(values):
    x, y, z = values
    if not all(map(isfinite, (x, y, z))):
        raise ValueError("Expected three finite coordinates")
    return x, y, z


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


@dataclass(frozen=True)
class Camera:
    width: int
    height: int
    focal_px: float
    pitch_deg: float
    origin: tuple = (0, 0, 0)
    yaw_deg: float = 0.0
    roll_deg: float = 0.0
    shift_x: float = 0.0
    shift_y: float = 0.0

    def __post_init__(self):
        if (not all(isfinite(n) and n > 0 for n in (self.width, self.height, self.focal_px))
                or not all(isfinite(n) for n in (self.pitch_deg, self.yaw_deg, self.roll_deg,
                                                 self.shift_x, self.shift_y))):
            raise ValueError("Invalid image size, lens, rotation or shift")
        object.__setattr__(self, "origin", _xyz(self.origin))

    @property
    def principal_point(self):
        """Optical center (cx, cy) in top-left pixel coordinates (horizontal sensor fit)."""
        cx = self.width * 0.5 - self.shift_x * self.width
        cy = self.height * 0.5 + self.shift_y * self.width
        return cx, cy

    def focal_mm(self, sensor_width_mm=36.0):
        if not isfinite(sensor_width_mm) or sensor_width_mm <= 0:
            raise ValueError("Expected positive finite sensor width")
        return sensor_width_mm * self.focal_px / self.width

    def basis(self):
        """Return orthonormal (right, forward, up) unit vectors in world coordinates."""
        ap = radians(self.pitch_deg)
        ay = radians(self.yaw_deg)
        ar = radians(self.roll_deg)
        cp, sp = cos(ap), sin(ap)
        cy, sy = cos(ay), sin(ay)
        cr, sr = cos(ar), sin(ar)

        # Pitch around local +X, then yaw around world +Z (Blender Z-up convention).
        r0 = (cy, sy, 0.0)
        f0 = (-sy * cp, cy * cp, sp)
        u0 = (sy * sp, -cy * sp, cp)

        # Roll counter-clockwise around forward axis.
        right = (r0[0] * cr + u0[0] * sr, r0[1] * cr + u0[1] * sr, r0[2] * cr + u0[2] * sr)
        up = (u0[0] * cr - r0[0] * sr, u0[1] * cr - r0[1] * sr, u0[2] * cr - r0[2] * sr)
        return right, f0, up

    def ray(self, u, v):
        """Return unnormalized world-space ray direction from origin through pixel (u, v)."""
        if not all(map(isfinite, (u, v))):
            raise ValueError("Expected finite pixel coordinates")
        cx, cy = self.principal_point
        px = (u - cx) / self.focal_px
        pz = (cy - v) / self.focal_px
        right, forward, up = self.basis()
        return (
            forward[0] + px * right[0] + pz * up[0],
            forward[1] + px * right[1] + pz * up[1],
            forward[2] + px * right[2] + pz * up[2],
        )

    def on_plane(self, u, v, depth_y):
        """Intersect pixel ray with Y = origin_y + depth_y."""
        if not all(map(isfinite, (u, v, depth_y))):
            raise ValueError("Expected finite pixel and depth")
        if depth_y <= 0:
            raise ValueError("No forward intersection")
        dx, dy, dz = self.ray(u, v)
        if dy <= 1e-9:
            raise ValueError("No forward intersection")
        d = depth_y / dy
        x, y, z = self.origin
        return (x + d * dx, y + depth_y, z + d * dz)

    def on_ground(self, u, v, z=0.0):
        """Intersect pixel ray with horizontal plane Z = z."""
        if not all(map(isfinite, (u, v, z))):
            raise ValueError("Expected finite pixel and ground height")
        dx, dy, dz = self.ray(u, v)
        if abs(dz) <= 1e-9:
            raise ValueError("Ray parallel to ground plane")
        t = (z - self.origin[2]) / dz
        if t <= 1e-9:
            raise ValueError("Ground intersection behind camera")
        x, y, _ = self.origin
        return (x + t * dx, y + t * dy, z)

    def project(self, point):
        rel = tuple(v - c for v, c in zip(_xyz(point), self.origin))
        right, forward, up = self.basis()
        d = _dot(rel, forward)
        if d <= 1e-9:
            raise ValueError("Point behind camera")
        cx, cy = self.principal_point
        return (
            cx + _dot(rel, right) * self.focal_px / d,
            cy - _dot(rel, up) * self.focal_px / d,
        )


def project_landmarks(cameras, landmarks, observed=None):
    """Reproject named world points. Frustum membership does not imply visibility."""
    if not cameras or not landmarks:
        raise ValueError("need cameras and landmarks")
    if observed is None:
        observed = {}
    if not isinstance(observed,dict) or set(observed)-set(cameras):
        raise ValueError("unknown observed camera")
    result = {}
    positions={}
    for key,point in landmarks.items():
        positions.setdefault(_xyz(point),[]).append(key)
    for view, camera in cameras.items():
        marks = observed.get(view,{})
        if not isinstance(marks,dict) or set(marks)-set(landmarks):
            raise ValueError("unknown observed landmark")
        rows = result[view] = {}
        forward = camera.basis()[1]
        for key, point in landmarks.items():
            offset = tuple(a-b for a,b in zip(_xyz(point),camera.origin))
            depth = _dot(offset,forward)
            row = rows[key] = dict(depth=depth,position="behind")
            same=positions[tuple(point)]
            if len(same)>1:
                row["same_position"]=[n for n in same if n!=key]
            if key in marks:
                xy = marks[key]
                if not isinstance(xy,(list,tuple)) or len(xy)!=2 or not all(map(isfinite,xy)):
                    raise ValueError("expected observed pixel coordinates")
                row["observed_px"] = xy
            if depth <= 1e-9:
                continue
            x,y = camera.project(point)
            inside = 0<=x<camera.width and 0<=y<camera.height
            row.update(projected_px=(x,y),position="in_frame" if inside else "outside")
            if key in marks:
                row["error_px"] = hypot(x-xy[0],y-xy[1])
    return result


if __name__ == "__main__":
    for pitch in (-16, 0, 10.2):
        cam = Camera(1916, 959, 1150, pitch, (3, 2, 2.4))
        for u, v, y in [(804, 51, 60), (1365, 711, 17), (0, 0, 1), (958, 479.5, 5)]:
            x1, y1 = cam.project(cam.on_plane(u, v, y))
            assert hypot(x1 - u, y1 - v) < 1e-8
    tilted = Camera(1920, 1080, 1200, -8.5, (1.5, -4.0, 2.2), yaw_deg=12.0, roll_deg=-2.5,
                    shift_x=0.02, shift_y=-0.03)
    for u, v in [(300, 750), (960, 820), (1600, 900)]:
        x1, y1 = tilted.project(tilted.on_ground(u, v, z=0.0))
        assert hypot(x1 - u, y1 - v) < 1e-8
    print("15 round trips passed")
