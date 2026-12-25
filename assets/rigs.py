"""Vanilla-proportion box-based voxel character rigs parented to empties (NO armatures).

Types:
  - golem     (narrow waist + broad chest + 30px long arms + climbing vines)
  - villager  (long robe + oversized baby head + crossed folded arms + nose)
  - biped     (exact 16 px = 1 block player/zombie proportions)
  - quadruped (fox/wolf/sheep)
  - hopper    (rabbit)
"""
import json
import math
from pathlib import Path
import bpy
from assets.props import make_box_obj, pixel_mat, swap_mat_texture

CHARS_JSON = Path(__file__).resolve().parent / "characters.json"


def load_specs():
    return json.loads(CHARS_JSON.read_text(encoding="utf8"))


def _empty(name, loc=(0.0, 0.0, 0.0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.25
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    return obj


def _make_head_with_face(name, size, mat_head, mat_face, parent, head_scale=1.0, nose_size=None, mat_nose=None):
    sx, sy, sz = size[0] * head_scale, size[1] * head_scale, size[2] * head_scale
    head_piv = _empty(f"{name}_head_piv", (0.0, 0.0, 0.0), parent=parent)
    head = make_box_obj(f"{name}_head", (sx, sy, sz), None, (0.0, 0.0, sz * 0.5), parent=head_piv)
    head.data.materials.append(mat_head)
    head.data.materials.append(mat_face)
    for poly in head.data.polygons:
        poly.material_index = 1 if poly.normal.y < -0.5 else 0

    if nose_size and mat_nose:
        nx, ny, nz = (v * head_scale for v in nose_size)
        make_box_obj(
            f"{name}_nose",
            (nx, ny, nz),
            mat_nose,
            (0.0, -sy * 0.5 - ny * 0.45, sz * 0.28),
            parent=head_piv,
        )
    return head_piv


def build_character(char_id: str, name: str | None = None, loc=(0.0, 0.0, 0.0), yaw_deg: float = 0.0):
    specs = load_specs()
    spec = specs[char_id]
    cname = name or char_id
    sc = spec.get("scale", 1.0)

    root = _empty(f"rig_{cname}", loc=loc)
    root.scale = (sc, sc, sc)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    ctype = spec["type"]
    tex = spec["textures"]
    parts = {"root": root, "spec": spec, "char_id": char_id}

    if ctype == "golem":
        pr = spec["proportions"]
        lx, ly, lz = pr["leg_size"]
        wx, wy, wz = pr["waist_size"]
        cx, cy, cz = pr["chest_size"]
        ax, ay, az = pr["arm_size"]
        hx, hy, hz = pr["head_size"]

        m_head = pixel_mat(tex["head"], f"mat_{cname}_head")
        m_face = pixel_mat(tex["face"], f"mat_{cname}_face")
        m_body = pixel_mat(tex["body"], f"mat_{cname}_body")
        m_waist = pixel_mat(tex["waist"], f"mat_{cname}_waist")
        m_arm = pixel_mat(tex["arm"], f"mat_{cname}_arm")
        m_leg = pixel_mat(tex["leg"], f"mat_{cname}_leg")
        m_nose = pixel_mat(tex["nose"], f"mat_{cname}_nose")

        # Legs grounded at z = 0
        leg_l = _empty(f"{cname}_leg_l_piv", (-0.28, 0.0, lz), parent=root)
        leg_r = _empty(f"{cname}_leg_r_piv", (0.28, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_leg_l", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_l)
        make_box_obj(f"{cname}_leg_r", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_r)

        # Signature narrow waist + broad chest!
        body_piv = _empty(f"{cname}_body_piv", (0.0, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_waist", (wx, wy, wz), m_waist, (0.0, 0.0, wz * 0.5), parent=body_piv)
        make_box_obj(f"{cname}_chest", (cx, cy, cz), m_body, (0.0, 0.0, wz + cz * 0.5), parent=body_piv)

        # Massive long arms hanging low past the knees
        arm_off_x = cx * 0.5 + ax * 0.5
        arm_z = wz + cz - 0.14
        arm_l = _empty(f"{cname}_arm_l_piv", (-arm_off_x, 0.0, arm_z), parent=body_piv)
        arm_r = _empty(f"{cname}_arm_r_piv", (arm_off_x, 0.0, arm_z), parent=body_piv)
        make_box_obj(f"{cname}_arm_l", (ax, ay, az), m_arm, (0.0, 0.0, -az * 0.45), parent=arm_l)
        make_box_obj(f"{cname}_arm_r", (ax, ay, az), m_arm, (0.0, 0.0, -az * 0.45), parent=arm_r)

        head_piv = _make_head_with_face(
            cname, (hx, hy, hz), m_head, m_face, body_piv,
            head_scale=1.0, nose_size=pr["nose_size"], mat_nose=m_nose,
        )
        head_piv.location = (0.0, -0.05, wz + cz)

        parts.update({
            "body_piv": body_piv, "head_piv": head_piv,
            "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r,
            "face_mat": m_face,
        })

    elif ctype == "villager":
        pr = spec["proportions"]
        lx, ly, lz = pr["leg_size"]
        bx, by, bz = pr["body_size"]
        ax, ay, az = pr["arm_size"]
        hx, hy, hz = pr["head_size"]
        hsc = spec.get("head_scale", 1.0)

        m_head = pixel_mat(tex["head"], f"mat_{cname}_head")
        m_face = pixel_mat(tex["face"], f"mat_{cname}_face")
        m_body = pixel_mat(tex["body"], f"mat_{cname}_body")
        m_arm = pixel_mat(tex["arm"], f"mat_{cname}_arm")
        m_leg = pixel_mat(tex["leg"], f"mat_{cname}_leg")
        m_nose = pixel_mat(tex["nose"], f"mat_{cname}_nose")

        leg_off_x = bx * 0.27
        leg_l = _empty(f"{cname}_leg_l_piv", (-leg_off_x, 0.0, lz), parent=root)
        leg_r = _empty(f"{cname}_leg_r_piv", (leg_off_x, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_leg_l", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_l)
        make_box_obj(f"{cname}_leg_r", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_r)

        body_piv = _empty(f"{cname}_body_piv", (0.0, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_torso", (bx, by, bz), m_body, (0.0, 0.0, bz * 0.5), parent=body_piv)
        # Signature villager long robe skirt hanging slightly over tops of legs
        sk = pr.get("robe_skirt_h", 0.24)
        make_box_obj(f"{cname}_skirt", (bx + 0.06, by + 0.06, sk), m_body, (0.0, 0.0, -sk * 0.35), parent=body_piv)

        # Signature crossed folded arms
        arm_piv = _empty(f"{cname}_arms_piv", (0.0, -0.06, bz - 0.14), parent=body_piv)
        arm_piv.rotation_euler = (math.radians(-48), 0.0, 0.0)
        make_box_obj(f"{cname}_arm_l", (ax, ay, az), m_arm, (-bx * 0.5 - ax * 0.35, 0.0, -az * 0.32), parent=arm_piv)
        make_box_obj(f"{cname}_arm_r", (ax, ay, az), m_arm, (bx * 0.5 + ax * 0.35, 0.0, -az * 0.32), parent=arm_piv)
        make_box_obj(f"{cname}_arm_mid", (bx * 0.92, ay, ax), m_arm, (0.0, 0.0, -az * 0.58), parent=arm_piv)

        head_piv = _make_head_with_face(
            cname, (hx, hy, hz), m_head, m_face, body_piv,
            head_scale=hsc, nose_size=pr.get("nose_size"), mat_nose=m_nose,
        )
        head_piv.location = (0.0, 0.0, bz)

        parts.update({
            "body_piv": body_piv, "head_piv": head_piv,
            "arm_l": arm_piv, "arm_r": arm_piv, "leg_l": leg_l, "leg_r": leg_r,
            "face_mat": m_face,
        })

    elif ctype == "biped":
        pr = spec["proportions"]
        lx, ly, lz = pr["leg_size"]
        bx, by, bz = pr["body_size"]
        ax, ay, az = pr["arm_size"]
        hx, hy, hz = pr["head_size"]

        m_head = pixel_mat(tex["head"], f"mat_{cname}_head")
        m_face = pixel_mat(tex["face"], f"mat_{cname}_face")
        m_body = pixel_mat(tex["body"], f"mat_{cname}_body")
        m_arm = pixel_mat(tex["arm"], f"mat_{cname}_arm")
        m_leg = pixel_mat(tex["leg"], f"mat_{cname}_leg")

        leg_l = _empty(f"{cname}_leg_l_piv", (-lx * 0.5, 0.0, lz), parent=root)
        leg_r = _empty(f"{cname}_leg_r_piv", (lx * 0.5, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_leg_l", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_l)
        make_box_obj(f"{cname}_leg_r", (lx, ly, lz), m_leg, (0.0, 0.0, -lz * 0.5), parent=leg_r)

        body_piv = _empty(f"{cname}_body_piv", (0.0, 0.0, lz), parent=root)
        make_box_obj(f"{cname}_torso", (bx, by, bz), m_body, (0.0, 0.0, bz * 0.5), parent=body_piv)

        arm_off_x = bx * 0.5 + ax * 0.5
        arm_z = bz - 0.12
        arm_l = _empty(f"{cname}_arm_l_piv", (-arm_off_x, 0.0, arm_z), parent=body_piv)
        arm_r = _empty(f"{cname}_arm_r_piv", (arm_off_x, 0.0, arm_z), parent=body_piv)
        make_box_obj(f"{cname}_arm_l", (ax, ay, az), m_arm, (0.0, 0.0, -az * 0.42), parent=arm_l)
        make_box_obj(f"{cname}_arm_r", (ax, ay, az), m_arm, (0.0, 0.0, -az * 0.42), parent=arm_r)

        head_piv = _make_head_with_face(cname, (hx, hy, hz), m_head, m_face, body_piv, head_scale=1.0)
        head_piv.location = (0.0, 0.0, bz)

        parts.update({
            "body_piv": body_piv, "head_piv": head_piv,
            "arm_l": arm_l, "arm_r": arm_r, "leg_l": leg_l, "leg_r": leg_r,
            "face_mat": m_face,
        })

    return parts


def set_face(rig, mood: str):
    char_id = rig["char_id"]
    prefix = {"baby_villager": "bv_face_", "iron_golem": "golem_face_", "zombie": "zombie_face_"}[char_id]
    swap_mat_texture(rig["face_mat"], f"{prefix}{mood}")
