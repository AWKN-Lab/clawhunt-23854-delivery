"""#23854 场景与渲染：为参数化立面补相机/灯光/地面，输出关键截图并回写 .blend

用法：blender --background <blend> --python 23854_scene.py -- [--render] [--preview]
"""
import bpy
import math
import os
import sys

OUT = r"D:/awkn-lab/clawhunt/gt/23854"
SHOTS = os.path.join(OUT, "shots")
BLEND = os.path.join(OUT, "out", "GT-23854-parametric-facade.blend")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--render" in ARGS
PREVIEW = "--preview" in ARGS
os.makedirs(SHOTS, exist_ok=True)

ob = bpy.data.objects["Parametric_Facade"]
mod = ob.modifiers["FacadeGenerator"]


def iface_inputs():
    return [s for s in mod.node_group.interface.items_tree
            if getattr(s, "in_out", None) == "INPUT" and s.socket_type != "NodeSocketGeometry"]


def set_param(name, value):
    for s in iface_inputs():
        if s.name == name:
            mod[s.identifier] = value
            return True
    return False


print("MOD_INPUTS", [(s.name, mod[s.identifier]) for s in iface_inputs()])

# ---------------------------------------------------------------- 世界
world = bpy.data.worlds.new("Sky") if not bpy.data.worlds else bpy.data.worlds[0]
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.62, 0.72, 1.0)
bg.inputs["Strength"].default_value = 1.1

# ---------------------------------------------------------------- 地面
if "Ground" not in bpy.data.objects:
    bpy.ops.mesh.primitive_plane_add(size=160, location=(12, 0, -0.02))
    g = bpy.context.object
    g.name = "Ground"
    m = bpy.data.materials.new("Ground_Concrete")
    m.use_nodes = True
    b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]
    b.inputs["Base Color"].default_value = (0.30, 0.30, 0.31, 1)
    b.inputs["Roughness"].default_value = 0.85
    g.data.materials.append(m)

# ---------------------------------------------------------------- 灯光
if "Key_Sun" not in bpy.data.objects:
    sun_data = bpy.data.lights.new("Key_Sun", "SUN")
    sun_data.energy = 4.4
    sun_data.angle = math.radians(6)
    sun = bpy.data.objects.new("Key_Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(58), 0, math.radians(38))

if "Fill_Area" not in bpy.data.objects:
    al = bpy.data.lights.new("Fill_Area", "AREA")
    al.energy = 1400
    al.size = 24
    a = bpy.data.objects.new("Fill_Area", al)
    bpy.context.collection.objects.link(a)
    a.location = (-16, -22, 18)
    a.rotation_euler = (math.radians(62), 0, math.radians(-38))

# ---------------------------------------------------------------- 相机
cam = bpy.data.objects.get("Camera")
if cam is None:
    cd = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cd)
    bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam.data.lens = 45


def aim(loc, target):
    from mathutils import Vector
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


# ---------------------------------------------------------------- 渲染设置
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 24 if PREVIEW else 72
sc.cycles.use_denoising = True
sc.render.resolution_x = 960 if PREVIEW else 1920
sc.render.resolution_y = 540 if PREVIEW else 1080
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast" if not PREVIEW else "None"


def shot(name, loc, target, lens=45):
    cam.data.lens = lens
    aim(loc, target)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(SHOTS, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, os.path.exists(sc.render.filepath + ".png"))


if DO_RENDER:
    # 1) 整体 3/4 视角（默认参数：8 层 6 开间）
    shot("01_overview_default_8f_6b", (44, -50, 16), (8.6, 0, 14.2), 30)
    # 2) 近景：窗格 / 竖梃 / 阳台细节
    shot("02_detail_bay_closeup", (14.5, -15.0, 9.6), (8.0, -0.6, 8.2), 42)
    # 3) 参数变化：14 层 9 开间、窗墙比 0.75
    set_param("Floors", 14)
    set_param("Bays", 9)
    set_param("Window Ratio", 0.80)
    bpy.context.view_layer.update()
    print("PARAM_CHANGED", [(s.name, mod[s.identifier]) for s in iface_inputs()])
    shot("03_param_variant_14f_9b", (66, -78, 32), (13.5, 0, 26), 32)
    # 恢复默认并保存
    set_param("Floors", 8)
    set_param("Bays", 6)
    set_param("Window Ratio", 0.70)
    bpy.context.view_layer.update()

# 默认相机位保持整体视角
cam.data.lens = 32
aim((44, -50, 16), (8.6, 0, 14.2))
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SCENE_SAVED", BLEND)
