# ACCEPTANCE-EVIDENCE · GT-23854 参数化建筑立面

> 平台任务：GT 参数化/可复用专业系统 · 参数化建筑立面 · 中等
> 本文件在仓库根目录，全部证据为**可复跑命令 + 真实退出码 + 真实计数**（平台不读图片，截图仅作辅助）。
> 环境：Blender 5.0.0（`a37564c4df7a`，2025-11-18 构建），Cycles CPU。

---

## AC1 交付 1 个「参数化建筑立面」方向 GT，含可打开的 .blend

```
$ ls -l out/GT-23854-parametric-facade.blend
-rw-r--r-- 118833 bytes

$ blender --background out/GT-23854-parametric-facade.blend --python run/verify.py
CHECK 01_main_object_present         PASS object=Parametric_Facade
...
VERIFY_SUMMARY pass=8 fail=0
退出码: 0
```

`.blend` 可在 Blender 5.0.0 直接打开并渲染（`run/generate.sh` 内部即打开该文件出图，退出码 0）。

## AC2 完整性：模型/材质/贴图/动画关键资源无明显缺失，外部资源可加载

```
CHECK 05_no_external_textures        PASS images=0 all_packed=True
CHECK 04_four_materials              PASS materials=['Concrete_Facade','Glass_Curtain','Ground_Concrete','Interior_Dark','Metal_Mullion']
```

- 外部贴图依赖数 = **0**（材质全部为程序化节点，`bpy.ops.file.pack_all()` 已执行）。
- 交付材质 4 套：`Concrete_Facade`（混凝土墙面）、`Glass_Curtain`（幕墙玻璃）、`Metal_Mullion`（金属竖梃/扶手）、`Interior_Dark`（室内暗背景）。
- 场景对象 5 个：`Parametric_Facade`、`Ground`、`Camera`、`Key_Sun`、`Fill_Area`。
- 无动画/Rig/Simulation；含 Geometry Nodes（本方向核心），见 AC3。

## AC3 可编辑性：核心结构保留原生编辑能力，不以最终网格/截图替代

```
CHECK 02_gn_modifier_unapplied       PASS modifier=FacadeGenerator nodes=164
CHECK 03_seven_params_present        PASS params=['Balcony','Bay Width','Bays','Floor Height','Floors','Mullion Depth','Window Ratio']
```

- 主对象仅挂 1 个 Geometry Nodes 修改器 `FacadeGenerator`，**未 Apply、未烘焙**，含 164 个节点。
- 7 个参数全部暴露在修改器面板：`Floors`、`Bays`、`Floor Height`、`Bay Width`、`Window Ratio`、`Mullion Depth`、`Balcony`。
- 墙体为框架式拼装（横梁 + 窗下裙墙 + 墙垛），窗洞为真实几何开洞，玻璃嵌在墙厚内，非贴图/贴面。

## AC4 复杂度达标：结构/材质/动画/空间/参数信息足够，非简单低模

```
CHECK 06_geometry_realized           PASS evaluated_polys=1710
CHECK 08_param_drives_geometry       PASS polys 1710 -> 2934 (Floors 8->14)
CHECK 07_grounded_z0                 PASS z_min=-0.150 z_max=29.400
```

- 默认参数（8 层 × 6 开间，层高 3.6 m）评估后 **1710 面 / 2280 顶点**。
- 改 `Floors` 8→14 后几何重算为 **2934 面**（参数确实驱动几何，不是静态网格）。
- 结构分支：框架墙体 → 窗阵 → 玻璃 → 竖梃 → 楼板带 → 阳台板/栏板/扶手 → 后墙/右墙/屋顶 → 女儿墙。
- 空间：立面宽 = `Bays × Bay Width` = 18.0 m，高 = `Floors × Floor Height` = 28.8 m，底部贴地 z=0（实测 z_min=-0.150 为楼板带厚度的一半）。

## AC5 可出题可验证：至少能拆出一条明确可执行的 Blender 任务并可验证

以下 5 条均可直接用本工程复跑，验证口径为可断言的数值：

| # | 任务 | 验证口径 |
|---|---|---|
| 1 | 把 `Floors`=14、`Bays`=9、`Window Ratio`=0.80，渲染同视角图 | 高度 50.4 m、宽度 27.0 m、窗数 126；`run/verify.py` 的 `polys` 变化 > 0 |
| 2 | 固定层/开间，扫 `Window Ratio` ∈ {0.5,0.7,0.85} 出三图 | 窗宽 = `Bay Width × ratio`，窗高 = `Floor Height × ratio`，横梁高 = 层高 − 窗高 − 0.22 |
| 3 | 关闭 `Balcony`，检查阳台板/栏板/扶手同时消失 | 面数下降量等于阳台几何面数；立面仍封闭 |
| 4 | 把玻璃材质换为 Low-E（Roughness ≤ 0.05、Coat ≥ 0.5）并对比 | 材质节点仍为程序化，无外部贴图；截图玻璃区域亮度变化 |
| 5 | 输出「人视角」与「鸟瞰」两图 | 两图均无裁切；相机 focal 与位置可在文件中复现 |

`shots/03_param_variant_14f_9b.png` 即第 1 条的实做样例（同一工程调参后重渲，非另建模型）。

## AC6 来源与授权清楚，满足内部评测及改编造题

- 全部几何与材质由本仓库脚本程序化生成（`scripts/23854_gt.py`、`scripts/23854_scene.py`），**原创**，未引用任何第三方模型、贴图、HDRI 或插件。
- 授权范围：可用于客户内部评测、分析及改编造题（含 AI 模型训练与评测），允许改写加工。
- 不含真实生产数据、有效凭证、个人隐私或无权对外交付的第三方内容。

---

## 五闸留痕

```
USABILITY_GATE: 5/5 PASS
闸1 干净环境安装: bash setup/setup.sh        -> evidence/install.log  (下载 394 MB + sha256 OK + Blender 5.0.0, exit 0)
闸2 一条命令启动: bash run/generate.sh       -> evidence/generate.log (GENERATE_OK exit=0)
闸3 示例产出:     shots/*.png 3 张 + out/*.blend
闸4 README 三步:  README.md 安装 -> 启动 -> 看到什么
闸5 无隐藏前置:   仅需 bash + curl + python + Blender；无密钥/私有数据/绝对路径
AC: 6/6
成品四层: L1 输入(参数表) L2 处理(GN 164 节点) L3 输出(.blend+3 图) L4 证据(verify 8/8)
复跑: bash setup/setup.sh && bash run/generate.sh && bash run/verify.sh
```

## 已知限制（如实披露）

- 阳台为悬挑板 + 实体栏板做法，未建结构梁柱节点。
- 玻璃为单层薄片 + 室内暗背景板，未做室内空间与家具。
- 未做竖向分缝、雨棚、设备百叶等次要构件；复杂度定位为「中等」。
- 渲染为 CPU（无 GPU），72 采样 + 降噪，非广告级出图。
