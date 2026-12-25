"""Universal Rig Adapter — maps logical joints to any rig's empty hierarchy.

Reads character profiles (animation/profiles/<id>.json), enforces joint limits,
skips missing joints gracefully, and provides ground-contact snapping & head tracking.
"""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

PROFILES_DIR = Path(__file__).resolve().parent / "profiles"


def load_profile(profile_id: str) -> dict:
    path = PROFILES_DIR / f"{profile_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing character profile: {path}")
    return json.loads(path.read_text(encoding="utf8"))


def _clamp_angle(val: float, lim) -> float:
    return max(lim[0], min(lim[1], val))


class UniversalRigAdapter:
    """Character-independent adapter wrapping any mc_box_uv rig dict + profile JSON."""

    def __init__(self, rig_parts: dict, profile: dict):
        self.rig = rig_parts
        self.profile = profile
        self.joint_map: dict[str, str] = profile.get("available_joints", {})
        self.limits: dict[str, dict] = profile.get("joint_limits", {})
        self.supported_motions: set[str] = set(profile.get("supported_motions", []))
        self.params: dict = profile.get("motion_params", {})
        self.base_loc = Vector(rig_parts["root"].location)
        self.px = 1.0 / 16.0

    def has_joint(self, logical_name: str) -> bool:
        actual = self.joint_map.get(logical_name)
        return bool(actual and actual in self.rig.get("joints", {}))

    def supports(self, motion_name: str) -> bool:
        return motion_name in self.supported_motions

    def apply_pose(self, pose: dict, base_yaw_deg: float = 0.0, ground_snap: bool = True):
        """Apply a logical pose safely, clamping to joint limits and skipping missing joints."""
        joints = self.rig.get("joints", {})
        root = self.rig["root"]

        dx, dy, dz = pose.get("root_offset", (0.0, 0.0, 0.0))
        root.location = (self.base_loc.x + dx, self.base_loc.y + dy, self.base_loc.z + dz)
        root.rotation_euler = (0.0, 0.0, math.radians(base_yaw_deg))

        # Reset every mapped joint to rest (0,0,0) so NO stale state carries over between poses
        for actual in set(self.joint_map.values()):
            if actual in joints:
                joints[actual].rotation_euler = (0.0, 0.0, 0.0)

        for logical, rot_deg in pose.get("joints", {}).items():
            actual = self.joint_map.get(logical)
            if not actual or actual not in joints:
                continue
            lim = self.limits.get(logical, {})
            rx = _clamp_angle(rot_deg[0], lim.get("x", (-180.0, 180.0)))
            ry = _clamp_angle(rot_deg[1], lim.get("y", (-180.0, 180.0)))
            rz = _clamp_angle(rot_deg[2], lim.get("z", (-180.0, 180.0)))
            joints[actual].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))

        bpy.context.view_layer.update()
        if ground_snap and self.profile.get("ground_contact_parts"):
            self.snap_to_ground(floor_z=self.base_loc.z)

    def world_min_z(self, part_names=None) -> float:
        names = part_names or self.profile.get("ground_contact_parts", [])
        mz = 999.0
        for pname in names:
            obj = self.rig.get(pname)
            if obj is None or obj.type != "MESH":
                continue
            mw = obj.matrix_world
            for v in obj.data.vertices:
                wz = (mw @ v.co).z
                if wz < mz:
                    mz = wz
        return mz if mz < 999.0 else 0.0

    def snap_to_ground(self, floor_z: float = 0.0):
        """Shift root Z so lowest ground-contact vertex sits cleanly on floor_z (no sinking/floating)."""
        min_z = self.world_min_z()
        dz = floor_z - min_z
        self.rig["root"].location.z += dz
        bpy.context.view_layer.update()

    def compute_look_at_deg(self, target_world: tuple[float, float, float]) -> tuple[float, float, float]:
        """Compute clamped (pitch, 0, yaw) in degrees for head tracking toward target_world (forward=-Y)."""
        if not self.has_joint("head"):
            return (0.0, 0.0, 0.0)
        head_obj = self.rig["joints"][self.joint_map["head"]]
        origin = head_obj.matrix_world.translation
        d = Vector(target_world) - origin
        # Local forward is -Y
        yaw_deg = math.degrees(math.atan2(d.x, -d.y))
        horiz = math.hypot(d.x, d.y)
        pitch_deg = -math.degrees(math.atan2(d.z, max(1e-4, horiz)))
        return (pitch_deg, 0.0, yaw_deg)

    def check_part_bbox_overlap(self, part_a: str, part_b: str) -> bool:
        """Simple AABB intersection check between two rig mesh parts."""
        oa, ob = self.rig.get(part_a), self.rig.get(part_b)
        if not oa or not ob or oa.type != "MESH" or ob.type != "MESH":
            return False

        def aabb(obj):
            pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
            return (
                min(p.x for p in pts), max(p.x for p in pts),
                min(p.y for p in pts), max(p.y for p in pts),
                min(p.z for p in pts), max(p.z for p in pts),
            )

        ax0, ax1, ay0, ay1, az0, az1 = aabb(oa)
        bx0, bx1, by0, by1, bz0, bz1 = aabb(ob)
        return (ax0 < bx1 and ax1 > bx0) and (ay0 < by1 and ay1 > by0) and (az0 < bz1 and az1 > bz0)
