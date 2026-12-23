"""#23854 GT 生成器：参数化建筑立面（Geometry Nodes 驱动，原创资产）

坐标约定（全部由参数驱动，改参数后仍严格对齐）：
  墙体    中心 (wall_w/2, 0, wall_h/2)，尺寸 (wall_w, 0.30, wall_h)
  玻璃    中心 (half_bay + i*bay_w, -0.19, half_floor + j*floor_h)
  竖梃    中心 (i*bay_w, -0.22, wall_h/2)，i = 0..bays
  楼板带  中心 (wall_w/2, -0.18, j*floor_h)，j = 0..floors
  阳台板  中心 (half_bay + i*bay_w, -0.95, floor_h + 1.05)
  栏板    中心 (同上 x, -1.58, floor_h + 1.62)

用法：blender --background --factory-startup --python 23854_gt.py
"""
import bpy
import math
import os
import sys

OUT = r"D:/awkn-lab/clawhunt/gt/23854"
BLEND = os.path.join(OUT, "out", "GT-23854-parametric-facade.blend")


# ---------------------------------------------------------------- 材质
def principled(mat):
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


def set_input(node, names, value):
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    return False


def make_mat(name, base, rough, metal=0.0, transmission=0.0, noise=None, bump=0.06, ior=1.45, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = principled(m)
    set_input(b, ["Base Color"], (*base, 1.0))
    set_input(b, ["Roughness"], rough)
    set_input(b, ["Metallic"], metal)
    set_input(b, ["IOR"], ior)
    if transmission:
        set_input(b, ["Transmission Weight", "Transmission"], transmission)
    if coat:
        set_input(b, ["Coat Weight"], coat)
        set_input(b, ["Coat Roughness"], 0.02)
    if noise:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 6.0
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        nt.links.new(tex.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- GN 辅助
def m_node(nt, op, a=None, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is not None:
            n.inputs[i].default_value = v
    return n


def vec3(nt, x=None, y=None, z=None):
    """CombineXYZ；参数可为 socket（连线）或数值。"""
    n = nt.nodes.new("ShaderNodeCombineXYZ")
    for axis, v in (("X", x), ("Y", y), ("Z", z)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[axis].default_value = v
        else:
            nt.links.new(v, n.inputs[axis])
    return n


def cube(nt, sx=None, sy=None, sz=None):
    """Mesh Cube，尺寸可为 socket 或数值。"""
    n = nt.nodes.new("GeometryNodeMeshCube")
    n.inputs["Size"].default_value = (1.0, 1.0, 1.0)
    n.inputs["Vertices X"].default_value = 2
    n.inputs["Vertices Y"].default_value = 2
    n.inputs["Vertices Z"].default_value = 2
    # 用 Transform 缩放，避免 Size 只能接向量常量
    tr = nt.nodes.new("GeometryNodeTransform")
    nt.links.new(n.outputs["Mesh"], tr.inputs["Geometry"])
    s = vec3(nt, sx, sy, sz)
    nt.links.new(s.outputs["Vector"], tr.inputs["Scale"])
    return tr


def build_gn(mat_wall, mat_glass, mat_metal, mat_interior):
    ng = bpy.data.node_groups.new("FacadeGenerator", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, st, dv in [
        ("Floors", "NodeSocketInt", 8),
        ("Bays", "NodeSocketInt", 6),
        ("Floor Height", "NodeSocketFloat", 3.6),
        ("Bay Width", "NodeSocketFloat", 3.0),
        ("Window Ratio", "NodeSocketFloat", 0.70),
        ("Mullion Depth", "NodeSocketFloat", 0.22),
        ("Balcony", "NodeSocketBool", True),
    ]:
        s = ng.interface.new_socket(name, in_out="INPUT", socket_type=st)
        s.default_value = dv
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nt = ng
    gi = nt.nodes.new("NodeGroupInput")
    go = nt.nodes.new("NodeGroupOutput")
    gi.location = (-1800, 0)

    def f(name):
        for s in gi.outputs:
            if s.name == name:
                return s
        raise KeyError(name)

    def L(a, b):
        nt.links.new(a, b)

    # ---- 派生尺寸
    wall_w = m_node(nt, "MULTIPLY")
    L(f("Bays"), wall_w.inputs[0])
    L(f("Bay Width"), wall_w.inputs[1])

    wall_h = m_node(nt, "MULTIPLY")
    L(f("Floors"), wall_h.inputs[0])
    L(f("Floor Height"), wall_h.inputs[1])

    half_w = m_node(nt, "MULTIPLY")
    L(wall_w.outputs[0], half_w.inputs[0])
    half_w.inputs[1].default_value = 0.5

    half_h = m_node(nt, "MULTIPLY")
    L(wall_h.outputs[0], half_h.inputs[0])
    half_h.inputs[1].default_value = 0.5

    win_w = m_node(nt, "MULTIPLY")
    L(f("Bay Width"), win_w.inputs[0])
    L(f("Window Ratio"), win_w.inputs[1])

    win_h = m_node(nt, "MULTIPLY")
    L(f("Floor Height"), win_h.inputs[0])
    L(f("Window Ratio"), win_h.inputs[1])

    half_bay = m_node(nt, "MULTIPLY")
    L(f("Bay Width"), half_bay.inputs[0])
    half_bay.inputs[1].default_value = 0.5

    half_floor = m_node(nt, "MULTIPLY")
    L(f("Floor Height"), half_floor.inputs[0])
    half_floor.inputs[1].default_value = 0.5

    one_plus_bays = m_node(nt, "ADD")
    L(f("Bays"), one_plus_bays.inputs[0])
    one_plus_bays.inputs[1].default_value = 1.0

    one_plus_floors = m_node(nt, "ADD")
    L(f("Floors"), one_plus_floors.inputs[0])
    one_plus_floors.inputs[1].default_value = 1.0

    # ---- A. 框架式墙体：横梁 + 窗下裙墙 + 墙垛（真实窗洞，玻璃凹进墙内）
    sill_h = 0.22          # 窗下裙墙高
    head_h = 0.22          # 窗上横梁高
    # 横梁高度 = 层高 - 窗高 - 裙墙高
    beam_h = m_node(nt, "SUBTRACT")
    L(f("Floor Height"), beam_h.inputs[0])
    L(win_h.outputs[0], beam_h.inputs[1])
    beam_h2 = m_node(nt, "SUBTRACT")
    L(beam_h.outputs[0], beam_h2.inputs[0])
    beam_h2.inputs[1].default_value = head_h
    # 横梁中心 z = head_h + win_h + beam_h/2
    beam_half = m_node(nt, "MULTIPLY")
    L(beam_h2.outputs[0], beam_half.inputs[0])
    beam_half.inputs[1].default_value = 0.5
    head_win = m_node(nt, "ADD")
    L(win_h.outputs[0], head_win.inputs[0])
    head_win.inputs[1].default_value = head_h
    beam_z = m_node(nt, "ADD")
    L(head_win.outputs[0], beam_z.inputs[0])
    L(beam_half.outputs[0], beam_z.inputs[1])

    beam_line = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Floors"), beam_line.inputs["Count"])
    L(vec3(nt, half_w.outputs[0], 0.0, 0.0).outputs["Vector"], beam_line.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], beam_line.inputs["Offset"])
    beam = cube(nt, wall_w.outputs[0], 0.30, beam_h2.outputs[0])
    beam_mv = nt.nodes.new("GeometryNodeTransform")
    L(beam.outputs["Geometry"], beam_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, 0.0, beam_z.outputs[0]).outputs["Vector"], beam_mv.inputs["Translation"])
    beam_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(beam_line.outputs["Mesh"], beam_inst.inputs["Points"])
    L(beam_mv.outputs["Geometry"], beam_inst.inputs["Instance"])
    beam_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(beam_inst.outputs["Instances"], beam_real.inputs["Geometry"])
    beam_mat = nt.nodes.new("GeometryNodeSetMaterial")
    beam_mat.inputs["Material"].default_value = mat_wall
    L(beam_real.outputs["Geometry"], beam_mat.inputs["Geometry"])

    # 窗下裙墙
    sill_line = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Floors"), sill_line.inputs["Count"])
    L(vec3(nt, half_w.outputs[0], 0.0, sill_h * 0.5).outputs["Vector"], sill_line.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], sill_line.inputs["Offset"])
    sill = cube(nt, wall_w.outputs[0], 0.30, sill_h)
    sill_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(sill_line.outputs["Mesh"], sill_inst.inputs["Points"])
    L(sill.outputs["Geometry"], sill_inst.inputs["Instance"])
    sill_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(sill_inst.outputs["Instances"], sill_real.inputs["Geometry"])
    sill_mat = nt.nodes.new("GeometryNodeSetMaterial")
    sill_mat.inputs["Material"].default_value = mat_wall
    L(sill_real.outputs["Geometry"], sill_mat.inputs["Geometry"])

    # 墙垛（竖梃位置的实墙，宽 = 开间 - 窗宽）
    pier_w = m_node(nt, "SUBTRACT")
    L(f("Bay Width"), pier_w.inputs[0])
    L(win_w.outputs[0], pier_w.inputs[1])
    pier_x = nt.nodes.new("GeometryNodeMeshLine")
    L(one_plus_bays.outputs[0], pier_x.inputs["Count"])
    L(vec3(nt, 0.0, 0.0, 0.0).outputs["Vector"], pier_x.inputs["Start Location"])
    L(vec3(nt, f("Bay Width"), 0.0, 0.0).outputs["Vector"], pier_x.inputs["Offset"])
    pier_z = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Floors"), pier_z.inputs["Count"])
    pier_half = m_node(nt, "MULTIPLY")
    L(win_h.outputs[0], pier_half.inputs[0])
    pier_half.inputs[1].default_value = 0.5
    pier_zc = m_node(nt, "ADD")
    L(pier_half.outputs[0], pier_zc.inputs[0])
    pier_zc.inputs[1].default_value = sill_h
    L(vec3(nt, 0.0, 0.0, pier_zc.outputs[0]).outputs["Vector"], pier_z.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], pier_z.inputs["Offset"])
    pier = cube(nt, pier_w.outputs[0], 0.30, win_h.outputs[0])
    pier_i1 = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(pier_x.outputs["Mesh"], pier_i1.inputs["Points"])
    L(pier_z.outputs["Mesh"], pier_i1.inputs["Instance"])
    pier_r1 = nt.nodes.new("GeometryNodeRealizeInstances")
    L(pier_i1.outputs["Instances"], pier_r1.inputs["Geometry"])
    pier_pts = nt.nodes.new("GeometryNodeMeshToPoints")
    L(pier_r1.outputs["Geometry"], pier_pts.inputs["Mesh"])
    pier_i2 = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(pier_pts.outputs["Points"], pier_i2.inputs["Points"])
    L(pier.outputs["Geometry"], pier_i2.inputs["Instance"])
    pier_r2 = nt.nodes.new("GeometryNodeRealizeInstances")
    L(pier_i2.outputs["Instances"], pier_r2.inputs["Geometry"])
    pier_mat = nt.nodes.new("GeometryNodeSetMaterial")
    pier_mat.inputs["Material"].default_value = mat_wall
    L(pier_r2.outputs["Geometry"], pier_mat.inputs["Geometry"])

    # 室内暗背景（玻璃后 0.55 m，让玻璃有内容可折射，避免穿帮）
    back = cube(nt, wall_w.outputs[0], 0.05, wall_h.outputs[0])
    back_mv = nt.nodes.new("GeometryNodeTransform")
    L(back.outputs["Geometry"], back_mv.inputs["Geometry"])
    L(vec3(nt, half_w.outputs[0], 0.55, half_h.outputs[0]).outputs["Vector"], back_mv.inputs["Translation"])
    back_mat = nt.nodes.new("GeometryNodeSetMaterial")
    back_mat.inputs["Material"].default_value = mat_interior
    L(back_mv.outputs["Geometry"], back_mat.inputs["Geometry"])

    # ---- B. 窗点阵（单元格中心）
    xline = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Bays"), xline.inputs["Count"])
    L(vec3(nt, half_bay.outputs[0], 0.0, 0.0).outputs["Vector"], xline.inputs["Start Location"])
    L(vec3(nt, f("Bay Width"), 0.0, 0.0).outputs["Vector"], xline.inputs["Offset"])

    zline = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Floors"), zline.inputs["Count"])
    L(vec3(nt, 0.0, 0.0, half_floor.outputs[0]).outputs["Vector"], zline.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], zline.inputs["Offset"])

    pts_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(xline.outputs["Mesh"], pts_inst.inputs["Points"])
    L(zline.outputs["Mesh"], pts_inst.inputs["Instance"])
    pts_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(pts_inst.outputs["Instances"], pts_real.inputs["Geometry"])
    pts = nt.nodes.new("GeometryNodeMeshToPoints")
    L(pts_real.outputs["Geometry"], pts.inputs["Mesh"])

    # ---- C. 玻璃
    win_w_p = m_node(nt, "ADD")
    L(win_w.outputs[0], win_w_p.inputs[0])
    win_w_p.inputs[1].default_value = 0.03
    win_h_p = m_node(nt, "ADD")
    L(win_h.outputs[0], win_h_p.inputs[0])
    win_h_p.inputs[1].default_value = 0.03
    glass = cube(nt, win_w_p.outputs[0], 0.05, win_h_p.outputs[0])
    glass_mv = nt.nodes.new("GeometryNodeTransform")
    L(glass.outputs["Geometry"], glass_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, 0.0, 0.22).outputs["Vector"], glass_mv.inputs["Translation"])
    glass_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(pts.outputs["Points"], glass_inst.inputs["Points"])
    L(glass_mv.outputs["Geometry"], glass_inst.inputs["Instance"])
    glass_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(glass_inst.outputs["Instances"], glass_real.inputs["Geometry"])
    glass_mat = nt.nodes.new("GeometryNodeSetMaterial")
    glass_mat.inputs["Material"].default_value = mat_glass
    L(glass_real.outputs["Geometry"], glass_mat.inputs["Geometry"])

    # ---- D. 竖梃
    mull_line = nt.nodes.new("GeometryNodeMeshLine")
    L(one_plus_bays.outputs[0], mull_line.inputs["Count"])
    L(vec3(nt, 0.0, 0.0, half_h.outputs[0]).outputs["Vector"], mull_line.inputs["Start Location"])
    L(vec3(nt, f("Bay Width"), 0.0, 0.0).outputs["Vector"], mull_line.inputs["Offset"])

    mull = cube(nt, 0.16, f("Mullion Depth"), wall_h.outputs[0])
    mull_mv = nt.nodes.new("GeometryNodeTransform")
    L(mull.outputs["Geometry"], mull_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, -0.20, 0.0).outputs["Vector"], mull_mv.inputs["Translation"])
    mull_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(mull_line.outputs["Mesh"], mull_inst.inputs["Points"])
    L(mull_mv.outputs["Geometry"], mull_inst.inputs["Instance"])
    mull_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(mull_inst.outputs["Instances"], mull_real.inputs["Geometry"])
    mull_mat = nt.nodes.new("GeometryNodeSetMaterial")
    mull_mat.inputs["Material"].default_value = mat_metal
    L(mull_real.outputs["Geometry"], mull_mat.inputs["Geometry"])

    # ---- E. 楼板带
    slab_line = nt.nodes.new("GeometryNodeMeshLine")
    L(one_plus_floors.outputs[0], slab_line.inputs["Count"])
    L(vec3(nt, half_w.outputs[0], -0.18, 0.0).outputs["Vector"], slab_line.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], slab_line.inputs["Offset"])

    slab_w = m_node(nt, "MULTIPLY")
    L(wall_w.outputs[0], slab_w.inputs[0])
    slab_w.inputs[1].default_value = 1.04

    slab = cube(nt, slab_w.outputs[0], 0.55, 0.30)
    slab_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(slab_line.outputs["Mesh"], slab_inst.inputs["Points"])
    L(slab.outputs["Geometry"], slab_inst.inputs["Instance"])
    slab_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(slab_inst.outputs["Instances"], slab_real.inputs["Geometry"])
    slab_mat = nt.nodes.new("GeometryNodeSetMaterial")
    slab_mat.inputs["Material"].default_value = mat_wall
    L(slab_real.outputs["Geometry"], slab_mat.inputs["Geometry"])

    # ---- F. 阳台（开关控制）
    bx = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Bays"), bx.inputs["Count"])
    L(vec3(nt, half_bay.outputs[0], 0.0, 0.0).outputs["Vector"], bx.inputs["Start Location"])
    L(vec3(nt, f("Bay Width"), 0.0, 0.0).outputs["Vector"], bx.inputs["Offset"])

    bz = nt.nodes.new("GeometryNodeMeshLine")
    L(f("Floors"), bz.inputs["Count"])
    L(vec3(nt, 0.0, 0.0, 0.0).outputs["Vector"], bz.inputs["Start Location"])
    L(vec3(nt, 0.0, 0.0, f("Floor Height")).outputs["Vector"], bz.inputs["Offset"])

    bal_pts_i = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(bx.outputs["Mesh"], bal_pts_i.inputs["Points"])
    L(bz.outputs["Mesh"], bal_pts_i.inputs["Instance"])
    bal_pts_r = nt.nodes.new("GeometryNodeRealizeInstances")
    L(bal_pts_i.outputs["Instances"], bal_pts_r.inputs["Geometry"])
    bal_pts = nt.nodes.new("GeometryNodeMeshToPoints")
    L(bal_pts_r.outputs["Geometry"], bal_pts.inputs["Mesh"])

    bal_w = m_node(nt, "MULTIPLY")
    L(f("Bay Width"), bal_w.inputs[0])
    bal_w.inputs[1].default_value = 1.0

    bal_slab = cube(nt, bal_w.outputs[0], 1.58, 0.30)
    bal_slab_mv = nt.nodes.new("GeometryNodeTransform")
    L(bal_slab.outputs["Geometry"], bal_slab_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, -0.64, 0.0).outputs["Vector"], bal_slab_mv.inputs["Translation"])
    bal_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(bal_pts.outputs["Points"], bal_inst.inputs["Points"])
    L(bal_slab_mv.outputs["Geometry"], bal_inst.inputs["Instance"])
    bal_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(bal_inst.outputs["Instances"], bal_real.inputs["Geometry"])
    bal_mat = nt.nodes.new("GeometryNodeSetMaterial")
    bal_mat.inputs["Material"].default_value = mat_metal
    L(bal_real.outputs["Geometry"], bal_mat.inputs["Geometry"])

    rail = cube(nt, bal_w.outputs[0], 0.04, 0.95)
    rail_mv = nt.nodes.new("GeometryNodeTransform")
    L(rail.outputs["Geometry"], rail_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, -1.42, 0.585).outputs["Vector"], rail_mv.inputs["Translation"])
    rail_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(bal_pts.outputs["Points"], rail_inst.inputs["Points"])
    L(rail_mv.outputs["Geometry"], rail_inst.inputs["Instance"])
    rail_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(rail_inst.outputs["Instances"], rail_real.inputs["Geometry"])
    rail_mat = nt.nodes.new("GeometryNodeSetMaterial")
    rail_mat.inputs["Material"].default_value = mat_wall
    L(rail_real.outputs["Geometry"], rail_mat.inputs["Geometry"])

    handrail = cube(nt, bal_w.outputs[0], 0.14, 0.09)
    handrail_mv = nt.nodes.new("GeometryNodeTransform")
    L(handrail.outputs["Geometry"], handrail_mv.inputs["Geometry"])
    L(vec3(nt, 0.0, -1.42, 1.13).outputs["Vector"], handrail_mv.inputs["Translation"])
    handrail_inst = nt.nodes.new("GeometryNodeInstanceOnPoints")
    L(bal_pts.outputs["Points"], handrail_inst.inputs["Points"])
    L(handrail_mv.outputs["Geometry"], handrail_inst.inputs["Instance"])
    handrail_real = nt.nodes.new("GeometryNodeRealizeInstances")
    L(handrail_inst.outputs["Instances"], handrail_real.inputs["Geometry"])
    handrail_mat = nt.nodes.new("GeometryNodeSetMaterial")
    handrail_mat.inputs["Material"].default_value = mat_metal
    L(handrail_real.outputs["Geometry"], handrail_mat.inputs["Geometry"])

    bal_join = nt.nodes.new("GeometryNodeJoinGeometry")
    L(bal_mat.outputs["Geometry"], bal_join.inputs[0])
    L(rail_mat.outputs["Geometry"], bal_join.inputs[0])
    L(handrail_mat.outputs["Geometry"], bal_join.inputs[0])

    switch = nt.nodes.new("GeometryNodeSwitch")
    switch.input_type = "GEOMETRY"
    L(f("Balcony"), switch.inputs["Switch"])
    L(bal_join.outputs["Geometry"], switch.inputs["True"])

    # ---- G2. 体块围合：后墙 + 右墙 + 屋顶
    backwall = cube(nt, wall_w.outputs[0], 0.30, wall_h.outputs[0])
    backwall_mv = nt.nodes.new("GeometryNodeTransform")
    L(backwall.outputs["Geometry"], backwall_mv.inputs["Geometry"])
    L(vec3(nt, half_w.outputs[0], 6.0, half_h.outputs[0]).outputs["Vector"], backwall_mv.inputs["Translation"])
    backwall_mat = nt.nodes.new("GeometryNodeSetMaterial")
    backwall_mat.inputs["Material"].default_value = mat_wall
    L(backwall_mv.outputs["Geometry"], backwall_mat.inputs["Geometry"])

    rightwall = cube(nt, 6.0, 0.30, wall_h.outputs[0])
    rightwall_mv = nt.nodes.new("GeometryNodeTransform")
    L(rightwall.outputs["Geometry"], rightwall_mv.inputs["Geometry"])
    rightwall_mv.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(90))
    L(vec3(nt, wall_w.outputs[0], 3.0, half_h.outputs[0]).outputs["Vector"], rightwall_mv.inputs["Translation"])
    rightwall_mat = nt.nodes.new("GeometryNodeSetMaterial")
    rightwall_mat.inputs["Material"].default_value = mat_wall
    L(rightwall_mv.outputs["Geometry"], rightwall_mat.inputs["Geometry"])

    roof = cube(nt, wall_w.outputs[0], 6.0, 0.30)
    roof_mv = nt.nodes.new("GeometryNodeTransform")
    L(roof.outputs["Geometry"], roof_mv.inputs["Geometry"])
    L(vec3(nt, half_w.outputs[0], 3.0, wall_h.outputs[0]).outputs["Vector"], roof_mv.inputs["Translation"])
    roof_mat = nt.nodes.new("GeometryNodeSetMaterial")
    roof_mat.inputs["Material"].default_value = mat_wall
    L(roof_mv.outputs["Geometry"], roof_mat.inputs["Geometry"])

    # ---- H. 女儿墙
    parapet = cube(nt, wall_w.outputs[0], 0.36, 0.60)
    parapet_mv = nt.nodes.new("GeometryNodeTransform")
    L(parapet.outputs["Geometry"], parapet_mv.inputs["Geometry"])
    ph = m_node(nt, "ADD")
    L(wall_h.outputs[0], ph.inputs[0])
    ph.inputs[1].default_value = 0.30
    L(vec3(nt, half_w.outputs[0], -0.02, ph.outputs[0]).outputs["Vector"], parapet_mv.inputs["Translation"])
    parapet_mat = nt.nodes.new("GeometryNodeSetMaterial")
    parapet_mat.inputs["Material"].default_value = mat_wall
    L(parapet_mv.outputs["Geometry"], parapet_mat.inputs["Geometry"])

    join_all = nt.nodes.new("GeometryNodeJoinGeometry")
    for out in (beam_mat.outputs["Geometry"], sill_mat.outputs["Geometry"],
                pier_mat.outputs["Geometry"], back_mat.outputs["Geometry"],
                glass_mat.outputs["Geometry"],
                mull_mat.outputs["Geometry"], slab_mat.outputs["Geometry"],
                switch.outputs[0],
                parapet_mat.outputs["Geometry"],
                backwall_mat.outputs["Geometry"], rightwall_mat.outputs["Geometry"],
                roof_mat.outputs["Geometry"]):
        L(out, join_all.inputs[0])

    final = nt.nodes.new("GeometryNodeRealizeInstances")
    L(join_all.outputs["Geometry"], final.inputs["Geometry"])
    L(final.outputs["Geometry"], go.inputs["Geometry"])
    return ng


bpy.ops.wm.read_factory_settings(use_empty=True)

MAT_WALL = make_mat("Concrete_Facade", (0.36, 0.34, 0.31), 0.78, noise=13.0, bump=0.20)
MAT_GLASS = make_mat("Glass_Curtain", (0.52, 0.60, 0.68), 0.03, transmission=0.55, ior=1.52, coat=0.45)
MAT_METAL = make_mat("Metal_Mullion", (0.16, 0.17, 0.18), 0.30, metal=0.92)
MAT_INTERIOR = make_mat("Interior_Dark", (0.09, 0.09, 0.10), 0.90)

ng = build_gn(MAT_WALL, MAT_GLASS, MAT_METAL, MAT_INTERIOR)

mesh = bpy.data.meshes.new("facade_base")
ob = bpy.data.objects.new("Parametric_Facade", mesh)
bpy.context.collection.objects.link(ob)
mod = ob.modifiers.new("FacadeGenerator", "NODES")
mod.node_group = ng

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = ob.evaluated_get(dg)
bb = [ev.matrix_world @ v.co for v in ev.data.vertices]
xs = [p.x for p in bb]
ys = [p.y for p in bb]
zs = [p.z for p in bb]
print("EVAL verts", len(ev.data.vertices), "polys", len(ev.data.polygons))
print("BBOX x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))

os.makedirs(os.path.dirname(BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED", BLEND)
