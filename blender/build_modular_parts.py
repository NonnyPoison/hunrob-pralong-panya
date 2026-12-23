# ============================================================
# หุ่นรบประลองปัญญา — Blender 5.3 Modular Equipment Pack (16 Parts)
# สร้างชิ้นส่วนเปลี่ยนแทนของเดิมทั้ง 4 ตระกูล × 4 ช่อง (หัว/แขนซ้าย/แขนขวา/ขา)
# - Exports: assets/modular_parts.glb (ใช้ร่วมทั้ง P1 แดง และ P2 น้ำเงิน เปลี่ยนสีอัตโนมัติ)
# - Renders: blender/showcase_tiger.png, showcase_elephant.png, showcase_eagle.png, showcase_naga.png
# ============================================================

import bpy
import bmesh
import math
import os
from mathutils import Vector

OUT_DIR = r"C:\Users\NonnyPoison\.gemini\antigravity\scratch\hunrob-github"
ASSETS_DIR = os.path.join(OUT_DIR, "assets")
BLENDER_DIR = os.path.join(OUT_DIR, "blender")
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(BLENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, base_color, metallic=0.40, roughness=0.34, emission=None, emission_strength=0.0, coat=0.15):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_mats():
    return {
        "primary":   make_mat("MAT_Primary",   (0.055, 0.210, 0.520), metallic=0.42, roughness=0.34, coat=0.22),
        "secondary": make_mat("MAT_Secondary", (0.024, 0.080, 0.220), metallic=0.48, roughness=0.32, coat=0.18),
        "silver":    make_mat("MAT_Silver",    (0.42, 0.48, 0.56), metallic=0.56, roughness=0.32, coat=0.12),
        "gunmetal":  make_mat("MAT_Gunmetal",  (0.07, 0.085, 0.115), metallic=0.80, roughness=0.34),
        "dark":      make_mat("MAT_DarkInner", (0.026, 0.032, 0.045), metallic=0.72, roughness=0.42),
        "gold":      make_mat("MAT_Gold",      (0.85, 0.62, 0.12), metallic=0.82, roughness=0.26, coat=0.2),
        "glow_amber":   make_mat("MAT_Glow_Tiger",    (1.0, 0.68, 0.06), 0.05, 0.16, (1.0, 0.50, 0.02), 3.4),
        "glow_blue":    make_mat("MAT_Glow_Elephant", (0.28, 0.65, 1.0), 0.05, 0.16, (0.14, 0.52, 1.0), 3.2),
        "glow_cyan":    make_mat("MAT_Glow_Eagle",    (0.06, 0.90, 1.0), 0.05, 0.16, (0.04, 0.80, 1.0), 3.6),
        "glow_emerald": make_mat("MAT_Glow_Naga",     (0.04, 0.94, 0.30), 0.05, 0.16, (0.02, 0.88, 0.22), 3.4),
        "acc_tiger":    make_mat("MAT_Acc_Tiger",     (0.92, 0.58, 0.06), 0.52, 0.30, coat=0.25),
        "acc_elephant": make_mat("MAT_Acc_Elephant",  (0.50, 0.55, 0.62), 0.60, 0.36, coat=0.10),
        "acc_eagle":    make_mat("MAT_Acc_Eagle",     (0.06, 0.54, 0.82), 0.52, 0.28, coat=0.28),
        "acc_naga":     make_mat("MAT_Acc_Naga",      (0.04, 0.58, 0.38), 0.54, 0.28, coat=0.28),
    }


def make_empty(name, loc=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    return obj


def finalize(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.012, bevel_seg=2, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0 and len(bm.edges) > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=bevel_seg,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    obj.parent = parent
    return obj


def box(name, size, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.012, taper_top=1.0, taper_bot=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if v.co.z > 0: v.co.x *= taper_top
        else: v.co.x *= taper_bot
    return finalize(name, bm, mat, parent, loc, rot, bevel_w=bevel_w)


def poly(name, pts, depth, mat, axis, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.012):
    bm = bmesh.new()
    if axis == "Y":
        vs = [bm.verts.new((p[0], -depth / 2.0, p[1])) for p in pts]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)])
    elif axis == "X":
        vs = [bm.verts.new((-depth / 2.0, p[0], p[1])) for p in pts]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(depth, 0, 0), verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)])
    else:
        vs = [bm.verts.new((p[0], p[1], -depth / 2.0)) for p in pts]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)])
    return finalize(name, bm, mat, parent, loc, rot, bevel_w=bevel_w)


def cyl(name, r1, r2, h, segs, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.006, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    return finalize(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=1, smooth=smooth)


def sphere(name, r, mat, parent, loc=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=r)
    for v in bm.verts:
        v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    return finalize(name, bm, mat, parent, loc, bevel_w=0.0, smooth=True)


def loft(name, sections, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.012):
    bm = bmesh.new()
    oct_pts = [(-0.55, -1), (0.55, -1), (1, -0.52), (1, 0.52), (0.55, 1), (-0.55, 1), (-1, 0.52), (-1, -0.52)]
    rings = [[bm.verts.new((px * rx, py * ry + cy, z)) for px, py in oct_pts] for z, rx, ry, cy in sections]
    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(len(r0)):
            jn = (j + 1) % len(r0)
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
    bm.faces.new(rings[-1])
    return finalize(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=1)


# ============================================================
# 1. HEAD REPLACEMENTS (Mounted at JOINT_Head local 0,0,0; facing -Y!)
# ============================================================
def build_head_tiger(m):
    root = make_empty("PART_head_tiger")
    sphere("HT_Skull", 0.235, m["primary"], root, (0, -0.02, 0.24), (1.06, 1.16, 0.96))
    # กรามพยัคฆ์แหลมมีเขี้ยว + ตาเรืองแสงสีทอง
    box("HT_Snout", (0.28, 0.24, 0.14), m["silver"], root, (0, -0.22, 0.18), taper_bot=0.78)
    box("HT_Jaw", (0.22, 0.18, 0.08), m["acc_tiger"], root, (0, -0.24, 0.08), rot=(math.radians(10), 0, 0))
    box("HT_VisorSocket", (0.30, 0.08, 0.10), m["dark"], root, (0, -0.22, 0.27))
    for s in (-1, 1):
        box(f"HT_Eye_{s}", (0.11, 0.05, 0.045), m["glow_amber"], root, (s * 0.08, -0.265, 0.275), rot=(0, s * math.radians(18), s * math.radians(12)))
        # หูพยัคฆ์แหลมคู่ + แผงข้างแก้ม
        ear = [(-0.07, 0.0), (0.07, 0.0), (0.02, 0.30), (-0.05, 0.26)]
        poly(f"HT_Ear_{s}", ear, 0.08, m["acc_tiger"], "Y", root, (s * 0.21, 0.04, 0.44), rot=(math.radians(-10), s * math.radians(-18), 0))
        cheek = [(-0.14, 0.0), (0.14, -0.06), (0.06, 0.16), (-0.12, 0.14)]
        poly(f"HT_Mane_{s}", cheek, 0.07, m["gold"], "X", root, (s * 0.26, 0.06, 0.22), rot=(0, 0, s * math.radians(22)))
        cyl(f"HT_Fang_{s}", 0.028, 0.0, 0.12, 6, m["silver"], root, (s * 0.07, -0.32, 0.12), rot=(math.radians(180), 0, 0), bevel_w=0.001)
    # สันขนสีทองด้านบน
    poly("HT_Crest", [(-0.20, 0), (0.16, 0), (0.24, 0.16), (-0.18, 0.20)], 0.09, m["gold"], "X", root, (0, 0.02, 0.38))
    return root


def build_head_elephant(m):
    root = make_empty("PART_head_elephant")
    box("HE_Dome", (0.50, 0.50, 0.40), m["primary"], root, (0, 0.0, 0.25), bevel_w=0.035, taper_top=0.86)
    box("HE_Crown", (0.34, 0.40, 0.16), m["acc_elephant"], root, (0, -0.04, 0.48), bevel_w=0.020)
    box("HE_Gem", (0.11, 0.08, 0.12), m["glow_blue"], root, (0, -0.25, 0.36))
    box("HE_EyeBand", (0.36, 0.08, 0.09), m["dark"], root, (0, -0.23, 0.24))
    for s in (-1, 1):
        box(f"HE_Eye_{s}", (0.12, 0.05, 0.04), m["glow_blue"], root, (s * 0.10, -0.275, 0.24))
        # งาช้างโค้งคู่ยื่นหน้าเชิดขึ้น (Signature Silhouette!)
        box(f"HE_TuskBase_{s}", (0.12, 0.16, 0.14), m["gunmetal"], root, (s * 0.24, -0.18, 0.14))
        cyl(f"HE_Tusk1_{s}", 0.058, 0.042, 0.36, 10, m["silver"], root, (s * 0.24, -0.34, 0.14), rot=(math.radians(82), 0, s * math.radians(-10)))
        cyl(f"HE_Tusk2_{s}", 0.042, 0.012, 0.34, 10, m["silver"], root, (s * 0.27, -0.58, 0.24), rot=(math.radians(48), 0, s * math.radians(-10)))
        # หูเกราะหนา
        box(f"HE_EarShield_{s}", (0.09, 0.32, 0.32), m["secondary"], root, (s * 0.32, 0.04, 0.22), rot=(0, 0, s * math.radians(-12)))
    # งวงเกราะสั้นด้านหน้า
    loft("HE_Trunk", [(0.02, 0.06, 0.06, -0.34), (0.12, 0.08, 0.08, -0.28), (0.20, 0.09, 0.08, -0.24)], m["secondary"], root)
    return root


def build_head_eagle(m):
    root = make_empty("PART_head_eagle")
    sphere("HA_Shell", 0.21, m["primary"], root, (0, 0.02, 0.24), (0.88, 1.24, 0.96))
    # จะงอยปากอินทรีทองแหลมคม
    beak_pts = [(-0.18, 0.08), (0.14, 0.10), (0.14, -0.02), (-0.18, -0.10)]
    poly("HA_Beak", beak_pts, 0.16, m["gold"], "X", root, (0, -0.26, 0.19), rot=(0, 0, 0))
    box("HA_Visor", (0.28, 0.12, 0.08), m["dark"], root, (0, -0.18, 0.28))
    for s in (-1, 1):
        box(f"HA_Eye_{s}", (0.12, 0.05, 0.042), m["glow_cyan"], root, (s * 0.08, -0.24, 0.285), rot=(0, s * math.radians(16), s * math.radians(16)))
        # ครีบปีกคู่กางกวาดเฉียงหลังสมมาตรเป๊ะ
        wing = [(0.0, 0.0), (0.36, 0.18), (0.48, 0.06), (0.18, -0.08)]
        w_obj = poly(f"HA_Wing_{s}", wing, 0.042, m["acc_eagle"], "Y", root, (s * 0.18, 0.08, 0.36),
                     rot=(math.radians(16), 0, 0))
        if s < 0:
            w_obj.scale.x = -1
            w_obj.rotation_euler = (math.radians(16), math.radians(18), math.radians(16))
        else:
            w_obj.rotation_euler = (math.radians(16), math.radians(-18), math.radians(-16))
    poly("HA_Mohawk", [(-0.26, 0), (0.14, 0), (0.28, 0.16), (-0.20, 0.12)], 0.06, m["silver"], "X", root, (0, 0.06, 0.40))
    return root


def build_head_naga(m):
    root = make_empty("PART_head_naga")
    sphere("HN_Skull", 0.22, m["primary"], root, (0, 0.0, 0.23), (0.92, 1.15, 0.98))
    box("HN_Mask", (0.22, 0.16, 0.15), m["silver"], root, (0, -0.18, 0.15), taper_bot=0.68)
    box("HN_Socket", (0.28, 0.08, 0.09), m["dark"], root, (0, -0.19, 0.26))
    for s in (-1, 1):
        box(f"HN_Eye_{s}", (0.11, 0.05, 0.04), m["glow_emerald"], root, (s * 0.08, -0.24, 0.26), rot=(0, s * math.radians(14), s * math.radians(14)))
        # พังพานเกราะแผ่กว้างหลังหัว (Iconic Naga Hood!)
        hood = [(0.0, -0.16), (0.42, -0.02), (0.50, 0.24), (0.26, 0.44), (0.0, 0.36)]
        h_obj = poly(f"HN_Hood_{s}", hood, 0.06, m["acc_naga"], "Y", root, (s * 0.06, 0.16, 0.22), rot=(math.radians(12), 0, 0))
        if s < 0: h_obj.scale.x = -1
        # เส้นลายทองบนพังพาน
        box(f"HN_HoodTrim_{s}", (0.34, 0.04, 0.06), m["gold"], root, (s * 0.26, 0.13, 0.34), rot=(math.radians(12), s * math.radians(-22), 0))
    # หงอนพญานาคทองทรงเมชาสูงเด่น
    hng_pts = [(-0.08, 0.0), (0.10, 0.0), (0.02, 0.26), (0.18, 0.46), (-0.06, 0.62), (-0.12, 0.32)]
    poly("HN_Crest", hng_pts, 0.07, m["gold"], "X", root, (0, 0.04, 0.38))
    sphere("HN_Gem", 0.065, m["glow_emerald"], root, (0, -0.14, 0.40))
    return root


# ============================================================
# 2. LEFT ARM REPLACEMENTS (Mounted at JOINT_Elbow_L local 0,0,0; forearm hangs -Z, front is -Y)
# ============================================================
def build_left_tiger(m):
    root = make_empty("PART_left_tiger")
    loft("LT_Gauntlet", [(-0.48, 0.15, 0.17, 0), (-0.28, 0.19, 0.20, 0), (-0.06, 0.16, 0.17, 0)], m["acc_tiger"], root)
    box("LT_Knuckle", (0.34, 0.22, 0.18), m["gunmetal"], root, (0.04, -0.12, -0.46))
    for i, off_x in enumerate((-0.09, 0.03, 0.15)):
        # 3 กรงเล็บพลาสม่าทองโค้งยาวพุ่งไปข้างหน้า!
        cyl(f"LT_Claw_{i}", 0.036, 0.0, 0.72, 6, m["gold"], root, (off_x, -0.42, -0.50), rot=(math.radians(82), 0, 0))
        cyl(f"LT_ClawEdge_{i}", 0.020, 0.0, 0.56, 6, m["glow_amber"], root, (off_x, -0.38, -0.53), rot=(math.radians(82), 0, 0))
    return root


def build_left_elephant(m):
    root = make_empty("PART_left_elephant")
    loft("LE_Arm", [(-0.48, 0.15, 0.16, 0), (-0.10, 0.16, 0.17, 0)], m["primary"], root)
    box("LE_Yoke", (0.28, 0.22, 0.22), m["gunmetal"], root, (0.14, -0.04, -0.28))
    # โล่จักรกระแทก 8 เหลี่ยมยักษ์หลายชั้น
    shield_base = cyl("LE_Shield", 0.62, 0.58, 0.12, 8, m["acc_elephant"], root, (0.28, -0.06, -0.28), rot=(0, math.pi / 2, 0), smooth=False)
    cyl("LE_ShieldRing", 0.44, 0.44, 0.16, 8, m["gunmetal"], root, (0.30, -0.06, -0.28), rot=(0, math.pi / 2, 0), smooth=False)
    cyl("LE_ShieldGlow", 0.30, 0.24, 0.18, 8, m["glow_blue"], root, (0.32, -0.06, -0.28), rot=(0, math.pi / 2, 0), smooth=False)
    cyl("LE_ShieldBoss", 0.16, 0.02, 0.22, 8, m["gold"], root, (0.40, -0.06, -0.28), rot=(0, math.pi / 2, 0), smooth=False)
    for k in range(4):
        ang = k * math.pi / 2.0
        box(f"LE_Spoke_{k}", (0.14, 0.10, 0.58), m["secondary"], root, (0.32, -0.06 + math.sin(ang) * 0.26, -0.28 + math.cos(ang) * 0.26), rot=(ang, 0, 0))
    return root


def build_left_eagle(m):
    root = make_empty("PART_left_eagle")
    loft("LA_Arm", [(-0.46, 0.14, 0.15, 0), (-0.08, 0.15, 0.16, 0)], m["primary"], root)
    box("LA_Yoke", (0.22, 0.28, 0.22), m["gunmetal"], root, (0.10, -0.08, -0.26))
    # กล่องยิงมิสไซล์ 6 ท่อทรงสปอร์ต
    box("LA_Pod", (0.42, 0.62, 0.36), m["gunmetal"], root, (0.22, -0.18, -0.26), bevel_w=0.025)
    box("LA_PodCap", (0.44, 0.20, 0.38), m["acc_eagle"], root, (0.22, 0.04, -0.26), bevel_w=0.02)
    for row in (-0.09, 0.09):
        for col in (-0.11, 0.0, 0.11):
            cyl(f"LA_Missile_{row}_{col}", 0.052, 0.0, 0.14, 8, m["glow_cyan"], root,
                (0.22 + col, -0.52, -0.26 + row), rot=(math.radians(90), 0, 0))
    return root


def build_left_naga(m):
    root = make_empty("PART_left_naga")
    loft("LN_Collar", [(-0.26, 0.19, 0.20, 0), (-0.04, 0.16, 0.17, 0)], m["acc_naga"], root)
    cyl("LN_Turbine", 0.24, 0.28, 0.24, 12, m["gunmetal"], root, (0.04, -0.24, -0.36), rot=(math.radians(90), 0, 0))
    cyl("LN_RingGlow", 0.26, 0.26, 0.06, 14, m["glow_emerald"], root, (0.04, -0.36, -0.36), rot=(math.radians(90), 0, 0))
    # สว่านวังวนมีเกลียวสเต็ปหลายชั้น!
    for i in range(6):
        r1 = 0.24 * (1.0 - i / 6.2)
        r2 = 0.24 * (1.0 - (i + 1) / 6.2)
        cyl(f"LN_Drill_{i}", r1, r2, 0.16, 6, m["acc_naga"] if i % 2 == 0 else m["silver"], root,
            (0.04, -0.44 - i * 0.14, -0.36), rot=(math.radians(90), i * 0.55, 0), smooth=False)
    cyl("LN_Tip", 0.04, 0.0, 0.18, 6, m["glow_emerald"], root, (0.04, -1.32, -0.36), rot=(math.radians(90), 0, 0))
    return root


# ============================================================
# 3. RIGHT ARM REPLACEMENTS (Mounted at JOINT_Elbow_R local 0,0,0)
# ============================================================
def build_right_tiger(m):
    root = make_empty("PART_right_tiger")
    loft("RT_Gauntlet", [(-0.48, 0.15, 0.17, 0), (-0.06, 0.16, 0.17, 0)], m["acc_tiger"], root)
    box("RT_Guard", (0.28, 0.30, 0.18), m["gunmetal"], root, (-0.04, -0.20, -0.46))
    # ดาบเขี้ยวคู่ขนาน คมเรืองแสงสีทอง!
    b1 = [(-0.04, -0.02), (0.04, -0.02), (0.08, 1.38), (0.0, 1.56), (-0.06, 1.24)]
    poly("RT_Blade1", b1, 0.04, m["silver"], "X", root, (-0.08, -0.24, -0.50), rot=(math.radians(90), 0, 0), bevel_w=0.005)
    box("RT_Edge1", (0.03, 1.18, 0.045), m["glow_amber"], root, (-0.08, -0.86, -0.56))
    b2 = [(-0.03, -0.02), (0.03, -0.02), (0.06, 1.00), (0.0, 1.14), (-0.05, 0.88)]
    poly("RT_Blade2", b2, 0.035, m["gold"], "X", root, (0.04, -0.22, -0.48), rot=(math.radians(90), 0, 0), bevel_w=0.004)
    return root


def build_right_elephant(m):
    root = make_empty("PART_right_elephant")
    loft("RE_Arm", [(-0.48, 0.15, 0.16, 0), (-0.08, 0.16, 0.17, 0)], m["primary"], root)
    # ค้อนถล่มดินติดไอพ่นหลังหัวค้อน!
    cyl("RE_Shaft", 0.055, 0.055, 1.48, 10, m["gunmetal"], root, (-0.02, -0.68, -0.48), rot=(math.radians(90), 0, 0))
    box("RE_Head", (0.56, 0.72, 0.56), m["acc_elephant"], root, (-0.02, -1.26, -0.48), bevel_w=0.04)
    for sy in (-0.36, 0.36):
        box(f"RE_Face_{sy}", (0.60, 0.12, 0.60), m["silver"], root, (-0.02, -1.26 + sy, -0.48), bevel_w=0.02)
    box("RE_Core", (0.62, 0.24, 0.24), m["glow_blue"], root, (-0.02, -1.26, -0.48))
    cyl("RE_Boost", 0.14, 0.09, 0.26, 10, m["gunmetal"], root, (-0.02, -1.26, -0.14))
    cyl("RE_BoostGlow", 0.10, 0.05, 0.05, 10, m["glow_blue"], root, (-0.02, -1.26, -0.02))
    return root


def build_right_eagle(m):
    root = make_empty("PART_right_eagle")
    loft("RA_Arm", [(-0.46, 0.14, 0.15, 0), (-0.08, 0.15, 0.16, 0)], m["primary"], root)
    # ปืนกลวายุ 6 ลำกล้อง Gatling!
    box("RA_Housing", (0.36, 0.44, 0.36), m["gunmetal"], root, (-0.12, -0.22, -0.36))
    cyl("RA_Drum", 0.16, 0.16, 0.24, 12, m["acc_eagle"], root, (-0.28, -0.22, -0.32), rot=(0, math.pi / 2, 0))
    for k in range(6):
        ang = k * TAU_STEP
        cyl(f"RA_Barrel_{k}", 0.035, 0.035, 0.96, 8, m["silver"], root,
            (-0.12 + math.cos(ang) * 0.10, -0.82, -0.36 + math.sin(ang) * 0.10), rot=(math.radians(90), 0, 0))
    cyl("RA_MuzzleRing", 0.16, 0.16, 0.08, 12, m["glow_cyan"], root, (-0.12, -1.20, -0.36), rot=(math.radians(90), 0, 0))
    return root


TAU_STEP = math.pi * 2.0 / 6.0


def build_right_naga(m):
    root = make_empty("PART_right_naga")
    loft("RN_Arm", [(-0.46, 0.14, 0.15, 0), (-0.08, 0.15, 0.16, 0)], m["primary"], root)
    # ปืนใหญ่มณีทรงปากพญานาค + แก้วมณีลอยกลางราง!
    box("RN_Body", (0.34, 0.68, 0.30), m["acc_naga"], root, (-0.06, -0.36, -0.44), bevel_w=0.025)
    for sz in (-0.14, 0.14):
        prong = [(-0.04, 0.0), (0.04, 0.0), (0.02, 0.72), (-0.05, 0.60)]
        poly(f"RN_Rail_{sz}", prong, 0.12, m["gold"], "X", root, (-0.06, -0.66, -0.44 + sz), rot=(math.radians(90), 0, 0))
    # ลูกแก้วมณีมรกตส่องแสงตรงกลาง
    sphere("RN_Jewel", 0.155, m["glow_emerald"], root, (-0.06, -1.06, -0.44), (0.9, 1.35, 0.9))
    return root


# ============================================================
# 4. LEG REPLACEMENTS (Replaces Shin + Knee + Calf Fin + Boot per leg; Ankle at local Z=-0.82 -> Sole at Z=-1.08!)
# ============================================================
def build_leg_pair(fam, m):
    parts = []
    for s_tag, sign in [("L", 1), ("R", -1)]:
        root = make_empty(f"PART_legs_{fam}_{s_tag}")
        # ข้อต่อข้อเท้า + คอลาร์ปิดช่องว่างระหว่างหน้าแข้งกับบูททุกตระกูล!
        cyl(f"LG_AnkleDrum_{fam}_{s_tag}", 0.125, 0.125, 0.28, 12, m["gunmetal"], root, (0, 0, -0.82), rot=(0, math.pi / 2, 0))
        box(f"LG_AnkleCollar_{fam}_{s_tag}", (0.34, 0.36, 0.22), m["silver"], root, (0, -0.02, -0.88), bevel_w=0.015)
        if fam == "tiger":
            # ขาเพรียวพยัคฆ์ + สนับเข่าเขี้ยวทอง + บูทกรงเล็บ
            loft(f"LGT_Shin_{s_tag}", [(-0.76, 0.17, 0.21, 0), (-0.42, 0.21, 0.25, 0), (-0.04, 0.18, 0.20, 0)], m["acc_tiger"], root)
            poly(f"LGT_Knee_{s_tag}", [(-0.12, -0.14), (0.12, -0.14), (0.15, 0.14), (0, 0.28), (-0.15, 0.14)], 0.18, m["gold"], "Y", root, (0, -0.22, 0.04))
            box(f"LGT_Glow_{s_tag}", (0.08, 0.06, 0.28), m["glow_amber"], root, (0, -0.25, -0.34))
            poly(f"LGT_Fin_{s_tag}", [(-0.06, -0.20), (0.08, -0.20), (0.34, -0.46), (0.08, 0.20)], 0.12, m["gold"], "X", root, (0, 0.25, -0.24))
            # บูทกรงเล็บแตะพื้น Z=-1.08 พอดี
            box(f"LGT_Sole_{s_tag}", (0.36, 0.62, 0.10), m["gunmetal"], root, (0, -0.12, -1.03))
            for cx in (-0.11, 0.0, 0.11):
                cyl(f"LGT_ToeClaw_{s_tag}_{cx}", 0.045, 0.0, 0.24, 6, m["gold"], root, (cx, -0.46, -1.01), rot=(math.radians(90), 0, 0))
        elif fam == "elephant":
            # ขาป้อมปราการหนาพิเศษ + เกราะกันกระแทก + เท้าคชสารใหญ่
            box(f"LGE_Shin_{s_tag}", (0.50, 0.56, 0.80), m["acc_elephant"], root, (0, -0.02, -0.40), bevel_w=0.04)
            box(f"LGE_Knee_{s_tag}", (0.44, 0.24, 0.36), m["secondary"], root, (0, -0.28, 0.02), bevel_w=0.03)
            box(f"LGE_Glow_{s_tag}", (0.20, 0.08, 0.14), m["glow_blue"], root, (0, -0.32, -0.38))
            box(f"LGE_Bumper_{s_tag}", (0.54, 0.22, 0.22), m["gold"], root, (0, -0.26, -0.78), bevel_w=0.02)
            box(f"LGE_Sole_{s_tag}", (0.52, 0.72, 0.16), m["gunmetal"], root, (0, -0.10, -1.00), bevel_w=0.025)
        elif fam == "eagle":
            # ขาอินทรีติดครีบไอพ่นคู่ + กรงเล็บเวหา
            loft(f"LGA_Shin_{s_tag}", [(-0.76, 0.15, 0.19, 0), (-0.42, 0.19, 0.23, 0), (-0.04, 0.16, 0.19, 0)], m["acc_eagle"], root)
            box(f"LGA_Glow_{s_tag}", (0.09, 0.06, 0.30), m["glow_cyan"], root, (0, -0.24, -0.34))
            # ปีกไอพ่นข้างน่อง (ยึดติดเข้ากับน่องด้วยฐานยึดแน่นหนา ไม่มีช่องว่าง)
            box(f"LGA_WingMount_{s_tag}", (0.14, 0.24, 0.30), m["gunmetal"], root, (sign * 0.15, 0.16, -0.34), bevel_w=0.015)
            wing = [(-0.08, -0.14), (0.34, 0.16), (0.46, 0.02), (0.14, -0.24), (-0.06, -0.22)]
            poly(f"LGA_Wing_{s_tag}", wing, 0.05, m["silver"], "X", root, (sign * 0.17, 0.14, -0.30), rot=(0, 0, sign * math.radians(-18)))
            cyl(f"LGA_Jet_{s_tag}", 0.09, 0.06, 0.28, 10, m["gunmetal"], root, (0, 0.21, -0.44), rot=(math.radians(24), 0, 0))
            cyl(f"LGA_JetGlow_{s_tag}", 0.07, 0.04, 0.05, 10, m["glow_cyan"], root, (0, 0.26, -0.56), rot=(math.radians(24), 0, 0))
            box(f"LGA_Sole_{s_tag}", (0.34, 0.58, 0.10), m["gunmetal"], root, (0, -0.10, -1.03))
            box(f"LGA_Talon_{s_tag}", (0.28, 0.24, 0.12), m["gold"], root, (0, -0.38, -1.02))
        elif fam == "naga":
            # ขาเกล็ดมรกต + ครีบวารีด้านข้าง
            loft(f"LGN_Shin_{s_tag}", [(-0.76, 0.18, 0.22, 0), (-0.42, 0.22, 0.26, 0), (-0.04, 0.18, 0.21, 0)], m["acc_naga"], root)
            box(f"LGN_Glow_{s_tag}", (0.10, 0.06, 0.34), m["glow_emerald"], root, (0, -0.26, -0.36))
            fin = [(0, -0.24), (0.32, -0.06), (0.28, 0.22), (0, 0.18)]
            poly(f"LGN_Fin_{s_tag}", fin, 0.05, m["gold"], "X", root, (sign * 0.21, 0.14, -0.36))
            box(f"LGN_Sole_{s_tag}", (0.38, 0.64, 0.12), m["gunmetal"], root, (0, -0.10, -1.02))
            box(f"LGN_Toe_{s_tag}", (0.34, 0.24, 0.14), m["gold"], root, (0, -0.34, -0.99))
        parts.append(root)
    return parts


def build_naga_tail(m):
    root = make_empty("PART_legs_naga_TAIL")
    # ฐานโคนหางยึดลึกเข้าหลังเอว ไม่มีช่องว่าง
    box("NT_RootMount", (0.34, 0.26, 0.26), m["gunmetal"], root, (0, 0.14, -0.02), bevel_w=0.02)
    cur_y = 0.22
    cur_z = -0.04
    pts = [(cur_y, cur_z)]
    # ต่อปล้องหางซ้อนเหลื่อมกันพร้อมข้อต่อทรงกลมและครีบหลังมรกต
    for i in range(6):
        s = 1.0 - i * 0.11
        seg_len = 0.34 * s
        seg_w = 0.28 * s
        seg_h = 0.24 * s
        pitch_deg = -16 + i * 7
        pitch = math.radians(pitch_deg)
        next_y = cur_y + seg_len * 0.72 * math.cos(pitch)
        next_z = cur_z + seg_len * 0.72 * math.sin(pitch)
        mid_y = (cur_y + next_y) * 0.5
        mid_z = (cur_z + next_z) * 0.5
        sphere(f"NT_Joint_{i}", seg_h * 0.48, m["gunmetal"], root, (0, cur_y, cur_z))
        box(f"NT_Seg_{i}", (seg_w, seg_len, seg_h), m["acc_naga"] if i % 2 == 0 else m["gold"], root,
            (0, mid_y, mid_z), rot=(pitch, 0, 0), bevel_w=0.016)
        box(f"NT_Spine_{i}", (0.045, seg_len * 0.55, 0.11 * s), m["glow_emerald"] if i % 2 == 0 else m["gold"], root,
            (0, mid_y, mid_z + seg_h * 0.55), rot=(pitch - 0.35, 0, 0), bevel_w=0.006)
        cur_y = next_y
        cur_z = next_z
        pts.append((cur_y, cur_z))
    # ปลายหางหอกมรกตเชื่อมติดแน่นกับปล้องสุดท้าย
    tip_pts = [(-0.08, 0.0), (0.14, 0.16), (0.48, 0.02), (0.14, -0.14)]
    poly("NT_Tip", tip_pts, 0.06, m["glow_emerald"], "X", root, (0, cur_y - 0.02, cur_z), rot=(math.radians(20), 0, 0))
    sphere("NT_TipCollar", 0.09, m["gold"], root, (0, cur_y - 0.02, cur_z))
    return root


def render_showcase(parts_by_fam, m):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 600
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.view_settings.exposure = -1.0

    world = bpy.data.worlds.new("ShowWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.72, 0.78, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    def add_light(name, loc, tgt, energy):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy; ld.size = 4.0
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    add_light("Key", (4.5, -5.0, 4.5), (0, 0, 0), 420)
    add_light("Fill", (-4.5, -4.0, 2.5), (0, 0, 0), 180)
    add_light("Rim", (0, 5.0, 3.8), (0, 0, 0), 300)

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (0.0, -5.6, 1.45)
    cam.data.lens = 42
    cam.rotation_euler = (Vector((0, 0, -0.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    # ซ่อนทุกชิ้นก่อน แล้วเปิดโชว์ทีละตระกูล 4 ชิ้นเรียงกัน!
    all_roots = [o for o in bpy.data.objects if o.name.startswith("PART_")]
    for fam in ("tiger", "elephant", "eagle", "naga"):
        for o in all_roots:
            hide_tree = True
            for ch in [o] + list(o.children_recursive):
                ch.hide_render = hide_tree
        p_head, p_left, p_right, p_leg_l = parts_by_fam[fam]
        layout = [(p_head, (-1.85, 0, -0.1)), (p_left, (-0.55, 0, 0.35)), (p_right, (0.75, 0, 0.35)), (p_leg_l, (2.0, 0, 0.48))]
        for obj, pos in layout:
            obj.location = pos
            obj.rotation_euler = (0, 0, math.radians(-22))
            for ch in [obj] + list(obj.children_recursive):
                ch.hide_render = False
        scene.render.filepath = os.path.join(BLENDER_DIR, f"showcase_{fam}.png")
        bpy.ops.render.render(write_still=True)
        for obj, _ in layout:
            obj.location = (0, 0, 0)
            obj.rotation_euler = (0, 0, 0)
            for ch in [obj] + list(obj.children_recursive):
                ch.hide_render = False


def main():
    clear_scene()
    m = make_mats()
    ht = build_head_tiger(m);    he = build_head_elephant(m);    ha = build_head_eagle(m);    hn = build_head_naga(m)
    lt = build_left_tiger(m);    le = build_left_elephant(m);    la = build_left_eagle(m);    ln = build_left_naga(m)
    rt = build_right_tiger(m);   re = build_right_elephant(m);   ra = build_right_eagle(m);   rn = build_right_naga(m)
    lgt = build_leg_pair("tiger", m); lge = build_leg_pair("elephant", m); lga = build_leg_pair("eagle", m); lgn = build_leg_pair("naga", m)
    ntail = build_naga_tail(m)

    # Export ทั้งหมดเป็นไฟล์ GLB เดียว (จัดวาง origin ที่ (0,0,0) ทุกชิ้นเพื่อให้สวมเข้าข้อต่อเป๊ะ!)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.name.startswith("PART_"):
            obj.select_set(True)
            for ch in obj.children_recursive:
                ch.select_set(True)
    glb_path = os.path.join(ASSETS_DIR, "modular_parts.glb")
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=True, export_yup=True, export_materials="EXPORT")
    print("EXPORTED modular_parts.glb")

    # Save .blend source and render 4 family showcase sheets!
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "modular_parts.blend"))
    render_showcase({
        "tiger": (ht, lt, rt, lgt[0]),
        "elephant": (he, le, re, lge[0]),
        "eagle": (ha, la, ra, lga[0]),
        "naga": (hn, ln, rn, lgn[0]),
    }, m)
    print("RENDERED 4 SHOWCASE SHEETS")


if __name__ == "__main__":
    main()
