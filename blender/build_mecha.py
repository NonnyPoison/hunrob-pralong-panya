# ============================================================
# หุ่นรบประลองปัญญา — Blender 5.3 Hard-Surface Mecha Builder
# สร้างโมเดล 3D ตาม BLUE MECHA - FIGHTING GAME CHARACTER DESIGN SHEET
# - Unit: meters, Total Height ~ 3.60 m, Sole strictly at Z = 0.000
# - Facing: -Y (Blender Front View / glTF +Z Front View)
# - Exports: mecha_blue.glb, mecha_red.glb, mecha_blue.blend,
#            turnaround_blue.png, pose_sheet_blue.png
# ============================================================

import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

OUT_DIR = r"C:\Users\NonnyPoison\.gemini\antigravity\scratch\hunrob-github"
ASSETS_DIR = os.path.join(OUT_DIR, "assets")
BLENDER_DIR = os.path.join(OUT_DIR, "blender")
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(BLENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, base_color, metallic=0.35, roughness=0.38, emission=None, emission_strength=0.0, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_palette(variant="blue"):
    if variant == "red":
        return {
            "primary":   make_mat("MAT_Primary",   (0.46, 0.055, 0.075), metallic=0.42, roughness=0.34, coat=0.22),
            "secondary": make_mat("MAT_Secondary", (0.19, 0.024, 0.036), metallic=0.48, roughness=0.32, coat=0.18),
            "silver":    make_mat("MAT_Silver",    (0.40, 0.45, 0.52), metallic=0.56, roughness=0.32, coat=0.12),
            "gunmetal":  make_mat("MAT_Gunmetal",  (0.065, 0.080, 0.110), metallic=0.82, roughness=0.34),
            "dark":      make_mat("MAT_DarkInner", (0.026, 0.032, 0.045), metallic=0.72, roughness=0.42),
            "glow":      make_mat("MAT_Glow",      (1.00, 0.72, 0.14), metallic=0.04, roughness=0.14,
                                  emission=(1.00, 0.54, 0.05), emission_strength=3.6),
            "tick":      make_mat("MAT_Tick",      (0.10, 0.80, 1.00), metallic=0.1, roughness=0.22,
                                  emission=(0.08, 0.70, 1.00), emission_strength=1.8),
        }
    return {
        "primary":   make_mat("MAT_Primary",   (0.052, 0.200, 0.510), metallic=0.42, roughness=0.34, coat=0.22),
        "secondary": make_mat("MAT_Secondary", (0.024, 0.075, 0.210), metallic=0.48, roughness=0.32, coat=0.18),
        "silver":    make_mat("MAT_Silver",    (0.38, 0.44, 0.53), metallic=0.56, roughness=0.32, coat=0.12),
        "gunmetal":  make_mat("MAT_Gunmetal",  (0.065, 0.080, 0.110), metallic=0.82, roughness=0.34),
        "dark":      make_mat("MAT_DarkInner", (0.026, 0.032, 0.045), metallic=0.72, roughness=0.42),
        "glow":      make_mat("MAT_Glow",      (0.12, 0.88, 1.00), metallic=0.04, roughness=0.14,
                              emission=(0.04, 0.82, 1.00), emission_strength=3.6),
        "tick":      make_mat("MAT_Tick",      (1.00, 0.44, 0.04), metallic=0.1, roughness=0.22,
                              emission=(0.95, 0.36, 0.02), emission_strength=1.8),
    }


def make_empty(name, loc=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.12
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    return obj


def finalize_mesh(name, bm, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.015, bevel_seg=2, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_w > 0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_w,
            segments=bevel_seg,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.location = loc
    obj.rotation_euler = rot
    if parent is not None:
        obj.parent = parent
    return obj


def add_chamfer_box(name, size, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.018, bevel_seg=2, taper_top=1.0, taper_y_top=1.0, taper_bot=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        if v.co.z > 0:
            v.co.x *= taper_top
            v.co.y *= taper_y_top
        else:
            v.co.x *= taper_bot
    return finalize_mesh(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=bevel_seg)


def add_poly_extrude(name, pts_2d, depth, mat, axis="Y", parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.014, bevel_seg=2):
    bm = bmesh.new()
    if axis == "Y":
        verts = [bm.verts.new((p[0], -depth / 2.0, p[1])) for p in pts_2d]
        face = bm.faces.new(verts)
        res = bmesh.ops.extrude_face_region(bm, geom=[face])
        ext_verts = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0.0, depth, 0.0), verts=ext_verts)
    elif axis == "X":
        verts = [bm.verts.new((-depth / 2.0, p[0], p[1])) for p in pts_2d]
        face = bm.faces.new(verts)
        res = bmesh.ops.extrude_face_region(bm, geom=[face])
        ext_verts = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(depth, 0.0, 0.0), verts=ext_verts)
    else:  # Z
        verts = [bm.verts.new((p[0], p[1], -depth / 2.0)) for p in pts_2d]
        face = bm.faces.new(verts)
        res = bmesh.ops.extrude_face_region(bm, geom=[face])
        ext_verts = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0.0, 0.0, depth), verts=ext_verts)
    return finalize_mesh(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=bevel_seg)


def add_cyl(name, r_bot, r_top, depth, segs, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.008, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r_bot,
        radius2=r_top,
        depth=depth,
    )
    return finalize_mesh(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=1, smooth=smooth)


def add_sphere(name, radius, segs, rings, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    return finalize_mesh(name, bm, mat, parent, loc, rot, bevel_w=0.0, smooth=True)


def add_lofted_armor(name, sections, mat, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), bevel_w=0.012):
    """สร้างรูปทรงเกราะแบบ Loft หลายหน้าตัดเพื่อให้ได้ส่วนโค้งเหลี่ยมแบบกันดั้ม/Mecha จริง"""
    bm = bmesh.new()
    rings = []
    for z, rx, ry, cy in sections:
        ring = []
        n = 8
        # หน้าตัด 8 เหลี่ยมเฉียง (chamfered octagon)
        oct_pts = [
            (-0.55, -1.00), (0.55, -1.00),
            (1.00, -0.52),  (1.00, 0.52),
            (0.55, 1.00),   (-0.55, 1.00),
            (-1.00, 0.52),  (-1.00, -0.52),
        ]
        for px, py in oct_pts:
            ring.append(bm.verts.new((px * rx, py * ry + cy, z)))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        m = len(r0)
        for j in range(m):
            jn = (j + 1) % m
            bm.faces.new([r0[j], r0[jn], r1[jn], r1[j]])
    bm.faces.new(rings[-1])
    return finalize_mesh(name, bm, mat, parent, loc, rot, bevel_w=bevel_w, bevel_seg=1)


def build_mecha(variant="blue"):
    p = make_palette(variant)

    root = make_empty("RIG_Root", (0, 0, 0))
    # ข้อต่อสะโพกสูง 1.94 ม. (คำนวณตรงกับขาเพื่อให้ฝ่าเท้าแตะ Z = 0.000 พอดี)
    pelvis = make_empty("JOINT_Pelvis", (0, 0, 1.94), root)

    # ============================================================
    # 1. สะโพกและกระโปรงเกราะ (Pelvis + T-Crotch + Angled Skirts)
    # ============================================================
    add_chamfer_box("Pelvis_InnerBlock", (0.76, 0.44, 0.30), p["gunmetal"], pelvis, (0, 0, 0.02), bevel_w=0.018)
    add_chamfer_box("Pelvis_UpperBelt", (0.72, 0.48, 0.14), p["secondary"], pelvis, (0, -0.02, 0.14), bevel_w=0.014, taper_top=0.92)
    add_chamfer_box("Pelvis_BeltBuckle", (0.20, 0.12, 0.16), p["silver"], pelvis, (0, -0.25, 0.10), bevel_w=0.012)

    # เกราะเป้าหน้า-หลังทรง T แหลมแบบในแบบ
    cod_pts = [(-0.14, 0.18), (0.14, 0.18), (0.16, -0.08), (0.09, -0.32), (-0.09, -0.32), (-0.16, -0.08)]
    add_poly_extrude("Pelvis_Codpiece", cod_pts, 0.34, p["primary"], "Y", pelvis, (0, -0.14, -0.03), bevel_w=0.018)
    add_chamfer_box("Pelvis_CodpieceTrim", (0.17, 0.10, 0.24), p["secondary"], pelvis, (0, -0.30, -0.04), bevel_w=0.012)
    add_chamfer_box("Pelvis_CodpieceBottom", (0.15, 0.08, 0.08), p["silver"], pelvis, (0, -0.28, -0.24), bevel_w=0.009)

    # เกราะก้น/หลัง
    rear_pts = [(-0.16, 0.16), (0.16, 0.16), (0.13, -0.24), (-0.13, -0.24)]
    add_poly_extrude("Pelvis_RearCenter", rear_pts, 0.22, p["primary"], "Y", pelvis, (0, 0.19, -0.02), bevel_w=0.016)

    for s_tag, sign in [("L", 1), ("R", -1)]:
        # กระโปรงหน้าเอียง
        f_pts = [(-0.15, 0.16), (0.15, 0.16), (0.18, -0.16), (0.06, -0.24), (-0.16, -0.16)]
        add_poly_extrude(f"Pelvis_FrontSkirt_{s_tag}", f_pts, 0.11, p["primary"], "Y", pelvis,
                         (sign * 0.29, -0.23, -0.05), rot=(math.radians(-10), sign * math.radians(6), sign * math.radians(-8)), bevel_w=0.014)
        add_chamfer_box(f"Pelvis_FrontSkirtInset_{s_tag}", (0.16, 0.05, 0.14), p["secondary"], pelvis,
                        (sign * 0.29, -0.285, -0.05), rot=(math.radians(-10), 0, sign * math.radians(-8)), bevel_w=0.008)
        # กระโปรงหลัง
        add_poly_extrude(f"Pelvis_BackSkirt_{s_tag}", f_pts, 0.11, p["primary"], "Y", pelvis,
                         (sign * 0.29, 0.23, -0.04), rot=(math.radians(10), 0, sign * math.radians(8)), bevel_w=0.014)
        add_chamfer_box(f"Pelvis_BackSkirtInset_{s_tag}", (0.16, 0.05, 0.12), p["secondary"], pelvis,
                        (sign * 0.29, 0.285, -0.04), rot=(math.radians(10), 0, sign * math.radians(8)), bevel_w=0.008)
        # เกราะข้างสะโพก
        s_pts = [(-0.18, 0.12), (0.18, 0.12), (0.15, -0.22), (-0.15, -0.22)]
        add_poly_extrude(f"Pelvis_SideSkirt_{s_tag}", s_pts, 0.09, p["primary"], "X", pelvis,
                         (sign * 0.45, 0.0, -0.04), rot=(0, sign * math.radians(10), 0), bevel_w=0.012)
        add_chamfer_box(f"Pelvis_SideTrim_{s_tag}", (0.04, 0.22, 0.10), p["silver"], pelvis,
                        (sign * 0.495, 0.0, -0.08), rot=(0, sign * math.radians(10), 0), bevel_w=0.006)

    # ============================================================
    # 2. เอว + ลำตัวกว้าง V-Taper + ช่องลมอกคู่ + แกนพลังหกเหลี่ยม
    # ============================================================
    torso = make_empty("JOINT_Torso", (0, 0, 0.18), pelvis)

    # เอว 2 ปล้องเรียว (Dark Gunmetal + Silver Trim + V-bracket ตามแบบ!)
    add_chamfer_box("Waist_Lower", (0.48, 0.36, 0.20), p["gunmetal"], torso, (0, 0.0, 0.10), bevel_w=0.015, taper_top=1.08)
    add_chamfer_box("Waist_Upper", (0.56, 0.40, 0.22), p["secondary"], torso, (0, -0.01, 0.26), bevel_w=0.016, taper_top=1.18)
    add_chamfer_box("Waist_AbsSilver", (0.28, 0.12, 0.20), p["silver"], torso, (0, -0.18, 0.18), bevel_w=0.010, taper_bot=0.72)
    add_chamfer_box("Waist_AbsCore", (0.16, 0.10, 0.12), p["dark"], torso, (0, -0.22, 0.18), bevel_w=0.008)

    for s_tag, sign in [("L", 1), ("R", -1)]:
        # ท่อไฮดรอลิกข้างเอว
        add_cyl(f"Waist_Piston_{s_tag}", 0.036, 0.036, 0.28, 10, p["silver"], torso,
                (sign * 0.26, -0.02, 0.18), rot=(0, sign * math.radians(-16), 0), bevel_w=0.003)

    # เกราะอกหลักทรง V-Taper ลาดเหลี่ยม
    chest_sections = [
        (0.32, 0.34, 0.22, 0.00),
        (0.48, 0.48, 0.30, -0.02),
        (0.76, 0.56, 0.34, -0.03),
        (0.92, 0.46, 0.26, 0.00),
    ]
    add_lofted_armor("Torso_ChestCore", chest_sections, p["primary"], torso, (0, 0, 0), bevel_w=0.016)

    # แผ่นอกหน้าซ้าย-ขวาเฉียงเท่ ๆ + ช่องลมกรอบเงิน
    for s_tag, sign in [("L", 1), ("R", -1)]:
        pec_pts = [(-0.22, -0.16), (0.22, -0.14), (0.26, 0.16), (-0.18, 0.20)]
        add_poly_extrude(f"Chest_PecPlate_{s_tag}", pec_pts, 0.20, p["primary"], "Y", torso,
                         (sign * 0.30, -0.28, 0.68), rot=(math.radians(-6), 0, sign * math.radians(-12)), bevel_w=0.016)

        # กรอบช่องลมสีเงิน + ด้านในสีเข้ม + ซี่ระบายอากาศ 2 ซี่
        add_chamfer_box(f"Chest_VentFrame_{s_tag}", (0.29, 0.09, 0.14), p["silver"], torso,
                        (sign * 0.31, -0.37, 0.66), rot=(math.radians(-6), sign * math.radians(8), sign * math.radians(-12)), bevel_w=0.009)
        add_chamfer_box(f"Chest_VentPocket_{s_tag}", (0.23, 0.06, 0.09), p["dark"], torso,
                        (sign * 0.31, -0.395, 0.66), rot=(math.radians(-6), sign * math.radians(8), sign * math.radians(-12)), bevel_w=0.004)
        add_chamfer_box(f"Chest_VentLouver_{s_tag}", (0.22, 0.04, 0.016), p["silver"], torso,
                        (sign * 0.31, -0.41, 0.66), rot=(math.radians(-6), sign * math.radians(8), sign * math.radians(-12)), bevel_w=0.002)

        # เกราะเหนืออกสีกรมท่าเข้ม & ชิ้นซี่ข้างอก
        add_chamfer_box(f"Chest_TopTrim_{s_tag}", (0.24, 0.20, 0.10), p["secondary"], torso,
                        (sign * 0.28, -0.20, 0.87), rot=(math.radians(16), sign * math.radians(-12), 0), bevel_w=0.010)
        add_chamfer_box(f"Chest_SideRib_{s_tag}", (0.16, 0.26, 0.22), p["secondary"], torso,
                        (sign * 0.42, -0.10, 0.48), rot=(0, sign * math.radians(24), 0), bevel_w=0.012)

    # แกนพลังหกเหลี่ยม/สี่เหลี่ยมคางหมูเรืองแสงกลางอก
    add_chamfer_box("Chest_CoreHousing", (0.26, 0.14, 0.24), p["secondary"], torso, (0, -0.36, 0.66), rot=(math.radians(-6), 0, 0), bevel_w=0.014)
    add_chamfer_box("Chest_CoreBezel", (0.20, 0.08, 0.18), p["gunmetal"], torso, (0, -0.41, 0.66), rot=(math.radians(-6), 0, 0), bevel_w=0.008)
    add_cyl("Chest_CoreGem", 0.072, 0.056, 0.06, 6, p["glow"], torso, (0, -0.445, 0.66), rot=(math.radians(84), 0, 0), bevel_w=0.005, smooth=False)

    # ปกคอสูงทรงเกราะ (Collar) + ลำคอโลหะ
    add_chamfer_box("Torso_CollarBack", (0.48, 0.16, 0.16), p["secondary"], torso, (0, 0.12, 0.92), bevel_w=0.012)
    for s_tag, sign in [("L", 1), ("R", -1)]:
        add_chamfer_box(f"Torso_CollarSide_{s_tag}", (0.09, 0.30, 0.16), p["silver"], torso,
                        (sign * 0.22, 0.00, 0.91), rot=(0, 0, sign * math.radians(-10)), bevel_w=0.009)
    add_cyl("Torso_NeckCyl", 0.115, 0.135, 0.16, 12, p["gunmetal"], torso, (0, 0.0, 0.93), bevel_w=0.006)

    # ============================================================
    # 3. Jetpack ด้านหลัง + ไอพ่นคู่ + เสาอาวุธ/เสาอากาศเฉียงคู่ (Back & Side View ตรงแบบ!)
    # ============================================================
    pack = make_empty("Torso_Backpack", (0, 0.36, 0.68), torso)
    add_chamfer_box("Pack_Body", (0.76, 0.30, 0.56), p["primary"], pack, (0, 0.04, 0.02), bevel_w=0.020, taper_top=0.90)
    add_chamfer_box("Pack_Spine", (0.28, 0.18, 0.44), p["secondary"], pack, (0, 0.18, 0.04), bevel_w=0.014)
    add_chamfer_box("Pack_CenterVent", (0.18, 0.06, 0.20), p["dark"], pack, (0, 0.26, 0.04), bevel_w=0.005)
    add_chamfer_box("Pack_CenterLight", (0.08, 0.05, 0.05), p["glow"], pack, (0, 0.27, 0.10), bevel_w=0.003)

    for s_tag, sign in [("L", 1), ("R", -1)]:
        # โครงครอบไอพ่น
        add_chamfer_box(f"Pack_Pod_{s_tag}", (0.26, 0.26, 0.38), p["primary"], pack,
                        (sign * 0.27, 0.12, -0.02), rot=(math.radians(-12), 0, 0), bevel_w=0.014)
        # กระบอกไอพ่นคู่เอียงหลัง-ลง (ยึดใน Parent เดียวกัน ป้องกันชิ้นลอย!)
        thr_root = make_empty(f"Pack_Thruster_{s_tag}", (sign * 0.24, 0.22, -0.14), pack)
        thr_root.rotation_euler = (math.radians(34), 0, sign * math.radians(-5))
        add_cyl(f"Pack_ThrusterBell_{s_tag}", 0.145, 0.095, 0.28, 16, p["gunmetal"], thr_root, (0, 0, -0.08), bevel_w=0.008)
        add_cyl(f"Pack_ThrusterRim_{s_tag}", 0.125, 0.148, 0.06, 16, p["silver"], thr_root, (0, 0, -0.22), bevel_w=0.004)
        add_cyl(f"Pack_ThrusterGlow_{s_tag}", 0.092, 0.055, 0.04, 14, p["glow"], thr_root, (0, 0, -0.24), bevel_w=0.002)

        # เสาคู่เฉียงขึ้นเหนือไหล่ (ยึดใน Parent เดียวกัน วางเรียงตามแกน Z ท้องถิ่น ต่อเนื่องไร้ช่องว่าง!)
        pyl_root = make_empty(f"Pack_Pylon_{s_tag}", (sign * 0.38, 0.04, 0.20), pack)
        pyl_root.rotation_euler = (math.radians(16), sign * math.radians(20), 0)
        add_cyl(f"Pack_PylonMount_{s_tag}", 0.072, 0.068, 0.24, 12, p["secondary"], pyl_root, (0, 0, 0.10), bevel_w=0.005)
        add_cyl(f"Pack_PylonRod_{s_tag}", 0.052, 0.056, 0.80, 12, p["silver"], pyl_root, (0, 0, 0.58), bevel_w=0.004)
        add_cyl(f"Pack_PylonTip_{s_tag}", 0.060, 0.036, 0.16, 12, p["gunmetal"], pyl_root, (0, 0, 1.02), bevel_w=0.004)

    # ============================================================
    # 4. ส่วนหัว (Head — Helmet + Crest + Forehead Sensor + Eyes + V-Ear Antennas)
    # ============================================================
    head = make_empty("JOINT_Head", (0, -0.01, 0.96), torso)

    add_sphere("Head_Dome", 0.225, 18, 12, p["primary"], head, (0, 0.0, 0.24), scale=(0.94, 1.08, 1.04))
    # เกราะขมับ/แก้ม + เสาสัญญาณหูคู่ (ยึดแน่นใน Parent เดียวกัน)
    for s_tag, sign in [("L", 1), ("R", -1)]:
        add_chamfer_box(f"Head_Cheek_{s_tag}", (0.095, 0.24, 0.17), p["primary"], head,
                        (sign * 0.155, -0.05, 0.15), rot=(0, sign * math.radians(-10), sign * math.radians(16)), bevel_w=0.010)
        add_chamfer_box(f"Head_EarHub_{s_tag}", (0.07, 0.13, 0.13), p["silver"], head, (sign * 0.215, 0.01, 0.22), bevel_w=0.009)
        ant_pts = [(-0.022, 0.0), (0.022, 0.0), (0.014, 0.36), (-0.018, 0.38)]
        add_poly_extrude(f"Head_Antenna_{s_tag}", ant_pts, 0.032, p["primary"], "X", head,
                         (sign * 0.235, 0.05, 0.25), rot=(math.radians(24), sign * math.radians(12), 0), bevel_w=0.004)

    # สันกลางหัว + เซ็นเซอร์หน้าผากเรืองแสง
    crest_pts = [(-0.18, 0.0), (0.16, 0.0), (0.20, 0.14), (0.08, 0.20), (-0.16, 0.14)]
    add_poly_extrude("Head_Crest", crest_pts, 0.10, p["primary"], "X", head, (0, 0.0, 0.37), bevel_w=0.010)
    add_chamfer_box("Head_ForeheadMount", (0.095, 0.10, 0.12), p["secondary"], head, (0, -0.175, 0.35), rot=(math.radians(-14), 0, 0), bevel_w=0.007)
    add_chamfer_box("Head_ForeheadGem", (0.062, 0.045, 0.082), p["glow"], head, (0, -0.225, 0.35), rot=(math.radians(-14), 0, 0), bevel_w=0.003)

    # หน้ากากเทาเงิน + เบ้าตาลึก + ดวงตาเรืองแสงเฉียงคมเด่นชัด (ไม่ถูกเบ้าตาบัง!)
    add_chamfer_box("Head_EyeSocket", (0.26, 0.10, 0.11), p["dark"], head, (0, -0.165, 0.235), bevel_w=0.006)
    for s_tag, sign in [("L", 1), ("R", -1)]:
        add_chamfer_box(f"Head_Eye_{s_tag}", (0.105, 0.05, 0.046), p["glow"], head,
                        (sign * 0.072, -0.232, 0.238), rot=(0, sign * math.radians(16), sign * math.radians(14)), bevel_w=0.003)
    add_chamfer_box("Head_FaceMask", (0.19, 0.14, 0.115), p["silver"], head, (0, -0.18, 0.135), bevel_w=0.009, taper_bot=0.72)
    add_chamfer_box("Head_ChinGuard", (0.095, 0.09, 0.075), p["secondary"], head, (0, -0.23, 0.09), bevel_w=0.008)
    add_chamfer_box("Head_BackVent", (0.22, 0.10, 0.18), p["secondary"], head, (0, 0.20, 0.20), bevel_w=0.010)

    # ============================================================
    # 5. แขนซ้าย-ขวา (Shoulder Pauldron ชิดลำตัว -> Silver Bicep -> Elbow -> Forearm Gauntlet -> Fist)
    # ============================================================
    for s_tag, sign in [("L", 1), ("R", -1)]:
        shoulder = make_empty(f"JOINT_Shoulder_{s_tag}", (sign * 0.64, 0.0, 0.68), torso)
        add_sphere(f"Shoulder_Joint_{s_tag}", 0.145, 14, 10, p["gunmetal"], shoulder, (0, 0, 0))
        add_cyl(f"Shoulder_Bridge_{s_tag}", 0.11, 0.11, 0.20, 10, p["gunmetal"], shoulder, (-sign * 0.08, 0, 0), rot=(0, math.pi / 2, 0), bevel_w=0.005)

        # เกราะไหล่มีสัน 2 ชั้น (Blue main + Dark navy inset + Silver rim)
        p_pts = [(-0.20, -0.16), (0.20, -0.16), (0.24, 0.12), (0.10, 0.20), (-0.18, 0.18)]
        add_poly_extrude(f"Shoulder_Pauldron_{s_tag}", p_pts, 0.44, p["primary"], "X", shoulder,
                         (sign * 0.10, 0.0, 0.08), rot=(0, sign * math.radians(10), 0), bevel_w=0.020)
        add_chamfer_box(f"Shoulder_TopInset_{s_tag}", (0.30, 0.30, 0.07), p["secondary"], shoulder,
                        (sign * 0.10, 0.0, 0.27), rot=(0, sign * math.radians(10), 0), bevel_w=0.009)
        add_chamfer_box(f"Shoulder_OuterTrim_{s_tag}", (0.07, 0.32, 0.16), p["silver"], shoulder,
                        (sign * 0.33, 0.0, 0.04), rot=(0, sign * math.radians(10), 0), bevel_w=0.007)
        add_chamfer_box(f"Shoulder_Tick_{s_tag}", (0.05, 0.08, 0.06), p["tick"], shoulder,
                        (sign * 0.34, -0.10, 0.04), rot=(0, sign * math.radians(10), 0), bevel_w=0.004)

        # ต้นแขนสีเทาเงิน (ตรงตามแบบ Front / Side / Back!)
        add_chamfer_box(f"Arm_Upper_{s_tag}", (0.22, 0.24, 0.42), p["silver"], shoulder, (sign * 0.05, 0.0, -0.25), bevel_w=0.016, taper_bot=0.90)
        add_cyl(f"Arm_UpperCollar_{s_tag}", 0.115, 0.115, 0.08, 12, p["gunmetal"], shoulder, (sign * 0.05, 0.0, -0.45), bevel_w=0.005)

        elbow = make_empty(f"JOINT_Elbow_{s_tag}", (sign * 0.05, 0.0, -0.52), shoulder)
        add_cyl(f"Elbow_Drum_{s_tag}", 0.11, 0.11, 0.24, 14, p["gunmetal"], elbow, (0, 0, 0), rot=(0, math.pi / 2, 0), bevel_w=0.006)
        add_chamfer_box(f"Elbow_Guard_{s_tag}", (0.18, 0.12, 0.16), p["secondary"], elbow, (0, 0.10, 0.0), bevel_w=0.010)

        # ปลายแขน Blue Gauntlet + รางเกราะด้านนอก + แสงฟ้าข้อมือ
        fa_sections = [
            (-0.48, 0.135, 0.145, 0.0),
            (-0.30, 0.165, 0.175, 0.0),
            (-0.08, 0.150, 0.160, 0.0),
        ]
        add_lofted_armor(f"Arm_Forearm_{s_tag}", fa_sections, p["primary"], elbow, (0, 0, 0), bevel_w=0.014)
        add_chamfer_box(f"Arm_OuterPlate_{s_tag}", (0.09, 0.20, 0.38), p["secondary"], elbow, (sign * 0.175, 0.0, -0.27), bevel_w=0.010)
        add_chamfer_box(f"Arm_WristRing_{s_tag}", (0.27, 0.28, 0.07), p["gunmetal"], elbow, (0, 0.0, -0.46), bevel_w=0.008)
        add_chamfer_box(f"Arm_WristGlow_{s_tag}", (0.12, 0.05, 0.05), p["glow"], elbow, (0, -0.15, -0.40), bevel_w=0.003)

        # กำปั้นปั้นแยกส่วน (นิ้วโป้งหันเข้าหาต้นขา + ฝ่ามือ + สันนิ้ว + แผ่นหลังมือ)
        fist = make_empty(f"Hand_Fist_{s_tag}", (0, 0.0, -0.58), elbow)
        add_chamfer_box(f"Fist_Palm_{s_tag}", (0.19, 0.18, 0.19), p["gunmetal"], fist, (0, 0, 0), bevel_w=0.014)
        add_chamfer_box(f"Fist_BackPlate_{s_tag}", (0.07, 0.17, 0.15), p["primary"], fist, (sign * 0.09, 0.0, 0.02), bevel_w=0.008)
        add_chamfer_box(f"Fist_Knuckles_{s_tag}", (0.18, 0.11, 0.10), p["dark"], fist, (-sign * 0.02, -0.05, -0.09), bevel_w=0.010)
        # นิ้วโป้งหันไปด้านหน้า-เข้าหาตัว
        add_chamfer_box(f"Fist_Thumb_{s_tag}", (0.075, 0.10, 0.11), p["gunmetal"], fist,
                        (-sign * 0.09, -0.09, 0.02), rot=(math.radians(24), 0, 0), bevel_w=0.008)

    # ============================================================
    # 6. ขาซ้าย-ขวา (Silver Thigh -> Blue Chunky Shin -> Glowing Vent + Rear Stabilizer Fin + Orange Tick -> Armored Boot Z=0!)
    # ============================================================
    for s_tag, sign in [("L", 1), ("R", -1)]:
        hip = make_empty(f"JOINT_Hip_{s_tag}", (sign * 0.34, 0.0, -0.10), pelvis)  # world Z = 1.84
        add_sphere(f"Hip_Ball_{s_tag}", 0.145, 12, 10, p["gunmetal"], hip, (0, 0, 0))

        # ต้นขาเทาเงินเรียวมีมัดกล้ามเกราะ (ตรงตาม Character Design Sheet!)
        thigh_sections = [
            (-0.70, 0.155, 0.185, 0.00),
            (-0.46, 0.185, 0.215, -0.01),
            (-0.18, 0.205, 0.230, 0.00),
            (-0.04, 0.170, 0.190, 0.00),
        ]
        add_lofted_armor(f"Leg_Thigh_{s_tag}", thigh_sections, p["silver"], hip, (0, 0, 0), bevel_w=0.016)
        add_chamfer_box(f"Leg_ThighSide_{s_tag}", (0.07, 0.24, 0.42), p["gunmetal"], hip, (sign * 0.19, 0.0, -0.36), bevel_w=0.008)

        knee = make_empty(f"JOINT_Knee_{s_tag}", (0, 0.0, -0.76), hip)  # world Z = 1.08
        add_cyl(f"Knee_Drum_{s_tag}", 0.14, 0.14, 0.32, 14, p["gunmetal"], knee, (0, 0, 0), rot=(0, math.pi / 2, 0), bevel_w=0.007)

        # สนับเข่าแหลมหน้า
        k_pts = [(-0.14, -0.18), (0.14, -0.18), (0.16, 0.12), (0.06, 0.22), (-0.06, 0.22), (-0.16, 0.12)]
        add_poly_extrude(f"Knee_Guard_{s_tag}", k_pts, 0.20, p["primary"], "Y", knee, (0, -0.19, 0.02), rot=(math.radians(-6), 0, 0), bevel_w=0.016)
        add_chamfer_box(f"Knee_GuardInset_{s_tag}", (0.16, 0.06, 0.14), p["secondary"], knee, (0, -0.28, 0.04), bevel_w=0.008)

        # หน้าแข้งหนา Blue Calf Armor
        shin_sections = [
            (-0.74, 0.190, 0.220, 0.02),
            (-0.48, 0.225, 0.275, 0.02),
            (-0.20, 0.235, 0.265, 0.01),
            (-0.02, 0.185, 0.215, 0.00),
        ]
        add_lofted_armor(f"Leg_Shin_{s_tag}", shin_sections, p["primary"], knee, (0, 0, 0), bevel_w=0.018)

        # แผ่นไฟเรืองแสงสีฟ้าหน้าแข้ง (ตามแบบ Front View!)
        add_chamfer_box(f"Leg_ShinVentFrame_{s_tag}", (0.16, 0.07, 0.28), p["secondary"], knee, (0, -0.245, -0.34), bevel_w=0.007)
        add_chamfer_box(f"Leg_ShinGlow_{s_tag}", (0.09, 0.05, 0.20), p["glow"], knee, (0, -0.275, -0.34), bevel_w=0.004)

        # จุดไฟสีส้มเล็ก ๆ ด้านข้าง/หลังน่อง (ตรงตาม Side View & Back View!)
        add_chamfer_box(f"Leg_SideTick_{s_tag}", (0.05, 0.09, 0.09), p["tick"], knee, (sign * 0.235, -0.02, -0.52), bevel_w=0.004)
        add_chamfer_box(f"Leg_BackTick_{s_tag}", (0.08, 0.05, 0.08), p["tick"], knee, (0, 0.27, -0.52), bevel_w=0.004)

        # ครีบหลังน่องแหลมพุ่งเฉียงขึ้นหลัง (Signature Side View silhouette!)
        fin_pts = [(-0.08, -0.22), (0.06, -0.22), (0.28, -0.44), (0.08, 0.18), (-0.06, 0.22)]
        add_poly_extrude(f"Leg_CalfFin_{s_tag}", fin_pts, 0.16, p["primary"], "X", knee, (0, 0.24, -0.26), bevel_w=0.014)
        add_chamfer_box(f"Leg_CalfNozzle_{s_tag}", (0.18, 0.14, 0.22), p["gunmetal"], knee, (0, 0.25, -0.48), rot=(math.radians(20), 0, 0), bevel_w=0.008)

        # ข้อเท้า & รองเท้าบูทหลายชิ้น (วัดพื้นล่างสุดที่ world Z = 0.000 พอดี!)
        ankle = make_empty(f"JOINT_Ankle_{s_tag}", (0, 0.0, -0.82), knee)  # world Z = 0.26
        add_cyl(f"Ankle_Joint_{s_tag}", 0.125, 0.125, 0.26, 12, p["gunmetal"], ankle, (0, 0, 0.0), rot=(0, math.pi / 2, 0), bevel_w=0.005)
        add_chamfer_box(f"Ankle_Collar_{s_tag}", (0.34, 0.36, 0.14), p["silver"], ankle, (0, -0.02, 0.01), bevel_w=0.010)
        # หลังเท้าสีน้ำเงิน + กรอบหน้าเท้าสีเทาเข้ม + พื้นบูทแบนแตะ Z=0 พอดี (ankle Z=0.26 -> local bottom=-0.26)
        add_chamfer_box(f"Foot_Instep_{s_tag}", (0.32, 0.42, 0.16), p["primary"], ankle, (0, -0.10, -0.08), rot=(math.radians(-16), 0, 0), bevel_w=0.012)
        add_chamfer_box(f"Foot_Toe_{s_tag}", (0.34, 0.32, 0.14), p["secondary"], ankle, (0, -0.28, -0.15), bevel_w=0.014, taper_top=0.82)
        add_chamfer_box(f"Foot_Sole_{s_tag}", (0.36, 0.64, 0.10), p["gunmetal"], ankle, (0, -0.12, -0.21), bevel_w=0.010)
        add_chamfer_box(f"Foot_Heel_{s_tag}", (0.30, 0.22, 0.12), p["secondary"], ankle, (0, 0.16, -0.14), bevel_w=0.010)

    return root, {
        "pelvis": pelvis, "torso": torso, "head": head,
        "sh_l": bpy.data.objects["JOINT_Shoulder_L"], "el_l": bpy.data.objects["JOINT_Elbow_L"],
        "sh_r": bpy.data.objects["JOINT_Shoulder_R"], "el_r": bpy.data.objects["JOINT_Elbow_R"],
        "hip_l": bpy.data.objects["JOINT_Hip_L"], "knee_l": bpy.data.objects["JOINT_Knee_L"], "ankle_l": bpy.data.objects["JOINT_Ankle_L"],
        "hip_r": bpy.data.objects["JOINT_Hip_R"], "knee_r": bpy.data.objects["JOINT_Knee_R"], "ankle_r": bpy.data.objects["JOINT_Ankle_R"],
    }


def setup_studio(render_w=960, render_h=960):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = render_w
    scene.render.resolution_y = render_h
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
    scene.view_settings.exposure = -1.15

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.76, 0.82, 0.89, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # พื้นรับเงา
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.data.materials.append(make_mat("MAT_Floor", (0.64, 0.70, 0.78), metallic=0.05, roughness=0.76))

    # แสง 3 จุดสมดุลไม่ล้นแสง (เห็นสันเกราะและโทนสีชัดเจน!)
    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("Key", (4.5, -5.8, 5.6), (0, 0, 1.8), 420, 3.8, (1.0, 0.96, 0.90))
    add_area("Fill", (-4.8, -4.0, 3.2), (0, 0, 1.8), 160, 4.8, (0.82, 0.91, 1.0))
    add_area("Rim", (0.2, 5.4, 4.4), (0, 0, 1.9), 340, 3.5, (0.72, 0.89, 1.0))


def look_cam_at(cam, loc, target, lens=50):
    cam.location = loc
    cam.data.lens = lens
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def reset_pose(j):
    for obj in j.values():
        obj.rotation_euler = (0, 0, 0)
    j["pelvis"].location = (0, 0, 1.94)


def apply_pose(j, name):
    reset_pose(j)
    if name == "idle":
        j["pelvis"].location = (0, 0, 1.82)
        j["torso"].rotation_euler = (math.radians(8), 0, math.radians(-18))
        j["head"].rotation_euler = (math.radians(-4), 0, math.radians(18))
        j["sh_l"].rotation_euler = (math.radians(-48), math.radians(-12), math.radians(14))
        j["el_l"].rotation_euler = (math.radians(-78), 0, 0)
        j["sh_r"].rotation_euler = (math.radians(-35), math.radians(10), math.radians(-18))
        j["el_r"].rotation_euler = (math.radians(-86), 0, 0)
        j["hip_l"].rotation_euler = (math.radians(-26), 0, math.radians(14))
        j["knee_l"].rotation_euler = (math.radians(34), 0, 0)
        j["ankle_l"].rotation_euler = (math.radians(-8), 0, 0)
        j["hip_r"].rotation_euler = (math.radians(20), 0, math.radians(-12))
        j["knee_r"].rotation_euler = (math.radians(22), 0, 0)
        j["ankle_r"].rotation_euler = (math.radians(-22), 0, 0)
    elif name == "punch":
        j["pelvis"].location = (0, 0, 1.78)
        j["torso"].rotation_euler = (math.radians(16), 0, math.radians(28))
        j["head"].rotation_euler = (math.radians(-10), 0, math.radians(-26))
        j["sh_l"].rotation_euler = (math.radians(-92), 0, math.radians(-10))
        j["el_l"].rotation_euler = (math.radians(-6), 0, 0)
        j["sh_r"].rotation_euler = (math.radians(26), 0, math.radians(-18))
        j["el_r"].rotation_euler = (math.radians(-98), 0, 0)
        j["hip_l"].rotation_euler = (math.radians(-36), 0, math.radians(12))
        j["knee_l"].rotation_euler = (math.radians(34), 0, 0)
        j["hip_r"].rotation_euler = (math.radians(32), 0, math.radians(-12))
        j["knee_r"].rotation_euler = (math.radians(12), 0, 0)
    elif name == "kick":
        j["pelvis"].location = (0, 0, 1.88)
        j["torso"].rotation_euler = (math.radians(-24), math.radians(14), math.radians(-18))
        j["head"].rotation_euler = (math.radians(16), 0, math.radians(16))
        j["hip_l"].rotation_euler = (math.radians(-98), 0, math.radians(18))
        j["knee_l"].rotation_euler = (math.radians(8), 0, 0)
        j["hip_r"].rotation_euler = (math.radians(12), 0, math.radians(-10))
        j["sh_l"].rotation_euler = (math.radians(-30), 0, math.radians(24))
        j["el_l"].rotation_euler = (math.radians(-70), 0, 0)
        j["sh_r"].rotation_euler = (math.radians(-42), 0, math.radians(-24))
        j["el_r"].rotation_euler = (math.radians(-80), 0, 0)


def measure_bounds(root_obj):
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name != "Studio_Floor":
            for corner in obj.bound_box:
                wc = obj.matrix_world @ Vector(corner)
                mn.x = min(mn.x, wc.x); mn.y = min(mn.y, wc.y); mn.z = min(mn.z, wc.z)
                mx.x = max(mx.x, wc.x); mx.y = max(mx.y, wc.y); mx.z = max(mx.z, wc.z)
    return mn, mx


def export_glb(root_obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    def select_tree(o):
        o.select_set(True)
        for ch in o.children:
            select_tree(ch)
    select_tree(root_obj)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
    )


def render_turnaround(joints):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    views = [
        ("front", (0.0, -7.8, 1.92), (0, 0, 1.92), 50),
        ("side",  (7.8, 0.0, 1.92),  (0, 0, 1.92), 50),
        ("back",  (0.0, 7.8, 1.92),  (0, 0, 1.92), 50),
        ("hero",  (4.6, -6.2, 2.55), (0, 0, 1.88), 46),
    ]
    scene.render.resolution_x = 640
    scene.render.resolution_y = 800
    for tag, loc, tgt, lens in views:
        reset_pose(joints)
        look_cam_at(cam, loc, tgt, lens)
        scene.render.filepath = os.path.join(BLENDER_DIR, f"view_{tag}.png")
        bpy.ops.render.render(write_still=True)

    # ท่าต่อสู้ 3 ท่าตัวอย่าง
    pose_views = [
        ("pose_idle",  (4.2, -5.8, 2.2), (0, 0, 1.82)),
        ("pose_punch", (4.4, -5.6, 2.1), (0, -0.3, 1.75)),
        ("pose_kick",  (4.8, -5.8, 2.2), (0, -0.3, 1.82)),
    ]
    for ptag, loc, tgt in pose_views:
        apply_pose(joints, ptag.replace("pose_", ""))
        look_cam_at(cam, loc, tgt, 46)
        scene.render.filepath = os.path.join(BLENDER_DIR, f"{ptag}.png")
        bpy.ops.render.render(write_still=True)

    reset_pose(joints)


def main():
    # --- 1) สร้าง BLUE MECHA + Render Turnaround + Export .blend & .glb ---
    clear_scene()
    root_b, joints_b = build_mecha("blue")
    mn, mx = measure_bounds(root_b)
    print(f"BLUE BOUNDS: min=({mn.x:.3f},{mn.y:.3f},{mn.z:.3f}) max=({mx.x:.3f},{mx.y:.3f},{mx.z:.3f}) height={mx.z-mn.z:.3f}")

    # Export GLB ที่ท่า Neutral (พื้น Z=0.000 พอดี)
    export_glb(root_b, os.path.join(ASSETS_DIR, "mecha_blue.glb"))
    print("EXPORTED mecha_blue.glb")

    setup_studio()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "mecha_blue.blend"))
    render_turnaround(joints_b)
    print("RENDERED TURNAROUND & POSES")

    # --- 2) สร้าง RED MECHA คู่ขนาน (P1) + Export .glb ---
    clear_scene()
    root_r, _ = build_mecha("red")
    export_glb(root_r, os.path.join(ASSETS_DIR, "mecha_red.glb"))
    print("EXPORTED mecha_red.glb")


if __name__ == "__main__":
    main()
