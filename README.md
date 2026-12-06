# Structure Atlas — JLU-CP iGEM 2027 · Task 2

交互式蛋白质结构可视化网页。**单个 `index.html`，双击即可打开，完全离线。**

> 提交前请把目录/仓库名中的 `yourname` 换成你的拼音姓名。`index.html` 内部不含姓名占位，无需改动。

## 1. 如何打开

双击 `index.html` 即可。不需要服务器、不需要联网、不需要安装依赖。

- 在任意现代浏览器（Chrome / Edge / Firefox / Safari）中打开；
- 页面已内联 3Dmol.js 与全部结构数据，运行时不发起任何网络请求；
- 已在 `file://` + 强制禁止域名解析的无头 Chrome 中验证通过。

## 2. 使用的库

- **3Dmol.js 2.5.5**（BSD-3-Clause），取 `build/3Dmol-min.js`，已完整内联在 `index.html` 中，未使用 CDN。
- 3D 渲染由 3Dmol.js 完成；本项目负责数据预处理、交互逻辑、视觉设计与离线打包。

## 3. 功能

| 要求 | 实现 |
|---|---|
| 三种结构切换 | 1EMA / 1M17 / 1BRS 卡片一键切换 |
| ≥ 4 种表示 | cartoon、stick、ball-and-stick、space-filling、wireframe、surface 共 6 种 |
| 样式可组合 | 蛋白质主样式 + 高亮目标独立样式；例如半透明 surface + 配体球棍 |
| 接触残基高亮 | 5 Å 内接触残基以青绿 stick 叠加显示 |
| 残基标签 | 显示残基名称 + 编号；1BRS 额外带链前缀 `A:` / `D:` |
| 视觉完成度 | 自研配色、布局层级、按钮状态、切换过渡、图例与信息浮层 |

加分功能：点击残基弹窗（名称、编号、到目标最小距离）、任意两原子测距、一键导出 PNG、窄屏响应式、色盲友好配色切换。

## 4. 三种结构与预处理

| PDB | 保留 | 去除 | 高亮目标 |
|---|---|---|---|
| 1EMA | A 链 + `CRO` 发色团 | 水、其余 HETATM | `CRO` |
| 1M17 | A 链 + `AQ4` 配体 | 水、其余 HETATM | `AQ4` |
| 1BRS | A、D 两条链 | 水、其余链与组分 | 对侧链 |

**接触残基判定：** 某残基的任意重原子（排除 H/D）与高亮目标任意重原子的距离 ≤ 5 Å，即为接触残基。1BRS 中，A 链残基以 D 链全部重原子为目标，反之亦然。

预处理细节：

- 只保留 `ATOM` / `HETATM` 坐标行，丢弃 PDB 文件头，减少体积并避免无关外链文本；
- altLoc 仅保留空白或 `A`，避免重复坐标；
- `CRO` 虽是 `HETATM`，但是共价嵌在 GFP 链内的发色团，必须保留；
- `AQ4` 按残基名匹配，不依赖其链 ID；
- 每个接触残基额外记录 CA 原子（无 CA 时用质心）作为标签锚点，并保存 `minDist` 供弹窗显示。

结果：`1EMA` 26 个、`1M17` 20 个、`1BRS` 41 个接触残基，最小距离范围见 `prep/contacts_summary.txt`。

## 5. 复现预处理与构建

只需 Python 3 标准库：

```bash
python prep/prepare.py    # prep/raw/*.pdb -> prep/data.json
python prep/build.py      # data.json + 3Dmol-min.js + template.html -> index.html
```

原始数据下载地址：

```text
https://files.rcsb.org/download/1ema.pdb
https://files.rcsb.org/download/1m17.pdb
https://files.rcsb.org/download/1brs.pdb
```

`prep/` 目录内容：

```text
raw/                  原始 PDB 文件
3Dmol-min.js          固定版本 3Dmol.js 构建产物
prepare.py            筛链、去水、计算 5 Å 接触残基
data.json             生成的 PDB 文本 + 接触残基列表
template.html         页面模板（含占位符）
build.py              把库与数据内联成单一 index.html
contacts_summary.txt  人工核对用摘要
```

截图（`screenshots/`）：

- `01-overview.png`：1EMA，默认配色，发色团与接触残基；
- `02-ligand.png`：1M17，药物结合口袋；
- `03-interface.png`：1BRS，双链界面 + 色盲友好配色。

## 6. 离线与"无外链"说明

- 无 `<script src=...>`、无 `<link href=...>`、无外部 `<a href="https://...">`；
- 应用代码不含 `fetch()`、`XMLHttpRequest` 或 `$3Dmol.download()`；
- 结构数据与库均以字符串形式内联，`addModel()` 解析的是内存字符串而非 URL；
- 页面不含外部字体、图标、图片；使用系统字体与 CSS 图形；
- 引用与文档链接只写在 `README.md`，不出现在交付的网页中。

## 7. README 三个问题

**1. 高亮残基的生物学意义**

这些残基分别构成 GFP 发色团微环境、EGFR 的 AQ4 药物结合口袋，以及 barnase–barstar 复合物的蛋白—蛋白界面，直接决定发色性质、药物识别与复合物高亲和力结合，是理解三类结构功能的关键位点。

**2. 视觉设计上的权衡**

采用浅灰底与冷灰 cartoon 作为默认，避免 3Dmol 默认的绿色/彩虹配色暴露"未自定义"；默认相机由 `zoomTo()` 自动取景，保证三个结构首屏都完整可见；`surface` 设为半透明并与目标分子的球棍样式组合，防止表面遮挡配体；1BRS 用深浅两种蓝区分两条链，接触残基用高对比底色标签；侧栏固定 302 px，把最大面积留给画布，窄屏时改为上下堆叠；另提供 Okabe-Ito 蓝/橙/绿的色盲友好方案。

**3. 耗时最长的一步**

最难的是"单文件 + 完全离线"：`file://` 下用 `fetch()` 读取本地 PDB 会被浏览器拦截，且 `addSurface()` 异步生成表面时直接导出图片会得到空白结果。最终通过把清洗后的 PDB 文本与库一起内联、导出前等待表面 Promise、并在预处理阶段预计算 CA 锚点坐标解决。

## 8. 仓库结构

```text
igem-drylab-2027-<pinyin-name>-task2/
├── README.md
├── AI_USAGE.md
├── index.html          单一离线交付物，双击运行
├── screenshots/        三张成品截图
└── prep/               原始 PDB、预处理与构建脚本
```
