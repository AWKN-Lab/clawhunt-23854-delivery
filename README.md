# GT-23854 · 参数化建筑立面（可复用专业系统）

可编辑的 Blender 原生工程：墙体、窗洞、幕墙竖梃、楼板带、悬挑阳台、女儿墙全部由一个
Geometry Nodes 修改器参数化生成，改参数即整体重算。**未 Apply、未烘焙**，可直接改参数出题。

- Blender 版本：**5.0.0**（`a37564c4df7a`，2025-11-18 构建）
- 渲染：Cycles CPU
- 来源：原创程序化资产，无第三方模型/贴图/插件
- 授权：可用于内部评测、分析及改编造题（含 AI 模型训练与评测），允许改写加工

## 三步复跑

### 1) 安装环境（下载并校验 Blender 5.0.0）

```bash
bash setup/setup.sh
```

输出末尾应看到 `SETUP_OK exit=0` 与 `Blender 5.0.0` 版本行。脚本会校验 sha256
`14d491b6e491c35950b89bac8caa4ab7115596cc056775f427806d3ea2eac698`。
已安装时自动跳过下载（可用 `BLENDER_CACHE` 指定已有目录）。

### 2) 一条命令生成并出图

```bash
bash run/generate.sh
```

产出：

```
out/GT-23854-parametric-facade.blend
shots/01_overview_default_8f_6b.png
shots/02_detail_bay_closeup.png
shots/03_param_variant_14f_9b.png
```

末尾应看到 `GENERATE_OK exit=0`。

### 3) 看到什么 / 怎么验证

```bash
bash run/verify.sh          # 或：blender --background out/GT-23854-parametric-facade.blend --python run/verify.py
```

预期输出 8 行 `CHECK ... PASS` 与 `VERIFY_SUMMARY pass=8 fail=0`，退出码 0。
逐条 AC 证据见 `ACCEPTANCE-EVIDENCE.md`。

## 参数表（修改器面板）

| 参数 | 类型 | 默认 | 作用 |
|---|---|---|---|
| Floors | 整数 | 8 | 楼层数 |
| Bays | 整数 | 6 | 开间数 |
| Floor Height | 浮点 | 3.6 | 层高（米） |
| Bay Width | 浮点 | 3.0 | 开间宽（米） |
| Window Ratio | 浮点 | 0.70 | 窗墙比（窗宽/窗高占开间/层高的比例） |
| Mullion Depth | 浮点 | 0.22 | 竖梃进深（米） |
| Balcony | 布尔 | 开 | 阳台板 + 栏板 + 扶手总开关 |

立面宽 = `Bays × Bay Width`，高 = `Floors × Floor Height`，改参数后保持贴地对齐。

## 目录

```
setup/setup.sh          安装（下载 + sha256 + 解压 + 版本自证）
run/generate.sh         生成 .blend 并渲染 3 张关键截图
run/verify.py           结构断言（8 项），输出 CHECK/VERIFY_SUMMARY
scripts/23854_gt.py     几何与材质生成脚本
scripts/23854_scene.py  场景、相机、灯光与渲染
out/                    主工程 .blend
shots/                  关键截图
evidence/               install / generate / verify 运行日志
ACCEPTANCE-EVIDENCE.md  逐条 AC 文本证据（含命令与退出码）
```

## 已知限制

- 阳台为悬挑板 + 实体栏板，未建结构梁柱节点。
- 玻璃为单层薄片 + 室内暗背景板，未做室内空间。
- 无动画 / Rig / Simulation；参数化为 Geometry Nodes。
- CPU 渲染（72 采样 + 降噪），非广告级出图。
