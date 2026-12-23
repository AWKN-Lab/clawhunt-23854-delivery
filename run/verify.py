"""闸5 无隐藏前置 + AC 结构断言：打开 .blend 逐项校验，输出 CHECK 行与汇总。

用法：blender --background out/GT-23854-parametric-facade.blend --python run/verify.py
退出码：0 = 全部 PASS；1 = 有 FAIL
"""
import bpy
import os
import sys

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


ob = bpy.data.objects.get("Parametric_Facade")
check("01_main_object_present", ob is not None, "object=Parametric_Facade")

mod = ob.modifiers.get("FacadeGenerator") if ob else None
check("02_gn_modifier_unapplied", mod is not None and mod.node_group is not None,
      "modifier=%s nodes=%s" % (mod.name if mod else None, len(mod.node_group.nodes) if mod and mod.node_group else 0))

ng = mod.node_group if mod else None
params = {}
if ng:
    for s in ng.interface.items_tree:
        if getattr(s, "in_out", None) == "INPUT" and s.socket_type != "NodeSocketGeometry":
            params[s.name] = mod[s.identifier]
expected = {"Floors": 8, "Bays": 6, "Floor Height": 3.6, "Bay Width": 3.0,
            "Window Ratio": 0.7, "Mullion Depth": 0.22, "Balcony": True}
ok = all(k in params for k in expected) and all(
    (params[k] == v if isinstance(v, bool) else abs(float(params[k]) - float(v)) < 1e-4)
    for k, v in expected.items())
check("03_seven_params_present", ok, "params=%s" % sorted(params))

mats = [m.name for m in bpy.data.materials]
need = ["Concrete_Facade", "Glass_Curtain", "Metal_Mullion", "Interior_Dark"]
check("04_four_materials", all(n in mats for n in need), "materials=%s" % sorted(mats))

packed = all(not (i.filepath and not i.packed_file) for i in bpy.data.images)
check("05_no_external_textures", packed,
      "images=%d all_packed=%s" % (len(bpy.data.images), packed))

dg = bpy.context.evaluated_depsgraph_get()
ev = ob.evaluated_get(dg)
polys = len(ev.data.polygons)
check("06_geometry_realized", polys > 1000, "evaluated_polys=%d" % polys)

zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
check("07_grounded_z0", abs(min(zs)) < 0.30, "z_min=%.3f z_max=%.3f" % (min(zs), max(zs)))

# 参数生效：Floors 8→14 后几何必须变化
before = polys
for s in ng.interface.items_tree:
    if getattr(s, "in_out", None) == "INPUT" and s.name == "Floors":
        mod[s.identifier] = 14
ob.update_tag()
bpy.context.view_layer.update()
dg2 = bpy.context.evaluated_depsgraph_get()
dg2.update()
after = len(ob.evaluated_get(dg2).data.polygons)
check("08_param_drives_geometry", after > before, "polys %d -> %d (Floors 8->14)" % (before, after))

# 还原
for s in ng.interface.items_tree:
    if getattr(s, "in_out", None) == "INPUT" and s.name == "Floors":
        mod[s.identifier] = 8

fails = [r for r in results if not r[1]]
for n, okk, d in results:
    print("CHECK %-30s %s %s" % (n, "PASS" if okk else "FAIL", d))
print("VERIFY_SUMMARY pass=%d fail=%d" % (len(results) - len(fails), len(fails)))
sys.exit(0 if not fails else 1)
